import ast
import operator
from datetime import datetime, timezone

OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}

def calculate(expression):
    if len(expression) > 200:
        raise ValueError("Expression too long.")

    tree = ast.parse(expression, mode="eval")

    def evaluate(node):
        if isinstance(node, ast.Expression):
            return evaluate(node.body)

        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return node.value

        if isinstance(node, ast.BinOp) and type(node.op) in OPERATORS:
            left = evaluate(node.left)
            right = evaluate(node.right)

            if isinstance(node.op, ast.Pow) and abs(right) > 10:
                raise ValueError("Exponent too large.")

            result = OPERATORS[type(node.op)](left, right)

            if isinstance(result, (int, float)) and abs(result) > 1e100:
                raise ValueError("Result too large.")

            return result

        if isinstance(node, ast.UnaryOp) and type(node.op) in OPERATORS:
            return OPERATORS[type(node.op)](evaluate(node.operand))

        raise ValueError("Unsupported mathematical expression.")

    return evaluate(tree)

def current_time():
    return datetime.now(timezone.utc).isoformat()

def analyze_text(text):
    words = text.split()
    return {
        "characters": len(text),
        "words": len(words),
        "lines": len(text.splitlines()),
        "sentences": sum(text.count(x) for x in ".!?")
    }

TOOLS = {
    "calculator": calculate,
    "current_time": current_time,
    "text_analysis": analyze_text
}

def execute_tool(name, argument):
    if name not in TOOLS:
        raise ValueError("Tool not registered.")
    return TOOLS[name](argument)

def tool_manifest():
    return [
        {"name": "calculator", "description": "Safely calculate a mathematical expression."},
        {"name": "current_time", "description": "Get the current UTC time."},
        {"name": "text_analysis", "description": "Analyze text length, words and sentences."}
    ]
