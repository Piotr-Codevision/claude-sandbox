#!/usr/bin/env python3

from dotenv import load_dotenv
from anthropic import Anthropic
from anthropic.types import Message
from anthropic.types import ToolParam
from datetime import datetime, timedelta
import calendar
import json

DEFAULT_OUTPUT_FORMAT = "%A, %B %d, %Y %I:%M:%S %p"
_TIMEDELTA_UNITS = {"seconds", "minutes", "hours", "days", "weeks"}
_CALENDAR_UNITS = {"months", "years"}

# Load enf variables
load_dotenv()

# Create an API client
client = Anthropic()
model = "claude-haiku-4-5"

# Helper functions
def add_user_message(messages, message):
    user_message = {
        "role": "user",
        "content": message.content if isinstance(message, Message) else message
    }
    messages.append(user_message)

def add_assistant_message(messages, message):
    assistant_message = {
        "role": "assistant",
        "content": message.content if isinstance(message, Message) else message
    }
    messages.append(assistant_message)

def chat(messages, system=None, stop_sequences=[], tools=None):
    params = {
        "model": model,
        "max_tokens": 1000,
        "messages": messages,
        "stop_sequences": stop_sequences,
    }

    if tools:
        tools_clone = tools.copy()
        last_tool = tools_clone[-1].copy()
        last_tool["cache_control"] = {"type": "ephemeral"}
        tools_clone[-1] = last_tool
        params["tools"] = tools_clone

    if system:
        params["system"] = [
            {
                "type": "text",
                "text": system,
                "cache_control": {"type": "ephemeral"}
            }
        ]
    
    message = client.messages.create(**params)
    return message

def text_from_message(message):
    return "\n".join(
        [block.text for block in message.content if block.type == "text"]
    )

# Tools and Schemas
def get_current_datetime(date_format="%Y-%m-%d %H:%M:%S"):
    if not date_format:
        raise ValueError("date_format cannot be empty")
    return datetime.now().strftime(date_format)

get_current_datetime_schema = ToolParam({
    "name": "get_current_datetime",
    "description": "Returns the current date and time formatted according to the specified format",
    "input_schema": {
        "type": "object",
        "properties": {
            "date_format": {
                "type": "string",
                "description": "A string specifying the format of the returned datetime. Uses Python's strftime format codes.",
                "default": "%Y-%m-%d %H:%M:%S"
            }
        },
        "required": []
    }
})

def add_duration_to_datetime(
    datetime_str,
    duration=0,
    unit="days",
    input_format="%Y-%m-%d",
    output_format=DEFAULT_OUTPUT_FORMAT,
):
    # Fractions break the months/years logic, and bool is a subclass of int
    if isinstance(duration, bool) or not isinstance(duration, int):
        raise ValueError(f"duration must be an integer, got {duration!r}")

    try:
        date = datetime.strptime(datetime_str, input_format)
    except ValueError:
        raise ValueError(
            f"'{datetime_str}' does not match input_format '{input_format}'"
        ) from None

    if unit in _TIMEDELTA_UNITS:
        new_date = date + timedelta(**{unit: duration})
    elif unit in _CALENDAR_UNITS:
        total_months = duration * 12 if unit == "years" else duration
        # Count months since year 0 so negative values and year rollover work
        year, month0 = divmod(date.year * 12 + (date.month - 1) + total_months, 12)
        month = month0 + 1
        # Clamp the day: Jan 31 + 1 month -> Feb 28/29, Feb 29 + 1 year -> Feb 28
        day = min(date.day, calendar.monthrange(year, month)[1])
        new_date = date.replace(year=year, month=month, day=day)
    else:
        raise ValueError(
            f"Unsupported time unit: {unit}. "
            f"Use one of: {sorted(_TIMEDELTA_UNITS | _CALENDAR_UNITS)}"
        )

    return new_date.strftime(output_format)

