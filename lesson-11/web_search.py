#!/usr/bin/env python3

from dotenv import load_dotenv
from anthropic import Anthropic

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

def chat(messages, system=None, stop_sequences=[], tools=None):
    params = {
        "model": model,
        "max_tokens": 1000,
        "messages": messages,
        "stop_sequences": stop_sequences,
    }
    if system:
        params["system"] = system
    if tools:
        params["tools"] = tools
    message = client.messages.create(**params)
    return message

web_search_schema = {
    "type": "web_search_20250305",
    "name": "web_search", 
    "max_uses": 5
}

# List of messages
messages = []

# Add the initial user question
add_user_message(
    messages,
    """
    What are 3 most important facts that happened in 2025?
    """
)

response = chat(messages, tools=[web_search_schema])
print(response)
