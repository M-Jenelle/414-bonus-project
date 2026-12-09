"""Run independent scored playthroughs with fresh browser and model state."""

import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from uuid import uuid4

from agent.api import DEFAULT_MODEL, ApiError, Evaluator, config
from agent.browser import CONTROLS, VIEWPORT, GameBoard, launch_chromium, serve_games
from scripts.study import (
    AI_FIELDS, BUILD, GAMES, INPUT_LIMIT, LABELS, QUESTIONS, RATINGS, ROOT, SITE,
    append_row, board_seed, build_fingerprint, fingerprint, game_path, read_rows,
)


SCORES = ROOT / "data/ai_scores.csv"
LOGS = ROOT / "agent/logs"
STRING = {"type": "string"}
NAVIGATION_LIMIT = 24
TOTAL_NAVIGATION_LIMIT = 80
RATING_SCHEMA = {
    **{key: {"type": "integer", "minimum": 1, "maximum": 10} for key in RATINGS},
    "functionality_pro": STRING,
    "functionality_con": STRING,
    "play_examples": {"type": "array", "items": STRING, "minItems": 2, "maxItems": 2},
}


def save_log(path, record):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temporary.replace(path)


def play_trial(browser, evaluator, base, game, version, number, pilot, revisions):
    label = f"Trial {number}"
    attempt = uuid4().hex[:12]
    root = BUILD / "ai-pilot" if pilot else LOGS
    folder = root / game / version / f"trial-{number}-{attempt}"
    folder.mkdir(parents=True)
    transcript = folder / "transcript.json"
    seed = board_seed("ai-pilot" if pilot else "ai", game, version, str(number))
    route = game_path(game, version, seed)
    game_config = GAMES[game]
    choices, max_batch, controls = CONTROLS[game]
    intro = (ROOT / "agent/prompt.txt").read_text(encoding="utf-8").format(
        game=game_config["name"], limit=game_config["limit"], controls=controls,
    )
    record = {
        "game": game, "version": version, "trial": label, "attempt": attempt,
        "pilot": pilot, "status": "running", "seed": seed, "route": route,
        "upstream_revision": game_config["revision"], "model_requested": evaluator.model,
        **revisions,
        "reasoning_effort": "low", "viewport": VIEWPORT, "browser_version": browser.version,
        "started_at_utc": datetime.now(timezone.utc).isoformat(), "steps": [],
    }
    context = None
    try:
        context = browser.new_context(viewport=VIEWPORT, locale="en-US", service_workers="block")
        board = GameBoard(context, game, base + route)
        instructions = board.open()
        if instructions:
            (folder / "instructions.jpg").write_bytes(instructions)
        history = []
        count = 0
        navigation = 0
        since_input = 0
        matches = 0
        latest_frames = []
        recent_match_frames = []
        stop = "input limit"
        while count < INPUT_LIMIT:
            if board.ended():
                stop = "game ended"
                break
            if since_input >= NAVIGATION_LIMIT or navigation >= TOTAL_NAVIGATION_LIMIT:
                stop = "navigation limit"
                break
            batch = min(max_batch, INPUT_LIMIT - count)
            prompt = (
                f"{intro}\nInputs used {count} of {INPUT_LIMIT}. "
                f"Choose one to {batch} new inputs and give a short observation of the current screen. "
                "If you have tried at least four inputs and cannot find a way to progress, "
                "describe the obstacle, set stuck to true, and give an empty actions list. "
                "Otherwise set stuck to false.\n"
                "The final image shows the current state. Any preceding images show instructions or earlier moments in this session.\n"
                + "\n".join(history)
            )
            screenshot = board.capture()
            shot = f"step-{len(history) + 1:02}.jpg"
            (folder / shot).write_bytes(screenshot)
            use_instructions = instructions is not None and not history
            image_names = (["instructions.jpg"] if use_instructions else []) + latest_frames + [shot]
            images = [(folder / name).read_bytes() for name in image_names]
            response = evaluator.respond(prompt, images, {
                "actions": {"type": "array", "items": {"type": "string", "enum": list(choices)}, "maxItems": batch},
                "observation": STRING,
                "stuck": {"type": "boolean"},
            })
            answer = response["answer"]
            step = {
                "prompt": prompt, "images": image_names,
                **response, "performed": [],
            }
            record["steps"].append(step)
            save_log(transcript, record)
            actions = answer["actions"]
            if answer["stuck"] and count >= 4 and not actions:
                stop = "evaluator reported being stuck"
                history.append(f"Observed obstacle: {answer['observation']}")
                break
            if not actions or len(actions) > batch or any(action not in choices for action in actions):
                raise ApiError("The evaluator did not choose valid gameplay inputs.")
            result = board.play(
                actions, INPUT_LIMIT - count,
                min(NAVIGATION_LIMIT - since_input, TOTAL_NAVIGATION_LIMIT - navigation),
            )
            step.update(performed=result.performed, inputs=result.inputs, navigation=result.navigation)
            count += result.inputs
            navigation += result.navigation
            since_input = result.navigation if result.inputs else since_input + result.navigation
            matches += result.matches
            latest_frames = []
            for elapsed, frame in result.frames:
                name = f"step-{len(history) + 1:02}-after-{elapsed:04}ms.jpg"
                (folder / name).write_bytes(frame)
                latest_frames.append(name)
            if latest_frames:
                recent_match_frames = latest_frames
                step["after_action_images"] = latest_frames
            history.append(
                f"Observed: {answer['observation']} | Inputs then sent: {', '.join(result.performed)}"
            )
            save_log(transcript, record)
        if not count:
            raise RuntimeError("No gameplay inputs reached the assigned game.")
        screenshot = board.capture()
        (folder / "final.jpg").write_bytes(screenshot)
        prompt = (
            f"{intro}\nPlay is over after {count} inputs. Stop reason: {stop}. "
            "Describe two concrete actions and what happened on screen. Rate the session using "
            "three whole numbers. Briefly give one functionality pro and one functionality con "
            "or say none observed. Describe only effects supported by the screenshots and action history. "
            "If multiple images are included, the last one is the final screen.\n"
            + "\n".join(QUESTIONS) + "\n\n"
            + "\n".join(history)
        )
        image_names = recent_match_frames + ["final.jpg"]
        rating = evaluator.respond(prompt, [(folder / name).read_bytes() for name in image_names], RATING_SCHEMA)
        record["rating_response"] = {"prompt": prompt, "images": image_names, **rating}
        values = rating["answer"]
        if any(type(values[key]) is not int or not 1 <= values[key] <= 10 for key in RATINGS):
            raise ApiError("A rating was outside the 1–10 scale.")
        row = {
            "game": game, "version": version, "trial": label,
            **{key: values[key] for key in (*RATINGS, "functionality_pro", "functionality_con")},
            "total": sum(values[key] for key in RATINGS),
            "evidence_path": str(transcript.relative_to(ROOT)),
        }
        record.update(
            status="completed", inputs=count, navigation_inputs=navigation,
            successful_swaps=matches if game == "gem-match" else None,
            stop=stop, score_row=row,
        )
        save_log(transcript, record)
        return row
    except (Exception, KeyboardInterrupt) as exc:
        record.update(status="failed", error=str(exc).replace(evaluator.key, "[redacted]"))
        save_log(transcript, record)
        print(f"Attempt saved to {transcript.relative_to(ROOT)}", flush=True)
        raise
    finally:
        if context:
            context.close()


