import json
import math
from typing import Any

from backend.tools import calculate, current_time, analyze_text

MAX_TOOL_CALLS = 3
MAX_ROUNDS = 3

TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "calculator",
            "description": "Safely calculate a mathematical expression.",
            "parameters": {
                "type": "object",
                "properties": {
                    "expression": {"type": "string"}
                },
                "required": ["expression"],
                "additionalProperties": False
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "current_time",
            "description": "Get the current UTC time.",
            "parameters": {
                "type": "object",
                "properties": {},
                "additionalProperties": False
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "text_analysis",
            "description": "Analyze text length, words, lines and sentences.",
            "parameters": {
                "type": "object",
                "properties": {
                    "text": {"type": "string"}
                },
                "required": ["text"],
                "additionalProperties": False
            }
        }
    }
]

def execute_allowed_tool(name: str, arguments: dict[str, Any]):
    if not isinstance(arguments, dict):
        raise ValueError("Arguments must be a JSON object.")

    if name == "calculator":
        if set(arguments) != {"expression"}:
            raise ValueError("Invalid calculator arguments.")
        expression = arguments["expression"]
        if not isinstance(expression, str):
            raise ValueError("Expression must be text.")
        return calculate(expression)

    if name == "current_time":
        if arguments:
            raise ValueError("current_time accepts no arguments.")
        return current_time()

    if name == "text_analysis":
        if set(arguments) != {"text"}:
            raise ValueError("Invalid text_analysis arguments.")
        value = arguments["text"]
        if not isinstance(value, str) or len(value) > 10000:
            raise ValueError("Text must be a string under 10,000 characters.")
        return analyze_text(value)

    raise ValueError("Tool not registered or not permitted.")

async def run_agent(client, messages, api_key, base_url, model):
    headers = {"Authorization": f"Bearer {api_key}"}
    tool_calls_executed = 0
    trace = []

    for round_number in range(MAX_ROUNDS + 1):
        payload = {
            "model": model,
            "messages": messages,
            "tools": TOOL_DEFINITIONS,
            "tool_choice": "auto"
        }

        response = await client.post(
            f"{base_url}/chat/completions",
            headers=headers,
            json=payload
        )

        if response.status_code != 200:
            raise RuntimeError(
                f"Kimi API error {response.status_code}: {response.text[:800]}"
            )

        data = response.json()
        choices = data.get("choices") or []
        if not choices:
            raise RuntimeError("Kimi returned no completion choices.")

        choice = choices[0]
        assistant = choice.get("message") or {}
        calls = assistant.get("tool_calls") or []

        if not calls:
            return {
                "response": assistant.get("content") or "",
                "tool_calls_executed": tool_calls_executed,
                "tool_trace": trace
            }

        # Preserve the complete assistant message, including tool-call IDs
        messages.append(assistant)

        for call in calls:
            call_id = call.get("id", "")
            function = call.get("function") or {}
            name = function.get("name", "")
            raw_arguments = function.get("arguments", "{}")

            try:
                if not call_id:
                    raise ValueError("Missing tool call ID.")

                if tool_calls_executed >= MAX_TOOL_CALLS:
                    raise ValueError("Per-request tool execution limit reached.")

                arguments = json.loads(raw_arguments)
                result = execute_allowed_tool(name, arguments)
                tool_calls_executed += 1

                result_text = json.dumps(
                    {"success": True, "result": result},
                    default=str
                )
                trace.append({"tool": name, "status": "executed"})

            except Exception as exc:
                result_text = json.dumps({
                    "success": False,
                    "error": str(exc)
                })
                trace.append({"tool": name or "unknown", "status": "rejected"})

            messages.append({
                "role": "tool",
                "tool_call_id": call_id,
                "name": name,
                "content": result_text
            })

    # Final answer request after the bounded tool loop
    response = await client.post(
        f"{base_url}/chat/completions",
        headers=headers,
        json={
            "model": model,
            "messages": messages,
            "tool_choice": "none"
        }
    )

    if response.status_code != 200:
        raise RuntimeError(
            f"Kimi final response error {response.status_code}: {response.text[:800]}"
        )

    choices = response.json().get("choices") or []
    if not choices:
        raise RuntimeError("Kimi returned no final answer.")

    return {
        "response": choices[0]["message"].get("content") or "",
        "tool_calls_executed": tool_calls_executed,
        "tool_trace": trace
    }
