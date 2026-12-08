"""Exercise the same browser controls as the evaluator without calling a model."""

from playwright.sync_api import sync_playwright

from agent.api import config
from agent.browser import VIEWPORT, GameBoard, launch_chromium, serve_games
from scripts.study import BUILD, GAMES, LABELS, board_seed, game_path


def check_rendering_and_play(board, game, modified):
    page = board.page
    if game == "water-sort":
        board.play(["1"])
        selected = page.locator(".tube.sel")
        assert selected.count() == 1, "Selecting a tube must change the board."
        style = selected.evaluate("(tube) => getComputedStyle(tube).outlineStyle")
        assert (style == "solid") == modified, "The selected tube outline must match the version."
        board.play(["4"])
        assert page.locator("#hud-moves").inner_text() == "1", "A legal pour must count as a move."
        assert selected.count() == 0, "Pouring must clear the tube selection."
    elif game == "gem-match":
        moves = page.locator("#moves")
        assert moves.inner_text() == "20", "A new Gem Match board must start with 20 moves."
        scale = moves.evaluate("(el) => getComputedStyle(el).transform")
        assert (scale == "matrix(1.24, 0, 0, 1.24, 0, 0)") == modified
        # These cells make a match on the fixed pilot board seed.
        board.play(["35", "34"])
        assert moves.inner_text() == "19", "A successful match must consume a move."
        assert int(page.locator("#score").inner_text()) > 0, "A successful match must score."
    elif game == "2048":
        instructions = page.locator(".game-explanation")
        assert ("2 tiles together" in instructions.inner_text()) == modified
        box = instructions.bounding_box()
        assert 0 <= box["y"] < box["y"] + box["height"] <= VIEWPORT["height"], "Instructions must be visible."
        board.play(["Down", "Left", "Up", "Right"])
        assert int(page.locator(".moves-container").inner_text()) > 0, "Arrow keys must move tiles."
    elif game == "retroban":
        goal = page.locator(".board .tile.goal:not(.crate):not(.player)").first
        ring = goal.evaluate("(el) => getComputedStyle(el).boxShadow")
        assert (ring != "none") == modified, "The goal outline must match the version."
        board.play(["Left"])
        assert page.locator(".move-count").inner_text() == "1", "Arrow keys must move the player."


def main():
    destination = BUILD / "browser-pilot"
    destination.mkdir(exist_ok=True, parents=True)
    settings = config()
    with serve_games() as base, sync_playwright() as tools:
        browser = launch_chromium(tools, settings["PLAYTEST_BROWSER"] or None)
        try:
            for game in GAMES:
                seed = board_seed("pilot", game)
                for version in LABELS:
                    context = browser.new_context(viewport=VIEWPORT, locale="en-US", service_workers="block")
                    try:
                        board = GameBoard(context, game, base + game_path(game, version, seed))
                        board.open()
                        check_rendering_and_play(board, game, version == "modified")
                        (destination / f"{game}-{version}.jpg").write_bytes(board.capture())
                        print(f"Passed · {game} · {version}", flush=True)
                    finally:
                        context.close()
        finally:
            browser.close()
    print("Browser pilot complete. Screenshots are in .build/browser-pilot.")


if __name__ == "__main__":
    main()
