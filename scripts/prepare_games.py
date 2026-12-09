"""Build all eight runnable variants from pinned upstream source and local changes."""

import argparse
import html
import json
import shutil
import tarfile
import urllib.request
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts.study import (
    BUILD, GAME_DIRECTORY, GAMES, LABELS, ROOT, SITE, board_seed, build_fingerprint, game_path,
)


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


def replace_block(path, start, end, replacement):
    source = path.read_text(encoding="utf-8")
    if source.count(start) != 1 or source.count(end) != 1 or source.index(end) <= source.index(start):
        raise ValueError(f"Expected one matching block in {path}")
    path.write_text(source[:source.index(start)] + replacement + source[source.index(end):], encoding="utf-8")


def add_stylesheet(changes, entry, name):
    shutil.copyfile(changes / name, entry.parent / name)
    insert(entry, "</head>", f'<link rel="stylesheet" href="{name}">\n</head>')


def modify_water_sort(changes, entry):
    add_stylesheet(changes, entry, "keyboard.css")
    start = '    <button class="btn-primary" id="btn-start"'
    insert(entry, start,
           '    <p class="over-sub keyboard-tip">Use the arrow keys to move between tubes. '
           'Press Space to choose a source tube, move to a destination, then press Space again to pour.</p>\n'
           + start)
    insert(entry, "    tubesEl.innerHTML = '';",
           "    cursor = 0;\n    tubesEl.innerHTML = '';")
    insert(entry, "      t.dataset.i = String(i);",
           "      t.dataset.i = String(i);\n"
           "      t.setAttribute('role', 'button');\n"
           "      t.setAttribute('aria-label', 'Tube ' + (i + 1));\n"
           "      t.tabIndex = i === cursor ? 0 : -1;")
    insert(entry, "      tubeEl.classList.toggle('sel', sel === i);",
           "      tubeEl.classList.toggle('sel', sel === i);\n"
           "      tubeEl.setAttribute('aria-pressed', String(sel === i));")
    insert(entry, "    tapTube(parseInt(el.dataset.i, 10));",
           "    focusTube(Number(el.dataset.i));\n    tapTube(cursor);")
    insert(entry, "  document.getElementById('btn-start').addEventListener('click', begin);",
           "  document.getElementById('btn-start').addEventListener('click', function () {\n"
           "    begin();\n    focusTube(cursor);\n  });")
    keyboard = (changes / "keyboard.js").read_text(encoding="utf-8")
    replace_block(entry, "  var cursor = 0;", "  function shareText() {", keyboard + "\n")


def modify_gem_match(changes, target):
    game = target / "game.js"
    animation = (changes / "match-animation.js").read_text(encoding="utf-8")
    replace_block(game, "  function resolve() {", "  function cellFromEvent(e) {", animation + "\n")
    insert(game, "  function onClick(e) {", "  async function onClick(e) {")
    insert(game, "    resolve();\n    busy = false;",
           "    canvas.dataset.resolving = 'true';\n"
           "    restartEl.disabled = true;\n"
           "    try {\n      await resolve();\n    } finally {\n"
           "      delete canvas.dataset.resolving;\n      restartEl.disabled = false;\n      busy = false;\n    }")
    insert(game, "  function draw() {", "  function draw(motion) {")
    insert(game, "        const x = c * TILE, y = r * TILE;",
           "        const x = c * TILE;\n"
           "        const from = motion?.fromRows?.get(r + ',' + c);\n"
           "        const y = (from === undefined ? r : from + (r - from) * motion.progress) * TILE;")
    drawing = (changes / "match-drawing.js").read_text(encoding="utf-8")
    insert(game, "        if (v < 0) continue;", "        if (v < 0) continue;\n" + drawing.rstrip())
    shine = "        roundRect(ctx, x + 11, y + 11, TILE - 22, (TILE - 22) / 2, 6); ctx.fill();"
    insert(game, shine, shine + "\n        ctx.restore();")


