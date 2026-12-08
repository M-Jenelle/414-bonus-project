"""Export one editable Word playtest sheet for each participant."""

import argparse
import shutil
import subprocess
from urllib.parse import urlsplit

from scripts.human import schedule
from scripts.study import GAMES, LABELS, PARTICIPANTS, QUESTIONS, ROOT


def sheet(participant, base_url):
    setup = {
        "water-sort": "Read the opening instructions, then click Start.",
        "gem-match": "Use the starting board.",
        "2048": "Use the default 4×4 board. Scroll below the board to read the directions before playing.",
        "retroban": "Click to start. On Novoban level 1, press H for the directions, then close them.",
    }
    stop_rules = "\n".join(
        f"| {game['name']} | {setup[key]} {game['limit']} |"
        for key, game in GAMES.items()
    )
    questions = "\n".join(f"{number}. {question}" for number, question in enumerate(QUESTIONS, start=1))
    ratings = "\n".join(
        f"| {number} | [{GAMES[game]['name']} ({LABELS[version].upper()})]({base_url}{path}) | | | | | |"
        for number, (game, version, _first, path) in enumerate(schedule(participant), start=1)
    )
    return f"""# Game playtest for {participant}

Open the eight game links in order on a computer with a keyboard. After each play, fill out its row **before opening the next link**. Return this sheet to the facilitator when all eight rows are filled. Use the participant ID shown above.

Play naturally. Use single clicks or key taps and count attempted inputs too. Stay on the starting board and leave restart, undo, hints, and autoplay alone.

## When to stop

| Game | Setup and stopping rule |
| ---- | ----------------------- |
{stop_rules}

## Rating questions

Use three whole numbers from 1 to 10 after each play.

{questions}

## Your links and ratings

| Play | Game link | Engagement | Functionality | Keep playing | Worked well | Got in the way |
| ---: | :-------- | :--------- | :------------ | :----------- | :---------- | :------------- |
{ratings}

If you played out of order or stopped early, tell the facilitator which play number and what happened.
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", required=True, help="HTTPS address of the hosted game builds.")
    args = parser.parse_args()
    base_url = args.base_url.rstrip("/")
    url = urlsplit(base_url)
    if url.scheme != "https" or not url.hostname or url.query or url.fragment:
        parser.error("--base-url must be an HTTPS site URL without a query or fragment.")
    pandoc = shutil.which("pandoc")
    if pandoc is None:
        raise SystemExit("Pandoc is required to export the editable Word sheets.")
    destination = ROOT / "private/playtest-sheets"
    destination.mkdir(parents=True, exist_ok=True)
    for participant in PARTICIPANTS:
        path = destination / f"{participant}_Rating_Sheet.docx"
        if path.exists():
            print(f"Keeping existing {path.relative_to(ROOT)}")
            continue
        subprocess.run(
            [pandoc, "--from=markdown", "--to=docx", "--output", str(path)],
            input=sheet(participant, base_url), text=True, encoding="utf-8", check=True,
        )
        print(path.relative_to(ROOT))


if __name__ == "__main__":
    main()
