#!/usr/bin/env python3

from dotenv import load_dotenv
from anthropic import Anthropic
from anthropic.types import Message, ToolParam
import json
import re

# Load env variables
load_dotenv()

# Create an API client
client = Anthropic()
model = "claude-haiku-4-5"


# Helper functions
def add_user_message(messages, message):
    messages.append({
        "role": "user",
        "content": message.content if isinstance(message, Message) else message,
    })


def add_assistant_message(messages, message):
    messages.append({
        "role": "assistant",
        "content": message.content if isinstance(message, Message) else message,
    })


# Tools and schemas
def analyze_paper(paper_text, max_abstract_sentences=3):
    """Returns {"abstract": str, "meta": {"word_count": int, "review": str}}."""
    if not isinstance(paper_text, str) or not paper_text.strip():
        raise ValueError("paper_text must be a non-empty string")
    if (
        isinstance(max_abstract_sentences, bool)
        or not isinstance(max_abstract_sentences, int)
        or max_abstract_sentences < 1
    ):
        raise ValueError("max_abstract_sentences must be a positive integer")

    sentences = re.split(r"(?<=[.!?])\s+", paper_text.strip())
    abstract = " ".join(sentences[:max_abstract_sentences])
    word_count = len(paper_text.split())

    # Stub review: swap in your own logic (or an LLM call) here
    review = f"Paper of {word_count} words. Opens with: {sentences[0][:50]}"

    return {
        "abstract": abstract,
        "meta": {"word_count": word_count, "review": review},
    }


analyze_paper_schema = ToolParam({
    "name": "analyze_paper",
    "description": (
        "Analyzes the text of a scientific paper and returns a short abstract, "
        "the word count, and a brief review. Use it when the user provides paper "
        "text and wants a summary or basic statistics. Returns JSON with "
        "'abstract' and a 'meta' object containing 'word_count' and 'review'."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "paper_text": {
                "type": "string",
                "description": "The full plain text of the paper.",
            },
            "max_abstract_sentences": {
                "type": "integer",
                "minimum": 1,
                "description": "Maximum number of sentences in the generated abstract. Defaults to 3.",
                "default": 3,
            },
        },
        "required": ["paper_text"],
    },
})


def run_tool(tool_name, tool_input):
    if tool_name == "analyze_paper":
        return analyze_paper(**tool_input)
    raise ValueError(f"Unknown tool: {tool_name}")


def run_tools(message):
    tool_requests = [b for b in message.content if b.type == "tool_use"]

    tool_result_blocks = []
    for tool_request in tool_requests:
        try:
            tool_output = run_tool(tool_request.name, tool_request.input)
            tool_result_blocks.append({
                "type": "tool_result",
                "tool_use_id": tool_request.id,
                "content": json.dumps(tool_output),
                "is_error": False,
            })
        except Exception as e:
            tool_result_blocks.append({
                "type": "tool_result",
                "tool_use_id": tool_request.id,
                "content": f"Error: {e}",
                "is_error": True,
            })

    return tool_result_blocks


def run_conversation(messages, tools=None, tool_choice=None):
    while True:
        params = {
            "model": model,
            "max_tokens": 1000,
            "messages": messages,
        }
        if tools:
            params["tools"] = tools
        if tool_choice:
            params["tool_choice"] = tool_choice

        with client.messages.stream(**params) as stream:
            for chunk in stream:
                if chunk.type == "text":
                    print(chunk.text, end="")

                if chunk.type == "content_block_start":
                    if chunk.content_block.type == "tool_use":
                        print(f'\n>>> Tool Call: "{chunk.content_block.name}"')

                if chunk.type == "input_json" and chunk.partial_json:
                    print(chunk.partial_json, end="")

                if chunk.type == "content_block_stop":
                    print("\n")

            response = stream.get_final_message()

        add_assistant_message(messages, response)

        if response.stop_reason != "tool_use":
            break

        tool_results = run_tools(response)
        add_user_message(messages, tool_results)

        # With a forced tool_choice, stop after one round
        # (Claude won't write a final answer after the tool result)
        if tool_choice:
            break

    return messages


if __name__ == "__main__":
    messages = []

    add_user_message(
        messages,
        "Create fake computer science article up to 300 characters long and analyze the paper",
    )

    run_conversation(messages, tools=[analyze_paper_schema])
