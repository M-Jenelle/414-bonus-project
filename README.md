# STATS 414 bonus project | AI agents as playtesters

Can an AI playtester identify which version of a game six human participants rate more highly? The study compares four assigned games separately. Collect **48 human ratings records and at least 40 AI trial records**, with three scores in each record. The [assignment handout](BP_Instructions/Bonus_Project.docx) gives **December 11 at 5 p.m. Pacific** as the submission deadline.

The [revision plan](docs/playtest-revision-plan.md) describes each design decision and the checks for the revised playtest.

## 1. Build and pilot all eight versions

From the repository folder, activate the existing environment or create one with Python 3.12 or newer.

```sh
# First-time setup if .venv does not exist
python3 -m venv .venv
source .venv/bin/activate

python -m pip install -r requirements.txt
python -m scripts.prepare_games
python -m scripts.pilot
```

The pilot uses headless Chromium. On this Mac it detects Brave automatically. On a machine without Brave or Chrome, run `python -m playwright install chromium`. Set `PLAYTEST_BROWSER` in `.env` to select another Chromium executable. The pilot checks both builds of each game and saves screenshots in `.build/browser-pilot/revised/`. The scripted pilot sits outside the scored experiment.

The build command downloads pinned upstream archives on first use and reuses them afterward. The detailed [source manifest](games/sources.json) records exact commits, required files, and starting conditions. Playable copies, with upstream assets and license notices, go in `.build/site/revised/games/`. The project source for each change is in its `games/<game>/modified/` folder.

