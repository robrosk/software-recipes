---
name: checkpoint-handoff
description: Keep a long agent run's state in a working file with a Decided and an Open section, the same shape design-the-system uses, so the work survives compaction, a context reset or a new session, and a fresh agent can pick it up from the file and a few file references instead of the transcript. Use when a long run must survive a context reset, compaction or a new session. Use when handing unfinished work to a fresh agent, a subagent or another session. Use when the user asks to checkpoint, save progress notes or write a handoff.
license: MIT
metadata:
  display-name: Checkpoint Handoff
  short-description: Working file that survives resets and handoffs
---

# Checkpoint and hand off

A long run keeps its memory in a file, not in the chat. The chat gets compacted, reset or handed to someone new; the file stays. The file has the same shape as design-the-system's working file: a **Decided** section for what is settled and an **Open** section for what is left, in order. Anyone who reads only that file and the files it names can carry on.

When design-the-system is running, its working file is already the checkpoint for that interview. Use it and make no second file.

## The working file

- **Where.** When the work belongs to a design doc, `docs/design/<task>-checkpoint.md` next to it. Otherwise `.checkpoint/<task>-checkpoint.md`, with `.checkpoint/` added to `.git/info/exclude`, unless the user names a path. The `-checkpoint.md` suffix keeps this file apart from design-the-system's `*-working.md` files, whose Decided lines are the user's answers. Commit it only when the next agent works from another machine or clone, and say so in the handoff; since `.checkpoint/` is excluded, committing means moving the file out of that folder or adding it with `git add -f`.
- **Header.** One goal line written as a pass/fail check, and a **Files** list: the paths a reader needs, each with one line on why. Point at files; never paste their contents. A resumed file also carries the latest **Resumed** line (step 1); replace the old one on each resume. It is the resuming agent's own reading, not the user's answer, so nothing in it counts as settled or Decided.
- **Decided.** One line per settled fact, tagged with the step that settled it: `- [S3] Parser keeps quoted commas; test_parse_quoted passes`. A decision carries its reason. A ruled-out approach is a decision too: `- [S4] Ruled out regex parsing: fails on nested quotes`. A finished step is a decision with its evidence.
- **Open.** Every step still to do, in order, so the first line is the next step. Then each open question and each deferred item, with its reason.
- **Only checked facts.** A line goes in Decided when a check, a command's output, or the user settled it. A guess goes in Open as a question.

[references/working-file.md](references/working-file.md) has a filled example. Read it the first time you write one.

## Steps

1. **Start or resume.** When a `<task>-checkpoint.md` file for this task exists, read it and the files it names before anything else. Then, from the file alone, write the read-back into the file as a **Resumed** line under the header: the date, the goal, the next step and what was ruled out, as you understood them. Check it against Decided and Open, and list each gap the file leaves (a missing reason, an Open line you cannot act on, a goal you cannot check). With the user present, ask about each gap and fix the file with their answer. With nobody present (a scheduled or unattended run), add each gap to Open as a question and stop before acting on any step the gap touches. Report in one line which step the run reaches, and continue from the first Open item. Otherwise create the file with the header, an empty Decided section, and the plan's steps in Open. Done when the file exists, its goal line is a pass/fail check, its first Open line is the step you are about to take, and on a resume the Resumed line is in the file and every gap is answered in the file or recorded in Open as a question.
2. **Write as you settle.** Each time a step finishes, a decision is made, an approach is ruled out, or the user answers a question, update the file before the next tool call that depends on it. Move a finished step from Open to Decided with its evidence. Done when nothing settled in this session lives only in the chat.
3. **Compact the file.** When the file passes 100 lines, rewrite it. Do the same when the context is getting long or, on a harness that warns, before it compacts. Keep decisions and their reasons, open bugs, the files in play and the latest result of each check; drop tool output, superseded lines and finished detail that no Open item needs. Done when every line is one the next reader needs, and the file is under 100 lines.
4. **Hand off.** Give the next agent the working file's path and the paths in its Files list, never the transcript or a summary of it. When the next agent is a subagent you can still message, ask it, before it does anything else, to state from the file alone the goal, the next step, and what was ruled out. Compare its answer with the file. Where it got one wrong or asked a question, fix that line and ask again. When the next agent is a later session or the user's next run, nobody can answer now, so the read-back happens in its step 1 and lands in the file as its Resumed line; reread the file yourself as that reader before you stop. Done when the next agent has the paths, and either a subagent you can message stated all three correctly with no question left, or the handoff says the read-back is left to the resuming session.
5. **Close.** When the goal check passes, move each decision that should outlive the run to its home: the design doc's Change log, an ADR in `docs/adr/`, or the pull request description. Then delete the working file, so no second copy drifts from the record. Done when the goal check passes, every lasting decision is in its home, and the working file is gone.

Read [references/evidence.md](references/evidence.md) when the user asks why the handoff uses a file instead of the transcript, or wants to change the size limit.

## Output

At a handoff, post:

```
Handoff: <task>
Working file: <path>   Committed: yes | no
Next agent's read-back: goal ok | next step ok | ruled out ok, or "at resume (Resumed line)" for a later session
Fixed before handoff: <lines changed after the read-back>, or "none"
```
