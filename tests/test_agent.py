"""Tests for the ReAct loop using a fake Anthropic client (no network)."""
import asyncio
from types import SimpleNamespace

from app.agent.loop import Agent


def _resp(stop_reason, content):
    return SimpleNamespace(stop_reason=stop_reason, content=content)


class _FakeMessages:
    def __init__(self, scripted):
        self._scripted = scripted
        self.calls = 0

    async def create(self, **kwargs):  # signature matches client.messages.create
        resp = self._scripted[self.calls]
        self.calls += 1
        return resp


class FakeClient:
    def __init__(self, scripted):
        self.messages = _FakeMessages(scripted)


def test_agent_runs_tool_then_answers():
    tool_use = SimpleNamespace(
        type="tool_use", name="calculator", id="t1", input={"expression": "2 + 2"}
    )
    first = _resp("tool_use", [tool_use])
    final = _resp("end_turn", [SimpleNamespace(type="text", text="The answer is 4.")])

    agent = Agent(FakeClient([first, final]), model="x", system_prompt="s", max_iterations=5)
    result = asyncio.run(agent.run("what is 2+2?"))

    assert result.answer == "The answer is 4."
    assert result.iterations == 2
    assert result.tool_calls[0]["tool"] == "calculator"
    assert result.tool_calls[0]["output"] == "4"


def test_agent_respects_max_iterations():
    looping = _resp(
        "tool_use",
        [SimpleNamespace(type="tool_use", name="calculator", id="t", input={"expression": "1+1"})],
    )
    agent = Agent(FakeClient([looping] * 10), model="x", system_prompt="s", max_iterations=3)
    result = asyncio.run(agent.run("loop"))

    assert result.iterations == 3
    assert "maximum" in result.answer.lower()
