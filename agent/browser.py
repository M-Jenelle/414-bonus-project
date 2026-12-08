"""Give the evaluator only screenshots and ordinary game inputs."""

import os
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit

from scripts.study import GAMES, SITE


VIEWPORT = {"width": 960, "height": 900}
ARROWS = ("Up", "Down", "Left", "Right")
CONTROLS = {
    "water-sort": (
        tuple(str(i) for i in range(1, 6)), 1,
        "Click a tube by its number from left to right, starting at 1. The next screen shows the result of each click.",
    ),
    "gem-match": (
        tuple(f"{row}{column}" for row in range(1, 9) for column in range(1, 9)), 2,
        "Click gems by row then column. The upper left gem is 11 and the lower right is 88.",
    ),
    "2048": (ARROWS, 4, "Press an arrow key to move using Up, Down, Left, or Right."),
    "retroban": (ARROWS, 4, "Press an arrow key to move using Up, Down, Left, or Right."),
}


class GameRequestHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_args):
        pass


@contextmanager
def serve_games():
    if not (SITE / "index.html").is_file():
        raise RuntimeError("Build the games first with python -m scripts.prepare_games.")
    handler = partial(GameRequestHandler, directory=str(SITE))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            thread.join()


def launch_chromium(playwright, executable=None):
    if executable is None:
        candidates = [
            Path("/Applications/Brave Browser.app/Contents/MacOS/Brave Browser"),
            Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
        ]
        executable = next((str(path) for path in candidates if path.is_file()), None)
    # Browser processes need no access to the API key, even if it was exported.
    environment = dict(os.environ)
    environment.pop("OPENAI_API_KEY", None)
    return playwright.chromium.launch(headless=True, executable_path=executable, env=environment)


class GameBoard:
    def __init__(self, context, game, url):
        self.game = game
        self.url = url
        origin = urlsplit(url).netloc
        context.route(
            "**/*",
            lambda route: route.continue_() if urlsplit(route.request.url).netloc == origin else route.abort(),
        )
        self.page = context.new_page()
        self.page.set_default_timeout(8_000)

    def open(self):
        response = self.page.goto(self.url, wait_until="domcontentloaded")
        if response is None or not response.ok:
            raise RuntimeError("Could not load the assigned game page.")
        self.page.locator(GAMES[self.game]["ready"]).first.wait_for()
        startup = None
        if self.game in {"water-sort", "retroban"}:
            if self.game == "water-sort":
                startup = self.capture()
            self.page.locator(GAMES[self.game]["ready"]).first.click()
        if self.game == "water-sort":
            self.page.locator(".tube").first.wait_for()
        elif self.game == "2048":
            self.page.locator(".game-container").evaluate(
                "(board) => scrollTo(0, board.getBoundingClientRect().top + scrollY - 100)"
            )
        elif self.game == "retroban":
            self.page.locator(".board .tile.player").first.wait_for()
            self.page.keyboard.press("h")
            self.page.locator("#help-dialog").wait_for()
            startup = self.capture()
            self.page.locator("#help-dialog button").click()
        return startup

    def capture(self):
        return self.page.screenshot(type="jpeg", quality=78, scale="css")

    def ended(self):
        if self.game == "water-sort":
            return self.page.locator("#over-overlay").is_visible()
        if self.game == "gem-match":
            return self.page.locator("#moves").inner_text() == "0"
        if self.game == "2048":
            return self.page.locator(".game-message.game-over, .game-message.game-won").is_visible()
        return self.page.locator("#level-complete-dialog").is_visible()

    def play(self, actions):
        performed = []
        for action in actions:
            if self.ended():
                break
            if self.game == "water-sort":
                self.page.locator(".tube").nth(int(action) - 1).click()
            elif self.game == "gem-match":
                canvas = self.page.locator("#game")
                box = canvas.bounding_box()
                row, column = map(int, action)
                canvas.click(position={
                    "x": (column - 0.5) * box["width"] / 8,
                    "y": (row - 0.5) * box["height"] / 8,
                })
            else:
                self.page.keyboard.press(f"Arrow{action}")
            performed.append(action)
            self.page.wait_for_timeout(190)
        return performed
