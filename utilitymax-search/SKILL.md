---
name: "utilitymax-search"
description: "Use when the user wants to find the best creative or strategic candidate with the UtilityMax search method (objective objective, subjective variables, orthogonal concepts, blind subagent judging). Requires the utilitymax skill."
---

# UtilityMax Search

A method for finding the best candidate (a post, a video concept, a title, a strategy) when the user has taste that can't be measured but the world only rewards what can be measured.

The core separation:
- **The user's taste generates candidates.**
- **A measurable objective, applied blind by fresh judges, scores them.**
- **The user decides, knowing where the two disagree.**

## Dependency: load UtilityMax first

This skill builds on the `utilitymax` skill: its influence diagram, gate/quality composition, phrasing test and prompt template.

- Before Step 1, load it with the Skill tool (`utilitymax`).
- If it isn't in the skill list or fails to load, stop. Tell the user: "This method needs the UtilityMax skill, which isn't available in this session." Do not reconstruct UtilityMax from memory.
- Judge and validator subagents don't need the skill. Their briefs below are self-contained, because a fresh subagent can't be assumed to have any skill loaded.

## Roles

| Role | Who | Sees |
|---|---|---|
| Owner | The user | Everything. Sets the weights, owns the subjective variables, makes the final decision |
| Generator | You (main thread) | Everything |
| Validators | 3 fresh subagents (Step 1) | The task brief only |
| Judges | ≥3 fresh subagents (Step 6) | The frozen objective objective and neutrally labelled candidates only |

Spawn validators and judges as **fresh** agents (general-purpose), never as forks. A fork inherits this conversation, including the user's taste, so its judgement is biased by construction.

## Step 1: Build the objective objective

Build the utility with the UtilityMax construction process, under one extra rule: **every variable must be observable.**

- **Model the mechanical process the platform actually runs**, as a chain of events that can each be counted. Example for a video: impression → click → watches to the end → engages (likes, comments) → subscribes. It doesn't have to be the best possible funnel; it has to be measurable.
- **For every node, name the metric and where it's measured.** "Stayed-to-watch % in Studio" qualifies; "viewer is hooked" doesn't.
- **Test each node with this question:** could two observers disagree about whether this event happened? If yes, rewrite the node or drop it.

**Independent drafting (reduces agreement bias).**
1. Give 3 fresh subagents the same brief: the task, the answer space, the platform, and "write the objective objective as a UtilityMax utility; for each node, name its metric".
2. Give them no candidate ideas and nothing about the user's taste.
3. Compare the three drafts:
   - Nodes all three agree on are kept.
   - Disagreements show where subjectivity or ambiguity has leaked in. Resolve them with the user.
4. Do not ask agents whether they agree with a draft. They will mostly say yes.

**Structure vs weights.**
- The funnel structure is objective.
- The weights (for example a subscribe worth 3× a like) are the user's values. The user sets them explicitly.

**Constraints are not variables.**
- Hard requirements (truthfulness, privacy, platform rules, required format) prune the answer space before anything is scored.
- List them separately as C1, C2, …

**Freeze.** Write a FROZEN SPEC block containing O_obj, the node definitions with their metrics, the weights and the constraints. Nothing in it changes once generation starts. If it must change, version it (v2) and redo the judging.

## Step 2: Add the subjective variables

