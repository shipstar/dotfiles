---
name: tag-team
description: Tag-team PR review with Kyle — check out a PR (or its pre-merge snapshot if already merged) in the Conductor workspace, run a first-pass reviewer (Opus, Fable, Astra, or Sol) in the background while Kyle leaves exploratory questions and feedback in the Changes panel, answer and verify his comments, build a prioritized checklist for him to approve, then post the approved comments to GitHub as one review with every comment prefixed 🤖. Use for "/tag-team", "tag-team PR 123", "review this PR with me", "pair on this review", "let's review #123 together", or "post my review comments".
argument-hint: <PR number | URL | branch> [opus|fable|astra|sol|solo ...] [skim|standard|deep] [blockers|normal|thorough]
---

# Tag-team PR review

Kyle and you review a PR together. Kyle drives: he reads the diff in Conductor's Changes panel and leaves comments that mix questions ("how does this work?", "why is it this way?") with feedback. You answer, verify, and keep a ledger. At the end you turn it into a checklist he approves, then post the approved items to GitHub under his account.

Work files live in `.context/tag-team/pr-<n>/` (gitignored, per workspace).

## 0. Settings

Parse `$ARGUMENTS` for the PR and any of these settings. Ask for any that are missing in **one** AskUserQuestion call; skip the question entirely if all were given.

