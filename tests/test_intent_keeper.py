"""Tests for skills/intent-keeper/scripts/intent_keeper_hook.py."""
import json
import subprocess
import sys
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

HOOK = Path(__file__).resolve().parent.parent / "skills/intent-keeper/scripts/intent_keeper_hook.py"


def call(event, cwd, sid, **fields):
    ev = {"hook_event_name": event, "session_id": sid, "cwd": str(cwd), **fields}
    res = subprocess.run([sys.executable, str(HOOK)], input=json.dumps(ev, ensure_ascii=False).encode("utf-8"),
                         capture_output=True, env={"HOME": str(cwd / "home"), "PATH": ""})
    assert res.returncode == 0
    text = res.stdout.decode("utf-8")
    return json.loads(text)["hookSpecificOutput"]["additionalContext"] if text else ""


@pytest.fixture
def proj(tmp_path):
    (tmp_path / ".agent").mkdir()
    (tmp_path / "home").mkdir()
    return tmp_path


@pytest.fixture
def sid():
    return "t" + uuid.uuid4().hex[:8]


@pytest.mark.parametrize("prompt,rule", [
    ("停", "Trouble mode"), ("停，别改了", "Trouble mode"), ("谁让你改B的", "Trouble mode"),
    ("我让你渲染了吗？", "Trouble mode"), ("问：阈值多少", "change nothing"), ("Q: what is it", "change nothing"),
    ("想：要不要换方法", "do not act"), ("帮我找一下上次的视频", "find request"), ("回顾", "global review"),
    ("做个全局回顾", "global review"), ("这样来得及吗", "speed it up"),
])
def test_prompt_rules_fire(proj, sid, prompt, rule):
    assert rule in call("UserPromptSubmit", proj, sid, prompt=prompt)


@pytest.mark.parametrize("prompt", ["训练停了吗", "先暂停一下实验吧", "有没有新结果", "全局光照的效果",
                                    "回顾一下 related work 里怎么写的", "继续"])
def test_ordinary_messages_stay_silent(proj, sid, prompt):
    assert call("UserPromptSubmit", proj, sid, prompt=prompt) == ""


def test_corrections_are_queued(proj, sid):
    out = call("UserPromptSubmit", proj, sid, prompt="记成规则：只改我指出的词")
    assert "queued" in out
    lines = (proj / ".agent/corrections.jsonl").read_text(encoding="utf-8").splitlines()
    assert json.loads(lines[0])["text"] == "记成规则：只改我指出的词"
    assert "1 queued correction" in call("SessionStart", proj, sid, source="startup")


def test_edit_reminder_only_for_listed_paths_once(proj, sid):
    edit = lambda p: call("PreToolUse", proj, sid, tool_name="Edit", tool_input={"file_path": p})
    assert edit("site/index.html") == ""                     # no list, no reminder
    (proj / ".agent/controlled-paths.txt").write_text("# user-controlled\nsite/\n", encoding="utf-8")
    assert "user-controlled" in edit("C:\\proj\\site\\index.html")
    assert edit("C:\\proj\\site\\index.html") == ""          # once per path per message
    assert edit("scripts/run.py") == ""
    call("UserPromptSubmit", proj, sid, prompt="继续")
    assert "user-controlled" in edit("site/index.html")      # resets on the next message


def test_counters_fire_once_under_parallel_calls(proj, sid):
    (proj / ".agent/goal.md").write_text("# Goal card\nGoal: walk longer routes\nDone when: 20 steps\n",
                                         encoding="utf-8")
    with ThreadPoolExecutor(16) as pool:
        outs = list(pool.map(lambda _: call("PostToolUse", proj, sid, tool_name="Bash"), range(100)))
    joined = "\n".join(outs)
    assert joined.count("give one line") == 1
    assert joined.count("Brief self-check") == 2               # at 40 and 80
    assert "Goal: walk longer routes" in joined


def test_session_start_is_silent_without_files_and_capped(proj, sid):
    assert call("SessionStart", proj, sid, source="startup") == ""
    (proj / ".agent/triggers.md").write_text("\n".join(f"- moment {i} → do {i} " + "x" * 80 for i in range(40)),
                                              encoding="utf-8")
    out = call("SessionStart", proj, sid, source="compact")
    assert out.startswith("[intent-keeper") and len(out) <= 1500


def test_project_rules_override_and_bad_input(proj, sid):
    (proj / ".agent/intent-keeper.json").write_text(json.dumps({"prompt_rules": [
        {"id": "find", "pattern": "^搜", "text": "custom find"}]}, ensure_ascii=False), encoding="utf-8")
    assert call("UserPromptSubmit", proj, sid, prompt="搜一下") == "custom find"
    assert call("UserPromptSubmit", proj, sid, prompt="帮我找一下") == ""
    res = subprocess.run([sys.executable, str(HOOK)], input=b"not json", capture_output=True)
    assert res.returncode == 0 and res.stdout == b""


def test_codex_apply_patch_paths(proj, sid):
    (proj / ".agent/controlled-paths.txt").write_text("site/\n", encoding="utf-8")
    patch = ("*** Begin Patch\n*** Update File: site/index.html\n@@\n-a\n+b\n"
             "*** Add File: scripts/new.py\n+print(1)\n*** End Patch\n")
    out = call("PreToolUse", proj, sid, tool_name="apply_patch", tool_input={"command": patch})
    assert "site/index.html" in out and "scripts/new.py" not in out


def test_gemini_event_names(proj, sid):
    assert "Trouble mode" in call("BeforeAgent", proj, sid, prompt="谁让你改的")
    outs = [call("AfterTool", proj, sid, tool_name="write_file") for _ in range(15)]
    assert "give one line" in outs[-1]


def test_unknown_event_is_silent(proj, sid):
    assert call("Notification", proj, sid, prompt="停") == ""
