# UtilityMax Skill

A [Claude skill](https://support.anthropic.com/en/articles/12111783-what-are-skills) for converting multi-objective tasks into formal UtilityMax prompts.

Based on [UtilityMax Prompting: A Formal Framework for Multi-Objective Large Language Model Optimization](https://arxiv.org/abs/2603.11583) by Ofir Marom.

## The Problem

Most LLM prompts specify objectives in natural language, which is inherently ambiguous when multiple objectives must be balanced simultaneously. Consider:

> "Maximise profit subject to a medium level of risk"

The LLM has to guess what "medium" means and how to trade profit against risk. No matter how carefully worded, any natural language multi-objective prompt leaves the model *interpreting* rather than *optimising*.

## The Solution

UtilityMax reconstructs the task as an influence diagram with:

- a decision node `A` — the LLM's answer
- chance nodes `X_1, ..., X_n` — task-relevant outcomes
- a utility function `U` the LLM must maximise

The LLM is instructed to find `a* = argmax E[U | A=a]`, forcing it to reason about each objective individually and combine them according to a precise mathematical rule rather than a subjective interpretation.

Validated across Claude Sonnet 4.6, GPT-5.4, and Gemini 2.5 Pro on a multi-objective movie recommendation task (MovieLens 1M), UtilityMax consistently outperforms natural language baselines on Precision@10 and NDCG@10 (`p < 0.01`, one-sided paired Wilcoxon signed-rank test).

## What This Skill Does

Given a user-supplied task and context, this skill converts them into a UtilityMax prompt adhering to the framework's variable and utility guidelines. Specifically, it:

- defines the answer space `A` and populates `K` with the supplied context
- decomposes objectives into random variables with the correct type (binary, continuous, categorical)
- chooses between the two tractable DAG structures (conditional independence or binary gating)
- chooses between multiplicative and additive utility — or a hybrid form if needed
- writes the final `O(a)` formula and fills in the template

## Installation

This repo contains two skills:

| Skill | Folder | What it does |
|---|---|---|
| `utilitymax` | `utilitymax/` | Converts a multi-objective task into a formal UtilityMax prompt |
| `utilitymax-search` | `utilitymax-search/` | Finds the best candidate with the UtilityMax search method. **Requires `utilitymax`**, so install both |

### Claude.ai

Download each `SKILL.md` and upload it via **Settings → Capabilities → Skills**.

```bash
curl -o utilitymax.md https://raw.githubusercontent.com/OfirMarom/utilitymax-skill/main/utilitymax/SKILL.md
curl -o utilitymax-search.md https://raw.githubusercontent.com/OfirMarom/utilitymax-skill/main/utilitymax-search/SKILL.md
```

### Claude Code (user-scoped)

Make the skills available across all projects:

```bash
for s in utilitymax utilitymax-search; do
  mkdir -p ~/.claude/skills/$s
  curl -o ~/.claude/skills/$s/SKILL.md \
    https://raw.githubusercontent.com/OfirMarom/utilitymax-skill/main/$s/SKILL.md
done
```

### Claude Code (project-scoped)

Scope the skills to a single repo:

```bash
for s in utilitymax utilitymax-search; do
  mkdir -p .claude/skills/$s
  curl -o .claude/skills/$s/SKILL.md \
    https://raw.githubusercontent.com/OfirMarom/utilitymax-skill/main/$s/SKILL.md
done
```

## UtilityMax Search

`utilitymax-search` is a method built on top of UtilityMax. Use it to find the best creative or strategic candidate (a post, a video concept, a title, a strategy) when your own taste matters but only measurable outcomes count. The core idea: **your taste generates the candidates, and a measurable objective, applied blind, scores them.**

1. **Objective objective.** Model the platform's mechanical process as a UtilityMax utility in which every node is a measurable event, e.g. click → watch to the end → engage → subscribe. Three fresh subagents draft it independently, and their drafts are merged. You set the weights, then the whole spec is frozen.
2. **Subjective variables.** Add your priors ("makes me laugh", "makes me feel tension") as a yes/no reaction, with examples. These are used only for generating candidates.
3. **Orthogonal concepts.** Each concept is encoded on 4–6 agreed axes. Cosine similarity is computed in code; each new concept must share at most one axis with any earlier concept.
4. **Explore, then refine.** Champion-vs-challenger rounds that you judge, then variants of the winner that each change exactly one thing.
5. **Blind judging.** At least 3 fresh subagents score every candidate on the objective objective only. Candidates have neutral labels and a shuffled order, and judges see none of your taste. They report each node, the spread across judges and ties.
6. **Decide and close the loop.** You pick, then record the real outcome against the prediction. Over time this shows whether the judges predict anything, and whether your picks beat theirs.

## When to Use

Reach for UtilityMax when:

- the task has **multiple competing objectives** that must be balanced
- objectives can be expressed as **probability estimates or expected values**
- you are on a **frontier-class model** — the framework depends on well-calibrated probability estimates

Natural language is usually sufficient when the task has a single objective, or when the LLM lacks the domain knowledge to calibrate the component estimates.

## Example

Task: recommend the top 10 movies for a user in the mood for comedy and romance.

Variables:
- `S` — predicted star rating (categorical)
- `G1` — comedy genre flag (binary)
- `G2` — romance genre flag (binary)

Objective — multiplicative, since a good recommendation must satisfy all three:

```
O(a) = E[S | A=a] × P(G1=1 | A=a) × P(G2=1 | A=a)
```

This is the exact objective validated in the paper.

## How to Know It's Working

The skill is working if outputs include:

- an explicit `O(a)` formula, not a natural language objective
- each objective represented as a distinct random variable with a defined type
- conditioning on parent variables when binary gating is used
- the three-step reasoning protocol (generate candidates → estimate each term → return `argmax`)

## Citation

```bibtex
@techreport{marom2026utilitymax,
  title  = {UtilityMax Prompting: A Formal Framework for Multi-Objective
            Large Language Model Tasks},
  author = {Marom, Ofir},
  year   = {2026},
  type   = {Technical Report},
  url    = {https://arxiv.org/abs/2603.11583}
}
```

## License

MIT