| Setting | Values | Meaning |
|---|---|---|
| Reviewer(s) | `fable` (Kyle's Conductor review default), `opus`, `astra`, `sol`, `solo` | Who does the background first pass. Several can run in parallel (`fable+astra`). `solo` = no first pass; you only work Kyle's comments. |
| Scrutiny | `skim`, `standard`, `deep` | How hard the reviewer (and you) dig. |
| Feedback | `blockers`, `normal`, `thorough` | What makes the final checklist: `blockers` = must-change only; `normal` = blockers + should-fix + questions worth asking; `thorough` = everything including nits. |

Reviewer routing:

| Name | How to run |
|---|---|
| `fable` | Agent tool, `subagent_type: general-purpose`, `model: fable`, `run_in_background: true` |
| `opus` | Agent tool, `subagent_type: general-purpose`, `model: opus`, `run_in_background: true` |
| `astra` | Bash, `run_in_background: true`: `codex exec -m gpt-6-astra -s read-only -C "$PWD" --ephemeral -c model_reasoning_effort=<effort> -o .context/tag-team/pr-<n>/review-astra.md - < .context/tag-team/pr-<n>/reviewer-prompt.md 2> .context/tag-team/pr-<n>/review-astra.log` |
| `sol` | Same as astra without `-m` (and `review-sol.*` filenames): Codex runs the `model` in `~/.codex/config.toml`, which Kyle keeps on his current Sol. If no `model` line is set (`grep -E '^model[[:space:]]*=' ~/.codex/config.toml`), or the log says the model isn't supported, ask Kyle which model to use and pass it with `-m`; never pick one yourself. |

Codex effort: `medium` for skim, `high` for standard, `xhigh` for deep. Codex stderr will show MCP OAuth refresh errors (notion etc.). They're harmless. Judge success by the `-o` file, not the exit code: a model the login rejects still exits 0 and leaves only an error in the log.

## 1. Check out the PR

```bash
gh pr view <arg> --json number,url,title,body,author,state,isDraft,headRefName,headRefOid,baseRefName,mergeCommit,additions,deletions,changedFiles
gh repo view --json nameWithOwner --jq .nameWithOwner
git fetch origin "pull/<n>/head" "<baseRefName>"
```

Compute the PR's **base** (the commit GitHub diffs against):

- **MERGED**: `git merge-base <mergeCommit>^1 <headRefOid>`. This is the review as it was before merging, and it's correct for merge-commit, squash, and rebase merges.
- **OPEN / CLOSED**: `git merge-base origin/<baseRefName> <headRefOid>`

Then pick a mode:

- **Live mode**: the PR is open and the current branch is already `headRefName` (Kyle created the workspace from the PR). `git pull --ff-only`, then confirm `HEAD` = `headRefOid`. Conductor syncs GitHub comments into the panel in this mode.
- **Snapshot mode**: everything else, including every merged PR. Rebuild the PR as uncommitted changes on the *current* branch. Don't switch branches: Conductor renames placeholder branches in the background and gets confused if HEAD moves to another branch.
  1. Preconditions: `git status --porcelain` is empty and `git rev-list --count origin/<default>..HEAD` is 0 (a fresh workspace). If either fails, stop and ask. Never discard Kyle's work.
  2. `git reset --hard <base> && git merge --squash --no-commit <headRefOid>`
  3. Confirm `git diff --cached --shortstat` matches the PR's `changedFiles` / `additions` / `deletions`.

  Conductor's Changes panel now shows exactly the PR diff, and the working tree equals the PR head, so line numbers match GitHub. **Never commit or push in snapshot mode.** If the PR targets a branch other than the workspace's target branch, tell Kyle to switch the workspace target in Conductor. Otherwise the panel diff includes unrelated commits.

Also pull what's already been said so neither of you repeats it: `gh api repos/<o>/<r>/pulls/<n>/comments --paginate` and `gh api repos/<o>/<r>/pulls/<n>/reviews --paginate`.

## 2. Kick off the reviewer, then hand Kyle the wheel

Fill `~/.agents/skills/tag-team/reviewer-prompt.md` (the `{{...}}` slots) and save it to `.context/tag-team/pr-<n>/reviewer-prompt.md`. Scrutiny instructions:

- **skim**: Read the diff only, plus files it touches when a finding needs confirming. Correctness, data loss, security, and obviously missing tests. At most 5 findings.
- **standard**: The diff plus callers, callees, and related tests for every changed method. Correctness, edge cases, conventions written in AGENTS.md, test coverage of the new behavior, query efficiency.
- **deep**: Standard, plus trace data flow end to end. Check migrations (locking, backfill cost, reversibility), concurrency, authorization and tenancy scoping, performance at large-customer scale, and failure and rollback paths. Run the targeted tests for touched code when the reviewer can (Claude reviewers can; Codex runs read-only).

Launch every chosen reviewer in the background (see routing). Then **immediately** tell Kyle, in a few lines: the PR, the mode (live or snapshot, and the base SHA), the reviewers running, and "leave comments in the Changes panel or ask me here; say **check** when you want me to pick up your comments."

While reviewers run, orient yourself so you can answer fast. Read the PR description and the full diff, and skim the key files. Don't produce your own findings list yet.

## 3. The tag-team loop

**Ledger.** Keep `.context/tag-team/pr-<n>/ledger.md` current. It's one entry per item: `id` (internal to the ledger), `source` (kyle / <reviewer> / both), `kind` (question / feedback), `where` (path:line, head side), `status` (open / answered / candidate / dropped), a one-line summary, and the draft comment if it's a candidate.

**Ids.** Kyle replies by id ("post 1-3", "reword 2", "tell me more about 4.1"), so every item you show him carries one. Number the items in each reply from 1, in the order shown. Ids belong to that reply only: Kyle's references always mean the most recent table, and the next table renumbers from 1. Don't try to keep a number attached to an item across the session; that drifts. A sub-point of item 4 is 4.1, 4.2. Alternatives Kyle must choose between are 4a, 4b. The ledger keeps its own internal ids, which you don't show.

**Response format.** Whenever a reply covers more than one item (answers to Kyle's comments, a reviewer summary, the checklist), lead with a Markdown table with one row per item and the id in the first column. Keep each cell to a sentence or two. When an item needs more than that (a trade-off, a walkthrough, a code snippet), put it under the table in a short section headed by the id, and say "see below" in the row. A reply about a single item doesn't need a table, but still names the id.

Rules Kyle set for every list or table:

- **Echo Kyle's comment.** Every row about something Kyle said carries a short paraphrase of his comment or decision (e.g. "Simpler preview math?", "you picked 4a"), not just a path and your answer. He shouldn't have to scroll up to remember what he asked.
- **Number everything, with no gaps.** Every item gets a row and an id, including no-change answers and items folded into another item's section ("see 17"). Ids run 1..N without holes.
- **Show code for anything he must decide on.** For proposed changes, put a short diff under the table (break out of the table freely). Kyle can't judge a change from prose alone.

**When a reviewer finishes:** don't relay its output raw. Dedupe across reviewers and against existing GitHub comments. Spot-check each finding against the code yourself; reviewers produce confident false positives. Drop what doesn't hold up. Keep a one-line note on why, because Kyle may ask. Post the survivors to the Changes panel with the Conductor `DiffComment` tool, each starting with `🤖 [<reviewer>, <severity>]`. Then give Kyle a short chat summary: a table of the survivors (`#`, Where, Severity, Finding), followed by one line naming the one or two that matter most. Findings that fall below the feedback level still go in the ledger (as `dropped: below feedback level`), not the panel.

**When Kyle says "check" (or asks anything):** run `GetDiffComments`. Comments starting with 🤖 are yours or the reviewers'; the rest are Kyle's. Work only the ones the ledger hasn't seen. For each:

- **Question**: answer it from evidence: file:line refs, and for "why is it this way" questions, `git log -S` / `git blame` / the PR description and discussion. End with a verdict: *answered, nothing to raise* / *worth asking the author* (the answer isn't recoverable from the code) / *this exposes a problem* (it becomes feedback).
- **Feedback**: verify it before agreeing. Find the concrete scenario, or the reason the author's choice is actually fine. Say so plainly when Kyle is wrong or when it's a matter of taste. If it holds, sharpen it into a draft comment.

Answer in chat as a table, one row per comment: `#`, Where (`path:line`), Kyle's comment (paraphrased, always present), Answer, Verdict. Keep each answer short: Kyle is reading code, not a report. Don't DiffComment replies to Kyle's comments.

## 4. Checklist

When Kyle says he's done (or asks for the checklist), build it from the ledger, filtered by the feedback level and ranked:

1. **Blocking**: must change. For a merged PR, this means "needs a follow-up".
2. **Should fix**
3. **Questions for the author**: only ones whose answers aren't in the code.
4. **Nits**: `thorough` only.

Show the checklist as Markdown tables, one table per rank under a bold heading (**Blocking**, **Should fix**, **Questions for the author**, **Nits**, plus **Praise** if any). Never use a code block for the checklist: Kyle finds it harder to read. Number items continuously across tables, starting from 1:

| # | Where | From | Draft comment | Why |
|---|---|---|---|---|
| 3 | `app/models/foo.rb:42` | kyle+fable | 🤖 This runs one query per item — preload `:company` on the relation instead? | N+1 on large companies (~2k items → 2k queries) |

Table cells can't hold newlines or code blocks, so for a draft that carries a ` ```suggestion ` block, write the suggested line inline in the cell (e.g. *Includes a suggestion block:* `…`). The posted comment still gets the real block. When Kyle must choose between alternative drafts, give each its own row (`3a`, `3b`) and say "pick one" in the Why column.

Draft comments in Kyle's voice: first person, direct, and brief. Use one point per comment, phrase questions as questions, and add a GitHub ` ```suggestion ` block when the fix is a line or two. For merged PRs, frame as follow-ups. Every draft starts with `🤖 `.

When a draft is too long to read in a cell (multiple paragraphs or bullets), summarize it in the cell and quote the full text under the table, headed by its id. Kyle must be able to read every word that will post before he says "post".

After the list, show a collapsed **Dropped** section (one line each, with the reason) so Kyle can revive anything. Then end with **one plan line** that picks the posting details yourself rather than asking about them:

> Plan: post 1-3 as `COMMENT`, no summary. Say **post**, or adjust.

- **Items**: everything in the checklist.
- **Event**: `COMMENT` by default; `REQUEST_CHANGES` only when there's a Blocking item on an open PR that isn't Kyle's. Never `APPROVE` on your own. Merged PRs and Kyle's own PRs are `COMMENT` only.
- **Summary**: none for a review with only one or two independent comments. Draft one (and quote it in the plan) only when there are several comments that need tying together, or when the event is `REQUEST_CHANGES`, which requires one.

Kyle adjusts in free form ("drop 2", "reword 1: …", "request changes"). Re-show only what changed, with the updated plan line.

## 5. Post

1. Write `.context/tag-team/pr-<n>/review.json`:
   ```json
   {"commit_id": "<headRefOid>", "event": "COMMENT", "body": "🤖 …",
    "comments": [{"path": "…", "line": 42, "side": "RIGHT", "body": "🤖 …"}]}
   ```
   Use `start_line` + `start_side` for multi-line ranges, and `side: "LEFT"` for comments on deleted lines. Omit `body` when the plan has no summary.
2. Run `~/.agents/skills/tag-team/review_lines.py <base> <headRefOid> <owner/repo> .context/tag-team/pr-<n>/review.json`. It moves comments that fall outside the diff hunks into the body as permalinked bullets (GitHub would otherwise reject the whole review) and fails if any body lacks 🤖.
3. Kyle's **post** on the plan line is the go-ahead, because he has seen every word and the posting details. Post as soon as the script runs, unless it moved a comment into the body. In that case, show the new body and ask again. Never post without an explicit "post" (or equivalent) from Kyle on the current plan.
4. If the repo has a `pr` skill, follow its GitHub gotchas. Then post:
   `gh api repos/<o>/<r>/pulls/<n>/reviews --input .context/tag-team/pr-<n>/review.json`
   To reply to an existing thread instead: `gh api repos/<o>/<r>/pulls/<n>/comments/<comment_id>/replies -F body=@<file>`.
5. Report the review's `html_url` from the response. In snapshot mode, remind Kyle the workspace holds uncommitted PR changes and can be archived.

`~/.claude/hooks/robot-prefix-guard.py` denies any GitHub comment or review body that doesn't start with 🤖. If it fires, fix the prefix rather than working around it. Always pass bodies through files, never stdin, so the hook can read them.

## Running from Codex

This skill is shared: Claude Code reads it via the `~/.claude/skills/tag-team` symlink, and Codex reads it from `~/.agents/skills/tag-team` (invoked as `$tag-team`). If you're Codex, the steps above still apply, with these substitutions:

- **Settings questions**: ask in one chat message if you have no multiple-choice question tool.
- **Background reviewers**: start each with `nohup … &`, writing to `.context/tag-team/pr-<n>/review-<name>.md`. Check for the file when Kyle says "check".
  - `astra` / `sol`: the `codex exec` command from the routing table.
  - `fable` / `opus`: `nohup claude -p --model <fable|opus> --allowedTools "Read,Grep,Glob,Bash(git:*)" < .context/tag-team/pr-<n>/reviewer-prompt.md > .context/tag-team/pr-<n>/review-<name>.md 2> .context/tag-team/pr-<n>/review-<name>.log &`
  - Both need network access; request sandbox escalation if the launch is blocked.
- **Kyle's comments**: use the Conductor `GetDiffComments` tool if you have it. Otherwise read them read-only from Conductor's database. Rows with a null `author` are Kyle's:
  `sqlite3 -readonly ~/Library/Application\ Support/com.conductor.app/conductor.db "select file_path, line_number, end_line_number, author, body from diff_comments where workspace_id = '$CONDUCTOR_WORKSPACE_ID' and state != 'hidden' order by created_at"`
- **Reviewer findings**: use the Conductor `DiffComment` tool if you have it. Otherwise list them in chat keyed by `path:line`. Never write to Conductor's database.
- **The 🤖 prefix**: the same guard hook is registered in `~/.codex/hooks.json`, but Codex only runs it once Kyle has approved it in the interactive TUI. Until then nothing enforces the prefix, so check every body yourself before posting.
