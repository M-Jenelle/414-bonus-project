# AI Agents as Playtesters

STATS 414 bonus project. I compared the original and modified versions of four browser games. Build A is the original and Build B is the modified version.

| Game | Change in Build B |
| --- | --- |
| Water Sort | A marker shows which tube has keyboard focus. Arrow keys move between tubes, Space selects or pours, and the opening card explains the controls. |
| Gem Match | Matched gems light up and pop. The gems above them drop, then new gems fall in from the top. |
| 2048 | An outline marks the largest number on the board, including ties. |
| Retroban | Two opening slides explain the goal, how to push a box, and when a wall blocks a push. |

The modified source is in each game's `modified/` folder under [games](games). [sources.json](games/sources.json) pins the upstream versions and lists the build files and stopping rules. [Play both versions online](https://stats414-playtest-games-uq2iii.fun-mug-7725.chatgpt.site).

## Run the games locally

Use Python 3.12 or later.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m scripts.prepare_games
python -m http.server 8000 --bind 127.0.0.1 --directory .build/site
```

Open [the local launcher](http://127.0.0.1:8000/). The build script downloads the pinned original sources and applies the changes to Build B. The logs record a hash of the exact builds used by the AI. Run `python -m scripts.pilot` for scripted browser checks. The checks and AI runner use Brave or Chrome if detected. Otherwise install Chromium with `python -m playwright install chromium`.

## Human playtest

Six participants each rated eight plays. For every game, three were assigned A first and three B first. Each participant got the same starting board for both versions where the game uses a random board. The [schedule script](scripts/human.py) assigns the order and the [sheet generator](scripts/make_sheets.py) creates the forms.

```sh
python -m scripts.make_sheets --base-url https://stats414-playtest-games-uq2iii.fun-mug-7725.chatgpt.site
```

Participants were asked to rate each play before opening the next link. They gave 1–10 ratings for engagement, functionality, and willingness to keep playing. The sum is out of 30. The forms also asked what worked and what got in the way. [Human scores](data/human_scores.csv) contains all 48 plays under IDs P01–P06, with the first version in each pair. Feedback is transcribed as entered, including numbers that some participants put in the comment fields. Reported deviations are in `play_notes`. The intended limits were 20 tube selections in Water Sort, 20 gem clicks in Gem Match, and 20 arrow presses in 2048 and Retroban, with earlier stops allowed as specified in the [source manifest](games/sources.json).

## AI playtest

I used **GPT-6 Luna** (`gpt-6-luna`) through the OpenAI Responses API with low reasoning effort and Playwright at 960×900. Each trial started with a fresh browser context, a fresh agent history, and a recorded seed. The agent played using screenshots and sent clicks or key presses through the browser. It rated the same three categories as the participants and gave a functionality pro and con.

[Agent source and prompts](agent) · [Base prompt](agent/prompt.txt) · [Action and rating prompts](agent/run.py) · [AI scores](data/ai_scores.csv) · [Gameplay logs](agent/logs)

The AI CSV contains Trial 1 through Trial 5 for each game and version, for 40 scored trials. Each row links to a log with the prompts, actions, screenshots, and model response. To rerun collection, add an `OPENAI_API_KEY` to a local `.env` and set `OPENAI_MODEL=gpt-6-luna`. Use a separate checkout with an empty AI score file and empty `agent/logs/` directory for a new set of trials. The collector resumes from any trials already recorded in its checkout.

```sh
python -m agent.run --pilots --workers 3
python -m agent.run --collect --workers 3
```

## Recreate the results

```sh
python -m analysis.summarize --report
```

The script checks the scores and writes the tables and report to `.build/`. It pairs the two human scores for each participant within a game. The AI comparison uses the mean of the five independent trials for each version.

To export the report with Pandoc and XeLaTeX installed, run `pandoc .build/report.md --pdf-engine=xelatex -o .build/Moore_Jenelle_Bonus_Report.pdf`.
