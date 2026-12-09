"""Give the evaluator only screenshots and ordinary game inputs."""

import os
from contextlib import contextmanager
from dataclasses import dataclass, field
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from time import monotonic
from urllib.parse import urlsplit

from scripts.study import GAMES, INPUT_LIMIT, SITE, WATER_KEYBOARD_GUIDANCE


VIEWPORT = {"width": 960, "height": 900}
ARROWS = ("Up", "Down", "Left", "Right")
MATCH_FRAME_MS = (130, 285, 540, 865)
CONTROLS = {
    "water-sort": (
        ARROWS + ("Space",) + tuple(str(i) for i in range(1, 6)), 4,
        WATER_KEYBOARD_GUIDANCE + " Up, Down, Left, and Right press arrow keys. "
        "Space presses Space. Numbers 1 through 5 click tubes from left to right.",
    ),
    "gem-match": (
        tuple(f"{row}{column}" for row in range(1, 9) for column in range(1, 9)), 2,
        "Click gems by row then column. The upper left gem is 11 and the lower right is 88.",
    ),
    "2048": (ARROWS, 4, "Press an arrow key to move using Up, Down, Left, or Right."),
    "retroban": (
        ARROWS + ("Continue", "Help"), 4,
        "Use Up, Down, Left, or Right for movement. Use Continue to click a dialogue's "
        "visible button and Help to open the game's help while on the board.",
    ),
}


@dataclass
class InputBatch:
    performed: list[str] = field(default_factory=list)
    inputs: int = 0
    navigation: int = 0
    matches: int = 0
    frames: list[tuple[int, bytes]] = field(default_factory=list)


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
        if self.game == "water-sort":
            startup = self.capture()
            self.page.locator("#btn-start").click()
            self.page.locator(".tube").first.wait_for()
        elif self.game == "2048":
            self.page.locator(".game-container").evaluate(
                "(board) => scrollTo(0, board.getBoundingClientRect().top + scrollY - 100)"
            )
        elif self.game == "retroban":
            self.page.locator(".board .tile.player").first.wait_for(state="attached")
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

    def play(self, actions, remaining=INPUT_LIMIT, navigation_limit=24):
        batch = InputBatch()
        for action in actions:
            if self.ended() or batch.inputs >= remaining or batch.navigation >= navigation_limit:
                break
            if self.game == "water-sort":
                if action.isdigit():
                    self.page.locator(".tube").nth(int(action) - 1).click()
                else:
                    self.page.keyboard.press("Space" if action == "Space" else "Arrow" + action)
                counted = action not in ARROWS
            elif self.game == "gem-match":
                frames = self.click_gem(action)
                batch.frames.extend(frames)
                counted = True
                batch.matches += bool(frames)
            elif self.game == "retroban" and action == "Continue":
                button = self.page.locator("#splash-screen[open] button:visible, #help-dialog[open] button:visible")
                if button.count():
                    button.first.click()
                else:
                    batch.performed.append("Continue (no dialogue button)")
                    batch.navigation += 1
                    break
                counted = False
            elif self.game == "retroban" and action == "Help":
                self.page.keyboard.press("h")
                counted = False
            else:
                counted = self.game != "retroban" or not self.page.locator("dialog[open]").count()
                self.page.keyboard.press(f"Arrow{action}")
            batch.performed.append(action)
            if counted:
                batch.inputs += 1
            else:
                batch.navigation += 1
            self.page.wait_for_timeout(190)
            if self.game == "retroban" and action in {"Continue", "Help"}:
                # The evaluator sees each newly opened page before choosing another action.
                break
        return batch

    def click_gem(self, action):
        canvas = self.page.locator("#game")
        moves = self.page.locator("#moves")
        before = int(moves.inner_text())
        box = canvas.bounding_box()
        row, column = map(int, action)
        canvas.click(position={
            "x": (column - 0.5) * box["width"] / 8,
            "y": (row - 0.5) * box["height"] / 8,
        })
        start = monotonic()
        if int(moves.inner_text()) == before:
            return []
        frames = []
        for offset in MATCH_FRAME_MS:
            self.page.wait_for_timeout(max(0, offset - (monotonic() - start) * 1000))
            elapsed = round((monotonic() - start) * 1000)
            frames.append((elapsed, self.capture()))
        self.page.locator('#game[data-resolving]').wait_for(state="hidden")
        return frames
