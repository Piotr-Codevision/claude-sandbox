#!/usr/bin/env python3

from dotenv import load_dotenv
from anthropic import Anthropic
from anthropic.types import ToolParam
from datetime import datetime, timedelta

# Load enf variables
load_dotenv()

# Create an API client
client = Anthropic()
model = "claude-haiku-4-5"

# Helper functions
def add_user_message(messages, message_text):
    user_message = {
        "role": "user",
        "content": message_text
    }
    messages.append(user_message)

def add_assistant_message(messages, message_text):
    assistant_message = {
        "role": "assistant",
        "content": message_text
    }
    messages.append(assistant_message)

def chat(
        messages, 
        system=None, 
        stop_sequences=[],
        tools=None,
        thinking=False,
        thinking_budget=1024
        ):
    params = {
        "model": model,
        "max_tokens": 1000,
        "messages": messages,
        "stop_sequences": stop_sequences,
    }

    if thinking:
        params["max_tokens"] = params["max_tokens"] + thinking_budget
        params["thinking"] = {
            "type": "enabled",
            "budget_tokens": thinking_budget
        }
    
    if system:
        params["system"] = system

    if tools:
        params["tools"] = tools
    
    message = client.messages.create(**params)
    return message


# List of messages
messages = []

add_user_message(
    messages,
    "Write a one paragtaph guide to recursion."
)

response = chat(messages, thinking=True)
print(response)
