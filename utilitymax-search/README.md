# UtilityMax Search

A [Claude skill](https://support.anthropic.com/en/articles/12111783-what-are-skills) for finding the best creative or strategic candidate (a post, a video concept, a title, a strategy) when your own taste matters but only measurable outcomes count.

It is a method built on top of [UtilityMax](../utilitymax/README.md), and **requires the `utilitymax` skill**, so install both.

The core idea: **your taste generates the candidates, and a measurable objective, applied blind, scores them.**

## The Method

1. **Objective objective.** Model the platform's mechanical process as a UtilityMax utility in which every node is a measurable event, e.g. click → watch to the end → engage → subscribe. Three fresh subagents draft it independently, and their drafts are merged. You set the weights, then the whole spec is frozen.
2. **Subjective variables.** Add your priors ("makes me laugh", "makes me feel tension") as a yes/no reaction, with examples. These are used only for generating candidates.
3. **Orthogonal concepts.** Each concept is encoded on 4–6 agreed axes. Cosine similarity is computed in code; each new concept must share at most one axis with any earlier concept.
4. **Explore, then refine.** Champion-vs-challenger rounds that you judge, then variants of the winner that each change exactly one thing.
5. **Blind judging.** At least 3 fresh subagents score every candidate on the objective objective only. Candidates have neutral labels and a shuffled order, and judges see none of your taste. They report each node, the spread across judges and ties.
6. **Decide and close the loop.** You pick, then record the real outcome against the prediction. Over time this shows whether the judges predict anything, and whether your picks beat theirs.

## Installation

See the [main README](../README.md#installation) for install instructions. The skill file is [`SKILL.md`](SKILL.md).
