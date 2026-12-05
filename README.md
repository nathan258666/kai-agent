# Kai Agent

A personal AI agent being built to do real work end-to-end — not just chat.

Kai Agent plans multi-step tasks, uses tools (web research, files, code
execution), remembers long-term context about its user, and carries tasks
through to a finished, usable result: a researched report, a working
prototype, a generated video script, or a completed workflow.

> Status: early development. This repository is the public home of the
> project for the Grok for Builders application. The first milestone is a
> Grok-powered agent loop (Grok API + Grok Build) with tool calling,
> persistent memory, and a small set of real tools.

## Why Grok

- **Grok API** — the agent's reasoning core: text, code, image and voice
  models behind one API, with real-time web/X context for research tasks.
- **Grok Build** — the coding agent used to build Kai Agent itself:
  editor, terminal and cloud agents sharing one usage pool.
- **Grok Bot / Grok** — long-running background work and prototyping.

## Quick start

```bash
pip install -e .
export XAI_API_KEY=...        # from console.x.ai
python -m kai_agent "Research the cheapest way to access AI coding tools and write a short report"
```

Without an API key the CLI runs in `--dry-run` mode and prints the plan
it would execute, so the project can be explored with zero setup.

## Architecture

```
User task
  -> Planner (Grok model, structured plan)
  -> Agent loop (plan -> tool call -> observe -> re-plan)
  -> Tools: web_search | read_file | write_file | run_shell | memory
  -> Persistent memory (Markdown files, human-readable and editable)
  -> Final deliverable (report / code / file, not just a chat reply)
```

## Roadmap

- [x] Agent loop with pluggable model provider (Grok API first)
- [x] File + shell tools with working-directory sandboxing
- [x] Markdown-based long-term memory
- [ ] Streaming UI and voice input
- [ ] Grok Imagine / video generation tool for creative tasks
- [ ] Multi-agent delegation for long research tasks
- [ ] Public demo + hosted trial

## License

MIT