- **The user names 1–2 subjective variables** that inject their priors, e.g. "makes me laugh" or "makes me feel tension".
- **Define each one as a yes/no question about the user's own reaction**, e.g. "I laugh out loud reading it".
- **Collect anchors:** at least 2 examples that triggered it (and ones that didn't, if available). Anchors steer generation far better than adjectives.
- **Compose O_subj = O_obj × P(subjective gate).** Use a quality term instead of a gate only if the user says a candidate without it is still in contention.
- **O_subj is used for generation only.** It never reaches a judge.

## Step 3: Define the concept axes (formal orthogonality)

"Orthogonal" means the candidates sample different regions of the idea space, not reworded versions of one idea. Make it measurable:

1. **Agree 4–6 concept axes with the user**, each with a few categorical values. Typical axes:
   - premise or angle
   - structure (log, story, list, dialogue…)
   - mechanism that pulls the reader on (counter, escalation, reveal…)
   - tone
   - format or length
   - where the payoff lands
2. **Encode every concept as a one-hot vector** across the axes.
3. **Compute cosine similarity in code**, not by estimate. With k one-hot axes, cos = (number of axes with the same value) / k. So 0 means the concepts differ on every axis.
4. **Target:** each new concept has cos ≤ 1/k against every previous concept, so it shares at most one axis.
5. **Also check the text:** if two drafts read as the same idea despite different vectors, the axes are missing a dimension. Add it.

## Step 4: Explore (champion vs challenger)

1. **Round 1.** Generate 2 concepts that maximise O_subj, with cos ≈ 0 between them.
   - Present each as a finished draft, not a description, alongside its axis vector and the similarity.
   - The user picks one using their subjective variable. Record the reason they give: it's data about their priors.
2. **Each later round.** Keep the champion and generate one new challenger orthogonal to **all** previous concepts.
   - At least one challenger across the rounds should be a deliberately unusual, low-probability candidate (the "alpha" option).
3. **Stop** when the champion has survived 2 challengers in a row, when the user says stop, or after 5 rounds by default.
   - If the axes run out of unused values, say so and either add an axis or stop.
4. **Keep a concept log:** id, one-line summary, axis vector, round, user verdict, reason.

## Step 5: Refine (variants of the champion)

- Generate 4–8 variants of the champion. **Each changes exactly one thing**: the length, the structure, the opening, the ending, the title, or one axis value.
- The user may add their own variants. They go into the pool on equal terms.

## Step 6: Blind judging

**Pool.**
- All concepts from Steps 4–5, or a subset: the champion, the strongest challengers and all variants.
- Optionally add an **anchor**: a real past item with a known outcome, unlabelled among the candidates. It's a sanity check on the judges.

**Judges.**
- At least 3 fresh subagents, run in parallel.
- Each gets the candidates under neutral ids (C1…Cn), **in a different random order per judge**.

**A judge never receives:**
- the subjective variables, the anchor examples, or the user's taste;
- the generator's scores, the concept log, or which candidate the user prefers;
- labels like "winner", "V4" or "the funny one".

**Judge brief (self-contained; fill in the brackets):**

```
You are scoring candidate [ANSWER TYPE]s for [PLATFORM/CONTEXT].
Context you may use: [audience, platform norms, anything factual the estimate needs].

Let a be a candidate. Define the random variables:
[X1 | A=a: definition, measured as METRIC]
[X2 | X1=1, A=a: definition, measured as METRIC]
...
Objective: O(a) = [FROZEN FORMULA WITH WEIGHTS]

For every candidate:
1. Estimate each probability or expectation individually, from your knowledge of how
   this platform behaves. One line of reasoning per node.
2. Compute O(a).
Return a table: candidate id | each node estimate | O(a). Then name the top candidate
and the single node that most separates it from the runner-up.
Score each candidate independently. Do not rewrite or improve any candidate.

Candidates:
C1: ...
C2: ...
```

**Aggregate.**
- For each candidate: the mean O across judges, the spread (standard deviation), and the mean of each node.
- **Tie rule:** if the gap between two candidates is smaller than the larger of their spreads, call them tied.
- **Anchor check:** if the judges rank the anchor far from its real-world result, flag the objective or the brief as unreliable before trusting the ranking.

**Present to the user:**
- the ranking with spreads;
- the per-node breakdown;
- exactly where the user's champion gains or loses against the top candidate.

## Step 7: Decide

Agree the options before showing the results, so the decision stays honest:

| Outcome | Options |
|---|---|
| Judges rank the user's champion first | Ship it |
| Judges prefer another candidate | (a) ship the user's champion anyway (taste overrides; record it); (b) patch the champion on the node(s) where it lost, then re-judge only the patched version against the leader; (c) ship the leader; (d) ship both at different times as an A/B test |

The user decides.

## Step 8: Close the loop

**Save a run record** where the user keeps project files (ask where, the first time). It contains:
- the FROZEN SPEC (with its version);
- the axes and the concept log;
- the variants;
- each judge's per-node scores and the aggregate;
- the decision.

**When the real outcome arrives,** record the actual metrics next to the predicted node values.

**Across runs this answers two questions:**
1. Does the judges' O predict real outcomes? If not, fix the variables or the weights (new spec version).
2. Do the user's subjective picks beat the judges' picks? That measures what the user's priors are worth, and is the main thing the method learns over time.

## Checklist

- [ ] `utilitymax` skill loaded (stopped and told the user if it wasn't available)
- [ ] Objective objective drafted independently by 3 fresh agents and merged
- [ ] Every node has a named metric and passes the "could two observers disagree?" test
- [ ] Weights set by the user; constraints listed separately; FROZEN SPEC written
- [ ] Subjective variable defined as a yes/no reaction, with anchors; used in generation only
- [ ] Axes agreed; cosine computed in code; every challenger ≤ 1/k against all previous concepts
- [ ] Champion/challenger rounds logged, with the user's reasons
- [ ] One-change variants of the champion generated
- [ ] ≥3 fresh (not forked) judges; neutral ids; shuffled order; no taste or labels leaked
- [ ] Mean, spread and per-node breakdown reported; tie rule and anchor check applied
- [ ] Decision options agreed before results; decision recorded
- [ ] Run record saved; actual outcome added when known