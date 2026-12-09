"""Guide a facilitator through one participant's assigned games."""

import argparse
from urllib.parse import urlsplit

from scripts.study import (
    BASE_URL, GAMES, HUMAN_FIELDS, HUMAN_SETUP, LABELS, ORIGINAL_FIRST, PARTICIPANTS,
    QUESTIONS, RATINGS, ROOT, append_row, board_seed, game_path, read_rows,
)


def schedule(participant):
    games = list(GAMES)
    start = PARTICIPANTS.index(participant) % len(games)
    for game in games[start:] + games[:start]:
        variants = tuple(LABELS)
        if participant not in ORIGINAL_FIRST[game]:
            variants = variants[::-1]
        seed = board_seed("human", participant, game)
        for version in variants:
            yield game, version, variants[0], game_path(game, version, seed)


def ask(question):
    while True:
        raw = input(f"{question}\n  Rating (1–10) ").strip()
        if raw in [str(i) for i in range(1, 11)]:
            return int(raw)
        print("Enter one whole number from 1 through 10.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("participant", choices=PARTICIPANTS)
    parser.add_argument("--links", action="store_true", help="Show the schedule without asking for ratings.")
    parser.add_argument("--base-url", default=BASE_URL, help="Hosted site URL. Defaults to the local game server.")
    args = parser.parse_args()
    base_url = args.base_url.rstrip("/")
    url = urlsplit(base_url)
    if url.scheme not in {"http", "https"} or not url.hostname or url.query or url.fragment:
        parser.error("--base-url must be an http:// or https:// site URL without a query or fragment.")
    path = ROOT / "data/human_scores.csv"
    done = {
        (row["game"], row["version"])
        for row in read_rows(path)
        if row["participant_id"] == args.participant and all(row[k] for k in RATINGS)
    }
    print(f"{args.participant} · Facilitator schedule")
    if not args.links:
        print("Use the same script and exposure limit for both builds. Ask for ratings before opening the next link.")
        print("You can interrupt between sessions and rerun this command to continue.")
    for index, (game, version, first, route) in enumerate(schedule(args.participant), start=1):
        print(f"\n{index}. {GAMES[game]['name']} · Build {LABELS[version].upper()}")
        if (game, version) in done:
            print("   Ratings saved")
            continue
        print(f"   {base_url}{route}")
        print(f"   {HUMAN_SETUP[game]}")
        print(f"   {GAMES[game]['limit']}")
        if args.links:
            continue
        input("Press Enter after the participant stops playing. ")
        scores = {key: ask(question) for key, question in zip(RATINGS, QUESTIONS)}
        row = {
            "participant_id": args.participant, "game": game, "version": version,
            "first_version": first, **scores, "total": sum(scores.values()),
            "functionality_pro": input("What worked well? ").strip(),
            "functionality_con": input("What got in the way? ").strip(),
            "play_notes": input("Facilitator note, if any. Use participant IDs. ").strip(),
        }
        append_row(path, HUMAN_FIELDS, row)
        print("   Ratings saved")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        raise SystemExit("\nSession paused. Completed rows are saved.")