add_duration_to_datetime_schema = ToolParam({
    "name": "add_duration_to_datetime",
    "description": "Adds a duration to a date or datetime and returns the result as a formatted string, by default like 'Wednesday, December 02, 2026 12:00:00 AM'. Use it for questions such as 'what date is 3 weeks from X' or 'what is 90 minutes after X'. Negative durations subtract time. For 'months' and 'years', the day is clamped to the last valid day of the target month (Jan 31 + 1 month = Feb 28/29; Feb 29 + 1 year = Feb 28). Date-only input is treated as midnight, so by default the output shows 12:00:00 AM; set 'output_format' to '%A, %B %d, %Y' to show only the date.",
    "input_schema": {
        "type": "object",
        "properties": {
        "datetime_str": {
            "type": "string",
            "description": "The starting date or datetime as a string. It must match 'input_format' (by default YYYY-MM-DD, e.g. '2026-12-02')."
        },
        "duration": {
            "type": "integer",
            "description": "Whole number of units to add. Use a negative number to subtract. Defaults to 0.",
            "default": 0
        },
        "unit": {
            "type": "string",
            "enum": ["seconds", "minutes", "hours", "days", "weeks", "months", "years"],
            "description": "The unit of time for 'duration'. Defaults to 'days'.",
            "default": "days"
        },
        "input_format": {
            "type": "string",
            "description": "Python strptime format describing 'datetime_str'. Defaults to '%Y-%m-%d'. For a datetime with time, use e.g. '%Y-%m-%d %H:%M:%S'.",
            "default": "%Y-%m-%d"
        },
        "output_format": {
            "type": "string",
            "description": "Python strftime format for the result. Defaults to '%A, %B %d, %Y %I:%M:%S %p'. Use '%Y-%m-%d' for ISO date output.",
            "default": "%A, %B %d, %Y %I:%M:%S %p"
        }
        },
        "required": ["datetime_str"]
    }
})

def set_reminder(content, timestamp):
    print(
        f"----\nSetting the following reminder for {timestamp}:\n{content}\n----"
    )

set_reminder_schema = ToolParam({
  "name": "set_reminder",
  "description": "Sets a reminder that fires at a specific date and time. Use it when the user asks to be reminded about something at a given time, e.g. 'remind me to call Anna tomorrow at 9am'. Resolve relative times ('tomorrow', 'in 2 hours') to an absolute timestamp before calling; if the current date or time is unknown, call add_duration_to_datetime or ask the user. If the user doesn't state a time zone, use their local one.",
  "input_schema": {
    "type": "object",
    "properties": {
      "content": {
        "type": "string",
        "description": "What the user should be reminded of, phrased as a short, self-contained note, e.g. 'Call Anna about the contract'. Don't include the time, since it's stored separately."
      },
      "timestamp": {
        "type": "string",
        "description": "When the reminder should fire, as an ISO 8601 datetime with a UTC offset, e.g. '2026-12-03T09:00:00+01:00'."
      }
    },
    "required": ["content", "timestamp"]
  }
})

def run_tool(tool_name, tool_input):
    if tool_name == "get_current_datetime":
        return get_current_datetime(**tool_input)
    elif tool_name == "add_duration_to_datetime":
        return add_duration_to_datetime(**tool_input)
    elif tool_name == "set_reminder":
        return set_reminder(**tool_input)
    else:
        pass

def run_tools(message):
    tool_requests = [
        block for block in message.content if block.type == "tool_use"
    ]

    tool_result_blocks = []
    for tool_request in tool_requests:
        try:
            tool_output = run_tool(tool_request.name, tool_request.input)
            tool_result_block = {
                "type": "tool_result",
                "tool_use_id": tool_request.id,
                "content": json.dumps(tool_output),
                "is_error": False
            }
        except Exception as e:
            tool_result_block = {
                "type": "tool_result",
                "tool_use_id": tool_request.id,
                "content": f"Error: {e}",
                "is_error": True
            }

        tool_result_blocks.append(tool_result_block)

    return tool_result_blocks

_FILLER_RULE = (
    "Guideline {n}: When answering, be concise and accurate. Prefer calling a tool "
    "over guessing when the answer depends on the current date or time. Show "
    "arithmetic results plainly, state any assumptions about time zones, and never "
    "invent data that a tool could provide. If a request is ambiguous, pick the most "
    "reasonable interpretation, mention it briefly, and continue."
)

# Deterministic filler (must stay identical between runs, or the cache is invalidated).
# ~80 rules is roughly 6k tokens, well above the 4096-token minimum for Haiku 4.5.
code_prompt = (
    "You are a helpful assistant with access to date and time tools.\n"
    "Prompt caching makes API requests faster and cheaper when the same content "
    "is sent to Claude repeatedly. Follow these guidelines:\n\n"
    + "\n".join(_FILLER_RULE.format(n=i) for i in range(1, 81))
)

def run_conversation(messages):
    while True:
        response = chat(messages, tools=[
            get_current_datetime_schema,
            add_duration_to_datetime_schema,
            set_reminder_schema
            ],
            system=code_prompt)

        add_assistant_message(messages, response)
        u = response.usage
        print(
            f"[usage] input={u.input_tokens} "
            f"cache_write={u.cache_creation_input_tokens} "
            f"cache_read={u.cache_read_input_tokens} "
            f"output={u.output_tokens}"
        )
        print(text_from_message(response))

        if response.stop_reason != "tool_use":
            break

        tool_results = run_tools(response)
        add_user_message(messages, tool_results)

    return messages

# List of messages
messages = []

add_user_message(
    messages,
    "What is 1+1? What is current hour? What would be a hour a 6 hours later?")

run_conversation(messages)
print(messages)
