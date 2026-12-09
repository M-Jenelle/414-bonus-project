import csv
import hashlib
import json
from pathlib import Path
from urllib.parse import urlencode


ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / ".build"
SITE = BUILD / "site"
GAME_DIRECTORY = "revised/games"
GAMES = json.loads((ROOT / "games/sources.json").read_text(encoding="utf-8"))
LABELS = {"original": "a", "modified": "b"}
PARTICIPANTS = [f"P{i:02}" for i in range(1, 7)]
ORIGINAL_FIRST = {
    "water-sort": {"P02", "P03", "P04"},
    "gem-match": {"P03", "P05", "P06"},
    "2048": {"P01", "P02", "P03"},
    "retroban": {"P03", "P04", "P06"},
}
BASE_URL = "http://127.0.0.1:8000"
RATINGS = ("engagement", "functionality", "willingness")
QUESTIONS = (
    "How engaging was this session? Rate from 1 (held little attention) to 10 (held attention throughout).",
    "How well did the game function during play? Rate from 1 (very hard to operate) to 10 (worked clearly and reliably).",
    "If you had more time now, how willing would you be to keep playing? Rate from 1 (would stop) to 10 (would definitely continue).",
)
INPUT_LIMIT = 20
WATER_KEYBOARD_GUIDANCE = "Try your first pour using the arrow keys and Space. Then use either the mouse or the keyboard."
HUMAN_SETUP = {
    "water-sort": "Read the opening instructions and start the game. " + WATER_KEYBOARD_GUIDANCE,
    "gem-match": "Use the starting board.",
    "2048": "Use the default 4×4 board.",
    "retroban": "Click to start. Follow any screens you see before playing Novoban level 1.",
}
HUMAN_FIELDS = (
    "participant_id", "game", "version", "first_version", *RATINGS, "total",
    "functionality_pro", "functionality_con", "play_notes",
)
AI_FIELDS = (
    "game", "version", "trial", *RATINGS, "total", "functionality_pro",
    "functionality_con", "evidence_path",
)


def board_seed(*parts):
    """Stable 32 bit seed. Human versions share a seed within each game pair."""
    text = "|".join(("stats414", *parts))
    return int.from_bytes(hashlib.sha256(text.encode()).digest()[:4], "big")


def game_path(game, version, seed):
    directory = GAMES[game]["entry"].removesuffix("index.html")
    return f"/{GAME_DIRECTORY}/{game}/{LABELS[version]}/{directory}?{urlencode({'seed': seed})}"


def fingerprint(root, paths):
    digest = hashlib.sha256()
    for path in sorted(paths):
        digest.update(path.relative_to(root).as_posix().encode())
        digest.update(b"\0")
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def build_fingerprint(site=SITE):
    return fingerprint(site, [
        path for path in site.rglob("*") if path.is_file() and path != site / "study-build.json"
    ])


def read_rows(path):
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))


def append_row(path, fields, row):
    empty = not path.exists() or path.stat().st_size == 0
    with path.open("a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        if empty:
            writer.writeheader()
        writer.writerow(row)
