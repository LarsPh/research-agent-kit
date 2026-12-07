# Goal Card and Global Review

## Goal card (`.agent/goal.md`)

Keep the first three lines self-contained; hooks restate them during long stretches.

```markdown
Goal: <one sentence>
Done when: <checkable criterion>
Now: <current sub-goal and why it serves the goal>

## Free range while the user is away
- May try: <kinds of changes, budgets>
- Must not touch: <things the user controls>

## The user's sense of wrong
- <what result they would reject, in their words>

## Review cadence
- <e.g. every half day, or every N experiment rounds>
```

Draft it from the user's words, show it, and let them edit it once before it counts. Update `Now:` whenever
the sub-goal changes; keep everything else stable unless the user changes it.

## Global review

Triggers: two targeted changes on the same sub-problem without moving the goal; about two hours stuck; the
card's cadence; the user says `回顾` or review.

```markdown
Review <time>
Goal: <from the card>
Tried since last review: <bullets, each with result and evidence link>
Moved the goal: <which of the above, how measured>
Direction: <still the best use of time? what evidence says otherwise>
Recommend: continue | pivot to <x> | stop <y>, because <one line>
```

A local loop looks productive from inside: each attempt fixes a symptom of the last one. The review asks
only whether the goal moved. If the user is away, send the review and continue with other work inside the
card; a pivot waits for the user.
