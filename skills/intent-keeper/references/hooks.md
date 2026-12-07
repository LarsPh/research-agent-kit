# Optional Agent Hooks

The skill works without hooks; where an agent has none, the skill text and
[no-hooks.md](no-hooks.md) are the whole mechanism. Where it has them, `scripts/intent_keeper_hook.py` adds
each rule at the moment it applies. It needs only Python 3, reads the event name from the payload, and
runs unchanged on Claude Code, Codex, and Gemini CLI.

| Moment | Claude Code / Codex event | Gemini CLI event | Injects |
|---|---|---|---|
| Session start | `SessionStart` | `SessionStart` | Goal card head, `.agent/triggers.md`, count of queued corrections; under 1,500 characters |
| User message | `UserPromptSubmit` | `BeforeAgent` | Rules whose pattern matches the user's message; queues corrections |
| Before an edit | `PreToolUse` | (not documented for context) | Before the first change to a path listed in `.agent/controlled-paths.txt` |
| After a tool | `PostToolUse` | `AfterTool` | One progress note after 15 calls; a self-check with the goal restated every 40 calls |

Counters reset at each user message. Prompt rules come from `default_rules.json`, then
`~/.agent/intent-keeper.json`, then the project's `.agent/intent-keeper.json`; a later file overrides a rule with
the same `id` and can change the thresholds.

## Install

Replace `SKILL_DIR` with the installed skill path and use `python` where that is the interpreter's name.
Merge into existing `hooks` instead of replacing them, back up the file first, and check that it still
parses as JSON: one missing comma can make the agent skip the whole file. Verify in a new session with a
message that starts with `问:`; the reply should answer without changing anything.

**Claude Code** (`~/.claude/settings.json`, or a project's `.claude/settings.json`):

```json
{
  "hooks": {
    "SessionStart": [{"matcher": "startup|resume|compact",
      "hooks": [{"type": "command", "command": "python3 SKILL_DIR/scripts/intent_keeper_hook.py"}]}],
    "UserPromptSubmit": [{"hooks": [{"type": "command", "command": "python3 SKILL_DIR/scripts/intent_keeper_hook.py"}]}],
    "PreToolUse": [{"matcher": "Edit|Write|MultiEdit|NotebookEdit",
      "hooks": [{"type": "command", "command": "python3 SKILL_DIR/scripts/intent_keeper_hook.py"}]}],
    "PostToolUse": [{"matcher": "*",
      "hooks": [{"type": "command", "command": "python3 SKILL_DIR/scripts/intent_keeper_hook.py"}]}]
  }
}
```

**Codex** (`~/.codex/hooks.json`, or a repository's `.codex/hooks.json`): the same structure, with the
`PreToolUse` matcher `apply_patch` (the hook reads changed paths from the patch headers) and the
`SessionStart` matcher `startup|resume|compact`. Codex runs a non-managed hook only after you review and
trust it with `/hooks`.

**Gemini CLI** (`~/.gemini/settings.json`, or a project's `.gemini/settings.json`): the same command
under `SessionStart`, `BeforeAgent`, and `AfterTool` (matcher `.*`). Gemini does not document added
context for `BeforeTool`, so the edit reminder is not available there; the skill text covers it.

## Side effects and limits

- **Scope.** User-level settings apply to every session of that agent on the machine. Use the project
  file to limit the hooks to one project.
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

Keyword-triggered injection on prompt submit ([remindcc](https://github.com/JMCodes-Studio/remindcc)),
path-scoped rules (Cursor auto-attached rules, Kiro `fileMatch` steering), correction queues reviewed by the
user ([claude-reflect](https://github.com/BayramAnnakov/claude-reflect)), and restating the plan to keep the
goal in recent attention (Manus `todo.md`). Counter-based progress and review reminders are this skill's
own addition. Hook references: [Claude Code](https://code.claude.com/docs/en/hooks),
[Codex](https://learn.chatgpt.com/docs/hooks), [Gemini CLI](https://geminicli.com/docs/hooks/reference/).
