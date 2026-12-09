"""Check score coverage and generate the report tables from the raw CSVs."""

import argparse
import re
from collections import Counter, defaultdict
from fractions import Fraction

from scripts.study import BUILD, GAMES, LABELS, PARTICIPANTS, RATINGS, ROOT, read_rows


def validated_rows(filename, group, errors):
    rows = []
    keys = set()
    for line, row in enumerate(read_rows(ROOT / "data" / filename), start=2):
        try:
            game, version = row["game"], row["version"]
            if game not in GAMES or version not in LABELS:
                raise ValueError("unknown game or version")
            if group == "Human":
                identity = row["participant_id"]
                if identity not in PARTICIPANTS or row["first_version"] not in LABELS:
                    raise ValueError("invalid participant ID or first version")
            else:
                identity = row["trial"]
                if not re.fullmatch(r"Trial [1-9][0-9]*", identity):
                    raise ValueError("invalid trial label")
                evidence = (ROOT / row["evidence_path"]).resolve()
                if not evidence.is_relative_to(ROOT) or not evidence.is_file():
                    raise ValueError("missing or invalid evidence path")
            key = (game, version, identity)
            if key in keys:
                raise ValueError("duplicate game, version, and ID")
            ratings = {field: int(row[field]) for field in RATINGS}
            if any(value < 1 or value > 10 for value in ratings.values()):
                raise ValueError("rating outside 1–10")
            total = sum(ratings.values())
            if row.get("total") and int(row["total"]) != total:
                raise ValueError("total does not match the three ratings")
            keys.add(key)
            rows.append({**row, **ratings, "total": total})
        except (KeyError, TypeError, ValueError) as error:
            errors.append(f"{filename} row {line} · {error}")
    return rows


def check_coverage(humans, ai, errors):
    for game in GAMES:
        firsts = defaultdict(set)
        versions_by_person = defaultdict(set)
        for row in humans:
            if row["game"] == game:
                person = row["participant_id"]
                firsts[person].add(row["first_version"])
                versions_by_person[person].add(row["version"])
        pairs = sum(versions == set(LABELS) for versions in versions_by_person.values())
        ai_counts = Counter(row["version"] for row in ai if row["game"] == game)
        print(
            f"{GAMES[game]['name']} · Human pairs {pairs}/6 · "
            f"AI original {ai_counts['original']}/5, modified {ai_counts['modified']}/5",
            flush=True,
        )
        if pairs != len(PARTICIPANTS):
            errors.append(f"{game}: expected both versions for P01 through P06.")
        elif any(len(values) != 1 for values in firsts.values()):
            errors.append(f"{game}: a participant has conflicting first versions.")
        elif Counter(next(iter(choices)) for choices in firsts.values()) != {"original": 3, "modified": 3}:
            errors.append(f"{game}: expected three participants in each first-version group.")


def check_ai_coverage(ai, errors):
    for game in GAMES:
        for version in LABELS:
            trials = {row["trial"] for row in ai if row["game"] == game and row["version"] == version}
            if not {f"Trial {n}" for n in range(1, 6)} <= trials:
                errors.append(f"{game} {version}: missing one or more of Trials 1–5.")


def mean(rows, category):
    return Fraction(sum(row[category] for row in rows), len(rows))


def direction(delta):
    return "modified" if delta > 0 else "original" if delta < 0 else "tie"


def table(head, rows):
    header = [head, ["---"] * len(head)]
    return "\n".join("| " + " | ".join(values) + " |" for values in [*header, *rows])


def markdown_results(humans, ai):
    text = []
    for game, details in GAMES.items():
        ai_game = [row for row in ai if row["game"] == game]
        groups = [("AI", ai_game)]
        if humans is not None:
            human_game = [row for row in humans if row["game"] == game]
            groups.insert(0, ("Human", human_game))
        totals = {}
        means = []
        for group, group_rows in groups:
            for version in LABELS:
                rows = [row for row in group_rows if row["version"] == version]
                scores = [mean(rows, col) for col in (*RATINGS, "total")]
                means.append([group, version, str(len(rows)), *(f"{float(x):.2f}" for x in scores)])
                totals[group, version] = scores[-1]
        text.extend([
            f"### {details['name']}",
            table(["Group", "Version", "n", "Engagement", "Functionality", "Willingness", "Total /30"], means),
        ])
        ai_delta = totals["AI", "modified"] - totals["AI", "original"]
        if humans is not None:
            paired = {(row["participant_id"], row["version"]): row["total"] for row in human_game}
            changes = [paired[person, "modified"] - paired[person, "original"] for person in PARTICIPANTS]
            paired_values = ", ".join(f"{person} {change:+}" for person, change in zip(PARTICIPANTS, changes))
            human_delta = totals["Human", "modified"] - totals["Human", "original"]
            text.append(
                f"Human mean paired difference (modified − original) **{float(human_delta):+.2f}**. "
                f"{sum(x > 0 for x in changes)} participants rated modified higher, "
                f"{changes.count(0)} tied, and {sum(x < 0 for x in changes)} rated original higher. "
                f"The paired differences were {paired_values}. "
                f"Higher mean total for humans **{direction(human_delta)}**."
            )
        text.append(
            f"The AI mean difference (modified − original) was **{float(ai_delta):+.2f}**. "
            f"AI preference by mean total **{direction(ai_delta)}**."
        )
        trials = sorted(ai_game, key=lambda x: (int(x["trial"].split()[1]), x["version"] != "original"))
        text.append(table(
            ["AI trial", "Version", "Engagement", "Functionality", "Willingness", "Total /30"],
            [[row["trial"], row["version"], *(str(row[key]) for key in (*RATINGS, "total"))] for row in trials],
        ))
    return "\n\n".join(text)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--report", action="store_true", help="Fill the local report draft after checks pass.")
    mode.add_argument("--ai-only", action="store_true", help="Summarize completed AI trials before human collection finishes.")
    args = parser.parse_args()
    errors = []
    ai = validated_rows("ai_scores.csv", "AI", errors)
    humans = None
    if not args.ai_only:
        humans = validated_rows("human_scores.csv", "Human", errors)
        check_coverage(humans, ai, errors)
    check_ai_coverage(ai, errors)
    if errors:
        raise SystemExit("Score collection is incomplete or needs correction.\n" + "\n".join(f"- {item}" for item in errors))
    BUILD.mkdir(exist_ok=True)
    results = markdown_results(humans, ai)
    result_path = BUILD / ("ai-results.md" if args.ai_only else "results.md")
    result_path.write_text(results + "\n", encoding="utf-8")
    print(f"Results tables saved to {result_path.relative_to(ROOT)}")
    if args.report:
        draft = (ROOT / "report/draft.md").read_text(encoding="utf-8")
        (BUILD / "report.md").write_text(draft.replace("<!-- Fill from analysis.summarize -->", results), encoding="utf-8")
        print("Report with tables saved to .build/report.md")


if __name__ == "__main__":
    main()