def scored_schedule(count):
    for number in range(1, count + 1):
        for index, game in enumerate(GAMES):
            variants = tuple(LABELS)
            if (number + index) % 2 == 0:
                variants = variants[::-1]
            for version in variants:
                yield game, version, number


def current_revisions():
    manifest = SITE / "study-build.json"
    if not manifest.is_file():
        raise RuntimeError("Build the revised games first with python -m scripts.prepare_games.")
    build_revision = build_fingerprint()
    if json.loads(manifest.read_text(encoding="utf-8"))["build_revision"] != build_revision:
        raise RuntimeError("The game files differ from the build manifest. Rebuild before collecting scores.")
    paths = [
        ROOT / name for name in (
            "agent/api.py", "agent/browser.py", "agent/prompt.txt", "agent/run.py",
            "games/sources.json", "scripts/study.py",
        )
    ]
    return {"build_revision": build_revision, "runner_revision": fingerprint(ROOT, paths)}


def completed_trials(model, revisions):
    existing = read_rows(SCORES)
    seen = {(r["game"], r["version"], r["trial"]) for r in existing}
    if len(existing) != len(seen):
        raise RuntimeError("Duplicate rows in ai_scores.csv. Resolve those rows before resuming.")
    for row in existing:
        path = (ROOT / row["evidence_path"]).resolve()
        if not path.is_relative_to(LOGS.resolve()) or not path.is_file():
            raise RuntimeError(f"Missing AI evidence for {row['game']} {row['version']} {row['trial']}.")
        record = json.loads(path.read_text(encoding="utf-8"))
        if any(record.get(key) != value for key, value in revisions.items()):
            raise RuntimeError("ai_scores.csv contains another game or runner revision. Use a new score file.")
    # Recover a completed trial if the process stopped between logging and CSV write.
    for path in sorted(LOGS.glob("*/*/*/transcript.json")):
        record = json.loads(path.read_text(encoding="utf-8"))
        if record["status"] != "completed":
            continue
        if any(record.get(key) != value for key, value in revisions.items()):
            continue
        if record["model_requested"] != model:
            raise RuntimeError("Use the same OPENAI_MODEL as the existing scored trials.")
        row = record["score_row"]
        key = (row["game"], row["version"], row["trial"])
        if key not in seen:
            append_row(SCORES, AI_FIELDS, row)
            seen.add(key)
    return seen


