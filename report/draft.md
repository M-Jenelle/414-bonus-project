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
| Water Sort | A selected tube moves upward and its border lightens. | A gold outline marks selection. |
| Gem Match | The number of moves remaining uses the same size as the other counters. | The moves number is 24% larger. |
| 2048 | The instructions explain controls and merging. | New wording includes the sum of a merge, the example 2 + 2 = 4, and the goal. |
| Retroban / Sokoban | Goal tiles have a green symbol. | A contrasting ring marks unoccupied goals. |

## Experimental procedure

[Describe how the six participants were recruited and screened. Verify the order and exposure details below against the actual sessions.]

Six participants each played both versions of Water Sort, Gem Match, 2048, and Retroban. Three were randomly assigned to play the original first for each game, and three the modified first. Participants rated each build immediately after play. The three ratings were engagement, functionality with pros and cons, and willingness to keep playing, each from 1 to 10. Their sum defined the total out of 30.

[Record actual exposure, devices, and protocol deviations. The planned protocol allows at most 20 gameplay inputs per version. Within each human pair, the board seed is fixed. The builds start with fresh storage.]

[State the AI model returned by the API, settings, and number of valid sessions. The custom evaluator uses a new browser context and starts with fresh model context for each trial. It makes play decisions from screenshots and its history of actions in that trial. Its exact prompts, settings, actions, and ratings are saved in its logs. Explain any technical failures and retries.]

## Results

Raw ratings are available in the repository's [human scores](https://github.com/M-Jenelle/414-bonus-project/blob/main/data/human_scores.csv) and [AI scores](https://github.com/M-Jenelle/414-bonus-project/blob/main/data/ai_scores.csv). Preference is defined by the higher mean total for that game and evaluator group. Human differences pair each person's two ratings. AI differences compare independent trial averages.

<!-- Fill from analysis.summarize -->

## Human–AI comparison

- **Water Sort.** [Compare the preference and size of the effect. Use a gameplay observation to explain the result.]
- **Gem Match.** [Compare the preference and size of the effect. Consider whether either group noticed the counter.]
- **2048.** [Compare the preference and size of the effect. Consider the role of prior familiarity with 2048.]
- **Retroban.** [Compare the preference and size of the effect. Consider goal visibility and how far testers played.]

## Limitations

[Discuss the six-person sample, learning across two visits, the short play budget, any differences in browser interaction, and why repeat model trials describe variability for this evaluator. Explain where the evidence was mixed or the comparison was weak.]
