# Briefs

Read this in step 4 to write the implementer brief and in step 5 to write the verifier brief. Each brief is its role's whole prompt: the role has not seen the conversation, the other role or this skill, so anything the brief leaves out, the role will guess.

## Rules for both briefs

- **Paste, never point.** The plan, the commands and the conventions go in verbatim. "As discussed" gives a subagent nothing.
- **Done is a command.** Every criterion is a check that passes or a command whose output changes.
- **Say what not to do.** Off-limits files and forbidden actions are part of the brief.
- **Findings travel word for word.** Paste the verifier's findings into the next implementer brief as written. A summary drops the line that mattered.
- **Short reports.** Each role returns only its report block, so the orchestrating agent's context stays small.

## Implementer brief

````
# Implement: <change>, round <n> of <cap>

## Plan
<the frozen plan from .piv/<change>/plan.md, pasted in full>

## Where you work
Branch `<branch>` from `<base>`, in the working copy at <path>.
You may change: <files or globs the plan names>
You must not change: <everything else that matters, by path>

## Conventions
<pasted from AGENTS.md, the linter config and the glossary: naming,
formatting, import style, terms to use>

## Findings from the last round
<round 1: "none". Later rounds: the verifier's findings, word for word>

## Steps
1. For each new behavior in the plan, write a test that fails without it.
   Run it and confirm it fails for the reason it names.
2. Implement slice by slice, running each slice's verify check.
3. From round 2 on, fix every finding above, and only those.
4. Run `<check command>` and fix what it reports in the files you may change.
5. Commit on `<branch>` with a message that says what changed.
6. <Only when the caller asked for it:> push `<branch>` and open a pull
   request against `<base>`. Otherwise stop after the commit.

## Never
- Disable, skip or delete a test, or loosen a check, to get green.
- Add a module, pattern, option or dependency the plan does not list.
- Change a file outside "You may change".
- Merge, force-push, push to another branch, or spawn subagents.
When the plan cannot be built as written, stop and report it as a
plan gap instead of working around it.

## Report back
Return only this:
- Status: done | stopped
- Commit: <sha>
- Pull request: <url>, or "none"
- Slices: <each slice, verify check pass or fail>
- Check: pass | fail, with the first failing line
- Findings fixed: <each finding, fixed or not, with why>, or "none"
- Plan gap: <what the plan cannot express, and the options you see>, or "none"
````

## Verifier brief

The verifier never sees the implementer's report or reasoning, so it judges the code and not the story told about it. Keep it read-only over the source: it may run commands, never edit files.

````
# Verify: <change>, round <n> of <cap>

## Plan
<the frozen plan, pasted in full>

## What to check
Branch `<branch>` against `<base>`, at commit <sha>.

## Steps
1. Run `<check command>` in a clean working copy of the branch.
2. Run each slice's verify check and the plan's goal check.
3. For each new behavior, confirm a test exists that would fail without it.
4. Call the Skill tool with "surgical-diff-review", with the plan above as
   the approved plan and `<base>...<branch>` as the diff.
5. Run any extra checks the caller named: <checks, or "none">.

## Never
Edit, commit or push anything. Fix nothing yourself.

## Report back
Return only this:
- Checks: <each check: pass | fail with its first failing line | not run with the reason>
- Review verdict: clean | needs changes | unverified
- Findings: <numbered, each with the file and line, what is wrong, and
  the plan line or check it breaks>
- Plan gap: <a finding that is the plan's fault, not the code's>, or "none"
````

## Round log

`.piv/<change>/log.md` starts with the budget and gets one block per round.

```
Cap: 3 rounds. Stall: same check failing on the same first line twice, a finding repeated from the round before, or an empty diff.

## Round 1
Implementer: done, commit <sha>
Failing: <check>: <first failing line>
Review: needs changes (2 findings)
Outcome: next round
```
