---
title: AI Agents as Playtesters
subtitle: STATS 414 Bonus Project
author: "[First and last name]"
geometry: margin=0.8in
---

## Game modifications

Can an AI playtester identify the same preferred version as the participants? The study evaluates each game separately. The [repository README](https://github.com/M-Jenelle/414-bonus-project) identifies the exact upstream revisions and how to build both versions.

| Game | Original behavior | Change evaluated |
| --- | --- | --- |
| Water Sort | The arrow keys and Space control a keyboard cursor that is invisible on the board. | A visible caret follows keyboard focus. Up and Down navigate wrapped rows, and the opening card explains the keyboard controls. |
| Gem Match | A successful match clears and the board immediately redraws with gems in their new positions. | Matched gems highlight and pop. Existing gems fall vertically into the gaps and new gems enter from the top. |
| 2048 | Tile colors indicate values. | Every tile tied for the board's highest value gets a contrasting outline. |
| Retroban / Sokoban | A welcome screen leads directly to the first board. | Two opening slides explain the goal, pushing a box, and how a wall or another box can block a push. |

## Experimental procedure

[Describe how the six participants were recruited and screened. Verify the order and exposure details below against the actual sessions.]

The human protocol calls for the same six participants to play both versions of all four games. For each game, three assignments begin with the original and three begin with the modified version. Participants rate each build immediately after play. Both evaluator groups use the same three 1–10 ratings for engagement, functionality, and willingness to keep playing. The functionality response includes a pro and a con. The three ratings sum to a total out of 30.

[Record actual exposure, devices, and deviations. The planned protocol allows at most 20 tile activations, gem clicks, or board arrow presses per version, depending on the game. For Water Sort, participants attempt the first pour with the keyboard. Within each human pair, the starting board seed is fixed. The builds start with fresh storage.]

The AI evaluator uses GPT-6 Luna through the OpenAI Responses API with low reasoning effort and Playwright at a 960 × 900 viewport. It starts each trial with fresh browser and model state. It makes play decisions from screenshots and the history of actions in that trial. Each trial records a separate starting seed. The saved logs include the exact prompts, screenshots, performed actions, model responses, and fingerprints of the game package and evaluation code.

The AI evaluation produced five scored playthroughs per game and version, for 40 trials. One browser attempt stalled before it recorded gameplay. Its replacement started with fresh browser and model state. Every scored Gem Match trial recorded at least one successful swap.

## Results

Raw ratings are available in the repository's [human scores](https://github.com/M-Jenelle/414-bonus-project/blob/main/data/human_scores.csv) and [AI scores](https://github.com/M-Jenelle/414-bonus-project/blob/main/data/ai_scores.csv). Preference is defined by the higher mean total for that game and evaluator group. Human differences pair each person's two ratings. AI differences compare independent trial averages.

<!-- Fill from analysis.summarize -->

## Human–AI comparison

- **Water Sort.** [Compare the preference and size of the effect. Use a gameplay observation to explain the result.]
- **Gem Match.** [Compare the preference and size of the effect. Consider which sessions had successful matches and whether the animation clarified the board change.]
- **2048.** [Compare preference and effect size. Consider whether players noticed the highest tile and whether it influenced where they moved.]
- **Retroban.** [Compare preference and effect size. Consider whether the slides helped players understand blocked pushes and how far testers played.]

## Limitations

[Discuss the six-person sample, learning across two visits, the short play budget, and why repeated use of one model describes variability for that evaluator. The AI sees a sample of frames during Gem Match’s animation, while humans see continuous motion. The game updates the score and status text after the cascade resolves, so a prior message can remain on screen during an animation. Some Water Sort responses described numbered tube clicks as key presses. Use the browser action log when interpreting those comments.]
