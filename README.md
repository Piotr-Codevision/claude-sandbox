# claude-sandbox

Sandbox for experimenting with Claude Code, Anthropic API, and SDKs.

The repository follows a hands-on course on the Claude API. Each `lesson-N` folder is a small, self-contained experiment that builds on the previous ones, starting from a single API call and ending with a full MCP application. Most lessons are a single runnable Python script.

## Setup

1. Create a `.env` file in the repository root:
   ```
   ANTHROPIC_API_KEY=...   # used by all lessons
   VOYAGE_API_KEY=...      # only needed for the RAG lessons (12-14)
   CLAUDE_MODEL=claude-haiku-4-5   # only needed for lesson 21
   USE_UV=1                # only needed for lesson 21
   ```
2. Activate a virtual environment with the dependencies (`anthropic`, `python-dotenv`, and for specific lessons `voyageai`, `numpy`).
3. Run a lesson, for example `python lesson-1/simple_request.py`. Lesson 21 is a separate project with its own `README.md` and `pyproject.toml`.

## Lessons

There is no lesson 3 in this repository.

### Basics

| Lesson | Topic | What it does |
|---|---|---|
| [1](lesson-1) | First request | Sends a question to Claude and then a follow-up. It shows that the API is stateless: the conversation is a list of messages that you grow and resend each time. |
| [2](lesson-2) | System prompts | Gives Claude a "patient teacher" role through a system prompt. Instead of answering a maths puzzle directly, it guides the student step by step. |
| [4](lesson-4) | Streaming | Prints the response as it is generated, instead of waiting for the full answer. It also shows how to get the complete message once the stream ends. |
| [5](lesson-5) | Structured output | Gets clean HTML back with no commentary. The trick is to prefill the assistant turn with an opening code fence and use a stop sequence on the closing one. |

### Prompt engineering and evaluation

| Lesson | Topic | What it does |
|---|---|---|
| [6](lesson-6) | Prompt evaluation | Builds a small evaluation pipeline. Claude generates a dataset of AWS-related coding tasks, then a prompt is run on each task and graded. The grade averages a Claude-as-judge score with a syntax check. |
| [7](lesson-7) | Prompt engineering | Reuses the evaluation idea in a reusable `PromptEvaluator` class. It generates test cases in parallel, grades the outputs, and writes an HTML report. The example prompt creates one-day meal plans for athletes. |

### Tools

| Lesson | Topic | What it does |
|---|---|---|
| [8](lesson-8) | Tool use | Lets Claude call real Python functions, such as getting the current date and time or doing date arithmetic. It walks through the full cycle: tool schema, tool request, running it, and sending the result back. |
| [9](lesson-9) | Multi-turn tool use | Wraps the tool cycle in a loop, so Claude can chain several tools in one conversation. For example, it works out a date 15 days away and then sets a reminder. Tool errors are returned to Claude so it can react to them. |
| [10](lesson-10) | Streaming with tools | Combines streaming and tool use. You see the text and the tool calls (including partial JSON arguments) arrive live, and the tool loop keeps working. It also covers forcing a specific tool with `tool_choice`. |
| [11](lesson-11) | Web search | Turns on Claude's built-in web search tool, with a limit on searches per request. Claude can then answer questions about recent events from live results. |

### Retrieval-augmented generation (RAG)

| Lesson | Topic | What it does |
|---|---|---|
| [12](lesson-12) | Embeddings and vector search | Splits a long report into chunks (by characters, sentences or sections) and embeds them with Voyage AI. A small in-memory vector index then finds the chunks closest in meaning to a question. |
| [13](lesson-13) | BM25 keyword search | Implements BM25, a classic keyword-based ranking, as a second kind of index. It is better than embeddings at exact terms such as IDs and error codes. |
| [14](lesson-14) | Hybrid search | Runs the vector and BM25 indexes together and merges their rankings with Reciprocal Rank Fusion. The best chunks go to Claude as context to answer a question about a specific incident ID. |

### Richer inputs and outputs

| Lesson | Topic | What it does |
|---|---|---|
| [15](lesson-15) | Extended thinking | Lets Claude reason before it answers, with a configurable token budget for thinking. The response contains both the reasoning and the final answer. |
| [16](lesson-16) | Image analysis | Sends property photos to Claude as base64 images. A detailed prompt makes it assess tree-overhang risk on a roof and give a numeric rating. |
| [17](lesson-17) | PDF input | Passes a PDF straight to Claude as a document and asks for a one-sentence summary. No text extraction is needed. |
| [18](lesson-18) | Citations | Sends a PDF and a plain-text article with citations enabled. Claude's answer then points to the exact passages it used from each source. |

### Performance and advanced features

| Lesson | Topic | What it does |
|---|---|---|
| [19](lesson-19) | Prompt caching | Marks the large, unchanging parts of the request (the system prompt and tool definitions) as cacheable. It prints the token usage, so you can see cache writes on the first call and cheaper cache reads on later ones. |
| [20](lesson-20) | Files API and code execution | Uploads a CSV to the Files API and lets Claude analyse it in a sandbox with its code execution tool. The script then downloads the generated charts and reports. Generated images are git-ignored. |
| [21](lesson-21) | MCP (Model Context Protocol) | A command-line chat app that talks to a document server over MCP. The server exposes tools (read and edit documents), resources (list documents, read one) and a prompt (reformat as Markdown). The client lets you mention documents with `@` and run commands with `/`. It has its own [README](lesson-21/README.md). |
