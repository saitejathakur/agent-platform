"""The agent's reasoning loop.

Implements the standard Anthropic tool-use cycle:

  1. Send the conversation + available tools to the model.
  2. If the model returns stop_reason == "tool_use", run each requested tool,
     append the results, and loop again.
  3. Otherwise the model has produced its final answer — return it.

A hard iteration cap prevents runaway loops.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from . import tools


@dataclass
class AgentResult:
    answer: str
    iterations: int
    tool_calls: list[dict] = field(default_factory=list)


def _extract_text(content_blocks) -> str:
    parts = [b.text for b in content_blocks if getattr(b, "type", None) == "text"]
    return "\n".join(parts).strip()


class Agent:
    def __init__(
        self,
        client,
        model: str,
        system_prompt: str,
        max_tokens: int = 1024,
        max_iterations: int = 8,
    ):
        self.client = client
        self.model = model
        self.system_prompt = system_prompt
        self.max_tokens = max_tokens
        self.max_iterations = max_iterations

    async def run(self, message: str, history: list | None = None) -> AgentResult:
        messages: list = list(history or [])
        messages.append({"role": "user", "content": message})
        tool_calls: list[dict] = []

        for iteration in range(1, self.max_iterations + 1):
            response = await self.client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                system=self.system_prompt,
                tools=tools.tool_schemas(),
                messages=messages,
            )

            # Persist the assistant's turn so the model sees its own tool calls.
            messages.append({"role": "assistant", "content": response.content})

            if response.stop_reason != "tool_use":
                return AgentResult(_extract_text(response.content), iteration, tool_calls)

            # Execute every tool the model asked for and feed results back.
            results = []
            for block in response.content:
                if getattr(block, "type", None) != "tool_use":
                    continue
                tool_input = dict(block.input)
                output = tools.execute(block.name, tool_input)
                tool_calls.append(
                    {"tool": block.name, "input": tool_input, "output": output}
                )
                results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": output,
                    }
                )
            messages.append({"role": "user", "content": results})

        return AgentResult(
            "Stopped after reaching the maximum number of reasoning steps.",
            self.max_iterations,
            tool_calls,
        )
