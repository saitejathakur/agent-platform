"""FastAPI application exposing the agent over HTTP."""
from __future__ import annotations

from anthropic import AsyncAnthropic
from fastapi import Depends, FastAPI, HTTPException

from .agent import tools
from .agent.loop import Agent
from .agent.schemas import ChatRequest, ChatResponse, ToolCall
from .config import Settings, get_settings

app = FastAPI(
    title="Agent Platform",
    version="0.1.0",
    description="A FastAPI service running an Anthropic-powered ReAct tool-calling agent.",
)


def get_client(settings: Settings = Depends(get_settings)) -> AsyncAnthropic:
    """Create the Anthropic client lazily so the app imports without a key set."""
    if not settings.anthropic_api_key:
        raise HTTPException(
            status_code=500,
            detail="ANTHROPIC_API_KEY is not set. Copy .env.example to .env and add your key.",
        )
    return AsyncAnthropic(api_key=settings.anthropic_api_key)


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/tools")
async def available_tools():
    """List the tools currently registered with the agent."""
    return {"tools": tools.list_tools()}


@app.post("/chat", response_model=ChatResponse)
async def chat(
    req: ChatRequest,
    settings: Settings = Depends(get_settings),
    client: AsyncAnthropic = Depends(get_client),
):
    agent = Agent(
        client=client,
        model=settings.anthropic_model,
        system_prompt=settings.system_prompt,
        max_tokens=settings.max_tokens,
        max_iterations=settings.max_agent_iterations,
    )
    history = [{"role": m.role, "content": m.content} for m in req.history]
    result = await agent.run(req.message, history=history)
    return ChatResponse(
        answer=result.answer,
        iterations=result.iterations,
        tool_calls=[ToolCall(**tc) for tc in result.tool_calls],
    )
