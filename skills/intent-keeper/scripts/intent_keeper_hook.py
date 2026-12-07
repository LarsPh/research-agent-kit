#!/usr/bin/env python3
"""Agent hook for the intent-keeper skill. Injects a rule at the moment it applies; never blocks.

One script for Claude Code, Codex and Gemini CLI; it reads the event name from the payload:
  session start  (SessionStart): goal card head, situation rules, pending corrections.
  user message   (UserPromptSubmit / Gemini BeforeAgent): prompt rules that match; queues corrections.
  before an edit (PreToolUse): reminder before the first change to a user-controlled path. Paths come from
                 file_path-style fields or, for Codex apply_patch, from the patch's file headers.
  after a tool   (PostToolUse / Gemini AfterTool): one progress note after N calls, then a self-check with
                 the goal restated every M calls.

Project files live in $AGREEMENT_DIR or <cwd>/.agent: goal.md, triggers.md, controlled-paths.txt,
intent-keeper.json, corrections.jsonl, hooks.log. User-level rule overrides: ~/.agent/intent-keeper.json.
Prints nothing when nothing applies. Every error is caught and the exit status is always 0.
"""

import datetime as dt
import json
import os
import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load_json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def load_config(agent_dir):
    cfg = load_json(HERE / "default_rules.json")
    for extra in (Path.home() / ".agent" / "intent-keeper.json", agent_dir / "intent-keeper.json"):
        over = load_json(extra)
        rules = {r["id"]: r for r in cfg.get("prompt_rules", []) if "id" in r}
        for r in over.pop("prompt_rules", []) or []:
            if isinstance(r, dict) and "id" in r:
                rules[r["id"]] = {**rules.get(r["id"], {}), **r}
        cfg.update(over)
        cfg["prompt_rules"] = [r for r in rules.values() if r.get("pattern") and r.get("text")]
    return cfg


def read_lines(path):
    try:
        return [l.rstrip() for l in Path(path).read_text(encoding="utf-8").splitlines()]
    except OSError:
        return []


def goal_head(agent_dir, n):
    lines = [l for l in read_lines(agent_dir / "goal.md") if l.strip() and not l.startswith("#")]
    return "Goal card (.agent/goal.md): " + " | ".join(lines[:n]) if lines else ""


def search(pattern, text):
    try:
        return re.search(pattern, text, re.M | re.I) is not None
    except re.error:
        return False


def once(state, tag):
    """True exactly once per tag per user message, even when parallel tool calls race."""
    try:
        os.close(os.open(f"{state}.{tag}", os.O_CREAT | os.O_EXCL | os.O_WRONLY))
        return True
    except OSError:
        return False


def log(agent_dir, event, effect):
    if not agent_dir.is_dir():
        return
    try:
        with open(agent_dir / "hooks.log", "a", encoding="utf-8") as f:
            f.write(f"{dt.datetime.now().isoformat(timespec='seconds')} {event} {effect}\n")
    except OSError:
        pass


KINDS = {
    "SessionStart": "session",
    "UserPromptSubmit": "prompt", "BeforeAgent": "prompt",
    "PreToolUse": "pre",
    "PostToolUse": "post", "AfterTool": "post",
}
PATH_KEYS = ("file_path", "notebook_path", "path", "absolute_path", "filePath")
PATCH_HEADER = re.compile(r"^\*\*\* (?:Add File|Update File|Delete File|Move to): (.+?)\s*$", re.M)


def edited_paths(tool_input):
    """Paths a tool call is about to change: file_path-style fields, or the headers of an apply_patch."""
    ti = tool_input if isinstance(tool_input, dict) else {}
    paths = [str(ti[k]) for k in PATH_KEYS if isinstance(ti.get(k), str) and ti[k]]
    for key in ("command", "patch", "input"):
        value = ti.get(key)
        text = "\n".join(map(str, value)) if isinstance(value, list) else str(value or "")
        paths += PATCH_HEADER.findall(text)
    if isinstance(tool_input, str):
        paths += PATCH_HEADER.findall(tool_input)
    return [p.replace("\\", "/") for p in paths]


