---
name: implement
description: Take a Linear card or a plain description from plan to an open pull request — read the card, branch from main, study how the app already handles the same surfaces, build the smallest working version, iterate with Kyle on screenshots from the running app, then tests, /risk-adjusted-review, atomic commits, and the PR. Use for "/implement HUT-123", "implement this card", "build this", "start the next PR", or "work on <feature>".
argument-hint: "<Linear card id, URL, or a description of the change>"
disable-model-invocation: true
---

# Implement a card

The loop for turning a planned change into a merged-ready PR. Kyle reviews the shape on screenshots before any tests are written, and nothing is committed or published until he says so.

## 1. Understand the work

- **A Linear card:** read it, its comments, and its project's description. If the card is one of several PRs, the card or project says which slice comes next; build only that slice. Link the card to the workspace with Baton's `link_ticket`.
- **A description:** restate the scope in a few lines and confirm it before building.
- List the decisions the card leaves open. Ask about the ones that change what gets built; pick a sensible default for the rest and say so.

## 2. Branch

Fetch `origin/main` and create a task-focused branch from it. Check `git status` first: leftover changes from an earlier attempt are Kyle's call to keep or discard.

## 3. Read before writing

Before adding a component, controller, Stimulus controller, or model method, find how the app already does the same kind of thing: the closest table, page header, menu, modal, form field, or picker. Reuse it. Planning mockups are inspiration; the running app decides the look and behaviour.

When nothing fits, say so and show the options before writing new shared infrastructure. A new general-purpose piece (a Stimulus controller, a shared component change) is a decision for Kyle, not a side effect of the feature.

## 4. Build the smallest working version

- Follow AGENTS.md (thin controllers, the form builder, Turbo response rules, comments, feature flags gate UI only).
- The dev server belongs to Kyle (dogfooding skill). If it isn't running, ask him to press Run.
- Seed what the screens need with the seed-data skill, in the dev database only, and say what you seeded.

## 5. Iterate on screenshots

- Drive the running app with agent-browser and save screenshots under `.context/screenshots/<branch>/`.
- Show every changed surface at desktop width, and at phone width for anything used in the field.
- Check by hand what the screenshots can't show: that a form saves the right record, an error renders, a toggle works.
- Present a short numbered list of things to react to. Apply his comments, show the result, repeat.
- Give every UI decision as an eye test (eye-test skill): two or more options rendered from the running app (styling applied in the browser is fine for a quick variant), side by side in one labeled image, with your pick. Don't ask a visual question in prose alone, even a small one like a colour shade, an asterisk, or hint copy.
- Record decisions on the Linear card as they're made.

No tests until the shape has settled.

## 6. Tests

Write model, controller, and component tests for the behaviour that settled. For a fix that a test is meant to guard, remove the fix once and confirm the test fails. Run the full quick suite (`bin/rails test`) and the system tests for the areas touched.

## 7. Review

Ask Kyle to run `/risk-adjusted-review` (it is user-invoked only). Verify each finding against the code, fix or dismiss it, and report the table it asks for.

## 8. Commit and open the PR, when Kyle says so

- Atomic commits, each passing the relevant tests on its own. Check intermediate commits in a temporary worktree; it needs `.env`, a `node_modules` link, and `bin/rails tailwindcss:build`.
- Follow the pr skill: the repo template, the risk line from the review, and screenshots placed in the body with `--attach`.
- Open it ready for review unless Kyle asks for a draft.
- A PR title with the card id moves the card to Done when it merges. When the card spans several PRs, move it back to In Progress after each merge but the last.

## 9. Close out

Update the card and the project description with anything that changed, and file new cards for follow-ups the work turned up (the project's Cleanup milestone for problems in existing code).
