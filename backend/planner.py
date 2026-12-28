import re

def create_plan(goal: str):
    if not goal.strip():
        raise ValueError("Goal cannot be empty.")

    steps = [
        {"step": 1, "action": "Understand the objective", "status": "pending"},
        {"step": 2, "action": "Identify requirements and constraints", "status": "pending"},
        {"step": 3, "action": "Develop an execution strategy", "status": "pending"},
        {"step": 4, "action": "Execute and validate the work", "status": "pending"},
        {"step": 5, "action": "Review results and report completion", "status": "pending"}
    ]

    return {"goal": goal, "steps": steps, "status": "planned"}

def optimize_context(messages, max_messages=12, max_chars=24000):
    selected = []
    used = 0

    for item in reversed(messages[-max_messages:]):
        content = str(item.get("content", ""))
        if used + len(content) > max_chars:
            break
        selected.append(item)
        used += len(content)

    return list(reversed(selected))