def handle(ev):
    event = ev.get("hook_event_name", "")
    kind = KINDS.get(event, "")
    cwd = Path(ev.get("cwd") or os.getcwd())
    agent_dir = Path(os.environ.get("AGREEMENT_DIR") or cwd / ".agent")
    cfg = load_config(agent_dir)
    sid = re.sub(r"[^\w-]", "", str(ev.get("session_id") or "nosession"))
    state = os.path.join(tempfile.gettempdir(), f"intent_keeper_{sid}")
    out, fired = [], []

    if kind == "session":
        head = goal_head(agent_dir, cfg.get("goal_lines", 3))
        if head:
            out.append(head)
        rules = [l for l in read_lines(agent_dir / "triggers.md") if l.strip().startswith("- ")]
        if rules:
            out.append("Situation rules (.agent/triggers.md):\n" + "\n".join(rules))
        pending = len([l for l in read_lines(agent_dir / "corrections.jsonl") if l.strip()])
        if pending:
            out.append(f"{pending} queued correction(s) in .agent/corrections.jsonl wait for review with the user.")
        if out:
            out.insert(0, "[intent-keeper: background, not the user's words]")
            fired.append("session")
        text = "\n".join(out)
        limit = cfg.get("session_max_chars", 1500)
        out = [text if len(text) <= limit else text[: limit - 30] + "\n[cut; read .agent/ files]"]

    elif kind == "prompt":
        tmp = Path(tempfile.gettempdir())
        for f in tmp.glob(f"intent_keeper_{sid}.*"):
            try:
                f.unlink()
            except OSError:
                pass
        prompt = str(ev.get("prompt") or "")
        for rule in cfg["prompt_rules"]:
            if search(rule["pattern"], prompt):
                out.append(rule["text"])
                fired.append(rule["id"])
        if cfg.get("correction_pattern") and search(cfg["correction_pattern"], prompt):
            queue = agent_dir / "corrections.jsonl"
            try:
                agent_dir.mkdir(parents=True, exist_ok=True)
                with open(queue, "a", encoding="utf-8") as f:
                    f.write(json.dumps({"time": dt.datetime.now().isoformat(timespec="seconds"),
                                        "text": prompt[:500]}, ensure_ascii=False) + "\n")
                out.append(cfg["correction_text"].format(queue=".agent/corrections.jsonl"))
                fired.append("correction")
            except OSError:
                pass

    elif kind == "pre":
        fragments = [l.strip().replace("\\", "/") for l in read_lines(agent_dir / "controlled-paths.txt")
                     if l.strip() and not l.strip().startswith("#")]
        for path in edited_paths(ev.get("tool_input")):
            if any(f in path for f in fragments) and once(state, "edit_" + re.sub(r"[^\w]", "_", path)[-120:]):
                out.append(cfg["edit_text"].format(path=path))
                fired.append("edit")

    elif kind == "post":
        with open(f"{state}.cnt", "a", encoding="utf-8") as f:
            f.write(".")
        n = os.path.getsize(f"{state}.cnt")
        if n >= cfg.get("progress_at", 15) and once(state, "progress"):
            out.append(cfg["progress_text"].format(n=n))
            fired.append("progress")
        every = max(1, cfg.get("review_every", 40))
        if n >= every and once(state, f"review{n // every}"):
            out.append(cfg["review_text"].format(n=n))
            head = goal_head(agent_dir, cfg.get("goal_lines", 3))
            if head:
                out.append(head)
            fired.append("review")

    if fired:
        log(agent_dir, event, ",".join(fired))
    return event, [o for o in out if o]


def main():
    try:
        ev = json.loads(sys.stdin.buffer.read().decode("utf-8") or "{}")
        event, out = handle(ev)
        if out:
            payload = {"hookSpecificOutput": {"hookEventName": event, "additionalContext": "\n".join(out)}}
            sys.stdout.buffer.write(json.dumps(payload, ensure_ascii=False).encode("utf-8"))
    except Exception:  # a hook must never break the session
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
