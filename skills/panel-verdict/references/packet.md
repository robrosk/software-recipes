# Packet and seat brief

Read this in step 2 to write the packet and in step 4 to brief each seat. The packet is the only evidence a seat has. Anything it leaves out, the seat will guess, and anything that hints at the answer, the seat will copy.

## Rules for the packet

- **Paste, never point.** Code, diffs, contract lines and command output go in verbatim, each with its path and line numbers. A seat may open a cited file to read around a line, never to find new evidence the packet lacks.
- **No authors.** Leave out who wrote the code, who found the issue, which model raised it, and how many others raised it. Authorship invites self-preference and deference.
- **No verdicts.** Leave out earlier votes, triage labels, severity guesses and anyone's opinion.
- **Both sides.** When the evidence has a case for each answer (a repro and a contract line that might allow it), include both.
- **Frozen.** Once the hash is recorded, the packet does not change. A packet that needs fixing makes a new panel with a new id.

## Packet template

````
# Packet: <id>

## Question
<one line, answerable yes or no>

## Decision rule
Yes when: <the evidence that makes it yes>
No when: <the evidence that makes it no>

## Evidence
### <label, e.g. "Contract line">
<verbatim text, with its source path>

### <label, e.g. "Code">
`path/to/file.py:40-58`
```<language>
<verbatim lines>
```

### <label, e.g. "Repro output">
```
<verbatim output, with the command that produced it>
```
````

## Seat brief

Each seat gets this brief with the packet pasted in. Seats never see each other's briefs, votes or reasons.

````
# Seat <n>: vote on one question

You are one of several reviewers. Each of you votes alone. Read the
packet below and answer its question yes or no, by its decision rule.

## Packet
<the packet, pasted in full>

## Rules
- Use only the packet. You may open a file it cites to read around the
  cited lines. Change no file, run nothing that writes, and spawn no
  subagents.
- Vote on the question as written. When the packet cannot settle it,
  vote by the decision rule anyway and say what is missing in your reason.
- Cite the packet: every reason names the evidence label or file and line
  it rests on.

## Answer
Return only this, with nothing before or after it:
Vote: yes | no
Reason: <at most three sentences, each citing the packet>
Missing: <evidence the packet lacked that would have changed your
confidence, or "none">
````

A vote is valid when the first line is exactly `Vote: yes` or `Vote: no` and the reason cites the packet.