| Game | Upstream revision | Modification |
| --- | --- | --- |
| [Water Sort source](https://github.com/mashukui/web-games/tree/b718ed3c2b92aea243023a7cd07668481584027f/water-sort) | `b718ed3c2b92` | Make keyboard navigation visible, add navigation between rows, and explain the arrow keys and Space on the opening card. |
| [Gem Match source](https://github.com/gamelabz/html5-game-match-3/tree/54013e77223fa7a2f426a1c08253382899630f0d) | `54013e77223f` | Animate matching gems as they highlight and pop, surviving gems as they fall into gaps, and new gems as they fall in from above. |
| [2048 source](https://github.com/Hanazar-Games/2048-Original/tree/d5623620faa81a7f11dc92fa1dca235a64e96063) | `d5623620faa8` | Outline every tile tied for the highest value currently on the board. |
| [Retroban source](https://github.com/607011/Retroban/tree/4769498c5a939304983255149391743d5e8b68db) | `4769498c5a93` | Open a two-slide tutorial on the game objective, how to push boxes, and when walls block a push. |

Both versions receive the same study setup. Each launch starts with fresh tab storage. Seeded random draws let each person start both versions of a game on the same board. The 2048 service worker is disabled in both builds to prevent shared cache files from crossing builds. Build A is original and build B is modified. Use the A/B labels when facilitating.

## 2. Recruit and run the human sessions

Recruit the same six other people for all four games. Screen for prior play of the exact assigned versions and assign IDs P01–P06 in enrollment order. Tell participants that the course form requests their full name with their ID. Keep that roster outside this repository.

In one terminal, serve only the built game files over loopback.

```sh
python -m http.server 8000 --bind 127.0.0.1 --directory .build/site
```

Open [the pilot launcher](http://127.0.0.1:8000/) in a browser on the same computer. Play through the procedure yourself once to estimate appointment length. For scored sessions, open a second terminal in the repository, activate `.venv`, then run the facilitator command for the participant.

```sh
python -m scripts.human P01 --links
python -m scripts.human P01
```

The first command previews the assigned links. The second prompts for ratings and saves each completed play to [human_scores.csv](data/human_scores.csv). Enter the participant's ratings before opening the next version. Rerun the same command to resume after a break. Repeat for P02 through P06. If the actual first version differs from the schedule, put the actual value in **both** CSV rows for that participant and game and describe the deviation in `play_notes`.

| Game | Original first | Modified first |
| --- | --- | --- |
| Water Sort | P02, P03, P04 | P01, P05, P06 |
| Gem Match | P03, P05, P06 | P01, P02, P04 |
| 2048 | P01, P02, P03 | P04, P05, P06 |
| Retroban | P03, P04, P06 | P01, P02, P05 |

The draw used `random.Random(414)` and sampled three IDs successively for each game in the order listed. The schedule rotates the first game by participant ID. Each participant completes both builds of one game before moving to the next.

Read the same instructions each time.

> You’ll play two versions of each of four games. Play as you normally would using the game's own directions. Use single clicks or key taps, and stick with the starting board. Please leave resets, undo, hints, and autoplay alone. I’ll count the gameplay inputs and tell you when to stop. After each version, give three ratings and tell me what worked well or got in your way. Honest low ratings are useful.

| Game | Facilitator setup and stopping point |
| --- | --- |
| Water Sort | Let the participant read the startup card. Ask them to try their first pour with the arrow keys and Space. Then let them use either input method. Stop at 20 tube activations, puzzle completion, or if they get stuck. Count each Space press or tube click, including blocked attempts. Arrow navigation is outside this count. |
| Gem Match | Start on the first board. Stop at 20 gem clicks or round end. Count attempted swaps. |
| 2048 | Use the default 4×4 board. Stop at 20 arrow key taps or game over. |
| Retroban | Use Novoban level 1 in the default theme. Let the participant follow any opening screens. Stop at 20 arrow key taps on the board or the completion dialog. |

For both keypad games, count blocked inputs. If a player feels stuck and stops early, keep their ratings and record what happened. The collection script asks for engagement, functionality with pros and cons, and willingness to continue. Use the same 1–10 scale for everyone. Keep participant names out of rating comments.

### Remote sessions

The [hosted playtest games](https://stats414-playtest-games-uq2iii.fun-mug-7725.chatgpt.site) are available to anyone with the link. Open the homepage to preview the builds. For scored sessions, run the facilitator script with the hosted address so it prints the participant's assigned links.

```sh
python -m scripts.human P01 --base-url https://stats414-playtest-games-uq2iii.fun-mug-7725.chatgpt.site
```

On a call, send the participant one printed link at a time. Ask them to play on a computer with a keyboard and collect their ratings before sending the next link. You can have them share their screen so you can count inputs. Use the facilitator script on your computer to save the ratings as usual.

For participants playing on their own, send each person the Word sheet for their ID in `private/playtest-sheets/revised/`. The revised sheets use `/revised/games/` links and the updated play instructions. Ask participants to record ratings after each version and return the sheet after all eight. Enter the returned ratings with the facilitator script. Confirm which builds a participant used if you previously sent an older sheet.

```sh
python -m scripts.make_sheets --base-url https://stats414-playtest-games-uq2iii.fun-mug-7725.chatgpt.site
```

To host the same games elsewhere, build an upload package with `python -m scripts.prepare_games --zip` and upload `.build/playtest-games.zip` to a static host. The ZIP contains the playable game files and their assets. Keep the score CSVs, roster, and `.env` local.

## 3. Pilot and run the independent AI evaluator

Add a working `OPENAI_API_KEY` to your project `.env`. Ask the instructor about course API access if needed. Use an API project with credit and access to the model. `.env` is ignored by Git. Leave the key blank in [the example](.env.example).

The custom evaluator uses the OpenAI Responses API, `gpt-5.4-mini-2026-03-17` by default, low reasoning effort, and Playwright at 960×900. You can set `OPENAI_MODEL` before collecting if the course project provides a different vision model with structured outputs. Use the same model throughout. [OpenAI API setup](https://developers.openai.com/api/docs/quickstart) · [Default evaluator model](https://developers.openai.com/api/docs/models/gpt-5.4-mini)

```sh
python -m agent.run --pilots --workers 4
python -m agent.run --collect --limit 2 --workers 2
python -m agent.run --collect --workers 3
```

The first command runs one billable practice trial for each build. Check gameplay screenshots and the final ratings before collecting. The second command records the first two scored trials so you can review their evidence. The last command resumes until each version of each game has Trials 1–5. Use `--limit` to run a smaller batch and `--trials N` for N above five.

Each trial gets a fresh browser context and a new model history. The evaluator chooses clicks or key presses from screenshots and the actions in that trial. It sees the opening screens, both tutorial slides when present, and a sequence of timed screenshots after a successful Gem Match swap. Each scored trial has its own repeatable seed. Trial logs record hashes of the exact game package and evaluation code so a resumed run uses the same versions. Only game screenshots and study prompts go to the API.

The [base prompt](agent/prompt.txt), [action and scoring prompts](agent/run.py), and [rating questions](scripts/study.py) are versioned. The runner stores each trial's prompts, model responses, screenshots, and actions performed under `agent/logs/<game>/<version>/`. It appends valid scores and evidence paths to [ai_scores.csv](data/ai_scores.csv). Practice runs go in `.build/ai-pilot/`. If a technical failure interrupts collection, correct the error and resume. Failed attempts get their own logs. Retain a valid scored session when the evaluator plays and gets stuck.

## 4. Analyze and export the report

Use `python -m analysis.summarize --ai-only` to write the AI means and trial tables to `.build/ai-results.md` while human collection is in progress.

```sh
python -m analysis.summarize --report
```

The script checks that all six participants have both versions of every game, that each game has a 3/3 split by first version, and that each game/version has the required AI trials. It checks rating ranges, totals, duplicate records, and evidence links. Once complete, it generates per-game tables and fills the results in `.build/report.md`.

Edit [the report draft](report/draft.md) to describe the actual sessions and explain the agreement, disagreement, or tie for each game. Use what participants and the model observed in gameplay to interpret the gaps. The results compare each person's two scores, and compare the AI version means across independent trials. Equal unrounded means are ties. A small gap provides weak evidence for a shared preference. Discuss the small sample, prior familiarity with similar games, learning from repeat boards, and the difference between a person playing and a model acting through screenshots.

After finishing the draft, regenerate the report and export using Pandoc and XeLaTeX, or use a document editor that exports to PDF.

```sh
python -m analysis.summarize --report
pandoc .build/report.md --pdf-engine=xelatex -o .build/LastName_FirstName_Bonus_Report.pdf
```

## 5. Submit by December 11 at 5 p.m. Pacific

- Push the project source, instructions, anonymized raw scores, and scored AI evidence to [the configured repository](https://github.com/M-Jenelle/414-bonus-project). Check that the grader can access it and that the submitted files contain zero credentials and participant names.
- Upload one PDF covering all four games, at most 10 MB. Replace `LastName_FirstName` with your name.
- Enter the six full names beside P01–P06, one pair per line, in the participant field of [the course submission form](https://docs.google.com/forms/d/e/1FAIpQLScdGuGM4dSd_CEI5IDSv2oTa3dWxJhKDtW_ByOeDnCmhMRO3g/viewform).
