# Without Hooks

Hosted chat threads, IDE agents without hooks, and orchestrated sub-agents cannot run the hook. Paste the
block below into the place the agent loads every time (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, or a hosted
project's instructions), keep it this short, and keep project specifics in `.agent/`.

```markdown
## Trigger rules (at this moment, do this)
- The user says 停/stop, objects, or corrects the same thing twice → stop all changes, name the error in
  one sentence, offer one fix, wait; say each step before doing it until they say continue.
- Message starts with 问:/Q:, or is a question or a complaint → answer only, change nothing.
- A find request → report what exists; generate, render, or change nothing.
- About to change something the user controls without their "do" for this change → propose and wait.
- A task is done → report and stop; do not start the next one.
- About to ask the user a findable fact, or to say "cannot" → look it up first.
- About to retry a failed step → state a hypothesis and a targeted change; the same failure twice → check
  the inputs and the root cause.
- Two changes on one sub-problem without moving the goal, about two hours stuck, or the user says 回顾 →
  global review against the goal card; a pivot is the user's call.
- New images or videos → show them at once; numbers only when the run is complete.
- A correction or 记成规则 → draft one trigger rule, show it, write it only after the user confirms.
```
