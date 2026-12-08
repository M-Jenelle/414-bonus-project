"""Build all eight runnable variants from pinned upstream source and local changes."""

import argparse
import html
import shutil
import tarfile
import urllib.request

from scripts.study import BUILD, GAMES, LABELS, ROOT, SITE, board_seed, game_path


def upstream_archive(game, config):
    archives = BUILD / "archives"
    revision = config["revision"]
    path = archives / f"{game}-{revision}.tar.gz"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        url = f"https://codeload.github.com/{config['repository']}/tar.gz/{revision}"
        temporary = path.with_suffix(".download")
        try:
            with urllib.request.urlopen(url, timeout=60) as response:
                with temporary.open("wb") as destination:
                    shutil.copyfileobj(response, destination)
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)
    return path


def extract_files(archive_path, selected, target):
    with tarfile.open(archive_path, "r:gz") as archive:
        for member in archive:
            relative = member.name.partition("/")[2]
            if not any(relative == item or relative.startswith(item + "/") for item in selected):
                continue
            member.name = relative
            archive.extract(member, target, filter="data")
    for item in selected:
        if not (target / item).exists():
            raise ValueError(f"{archive_path.name} is missing {item}")


def insert(path, anchor, replacement):
    source = path.read_text(encoding="utf-8")
    if source.count(anchor) != 1:
        raise ValueError(f"Expected exactly one modification anchor in {path}")
    path.write_text(source.replace(anchor, replacement), encoding="utf-8")


def apply_change(game, target, entry):
    changes = ROOT / "games" / game / "modified"
    if game in {"water-sort", "gem-match"}:
        css = "selection.css" if game == "water-sort" else "moves.css"
        shutil.copyfile(changes / css, entry.parent / css)
        insert(entry, "</head>", f'<link rel="stylesheet" href="{css}">\n</head>')
    elif game == "2048":
        start = '<p class="game-explanation">'
        source = entry.read_text(encoding="utf-8")
        before, _, tail = source.partition(start)
        _, end, after = tail.partition("</p>")
        if not end:
            raise ValueError("Instructions paragraph missing from 2048")
        instructions = (changes / "instructions.html").read_text(encoding="utf-8").strip()
        entry.write_text(f"{before}{start}\n      {instructions}\n    </p>{after}", encoding="utf-8")
    elif game == "retroban":
        # Retroban defines tile styles inside a shadow root.
        css = (changes / "goals.css").read_text(encoding="utf-8")
        insert(target / "js/game.js", ".tile.crate {", css + ".tile.crate {")


def build_game(game, config):
    archive = upstream_archive(game, config)
    original = SITE / "games" / game / LABELS["original"]
    modified = SITE / "games" / game / LABELS["modified"]
    extract_files(archive, config["files"], original)
    shutil.copytree(original, modified, dirs_exist_ok=True)
    for version, target in [("original", original), ("modified", modified)]:
        entry = target / config["entry"]
        site_root = "../" * len(entry.parent.relative_to(SITE).parts)
        insert(entry, "<head>", f'<head>\n<script src="{site_root}study-start.js"></script>')
        if game == "2048":
            # The upstream worker uses a shared origin cache. For the study, leave
            # network delivery in place so a variant cannot serve the other's files.
            bootstrap = target / "js/bootstrap.js"
            insert(bootstrap, "var offlineAvailable = false;", "var offlineAvailable = true;")
            insert(bootstrap, "if ('serviceWorker' in navigator && /^https?:$/.test(location.protocol)) {",
                   "if (!offlineAvailable) {")
        if version == "modified":
            apply_change(game, target, entry)


def write_launcher():
    links = []
    for game, config in GAMES.items():
        seed = board_seed("pilot", game)
        variants = " · ".join(
            f'<a href="{html.escape(game_path(game, version, seed).lstrip("/"), quote=True)}">Build {label.upper()}</a>'
            for version, label in LABELS.items()
        )
        links.append(f"<li>{html.escape(config['name'])} {variants}</li>")
    source = """<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>STATS 414 playtest builds</title></head>
<body><h1>STATS 414 playtest builds</h1>
<p>These links are for piloting. Use the participant's assigned links for the scored session.</p>
<ul>""" + "\n".join(links) + "</ul></body></html>\n"
    (SITE / "index.html").write_text(source, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zip", action="store_true", help="Package the playable site for static hosting.")
    args = parser.parse_args()
    SITE.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / "scripts/study_start.js", SITE / "study-start.js")
    for game, config in GAMES.items():
        build_game(game, config)
        print(f"{config['name']}: {config['revision'][:12]} → A and B")
    write_launcher()
    print(f"Built eight game versions in {SITE.relative_to(ROOT)}")
    if args.zip:
        shutil.make_archive(str(BUILD / "playtest-games"), "zip", root_dir=SITE)
        print("Upload package saved to .build/playtest-games.zip")


if __name__ == "__main__":
    main()
