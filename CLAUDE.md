# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

A learning sandbox that follows a Claude API course. Each `lesson-N/` folder is an independent experiment, mostly one runnable script. There is no shared package, no test suite and no linter. `README.md` has a one-paragraph summary per lesson. There is no `lesson-3`. `lesson-0` is a plain-Python recap (`animal.py` + `main.py`, no API calls, no `.env` needed), not an API lesson.

Because lessons are independent, helpers (`add_user_message`, `add_assistant_message`, `chat`, ...) are deliberately copy-pasted and then extended from lesson to lesson, so don't factor them into a shared module. A new lesson usually starts as a copy of the previous one's helpers.

## Running things

- Run a lesson from inside its own folder. Scripts use relative paths (`streaming.csv`, `images/`, `dataset.json`, `earth.pdf`): `cd lesson-20 && python files_and_code.py`.
- One root `.env` and one root `.venv` serve all lessons. `load_dotenv()` finds the root `.env` by searching upward. Keys: `ANTHROPIC_API_KEY` (all lessons), `VOYAGE_API_KEY` (lessons 12–14), `CLAUDE_MODEL` and `USE_UV` (lesson 21 only).
- The default model in the scripts is `claude-haiku-4-5`.
- `uv` is installed only inside the root venv, so `source .venv/bin/activate` first. The system Python is externally managed (PEP 668), so don't `pip install` outside a venv.
- Lessons 20 and 21 call paid or beta APIs (Files API, code execution). Scripts make real requests when run.

## Conventions

- Commit messages follow `Dev: Claude API lesson N: <topic>`. The capitalisation "Dev:" matters.
- Some lesson folders have scratch output that should not be committed. `lesson-20/output/*.png` is git-ignored, and the text output there is tracked.
- `max_tokens` is a recurring pitfall. Code-execution and tool loops need a large value (lesson 20 uses 8000). `stop_reason == "max_tokens"` leaves a half-written tool call.

## Lesson 21 (MCP chat app) architecture

Unlike the other lessons, `lesson-21/` is a multi-file project with its own `pyproject.toml`, `uv.lock` and `README.md`. It supports Python 3.10–3.14. It is a CLI chat that talks to Claude and to MCP servers.

- `main.py` wires everything. It spawns `mcp_server.py` as a stdio subprocess through `MCPClient`, using `uv run` when `USE_UV=1` and plain `python` otherwise. It adds one extra client per extra script passed on the command line (these are always started with `uv run`).
- `mcp_server.py` (FastMCP) is the document server. It holds the in-memory `docs` dict and exposes the `read_document` / `edit_document` tools, the `docs://documents` and `docs://documents/{doc_id}` resources, and the `format` prompt. The "summarize" prompt is still a TODO.
- `mcp_client.py` is the `MCPClient` wrapper around `ClientSession`. `read_resource` parses JSON when the MIME type is `application/json` and returns plain text otherwise.
- `core/` is provided skeleton code and was not written as part of the lessons: `cli.py` (prompt_toolkit UI with `@`/`/` completion), `cli_chat.py` (`@doc` mentions become `<document>` context via resources, and `/command doc_id` runs an MCP prompt), `chat.py` (tool-use loop) and `tools.py` (`ToolManager` routes tool calls to whichever client owns the tool).
- The server and the skeleton share a contract that is easy to break. `cli_chat.py` hard-codes the resource URIs `docs://documents` and `docs://documents/{doc_id}`, and the prompt argument name `doc_id`. Changing them on the server side breaks `@` mentions and `/` commands.
- To inspect the server without the chat app, run `npx @modelcontextprotocol/inspector mcp run mcp_server.py` (from the lesson README).
- The dependencies resolve to current versions (`anthropic` 0.125, `mcp` 1.30). The old template pins in the README are out of date. After changing `requires-python`, refresh the lock with `uv lock --upgrade`, because an old lock can force source builds that fail on newer Python.
