# Four revised games and their A/B playtest

Use the pinned originals for Build A. Each revised Build B tests one design decision. Use the revised game links and rating sheets throughout the study.

## 1. Implement one change in each Build B

| Game | Change to implement | Acceptance check before recruiting players |
| --- | --- | --- |
| Water Sort | **Keyboard navigation.** Remove the gold selection outline. The original already handles Left, Right, and Space but moves an invisible keyboard cursor. Give the focused tube a visible keyboard caret. Left/Right move between tubes. Up/Down move to the nearest tube in the adjacent displayed row when one exists. Space activates the focused tube through the existing click/pour handler. Add a short hint to the opening card. | Using only the keyboard, start the game, find the focused tube, select a source, move focus, and pour into a legal destination. Verify that a blocked pour leaves the liquid in place. Check both a one-row layout and a wrapped layout. |
| Gem Match | **Feedback after a successful swap.** Restore the original moves display. Light up the entire match of three or more, briefly scale the matched gems outward, then remove them. Animate the surviving gems dropping vertically into the gaps in their own columns. Resolve each cascade in order. | On the same seed, perform the same successful swap in A and B. Check the visible highlight, pop, fall, and settled board. Check an invalid swap, an intersecting match, and a second cascade. Each swap and match should count exactly once. |
| 2048 | **Identify the highest value on the board.** Restore the original instructions. Give each tile tied for the current highest value a distinct outline that leaves its number legible. Use the numeric value from the board renderer, including on the starting board, after a move or merge, and after undo or restart. | With two 4s and a 2 on screen, both 4s should be marked. Merge them into an 8 and confirm only the 8 is marked. Undo and check that both 4s are marked again. |
| Retroban / Sokoban | **Two-slide tutorial on entry.** Restore the original goal-square appearance. Open the tutorial after “Click to start.” Show one slide at a time with **Next** and **Play** controls. Pause board input until the second slide is dismissed, then focus the board. | In a fresh session, both slides appear before the first move. Advancing slides with the keyboard must leave the player and boxes in their starting positions. Try an allowed push along a wall and a blocked push toward it. |

**Water Sort hint:** “Use the arrow keys to move between tubes. Press Space to choose a source tube, move to a destination, then press Space again to pour.” Integrate with the existing key handler so one Space press triggers one activation. Give keyboard focus and the selected source distinct appearances.

**Gem Match refill.** The board stays full, as requested. The original already compresses each column and fills its vacancies with random gems before it redraws. Show the existing gems falling first, then let new gems enter from the top of the affected columns. Preserve the original random draws, scoring, and move allowance so the final board and score match A after the same seeded moves. This makes the whole pop-and-drop sequence one change to the feedback for a match.

**Retroban slide copy**

1. **Get every box onto a goal.** “Use the arrow keys to walk. Step toward a box to push it one square. You can push one box at a time. Cover every goal to finish the level.”
2. **Watch the walls.** “A push needs an empty square beyond the box. A wall or another box blocks that push. You can push a box along a wall if you can stand behind it and the next square is free. A box pushed into a corner can get stuck because you can’t pull it back.”

Put the revised game code under `games/<game>/modified/`. Update `scripts/prepare_games.py` to apply each replacement to B. Build into a clean output directory so old CSS and tutorial files cannot linger in the package. Keep the four upstream revisions in `games/sources.json` as the baselines.

## 2. Give humans and the AI the same opportunity to experience each change

| Game | Playtest procedure and necessary runner change |
| --- | --- |
| Water Sort | In both versions ask the player to **try the first pour with the keyboard**, then allow either input method. This evaluates usability when keyboard use is prompted. The current AI wrapper only sends tube clicks. Extend it to send actual arrow and Space key events in either version. Count a click or Space as one tube activation, including illegal attempts. Count arrow navigation separately. Stop at 20 activations, puzzle completion, or a declared impasse. Limit repeated navigation without an activation in the runner and record the reason for an early stop. |
| Gem Match | Use the same 20 gem clicks or end-of-round rule in A and B. After a swap, capture a short sequence of screen images at the same times in both builds, including during the pop, during the fall, and after the board settles. Pass those images to the evaluator before the next decision or final rating. The current capture can miss the whole animation. Wait for the board to accept input before sending the next click. Record whether a match actually occurred and retain scored plays where it did not. |
| 2048 | Start both builds on the default 4×4 board. Use 20 arrow presses or game over. Capture the full board in both versions. Let the player notice any visual cue naturally. The evaluator should describe what it saw when tiles moved or merged. |
| Retroban | Start both builds on Novoban level 1 with the same theme. Let players follow the starting screens they see. Remove the current automatic H/help step from the runner and the human sheet. For B, give the AI a screenshot of each tutorial page and let it advance through the visible controls. Count only board moves toward the 20 arrow presses. Stop on level completion if it occurs earlier. |

