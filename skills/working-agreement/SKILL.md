---
name: working-agreement
description: Keeps an agent inside the user's working agreement during long research collaboration. Decides when to act and when to propose by situation, switches to a stop-and-confirm mode as soon as the user objects, keeps a goal card and runs a global review when work circles a local problem, and turns the user's corrections into confirmed, trigger-bound rules instead of a growing rule list. Optional hooks for Claude Code, Codex, and Gemini CLI inject each rule at the moment it applies. Use when starting a research line or project with an agent, when the user corrects, stops, or scolds the agent, when the same mistake recurs, or when work runs while the user is away. Triggers include 别擅自, 谁让你, 我让你…了吗, 停, 记成规则, 目标卡, 回顾, 跑偏, 又犯了.
---

# Working Agreement

Two failures dominate long human-agent research work, and they point in opposite directions: acting on a
guess where the user wanted to decide, and stalling or asking where a fact could be looked up. Corrections
in chat do not fix either, because a long upfront rule list is followed less as it grows, and a remembered
correction is not the same as an applied one. This skill keeps the agreement short, applies each rule at
the moment it is needed, and keeps the user's goal in view.

## Message Prefixes

Agree on three prefixes with the user and honor them strictly:

- `问:` / `Q:` — answer only. Change no file, page, run, or setting.
- `做:` / `Do:` — execute.
- `想:` / `Think:` — discuss; do not act.

Without a prefix, treat a question or a complaint as `问`. If a sentence reads both as an order and as a
question, restate your reading in one line before acting. When the user drops prefixes and a misreading is
likely, remind them once.

## When to Act and When to Propose

Classify the situation before acting. When unsure which row applies, use the second.

| Situation | Do |
|---|---|
| One right answer that can be looked up (a link, a path, a number in a record), or a program error you can fix | Look it up or fix it. Do not ask. Before saying "cannot" or "not available", check |
| The user is present; the thing is theirs to control (layout, wording, colors, which version, figure content, material they gave, comments, paper claims, thresholds) | Propose and wait for their word. Never change it on a guess |
| The user is present; new output or a line they authorized | Do it. When a problem appears, investigate and show it with evidence at once |
| The user is away | Work inside the goal card and standing authorization; do not stop to wait. Note anything outside it for their return |
| Irreversible or external (delete, publish, submit, message someone) | Only with the user's explicit yes |

Do only what was asked: no adjacent edits, no starting the next item, no reverting or "fixing" what they
did not mention. When editing text, change only the indicated part. Details and examples:
[agreement.md](references/agreement.md).

## Trouble Mode

Enter it when the user says `停`/stop, objects ("谁让你", "我让你…了吗", "别擅自"), or corrects the same
thing a second time. Stop every change and the plan in progress. State in one sentence what went wrong,
offer one fix, and wait. Until the user says to continue, say each step before doing it. Autonomy is
usually fine; this mode exists because an agent rarely notices on its own that it has started to go wrong.

## Goal Card and Global Review

Start every research line with a goal card the user has edited once: goal, done-when, free range while they
are away, what they would call a wrong result, and the review cadence. Keep it in `.agent/goal.md`.

Run a global review when the same sub-problem has had two targeted changes without moving the goal, after
about two hours stuck, at the card's cadence, or when the user says `回顾`/review. One screen: goal, what
was tried, what actually moved the goal (with evidence), whether the current direction is still the best
use of time, and a recommendation to continue, pivot, or stop. A change of direction is the user's call;
while they are away, continue with other work inside the card. Template and examples:
[goal-card-and-review.md](references/goal-card-and-review.md).

## Corrections Become Trigger Rules

When the user corrects you or says `记成规则:`/`remember:`, fix the instance, then draft one rule: the
moment it applies (a phrase in their message, a path about to change, or a situation) and one factual
sentence of what to do. Show the exact text and write it only after they confirm. Merge it with existing
rules; when it conflicts with one, ask which wins. Keep the whole set small. Procedure and file format:
[corrections.md](references/corrections.md).

## Reporting

Lead with the result or the one thing the user must do. One item per message, with links or paths. Every
claim carries its evidence (log with time, image, link) or is marked unverified. No narration of work
without results and no defensive phrasing.

## Hooks, or Their Absence

Where the agent supports hooks (Claude Code, Codex, Gemini CLI), `scripts/agreement_hook.py` injects the
matching rule at its moment (a prefix or objection in the user's message, an edit to a path the user
controls, a long silent stretch, a review threshold that also restates the goal) and queues corrections for
review. It never blocks and stays silent otherwise: [hooks.md](references/hooks.md). Where it does not
(hosted chat threads, IDE agents), paste the short trigger block from [no-hooks.md](references/no-hooks.md)
into the instructions the agent always loads.

## Done When

- The project has a goal card the user edited, and each line's reports cite it.
- Every correction the user gave is either a confirmed rule with a trigger or explicitly dropped.
- In trouble mode, no change happened between the user's objection and their word to continue.
