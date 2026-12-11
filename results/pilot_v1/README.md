# Pilot run (v1 agent): not used for the main results

40 trials with the first version of the agent (gpt-4.1, 30 single actions per trial,
1000x800 window, coordinate clicks only). Reading the agent's explanations showed that most
low scores came from the agent failing to operate the games, not from the games themselves:

- clicks missed buttons (Water Sort START, Sokoban "Click to start"), so many trials were spent stuck on start screens;
- the agent clicked a "Home" link and left the game page (Water Sort);
- the Gem Match board extended below the 800 px window and 30 single actions allowed at most 15 swaps,
  so the 20 vs 30 move budget could never matter.

Changes for v2: a list of clickable elements with ids (`click_element`), a coordinate grid on the
screenshot, navigation off the game page blocked, a 1000x1000 window, and up to 4 actions per turn
for 40 turns. These raw results are kept for transparency and can be discussed as a limitation.
