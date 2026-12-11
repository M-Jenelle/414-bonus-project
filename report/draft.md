---
title: AI Agents as Playtesters
subtitle: STATS 414 Bonus Project
author: Jenelle Moore
geometry: margin=0.8in
---

## Game modifications

I compared how six people and an AI agent rated the original and modified versions of four browser games. Build A is the original and Build B is the modified version. The source code and exact upstream revisions are in the [project repository](https://github.com/M-Jenelle/414-bonus-project).

| Game | Original behavior | Change evaluated |
| --- | --- | --- |
| Water Sort | The arrow keys and Space control a keyboard cursor that is invisible on the board. | A visible caret follows keyboard focus. Up and Down navigate wrapped rows, and the opening card explains the keyboard controls. |
| Gem Match | A successful match clears and the board immediately redraws with gems in their new positions. | Matched gems highlight and pop. Existing gems fall vertically into the gaps and new gems enter from the top. |
| 2048 | Tile colors indicate values. | Every tile tied for the board's highest value gets a contrasting outline. |
| Retroban / Sokoban | A welcome screen leads directly to the first board. | Two opening slides explain the goal, pushing a box, and how a wall or another box can block a push. |

## Experimental procedure

Six volunteers each played both versions of all four games. For each game, I randomly assigned three to start with A and three to start with B. I gave each person eight links in their assigned order and recorded responses under IDs P01–P06. Both versions used the same starting seed within each person's game pair.

Participants were asked to rate each version before opening the next link. Both groups used three 1–10 ratings for engagement, functionality, and willingness to keep playing. I added the three ratings to get a total out of 30. I also asked what worked and what got in the way. I kept the feedback as entered, including numbers that some participants put in the comment fields.

The intended limit was 20 tube selections in Water Sort, 20 gem clicks in Gem Match, and 20 arrow presses in 2048 and Retroban, with earlier stops for completion or getting stuck. Participants managed their own stopping points. P01 reported playing the original Retroban level for 92 moves. P06 reported running out of moves in both versions of Gem Match. I kept these ratings and recorded the deviations in the human scores file.

The AI evaluator uses GPT-6 Luna through the OpenAI Responses API with low reasoning effort and Playwright at a 960 × 900 viewport. It starts each trial with fresh browser and model state. It makes play decisions from screenshots and the history of actions in that trial. Each trial records a separate starting seed. The saved logs include the exact prompts, screenshots, performed actions, model responses, and fingerprints of the game package and evaluation code.

The AI evaluation produced five scored playthroughs per game and version, for 40 trials. One browser attempt stalled before it recorded gameplay. Its replacement started with fresh browser and model state. Every scored Gem Match trial recorded at least one successful swap.

## Results

Raw ratings are available in the repository's [human scores](https://github.com/M-Jenelle/414-bonus-project/blob/main/data/human_scores.csv) and [AI scores](https://github.com/M-Jenelle/414-bonus-project/blob/main/data/ai_scores.csv). Preference is defined by the higher mean total for that game and evaluator group. Human differences pair each person's two ratings. AI differences compare independent trial averages.

<!-- Fill from analysis.summarize -->

## Human–AI comparison

**Water Sort.** The human means tied at 25.67. The AI rated B two points higher, with the biggest difference in functionality. P06 was unsure how to cancel a tube selection in B. The keyboard marker helps show where the next input will go, but the comment shows that choosing and canceling a source can still be confusing.

**Gem Match.** All six people rated B higher, by an average of 8.83 points. P01 said the instant board changes in A took extra effort to follow. P06 found it easier to see which gems were removed in B. The AI rated A 0.80 points higher. The humans got a clearer view of the motion, while the AI saw a series of frames. That may help explain why the model's ratings were much closer.

**2048.** Four people tied the versions and two rated B one point higher. P06 found the outline useful for spotting the largest tile. P01 felt the tile colors already communicated that. The AI means were only 0.20 points apart, with A slightly higher. Both groups gave the two versions similar scores.

**Retroban.** Both group averages were higher for A, by 1.83 points for humans and 0.60 points for the AI. Three people still gave B a higher total. P06 found the opening instructions helpful, while P01 felt they made the puzzle sound more complicated. P01 also played A longer than planned and solved the level, so time spent with the game may have influenced that rating.

## Limitations

The human sample is small, and each person could learn a game's rules or board on their first play. Splitting the first version 3/3 helps balance that effect. The play limits were short and self-managed, so some experiences were longer than others. The AI trials show how one model rated these games with screenshots. It saw sampled frames in Gem Match, where the prior status message can remain until the animation finishes. It also sometimes called numbered Water Sort clicks key presses. The browser logs show the actual inputs. These differences matter when interpreting the ratings.
