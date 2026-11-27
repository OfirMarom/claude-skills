# Claude Skills

A collection of [Claude skills](https://support.anthropic.com/en/articles/12111783-what-are-skills) by Ofir Marom.

A skill is a folder with a `SKILL.md` that teaches Claude how to do a particular kind of task well. Claude loads a skill when your request matches its description, so you don't have to invoke it by hand. Each skill here lives in its own folder with its own README.

## Skills

### [UtilityMax](utilitymax/README.md)

Converts a multi-objective task into a formal UtilityMax prompt. Instead of describing competing objectives in ambiguous natural language ("maximise profit at medium risk"), it builds an influence diagram and an explicit utility function for the model to maximise. Based on the [UtilityMax paper](https://arxiv.org/abs/2603.11583).

### [UtilityMax Search](utilitymax-search/README.md)

Finds the best creative or strategic candidate (a post, a title, a video concept, a strategy). Your taste generates the candidates, and a measurable objective, applied blind by fresh subagent judges, scores them. **Requires `utilitymax`**, so install both.

### [Issue Tracker](issue-tracker/README.md)

Keeps a self-managed project tracker in `.tracker/`: tickets with priorities, dependencies and the reasoning behind them, plus a readable board. Claude maintains the record; you decide what gets worked on. Ships a script and hooks, so it installs as a Claude Code plugin only. Standalone.

## Installation

### Claude Code plugins (recommended)

This repo is a plugin marketplace. Add it once, then install what you want:

```
/plugin marketplace add OfirMarom/claude-skills
/plugin install issue-tracker@ofir-skills
/plugin install utilitymax-search@ofir-skills   # brings utilitymax with it
```

Pick **project** scope to turn a plugin on for everyone who works in a repository. Run `/plugin marketplace update ofir-skills` to pick up changes.

### Single-file skills

`utilitymax` and `utilitymax-search` are each a folder containing a `SKILL.md`, so they can also be installed as plain skills. Install only the ones you want, but remember `utilitymax-search` needs `utilitymax`. `issue-tracker` isn't available this way: it needs its script and hooks.

### Claude.ai

Download each `SKILL.md` and upload it via **Settings → Capabilities → Skills**. Replace `<skill>` with the folder name (for example `utilitymax`):

```bash
curl -o <skill>.md https://raw.githubusercontent.com/OfirMarom/claude-skills/main/<skill>/SKILL.md
```

### Claude Code (user-scoped)

Make skills available across all projects. Edit the list to the skills you want:

```bash
for s in utilitymax utilitymax-search; do
  mkdir -p ~/.claude/skills/$s
  curl -o ~/.claude/skills/$s/SKILL.md \
    https://raw.githubusercontent.com/OfirMarom/claude-skills/main/$s/SKILL.md
done
```

### Claude Code (project-scoped)

Scope skills to a single repo:

```bash
for s in utilitymax utilitymax-search; do
  mkdir -p .claude/skills/$s
  curl -o .claude/skills/$s/SKILL.md \
    https://raw.githubusercontent.com/OfirMarom/claude-skills/main/$s/SKILL.md
done
```

## Repo Layout

```
claude-skills/
  README.md                  # this file
  .claude-plugin/
    marketplace.json         # makes the repo installable with /plugin
  utilitymax/                # SKILL.md + README.md
  utilitymax-search/         # SKILL.md + README.md
  issue-tracker/             # plugin: SKILL.md, scripts/, hooks/, README.md
```

## License

MIT
