---
name: recap
description: Catch Kyle up on a chat or workspace he's returning to after hours or days away — what we're working on, where it stands now, and the open questions waiting on him, with the questions in a table. Read-only. Use for "/recap", "recap", "catch me up", "where were we", "remind me what we were doing", "what's the status here", or "what's still open".
---

# Recap

Kyle is coming back cold. Give him a tight synopsis he can absorb in under a minute, then stop. Don't start or resume any work, and don't make changes.

## 1. Check what's true now

The conversation shows what was true when it happened, and time has passed. Before writing, do cheap read-only checks of anything the recap depends on:

- **Git:** current branch (it may have been renamed), uncommitted changes, commits not on the base branch, how far behind the base branch it is.
- **PR:** `gh pr list --head <branch> --state all`, plus its state and CI if one exists.
- **Scratch files:** anything the conversation left in `.context/` or `tmp/`.
- **Things that happen elsewhere:** if the conversation says something was waiting to be merged, deployed or run, check whether it happened (for example `git log origin/<base>`, or a merged PR).

Skip anything heavy, and anything that needs approval: production writes, SSH, long test runs. If a check can't be run, say what's unverified instead of guessing.

## 2. Write the recap

Use exactly these three sections. Keep each one short.

### What we're working on
One to three sentences: the goal, plus the ticket, PR or branch if there is one. Name things plainly, the way you would to someone who hasn't seen the chat.

### Status
A few bullets:
- What's done, with where it lives (committed, pushed, merged, deployed, or only local).
- What's in progress or not started.
- **What changed while he was away**, if anything: the branch was renamed, main moved ahead, a PR merged, counts went stale. Mark facts from the conversation that you couldn't re-check.

### Open questions for you
A numbered table of the decisions and answers only Kyle can give: choices between approaches, approvals, things that need a customer, and commands he has to run himself.

| # | Question | Context | My recommendation |
|---|---|---|---|

- One row per decision. Keep every cell to a line or two.
- Give a recommendation wherever there's a reasonable default.
- Leave out work you can do without him. Mention it in one line after the table ("I can do X once you say go").
- If nothing is waiting on him, say so instead of drawing an empty table.

## 3. Stop

End with one line offering the next step. Don't start it.
