"""Pydantic request/response models for the API layer."""
from __future__ import annotations

from pydantic import BaseModel, Field


class Message(BaseModel):
    role: str = Field(..., description="'user' or 'assistant'")
    content: str


class ChatRequest(BaseModel):
    message: str = Field(..., description="The user's message to the agent")
    history: list[Message] = Field(
        default_factory=list,
        description="Optional prior turns, oldest first",
    )


class ToolCall(BaseModel):
    tool: str
    input: dict
    output: str


class ChatResponse(BaseModel):
    answer: str
    iterations: int = Field(..., description="Number of model turns taken")
    tool_calls: list[ToolCall] = Field(default_factory=list)
