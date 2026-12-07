#!/usr/bin/env python3

from dotenv import load_dotenv
from anthropic import Anthropic
import base64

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
        ):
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

with open("earth.pdf", "rb") as f:
    file_bytes = base64.standard_b64encode(f.read()).decode('utf-8')

# List of messages
messages = []

add_user_message(
    messages, [
        {
            "type": "document",
            "source": {
                "type": "base64",
                "media_type": "application/pdf",
                "data": file_bytes
            }
        },
        {
            "type": "text",
            "text": "Summarize the document in a single sentence."
        }
    ]
)

response = chat(messages)
if response.content[0] and response.content[0].type == "text":
    print(response.content[0].text)
else:
    print(f"Non-text response: {response}")