def modify_2048(changes, target, entry):
    add_stylesheet(changes, entry, "highest-tile.css")
    actuator = target / "js/html_actuator.js"
    insert(actuator, "if (tile) this.addTile(tile);",
           "if (tile) this.addTile(tile, tile.value === metadata.maxTile);")
    insert(actuator, "HTMLActuator.prototype.addTile = function (tile) {",
           "HTMLActuator.prototype.addTile = function (tile, isHighest) {")
    superclass = '  if (tile.value > 2048) wrapper.classList.add("tile-super");'
    insert(actuator, superclass, superclass + '\n  if (isHighest) wrapper.classList.add("tile-highest");')
    label = '  if (emoji) inner.setAttribute("aria-label", String(tile.value));'
    insert(actuator, label, label + '\n  if (isHighest) inner.setAttribute("aria-label", tile.value + ", highest tile");')


def modify_retroban(changes, target, entry):
    add_stylesheet(changes, entry, "tutorial.css")
    shutil.copyfile(changes / "tutorial.js", entry.parent / "tutorial.js")
    tutorial = (changes / "tutorial.html").read_text(encoding="utf-8")
    replace_block(entry, '        <dialog id="splash-screen">', '        <dialog id="collection-selector">', tutorial)
    insert(entry, "<sokoban-game></sokoban-game>", '<sokoban-game tabindex="0"></sokoban-game>')
    script = '    <script src="js/game.js" defer></script>'
    insert(entry, script, '    <script src="tutorial.js" defer></script>\n' + script)
    game = target / "js/game.js"
    insert(game, 'const okButton = el.splash.querySelector("button");',
           'const okButton = el.splash.querySelector("[data-tutorial-play]");')
    insert(game, "    function onKeyUp(e) {\n        switch (e.key)",
           "    function onKeyUp(e) {\n        if (el.splash.open) return;\n        switch (e.key)")
    insert(game, "                    el.game.paused = false;",
           "                    el.game.paused = false;\n                    el.game.focus();")


def apply_change(game, target, entry):
    changes = ROOT / "games" / game / "modified"
    if game == "water-sort":
        modify_water_sort(changes, entry)
    elif game == "gem-match":
        modify_gem_match(changes, target)
    elif game == "2048":
        modify_2048(changes, target, entry)
    elif game == "retroban":
        modify_retroban(changes, target, entry)


def build_game(site, game, config):
    archive = upstream_archive(game, config)
    original = site / GAME_DIRECTORY / game / LABELS["original"]
    modified = site / GAME_DIRECTORY / game / LABELS["modified"]
    extract_files(archive, config["files"], original)
    shutil.copytree(original, modified, dirs_exist_ok=True)
    for version, target in [("original", original), ("modified", modified)]:
        entry = target / config["entry"]
        site_root = "../" * len(entry.parent.relative_to(site).parts)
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


def write_launcher(site):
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
<p>These are the revised builds for practice. Use the links in your revised rating sheet for the scored session.</p>
<ul>""" + "\n".join(links) + "</ul></body></html>\n"
    (site / "index.html").write_text(source, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zip", action="store_true", help="Package the playable site for static hosting.")
    args = parser.parse_args()
    BUILD.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=BUILD, prefix="prepare-") as temporary:
        site = Path(temporary) / "site"
        site.mkdir()
        shutil.copyfile(ROOT / "scripts/study_start.js", site / "study-start.js")
        for game, config in GAMES.items():
            build_game(site, game, config)
            print(f"{config['name']}: {config['revision'][:12]} → A and B")
        write_launcher(site)
        revision = build_fingerprint(site)
        (site / "study-build.json").write_text(json.dumps({"build_revision": revision}) + "\n", encoding="utf-8")
        previous = Path(temporary) / "previous"
        if SITE.exists():
            SITE.rename(previous)
        try:
            site.rename(SITE)
        except OSError:
            if previous.exists():
                previous.rename(SITE)
            raise
    print(f"Built eight game versions in {SITE.relative_to(ROOT)} ({revision[:12]})")
    if args.zip:
        shutil.make_archive(str(BUILD / "playtest-games"), "zip", root_dir=SITE)
        print("Upload package saved to .build/playtest-games.zip")


if __name__ == "__main__":
    main()
