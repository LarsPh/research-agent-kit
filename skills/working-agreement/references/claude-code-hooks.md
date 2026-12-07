# Optional Claude Code Hooks

The skill works without hooks, and on platforms without them (Codex, hosted chat threads) the skill text
is the whole mechanism. On Claude Code, `scripts/agreement_hook.py` adds each rule at the moment it
applies. It needs only Python 3.

| Event | Matcher | Injects |
|---|---|---|
| SessionStart | `startup\|resume\|compact` | Goal card head, `.agent/triggers.md`, count of queued corrections; under 1,500 characters |
| UserPromptSubmit | (none) | Rules whose pattern matches the user's message; queues corrections |
| PreToolUse | `Edit\|Write\|MultiEdit\|NotebookEdit` | Before the first edit of a path listed in `.agent/controlled-paths.txt` |
| PostToolUse | `*` | One progress note after 15 calls; a self-check with the goal restated every 40 calls |

Counters reset at each user message. Prompt rules come from `default_rules.json`, then
`~/.claude/working-agreement.json`, then `.agent/agreement.json`; a later file overrides a rule with the
same `id` and can change the thresholds.

## Install

Save as part of the user or project settings, replacing `SKILL_DIR` with the installed skill path (use
`python` instead of `python3` where that is the interpreter's name):

```json
{
  "hooks": {
    "SessionStart": [{"matcher": "startup|resume|compact",
      "hooks": [{"type": "command", "command": "python3 SKILL_DIR/scripts/agreement_hook.py"}]}],
    "UserPromptSubmit": [{"hooks": [{"type": "command", "command": "python3 SKILL_DIR/scripts/agreement_hook.py"}]}],
    "PreToolUse": [{"matcher": "Edit|Write|MultiEdit|NotebookEdit",
      "hooks": [{"type": "command", "command": "python3 SKILL_DIR/scripts/agreement_hook.py"}]}],
    "PostToolUse": [{"matcher": "*",
      "hooks": [{"type": "command", "command": "python3 SKILL_DIR/scripts/agreement_hook.py"}]}]
  }
}
```

Merge into existing `hooks` instead of replacing them, back up the settings file first, and check that it
still parses as JSON: one missing comma makes Claude Code skip the whole file. Verify in a new session with
a message that starts with `问:`; the reply should answer without changing anything.

## Side effects and limits

- **Scope.** User-level settings apply to every Claude Code session on the machine. Put the hooks in a
  project's `.claude/settings.json` to limit them to that project.
- **Cost.** One Python start per tool call (tens of milliseconds) and a few lines of context when a rule
  fires. Nothing is printed when nothing applies.
- **Misfires.** Patterns match the user's words only, and are narrow: "训练停了吗", "暂停一下", "回顾一下相关工作"
  do not fire. A misfire costs one injected sentence; it never blocks.
- **Over-asking.** Edit reminders appear only for listed paths, once per path per message, and say to
  continue when the user already approved; an unlisted path gets none.
- **Not ending the turn.** Progress and review texts say to continue working, so an unattended run does not
  stop to "reply".
- **Relayed sessions.** When another agent writes the session's prompts (remote control, orchestration),
  prompt rules fire only if the relay passes the user's words through verbatim. Counters still work.
- **Sub-agents.** Their tool calls count toward the same session's counters.
- **Errors.** Every exception is caught; exit status is always 0. `.agent/hooks.log` records which rule
  fired and when, so you can see after a week what helped and what was noise.

## Related practice

Keyword-triggered injection on UserPromptSubmit ([remindcc](https://github.com/JMCodes-Studio/remindcc)),
path-scoped rules (Cursor auto-attached rules, Kiro `fileMatch` steering), correction queues reviewed by the
user ([claude-reflect](https://github.com/BayramAnnakov/claude-reflect)), and restating the plan to keep the
goal in recent attention (Manus `todo.md`). Counter-based progress and review reminders are this skill's
own addition.
