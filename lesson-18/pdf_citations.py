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

# Dummy Earth article
article_text = """
Earth's climate describes the long-term average weather patterns and environmental extremes
observed across the planet over decades, centuries, and longer timescales. Incoming solar energy
warms the surface unevenly because Earth is spherical and tilted on its axis, creating intense
heat at the equator and frigid temperatures at the poles. Atmospheric wind belts actively
redistribute this heat and moisture from low latitudes toward the polar regions. Meanwhile,
global ocean currents absorb vast thermal energy, transporting warmth slowly around the globe
and moderating coastal climates. Greenhouse gases in the atmosphere—such as water vapor,
carbon dioxide, and methane—trap outgoing infrared radiation to maintain a habitably warm surface temperature.
Regional climate variations are further shaped by local geography, including mountain rain shadows,
continental interiors, and elevation. Historically, Earth's climate has fluctuated through natural
drivers such as volcanic eruptions, orbital cycles, and internal oceanic oscillations like El Niño.
These processes create distinct global climate zones—tropical, arid, temperate, continental,
and polar—that dictate ecosystem distribution and human water supplies. Since the Industrial Revolution,
however, human emissions of greenhouse gases and widespread land-use changes have driven rapid global warming
while altering global precipitation and ice cover. Understanding these interconnected land, ocean, ice,
and atmospheric systems remains vital for societies anticipating environmental risks and building long-term resilience.
"""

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
                "data": file_bytes,
            },
            "title": "earth.pdf",
            "citations": { "enabled": True }
        },
        {
            "type": "document", 
            "source": {
                "type": "text",
                "media_type": "text/plain",
                "data": article_text,
            },
            "title": "earth_article",
            "citations": { "enabled": True }
        },
        {
            "type": "text",
            "text": "How were Earth's atmosphere and oceans formed and what are current climate challenges?"
        }
    ]
)

response = chat(messages)
print(response)
