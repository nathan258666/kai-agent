"""Kai Agent — a personal AI agent that finishes real work.

Single-file v0.1 prototype. The agent loop plans a task, calls tools
(web_search, read_file, write_file, run_shell, memory), observes the
results, and finishes with a concrete deliverable.

Model provider: the Grok API (xAI, OpenAI-compatible).
    export XAI_API_KEY=...   # from console.x.ai
    python kai_agent.py "Research AI coding tools and write a short report"

With no API key it runs in dry-run mode and prints the plan it would
execute, so anyone can explore it with zero setup. Zero dependencies:
Python 3.10+ standard library only.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import urllib.request
from pathlib import Path

GROK_API_URL = "https://api.x.ai/v1/chat/completions"
DEFAULT_MODEL = "grok-4"
SYSTEM_PROMPT = (
    "You are Kai, a personal AI agent. Plan the user's task, use tools when "
    "they help, and finish with a concrete deliverable, not just advice."
)
TOOL_NAMES = ["web_search", "read_file", "write_file", "run_shell", "memory"]


# ---------------------------------------------------------------- tools
def _safe_path(raw: str) -> Path:
    path = (Path.cwd() / raw).resolve()
    root = Path.cwd().resolve()
    if root not in path.parents and path != root:
        raise ValueError("path escapes the working directory")
    return path


def read_file(path: str) -> str:
    return _safe_path(path).read_text(encoding="utf-8")[:20_000]


def write_file(path: str, content: str) -> str:
    target = _safe_path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    return f"wrote {len(content)} chars to {path}"


def run_shell(command: str) -> str:
    done = subprocess.run(command, shell=True, capture_output=True,
                          text=True, timeout=60, cwd=Path.cwd())
    return (done.stdout + done.stderr)[-8_000:]


def web_search(query: str) -> str:
    # Grok models can answer with live web/X context server-side; this is
    # the local hook where a standalone search provider can be plugged in.
    return f"[web_search] plug a search provider in here for: {query}"


def memory(action: str, text: str = "") -> str:
    store = Path.cwd() / "MEMORY.md"
    if action == "read":
        return store.read_text(encoding="utf-8")[:20_000] if store.exists() else ""
    if action == "append":
        with store.open("a", encoding="utf-8") as fh:
            fh.write(text.rstrip() + "\n")
        return "saved to MEMORY.md"
    return f"unknown memory action: {action}"


_DISPATCH = {"read_file": read_file, "write_file": write_file,
             "run_shell": run_shell, "web_search": web_search,
             "memory": memory}


def dispatch(name: str, args: dict) -> str:
    fn = _DISPATCH.get(name)
    if fn is None:
        return f"unknown tool: {name}"
    try:
        return str(fn(**args))
    except Exception as exc:  # tool errors go back to the model
        return f"tool error ({name}): {exc}"


# ---------------------------------------------------------------- agent
class Agent:
    def __init__(self, model: str = DEFAULT_MODEL, api_key: str | None = None):
        self.model = model
        self.api_key = api_key or os.environ.get("XAI_API_KEY")
        self.dry_run = not self.api_key
        self.history = [{"role": "system", "content": SYSTEM_PROMPT}]

    def _call_model(self, messages: list[dict]) -> str:
        body = json.dumps({"model": self.model, "messages": messages}).encode()
        req = urllib.request.Request(
            GROK_API_URL, data=body, method="POST",
            headers={"Authorization": f"Bearer {self.api_key}",
                     "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = json.loads(resp.read().decode())
        return data["choices"][0]["message"]["content"]

    def run(self, task: str, max_steps: int = 8) -> str:
        self.history.append({"role": "user", "content": task})
        if self.dry_run:
            return (
                f"[dry-run] Task: {task}\n"
                "Plan: 1) research with web_search  2) draft the deliverable "
                "3) write it with write_file  4) verify and report back.\n"
                f"Available tools: {', '.join(TOOL_NAMES)}"
            )
        for _ in range(max_steps):
            reply = self._call_model(self.history)
            self.history.append({"role": "assistant", "content": reply})
            call = _parse_tool_call(reply)
            if call is None:
                return reply
            result = dispatch(call["name"], call.get("args", {}))
            self.history.append(
                {"role": "user", "content": f"Tool result ({call['name']}): {result}"})
        return self.history[-1]["content"]


def _parse_tool_call(text: str) -> dict | None:
    """Accept a fenced ```tool {...}``` JSON block as a tool call."""
    start = text.find("```tool")
    if start == -1:
        return None
    body = text[start + len("```tool"):].split("```", 1)[0].strip()
    try:
        return json.loads(body)
    except json.JSONDecodeError:
        return None


def main() -> int:
    if len(sys.argv) < 2:
        print('usage: python kai_agent.py "your task"')
        return 2
    print(Agent().run(" ".join(sys.argv[1:])))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
