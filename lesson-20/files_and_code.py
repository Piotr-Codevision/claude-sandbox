#!/usr/bin/env python3

from pathlib import Path

from dotenv import load_dotenv
from anthropic import Anthropic
from anthropic.types import Message

# Load enf variables
load_dotenv()

# Create an API client
client = Anthropic()
model = "claude-haiku-4-5"

# Helper functions
def add_user_message(messages, message):
    user_message = {
        "role": "user",
        "content": message.content if isinstance(message, Message) else message,
    }
    messages.append(user_message)

def add_assistant_message(messages, message):
    assistant_message = {
        "role": "assistant",
        "content": message.content if isinstance(message, Message) else message,
    }
    messages.append(assistant_message)

def text_from_message(message):
     return "\n".join(
          [block.text for block in message.content if block.type == "text"]
     )

def upload(file_path):
     path = Path(file_path)
     extension = path.suffix.lower()

     mime_type_map = {
          ".pdf": "application/pdf",
          ".txt": "text/plain",
          ".md": "text/plain",
          ".py": "text/plain",
          ".js": "text/plain",
          ".html": "text/plain",
          ".css": "text/plain",
          ".csv": "text/csv",
          ".json": "application/json",
          ".xml": "application/xml",
          ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
          ".xls": "application/vnd.ms-excel",
          ".jpeg": "image/jpeg",
          ".jpg": "image/jpeg",
          ".png": "image/png",
          ".gif": "image/gif",
          ".webp": "image/webp",
     }

     mime_type = mime_type_map.get(extension)

     if not mime_type:
          raise ValueError(f"Unknown mimetype for extension: {extension}")

     filename = path.name
     with open(file_path, "rb") as file:
          return client.beta.files.upload(file=(filename, file, mime_type))

def list_files():
     return client.beta.files.list()

def delete_file(id):
     return client.beta.files.delete(id)

def download_file(id, filename=None):
     file_content = client.beta.files.download(id)

     if not filename:
          file_metadata = get_metadata(id)
          file_content.write_to_file(file_metadata.filename)
     else:
          file_content.write_to_file(filename)

def get_metadata(id):
     return client.beta.files.retrieve_metadata(id)

def chat(messages, system=None, tools=None, stop_sequences=[]):
    params = {
        "model": model,
        "max_tokens": 8000,
        "messages": messages,
        "stop_sequences": stop_sequences,
    }
    
    if system:
        params["system"] = system

    if tools:
        params["tools"] = tools
    
    message = client.messages.create(**params)
    return message

file_metadata = upload("streaming.csv")
# print(file_metadata)

messages = []
add_user_message(
    messages,
    [
        {
            "type": "text",
            "text": """Run a detailed analysis to determine major drivers of churn.
            Your final output should include at least one detailed plot summarizing your findings."""
        },
        {"type": "container_upload", "file_id": file_metadata.id},
    ],
)

response = chat(
    messages,
    tools=[{"type": "code_execution_20250825", "name": "code_execution"}]
)

print(response)

def collect_output_file_ids(message):
    ids = []
    for block in message.content:
        if block.type != "bash_code_execution_tool_result":
            continue
        result = block.content
        # Error results have no output list
        for output in getattr(result, "content", None) or []:
            if output.type == "bash_code_execution_output":
                ids.append(output.file_id)
    return ids

def download_outputs(message, out_dir="output"):
    out = Path(out_dir)
    out.mkdir(exist_ok=True)
    # OUTPUT_DIR differs per tool call, so the same file can be captured many
    # times under different ids. Keep the latest id per filename.
    latest = {}
    for file_id in collect_output_file_ids(message):
        latest[get_metadata(file_id).filename] = file_id
    for filename, file_id in latest.items():
        client.beta.files.download(file_id).write_to_file(out / filename)
        print(f"Downloaded {filename} -> {out / filename}")

download_outputs(response)
