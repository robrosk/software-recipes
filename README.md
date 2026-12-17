# software-recipes

Rob's agent skills for planning, building and verifying software. One repo, installable as a plugin on Claude Code, OpenAI Codex and GitHub Copilot.

## Install

Every tool takes two steps in this order: register the repo as a marketplace, then install the plugin from it. The name after `@` is the marketplace's `name` in `.claude-plugin/marketplace.json`, which is `software-recipes`.

**Claude Code** (tested)

```bash
claude plugin marketplace add robrosk/software-recipes
claude plugin install software-recipes@software-recipes
```

**Codex** (tested with Codex CLI 0.177.4)

If `codex plugin marketplace list` already shows `software-recipes`, skip the first command.

```bash
codex plugin marketplace add robrosk/software-recipes
codex plugin add software-recipes@software-recipes
codex plugin list
```

Look for `installed, enabled` next to `software-recipes@software-recipes`. If it says `not installed`, the marketplace has downloaded but the plugin still needs the `codex plugin add` step.

Start a new Codex session and type `$` to find skills such as `software-recipes:plan-the-change`.

**GitHub Copilot CLI** (not yet tested)

```bash
copilot plugin marketplace add robrosk/software-recipes
copilot plugin marketplace list
copilot plugin install software-recipes@software-recipes
copilot plugin list
```

Run `marketplace add` first: `install` with `@software-recipes` only works once `marketplace list` shows `software-recipes`. If `marketplace add` fails to fetch the repo, run `/login` inside `copilot` and try again. To skip the marketplace entirely, `copilot plugin install robrosk/software-recipes` installs straight from the repo.

All three tools fall back to the Claude-style manifests in `.claude-plugin/`. Copilot checks `marketplace.json`, `.plugin/`, and `.github/plugin/` first, and Codex calls `.claude-plugin/` its legacy-compatible path. The repo ships only that one copy until a Codex and a Copilot install show a second is needed.

## Skills

**Model-invoked** (the agent reaches for these when the task fits)

- **[panel-verdict](./skills/panel-verdict/SKILL.md)**: Settle a yes or no call (is this a bug, is this finding real, should this merge) with reviewers on different models voting alone on one frozen packet; the majority decides and every dissent stays on the record. `break-it` and `garden` call it only for finds they are still unsure of after their own check.
- **[plan-the-change](./skills/plan-the-change/SKILL.md)**: Plan one change before coding it: goal as a check, modules, the simplest version and vertical slices. Reuses the design doc's patterns and never picks its own.
- **[checkpoint-handoff](./skills/checkpoint-handoff/SKILL.md)**: Keep a long run's state in a working file with Decided and Open sections, the shape design-the-system uses, so it survives compaction and a fresh agent can take over from the file alone.
- **[surgical-diff-review](./skills/surgical-diff-review/SKILL.md)**: Check every changed line traces to the ask or plan; flag drift and missing verification.
- **[plan-implement-verify](./skills/plan-implement-verify/SKILL.md)**: Carry one change from an approved plan to green checks and a clean review: an implementer subagent builds, a verifier that did not write the code checks, and findings loop back until clean, a round cap, or a stall.

**User-invoked** (only you can fire these, by typing `/name`)

- **[grill-the-plan](./skills/grill-the-plan/SKILL.md)**: Interview you one question at a time until the design is clear, then hand off to design-the-system for a big design or plan-the-change for a small change.
- **[design-the-system](./skills/design-the-system/SKILL.md)**: Pin down behavior, scale and robustness into a contract, draft the design yourself while the agent stress-tests it, and admit a pattern only where it rules out a named failure. Asks one question per turn and keeps your answers in `docs/design/<system>-working.md` until the final doc is saved. The only skill that chooses design patterns.
- **[orchestrate-prs](./skills/orchestrate-prs/SKILL.md)**: Turn a signed-off design into one PR per component, each built by a subagent from a linted standalone work order, in dependency waves, gated by review before you merge.
- **[break-it](./skills/break-it/SKILL.md)**: Pin down how the system must behave, send ten hunters, each with its own browser, at the running app, triage what they find, and fix each confirmed bug in its own PR.
- **[garden](./skills/garden/SKILL.md)**: Several different models (across labs on Copilot, across Claude models on Claude Code) sweep the codebase for drift from its docs; each confirmed find gets its own fix PR right away, up to ten a run, explaining the cause and why the fix fits the design. Fixes the doc when the doc is stale, the code when it breaks the contract, and asks when the design itself is in question; a weed that comes back becomes a lint rule.
- **[reflect](./skills/reflect/SKILL.md)**: Turn session lessons, including failed agent runs triaged by failure category, agent and step, into proposed edits to skills, lint rules or notes.
- **[copilot-review](./skills/copilot-review/SKILL.md)**: GitHub Copilot CLI only. The best available model from each of five labs (OpenAI, Anthropic, Google, xAI, Microsoft) tries to break a PR with `/fleet`, each in its own worktree, and keeps only findings it proved with a run, each traced to its root cause. The lead reruns every proof, checks that a trial fix at the cause clears it, and puts bugs few seats found to one blind vote. Reports only, never edits the repo, with fixed caps on findings, prompts and time. Shaped after Lauren Tan's `interrogate` and Matt Pocock's `code-review`.
- **[agent-eval-baseline](./skills/agent-eval-baseline/SKILL.md)**: Before adopting a multi-agent workflow, run it beside a single agent at the same budget on real tasks, five or more runs each, and report pass^1, pass^k and cost with confidence intervals.

The loop: `grill-the-plan` → `design-the-system` (a new system or cross-module change) or straight to `plan-the-change` (a small change) → build (by hand, or with `plan-implement-verify` for separate builder and checker roles) → `surgical-diff-review` → `break-it` → `garden` → `reflect`. Only `design-the-system` chooses design patterns; every later skill reuses its Patterns table. When `plan-the-change` departs from the design doc, the same PR updates the doc; a change to the signed contract needs your go-ahead and a concrete reason first.

For a large system, `orchestrate-prs` replaces the middle: `design-the-system` (required: it saves the design doc with the architecture and system-level behavior contract) → `orchestrate-prs` (waves of subagent PRs, each built through `plan-implement-verify` with a cap of 3 rounds (two fix rounds) and gated by `surgical-diff-review`, with a `garden` pass offered after each wave) → `break-it` → `reflect`.

## How the repo works

```
recipes.toml + skills/*/SKILL.md      single source of truth
        │
        ▼
tools/recipes  (load → validate → render)
        │
        ├── ClaudeAdapter          → .claude-plugin/plugin.json, marketplace.json
        ├── CodexSkillMetadata     → skills/*/agents/openai.yaml
        └── AgentPluginsAdapter    → plugin.json (off until verified)
```

```bash
make validate   # lint every SKILL.md
make build      # regenerate every platform file
make check      # tests + lint + fail on stale generated files (CI runs this)
```

Python 3.11+ standard library only. See [AGENTS.md](./AGENTS.md) for the authoring rules and [docs/PLAN.md](./docs/PLAN.md) for the design.

## Credits

Patterns borrowed from [Matt Pocock's skills](https://github.com/mattpocock/skills), [Lauren Tan's skills](https://github.com/poteto), and [Andrej Karpathy's notes on LLM coding pitfalls](https://x.com/karpathy/status/2015883857489522876). `garden` also draws on write-ups of Lauren Tan's talks on gardening agent-written code, [OpenAI's harness engineering post](https://openai.com/index/harness-engineering/) and [Builder.io's guide to de-slopping a codebase](https://www.builder.io/blog/de-slop-ai-generated-codebase).

## License

MIT
