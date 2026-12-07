# Corrections to Trigger Rules

## Capture

A correction is the user telling you that something you did was wrong, or saying `记成规则:` /
`remember:`. Fix the instance first. The optional hook also appends each detected correction to
`.agent/corrections.jsonl`; review that queue at a natural pause or when the user asks.

## Compile

For each correction draft one rule:

- **trigger**: when it applies, in one of three forms:
  - `prompt`: a regular expression on the user's message (e.g. `谁让你|别擅自`);
  - `path`: an edit to a path fragment listed in `.agent/controlled-paths.txt`;
  - `situation`: a moment only you can recognize ("before retrying a failed step").
- **text**: one factual sentence of what the user wants at that moment ("The user's rule: a find request
  reports what exists; nothing is generated."). Facts read better than orders inside injected context.

Generalize one level, not more: "never rewrite a whole paragraph after a word-level comment" rather than
"never touch paragraph 3" or "always be careful".

## Confirm and store

Show the exact rule and where it will live. Write it only after the user confirms, then remove the entry
from the queue. If it conflicts with an existing rule, show both and ask which wins; replace the loser.

- `prompt` rules: `.agent/intent-keeper.json` under `prompt_rules` (`id`, `pattern`, `text`); the hook reads it.
- `path` rules: add the path fragment to `.agent/controlled-paths.txt`.
- `situation` rules: one line each in `.agent/triggers.md` as `- <moment> → <what to do>`; the hook
  re-injects this file at session start and after compaction, so keep it under about 1,500 characters.
  Without hooks, add the line to the always-loaded instructions instead ([no-hooks.md](no-hooks.md)).

Rules that hold across projects go to the user-level file (`~/.agent/intent-keeper.json` for prompt rules)
after the user says so. Project specifics never go there.

## Keep the set small

When `.agent/triggers.md` passes about fifteen lines, merge rules that share a moment and drop rules that
have not fired or mattered for a long time, with the user's agreement.