Update `agent/browser.py`, `agent/run.py`, `agent/prompt.txt`, the limits in `games/sources.json`, and the instructions in `scripts/make_sheets.py`. Keep prompts and device capabilities identical across versions of a game. The evaluator gets the versions' own on-screen instructions. It can discover which inputs work. Save what it actually did and saw.

## 3. Pilot, then freeze the study version

1. Update `scripts/pilot.py` to check the four behaviors above. Build all eight games with `python -m scripts.prepare_games` and run `python -m scripts.pilot`. These scripted checks establish that the games work.
2. Run an unscored **LLM gameplay pilot** on each build using `python -m agent.run --pilot GAME --version VERSION`. Inspect its actual commands and screenshots. Make sure it can attempt a keyboard pour, see a match resolve, read the 2048 board, and advance both tutorial slides. Fix observation or input failures before starting scored trials.
3. Freeze the game package and evaluation code. The runner records a content hash for each alongside the upstream revision. Use the same revised package locally and on the hosted site. The sheet generator writes six newly labeled sheets into `private/playtest-sheets/revised/`. If older sheets have already been sent, identify any plays on those builds before collecting revised-build ratings.

## 4. Collect 40 independent AI gameplay trials

Use the existing custom Playwright and OpenAI Responses API evaluator. The editing conversation, source code, intended improvements, prior scores, and other participants' comments stay outside its inputs. Start each trial with a fresh browser context, game state, and empty model history. Within a trial the evaluator sees its own screenshots and recent actions so it can play coherently. Fix the model, settings, viewport, prompt, and stopping rule per game. Record the starting seed for each trial.

After play, ask: “Based on this session, what two actions did you take and what happened? Rate **engagement**, **functionality**, and **willingness to keep playing** from 1 to 10 each. For functionality, describe what worked well and any difficulty you observed.” Use the same scale anchors as the human sheet. Sum the three integers for a total out of 30.

Run `python -m agent.run --collect --limit 2` to review the first two scored logs, then `python -m agent.run --collect` to resume. Use **Trial 1 through Trial 5 for each version of each game**. Four games × two versions × five trials gives 40 scored playthroughs and 120 individual ratings. Preserve genuine low scores and stuck sessions. If a technical failure prevented play or scoring, keep the attempt log and retry in a fresh session. Scope resuming to the frozen build so trials from another revision cannot fill required slots.

Use `data/ai_scores.csv` for one row per trial with game, version, trial label, three ratings, total, functionality pro and con, and the evidence path. Keep the exact prompts, returned model ID, actions, screenshots, and responses in `agent/logs/`. The API runner needs a local `OPENAI_API_KEY` with model access and available credit. The live pilot establishes access and allows a cost estimate before the full run.

## 5. Collect the human comparison and finish the report

Use the existing per-game randomized orders for the same six eligible participants. Each plays both versions of every game, with three original-first and three modified-first people per game. Record **48 human rows**, each with anonymous ID, game, version, actual first version, the same three ratings, total, and functionality comments. Participants rate each version before opening the next. Put the full-name mapping only in the course form.

Update the README and `report/draft.md` with the four final changes and the procedure actually used. Run `python -m analysis.summarize --report`. For each game, report category means and mean total by version, the six paired human differences, the individual AI trials, and the difference between the two AI means. Explain agreement, disagreement, or ties using observed gameplay. State when an effect was hard to judge, such as trials with no successful gem match. Submit the repository URL and a single PDF under the course's 10 MB limit.
