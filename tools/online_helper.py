"""Asks Claude Code (online) for help when the local AI is stuck.

Claude Code runs with every tool switched off, in an empty scratch folder: it is sent text and sends text back.
It can't open, change or run anything on this computer. Specialists puts its answer in and tests it like any other.
"""
import json
import os
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

SHORT = "You repair and write small games in Godot 4. Follow the instructions in the message exactly. Answer with text only."


class Unavailable(Exception):
    """Claude Code isn't there, isn't signed in, is over its limit, or can't be reached."""


def find_claude():
    beside = Path.home() / ".local" / "bin" / ("claude.exe" if os.name == "nt" else "claude")
    found = shutil.which("claude") or (str(beside) if beside.exists() else None)
    if not found:
        raise Unavailable("Claude Code isn't installed.")
    return found


def command(model, short=SHORT):
    return [find_claude(), "-p", "--tools", "", "--restricted", "--strict-mcp-config", "--safe-mode",
            "--disable-slash-commands", "--no-session-persistence", "--output-format", "json",
            "--model", model, "--system-prompt", short]


def ask(system, user, model="sonnet", timeout=900, short=SHORT):
    """Send one request. Returns (answer, stats) like the local AI's."""
    # Use the owner's Claude plan, never a paid API key that happens to be set
    env = {k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")
           and not k.startswith("CLAUDECODE")}
    started = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="specialists_online_", ignore_cleanup_errors=True) as empty:
        try:
            done = subprocess.run(command(model, short), input=f"# Instructions\n\n{system}\n\n{user}", capture_output=True, text=True,
                                  encoding="utf-8", errors="replace", cwd=empty, env=env, timeout=timeout,
                                  creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except subprocess.TimeoutExpired:
            raise Unavailable(f"Claude Code didn't answer within {timeout // 60} minutes.")
        except OSError as e:
            raise Unavailable(f"Claude Code couldn't be started ({e}).")
    try:
        result = json.loads(done.stdout)
        if isinstance(result, list):
            result = result[-1]
        answer = (result.get("result") or "").strip()
    except (json.JSONDecodeError, AttributeError, IndexError):
        raise Unavailable("Claude Code gave no proper answer: " + (done.stderr or done.stdout or "nothing").strip()[:300])
    if result.get("is_error") or done.returncode or not answer:
        raise Unavailable("Claude Code said: " + (answer or done.stderr.strip() or "nothing")[:300])
    usage = result.get("usage") or {}
    read = sum(usage.get(k) or 0 for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
    return answer, {"seconds": round(time.monotonic() - started), "prompt_tokens": read,
                    "answer_tokens": usage.get("output_tokens") or 0, "cut_off": False}