def run_trials(pending, settings, evaluator, revisions, collect, workers):
    from playwright.sync_api import sync_playwright

    def run_one(task):
        game, version, number = task
        print(f"{game} · {version} · Trial {number}", flush=True)
        with sync_playwright() as tools:
            browser = launch_chromium(tools, settings["PLAYTEST_BROWSER"] or None)
            try:
                return play_trial(browser, evaluator, base, game, version, number, not collect, revisions)
            finally:
                browser.close()

    with serve_games() as base, ThreadPoolExecutor(max_workers=workers) as pool:
        # Only queue one group at a time so an API access error cannot start the entire experiment.
        for start in range(0, len(pending), workers):
            futures = [pool.submit(run_one, task) for task in pending[start:start + workers]]
            failures = []
            for future in futures:
                try:
                    row = future.result()
                except Exception as error:
                    failures.append(error)
                    continue
                if collect:
                    append_row(SCORES, AI_FIELDS, row)
                print(f"   {row['total']}/30 · {row['evidence_path']}", flush=True)
            if failures:
                raise failures[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--pilot", choices=GAMES, help="Run one billable practice trial outside the score CSV.")
    mode.add_argument("--pilots", action="store_true", help="Run a practice trial on each of the eight builds.")
    mode.add_argument("--collect", action="store_true", help="Run the billable scored experiment.")
    parser.add_argument("--version", choices=LABELS, default="original", help="Pilot version.")
    parser.add_argument("--trials", default=5, type=int, help="Scored trial count per version per game.")
    parser.add_argument("--limit", type=int, help="Stop after this many new scored trials.")
    parser.add_argument("--workers", type=int, choices=range(1, 5), default=1, help="Concurrent independent browser sessions.")
    args = parser.parse_args()
    if args.trials < 5 or (args.limit is not None and args.limit < 1):
        parser.error("Use at least five trials per version and a positive --limit.")
    settings = config()
    key = settings["OPENAI_API_KEY"]
    if not key:
        raise RuntimeError("OPENAI_API_KEY is missing. Add it to the ignored project .env and retry.")
    model = settings["OPENAI_MODEL"] or DEFAULT_MODEL
    evaluator = Evaluator(key, model)
    revisions = current_revisions()
    completed = completed_trials(model, revisions) if args.collect else set()
    if args.pilot:
        pending = [(args.pilot, args.version, 1)]
    elif args.pilots:
        pending = list(scored_schedule(1))
    else:
        pending = [
            (game, version, number) for game, version, number in scored_schedule(args.trials)
            if (game, version, f"Trial {number}") not in completed
        ][:args.limit]
    if not pending:
        print("All requested trials are already recorded.")
        return

    print(f"{len(pending)} new trial(s) using {model}.", flush=True)
    run_trials(pending, settings, evaluator, revisions, args.collect, args.workers)


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, KeyboardInterrupt) as error:
        raise SystemExit(str(error) or "Stopped. Completed trials are saved.") from None
