"""Exercise the same browser controls as the evaluator without calling a model."""

from playwright.sync_api import sync_playwright

from agent.api import config
from agent.browser import VIEWPORT, GameBoard, launch_chromium, serve_games
from scripts.study import BUILD, GAMES, LABELS, board_seed, game_path


def gem_colors(page):
    return page.locator("#game").evaluate("""canvas => {
        const palette = [[255,94,126], [255,209,102], [128,237,153], [76,201,240], [201,139,255], [255,157,94]];
        const ctx = canvas.getContext("2d");
        const side = canvas.width / 8;
        return Array.from({length: 64}, (_, index) => {
            const x = Math.floor((index % 8 + 0.5) * side);
            const y = Math.floor((Math.floor(index / 8) + 0.67) * side);
            const pixel = ctx.getImageData(x, y, 1, 1).data;
            const distances = palette.map(color => color.reduce((sum, value, channel) =>
                sum + (value - pixel[channel]) ** 2, 0));
            return distances.indexOf(Math.min(...distances));
        });
    }""")


def check_rendering_and_play(board, game, modified):
    page = board.page
    if game == "water-sort":
        assert page.locator(".keyboard-tip").count() == int(modified)
        board.play(["Space"])
        selected = page.locator(".tube.sel")
        assert selected.get_attribute("data-i") == "0", "Space must select the keyboard's current tube."
        board.play(["Right", "Space"])
        assert page.locator("#hud-moves").inner_text() == "0", "A blocked pour must leave the move count unchanged."
        board.play(["Right", "Right", "Space"])
        assert page.locator("#hud-moves").inner_text() == "1", "A legal keyboard pour must count as a move."
        assert selected.count() == 0
        if modified:
            assert page.locator(".tube:focus-visible").get_attribute("data-i") == "3", "The keyboard focus must remain visible."
            page.set_viewport_size({"width": 300, "height": 900})
            page.wait_for_function("new Set(Array.from(document.querySelectorAll('.tube'), t => t.offsetTop)).size > 1")
            page.keyboard.press("ArrowUp")
            assert page.locator(".tube:focus-visible").get_attribute("data-i") in {"0", "1", "2"}
    elif game == "gem-match":
        moves = page.locator("#moves")
        before = gem_colors(page)
        assert board.play(["11", "12"]).matches == 0, "An invalid swap must be undone."
        assert gem_colors(page) == before
        assert moves.inner_text() == "20"
        # On seed 23, this swap clears a five-gem intersection and then a second match.
        batch = board.play(["44", "45"])
        assert moves.inner_text() == "19", "A swap must use one move even when it has a cascade."
        assert page.locator("#score").inner_text() == "150", "The intersecting match and cascade must score once per gem."
        assert batch.matches == 1 and len(batch.frames) == 4
        if modified:
            assert len({frame for _, frame in batch.frames}) > 1, "The browser must see the animation in progress."
        return gem_colors(page)
    elif game == "2048":
        instructions = page.locator(".game-explanation")
        assert "merge into one" in instructions.inner_text()
        page.evaluate("""() => {
            const game = window.gameManager;
            game.grid = new Grid(4);
            game.grid.insertTile(new Tile({x: 0, y: 0}, 4));
            game.grid.insertTile(new Tile({x: 1, y: 0}, 4));
            game.grid.insertTile(new Tile({x: 0, y: 1}, 2));
            game.recalculateMaxTile();
            game.actuate();
        }""")
        assert page.locator(".tile-highest.tile-4").count() == 2 * modified
        board.play(["Left"])
        assert page.locator(".tile-8").count() == 1
        assert page.locator(".tile-highest.tile-8").count() == int(modified)
        page.keyboard.press("z")
        assert page.locator(".tile-highest.tile-4").count() == 2 * modified
    elif game == "retroban":
        board.play(["Continue"])
        if modified:
            assert page.get_by_role("heading", name="Get every box onto a goal").is_visible()
            assert board.play(["Up"]).inputs == 0
            page.keyboard.press("Enter")
            assert page.get_by_role("heading", name="Watch the walls").is_visible()
            page.keyboard.press("Enter")
        assert not page.locator("#splash-screen").is_visible()
        boxes = page.locator(".board .tile.crate")
        positions = "(boxes) => boxes.map(box => [box.style.top, box.style.left])"
        starting_boxes = boxes.evaluate_all(positions)
        board.play(["Left"])
        assert page.locator(".move-count").inner_text() == "1"
        board.play(["Left"])
        assert boxes.evaluate_all(positions) == starting_boxes, "The wall must block the push."
        board.play(["Right", "Up", "Up", "Up", "Up", "Left", "Left", "Down"])
        assert boxes.evaluate_all(positions) != starting_boxes, "A box can be pushed along a wall."


def main():
    destination = BUILD / "browser-pilot" / "revised"
    destination.mkdir(exist_ok=True, parents=True)
    settings = config()
    with serve_games() as base, sync_playwright() as tools:
        browser = launch_chromium(tools, settings["PLAYTEST_BROWSER"] or None)
        try:
            for game in GAMES:
                seed = 23 if game == "gem-match" else board_seed("pilot", game)
                original_canvas = None
                for version in LABELS:
                    context = browser.new_context(viewport=VIEWPORT, locale="en-US", service_workers="block")
                    try:
                        board = GameBoard(context, game, base + game_path(game, version, seed))
                        board.open()
                        final_canvas = check_rendering_and_play(board, game, version == "modified")
                        if game == "gem-match":
                            if version == "original":
                                original_canvas = final_canvas
                            else:
                                assert final_canvas == original_canvas, "Seeded moves must settle to the same board."
                        (destination / f"{game}-{version}.jpg").write_bytes(board.capture())
                        print(f"Passed · {game} · {version}", flush=True)
                    finally:
                        context.close()
        finally:
            browser.close()
    print("Browser pilot complete. Screenshots are in .build/browser-pilot.")


if __name__ == "__main__":
    main()
