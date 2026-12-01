# Seats

Read the section for your harness in step 3. The panel is only as independent as its models: reviewers trained alike make the same mistakes, so spread the seats across as many models and labs as the harness offers. The Claude Code section has been tried. The Codex and Copilot sections come from each vendor's docs as of December 2026 and are not yet tested, as in the README; when your harness behaves differently, trust what it does and tell the user this file is stale.

## Rules for every harness

- **Different models, never the author's.** Two seats on one model mostly cast one vote twice. A seat on the model that wrote the code or raised the finding tends to favour it.
- **Similar strength.** Seat models of roughly equal strength. A much weaker seat lowers the panel's accuracy more than its variety raises it; when the only extra model is far weaker, seat fewer and mark the panel correlated.
- **Name models so they do not go stale.** Use the alias the harness accepts or "the strongest model each lab offers", read from the live list. Never pin a version in a brief.
- **Read-only.** Seats change no file and spawn no subagents. Check the working copy is unchanged after they return.
- **Record each seat's exact model** in the record.

## Claude Code

- **Models:** one seat per model alias the `Agent` tool's `model` parameter accepts, strongest first. All are Anthropic models and share much of their training, so mark the panel correlated unless another lab's model is reachable from the session.
- **Spawn:** one `Agent` call per seat in one message, each with its `model` set, using a read-only agent (the built-in Explore agent, or a custom agent with only Read, Grep and Glob).
- **Expect a correlated panel:** in practice that is two or three seats on the strongest Anthropic models, since adding a much weaker one costs accuracy (see the strength rule). Step 3 allows this; record it as correlated.

## Codex (not yet tested)

- **Models:** subagents share the session's model provider. Give each seat a custom agent in `.codex/agents/<name>.toml` with a different `model` from that provider. Mark the panel correlated when they come from one lab.
- **Read-only:** say it in the brief and check the working copy after the seats return; instructions alone do not make a read-only sandbox.

## GitHub Copilot CLI (not yet tested)

- **Models:** read the live list with `/model`. Seat the strongest model from each of three labs on the list. With fewer than three labs, add a different family from the labs present before a smaller size of the same family.
- **Spawn:** `/fleet` runs subagents in parallel and defaults to a low-cost model, so name each seat's model in the prompt or in a custom agent's `model:` field.

## When there are no subagents

Without subagents the seats cannot be independent. Say so to the user and offer two choices: answer the question yourself and record it as a single review, or have the user ask the panel's models in separate sessions with the packet and the seat brief, then tally their answers here.
