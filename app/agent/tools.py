"""Tool registry for the agent.

Each tool is a plain Python function plus an Anthropic-compatible JSON schema.
Register new tools with the @register decorator and they are automatically
exposed to the model and runnable by the agent loop.
"""
from __future__ import annotations

import ast
import operator
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Callable
from zoneinfo import ZoneInfo


@dataclass
class ToolSpec:
    name: str
    description: str
    input_schema: dict
    func: Callable[..., str]


_REGISTRY: dict[str, ToolSpec] = {}


def register(name: str, description: str, input_schema: dict):
    """Decorator to register a function as an agent tool."""

    def decorator(func: Callable[..., str]) -> Callable[..., str]:
        _REGISTRY[name] = ToolSpec(name, description, input_schema, func)
        return func

    return decorator


def tool_schemas() -> list[dict]:
    """Schemas in the shape the Anthropic Messages API expects for `tools`."""
    return [
        {"name": t.name, "description": t.description, "input_schema": t.input_schema}
        for t in _REGISTRY.values()
    ]


def list_tools() -> list[str]:
    return list(_REGISTRY)


def execute(name: str, tool_input: dict) -> str:
    """Run a tool by name. Errors are returned as text so the model can recover."""
    spec = _REGISTRY.get(name)
    if spec is None:
        return f"Error: unknown tool '{name}'."
    try:
        return spec.func(**tool_input)
    except Exception as exc:  # surface the failure back to the model
        return f"Error executing '{name}': {exc}"


# --------------------------------------------------------------------------
# Tool: calculator  (safe arithmetic via AST — no eval, no code execution)
# --------------------------------------------------------------------------
_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
    ast.FloorDiv: operator.floordiv,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def _eval(node: ast.AST):
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _OPERATORS:
        return _OPERATORS[type(node.op)](_eval(node.left), _eval(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPERATORS:
        return _OPERATORS[type(node.op)](_eval(node.operand))
    raise ValueError("unsupported or unsafe expression")


@register(
    name="calculator",
    description=(
        "Evaluate a basic arithmetic expression using +, -, *, /, **, %, //. "
        "Example input: '(3 + 4) * 2'."
    ),
    input_schema={
        "type": "object",
        "properties": {
            "expression": {"type": "string", "description": "The arithmetic expression"}
        },
        "required": ["expression"],
    },
)
def calculator(expression: str) -> str:
    result = _eval(ast.parse(expression, mode="eval").body)
    # show ints without trailing .0
    if isinstance(result, float) and result.is_integer():
        result = int(result)
    return str(result)


# --------------------------------------------------------------------------
# Tool: current_datetime
# --------------------------------------------------------------------------
@register(
    name="current_datetime",
    description=(
        "Get the current date and time. Optionally pass an IANA timezone "
        "such as 'America/New_York' or 'Asia/Tokyo'. Defaults to UTC."
    ),
    input_schema={
        "type": "object",
        "properties": {
            "tz": {"type": "string", "description": "IANA timezone name (optional)"}
        },
    },
)
def current_datetime(tz: str | None = None) -> str:
    now = datetime.now(ZoneInfo(tz)) if tz else datetime.now(timezone.utc)
    return now.strftime("%Y-%m-%d %H:%M:%S %Z")


# --------------------------------------------------------------------------
# Tool: text_stats
# --------------------------------------------------------------------------
@register(
    name="text_stats",
    description="Return the word count, character count, and sentence count of a text.",
    input_schema={
        "type": "object",
        "properties": {
            "text": {"type": "string", "description": "The text to analyze"}
        },
        "required": ["text"],
    },
)
def text_stats(text: str) -> str:
    words = len(text.split())
    characters = len(text)
    sentences = sum(text.count(p) for p in ".!?") or (1 if text.strip() else 0)
    return f"words={words}, characters={characters}, sentences={sentences}"
