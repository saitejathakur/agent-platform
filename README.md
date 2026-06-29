# Agent Platform

A small, production-shaped **autonomous AI agent** built on **FastAPI** and the **Anthropic Claude API**. It implements a real **ReAct-style tool-calling loop**: the model reasons, decides when to call tools, the server executes them, and the results are fed back until the model produces a final answer.

This is **Stage 1** — a clean, runnable core. Heavier infrastructure (Postgres persistence, Kafka task queue, Docker Compose) is on the roadmap below.

---

## What it does

Send a message to `POST /chat`. The agent:

1. Sends your message plus the available tools to Claude.
2. If Claude decides to use a tool, the server runs it and returns the result.
3. This repeats (up to a configurable cap) until Claude has what it needs.
4. You get back the final answer **plus a trace of every tool call** it made.

**Example:** *"What is (15 × 12) + 30, and what time is it in Tokyo?"* → the agent calls the `calculator` tool, then the `current_datetime` tool, then answers — and the response shows both tool calls.

---

## Architecture

```
                 ┌──────────────────────────────────────────┐
   HTTP  ──────▶ │  FastAPI  (app/main.py)                   │
   POST /chat    │    └─ Agent loop (app/agent/loop.py)       │
                 │         ├─ call Claude (Anthropic SDK)     │
                 │         ├─ stop_reason == "tool_use"?      │
                 │         │     └─ run tool (app/agent/tools)│
                 │         │        └─ append result, repeat  │
                 │         └─ else → return final answer      │
                 └──────────────────────────────────────────┘
```

Tools live in a small registry (`app/agent/tools.py`). Adding a tool is a single decorated function — it's automatically exposed to the model and runnable by the loop.

---

## Tech stack

- **Python 3.11**
- **FastAPI** + **Uvicorn** (async HTTP)
- **Anthropic Python SDK** (`AsyncAnthropic`)
- **Pydantic v2** / **pydantic-settings** (validation + config)
- **pytest** (loop tested with a mocked client — no API calls in CI)

---

## Quickstart

```bash
# 1. clone, then create a virtual environment
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 2. install
pip install -r requirements.txt

# 3. add your API key
cp .env.example .env
#   then edit .env and paste your key from https://console.anthropic.com

# 4. run the server
uvicorn app.main:app --reload

# 5. in another terminal, try it
python examples/client.py
```

Or with the Makefile: `make install`, `make dev`, `make demo`.

### Try it with curl

```bash
curl -s http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "What is 47 * 89, and how many words are in this sentence?"}'
```

Interactive API docs are auto-generated at **http://localhost:8000/docs**.

---

## API

| Method | Path      | Description                              |
|--------|-----------|------------------------------------------|
| GET    | `/health` | Liveness check                           |
| GET    | `/tools`  | List registered tool names              |
| POST   | `/chat`   | Send a message; returns answer + trace   |

**`POST /chat` request:**
```json
{ "message": "your question", "history": [] }
```

**Response:**
```json
{
  "answer": "…",
  "iterations": 2,
  "tool_calls": [
    { "tool": "calculator", "input": {"expression": "47 * 89"}, "output": "4183" }
  ]
}
```

---

## Built-in tools

| Tool               | What it does                                              |
|--------------------|----------------------------------------------------------|
| `calculator`       | Safe arithmetic via AST parsing (no `eval`, no code exec) |
| `current_datetime` | Current date/time, optional IANA timezone                |
| `text_stats`       | Word / character / sentence counts                       |

### Adding your own tool

```python
# in app/agent/tools.py
@register(
    name="reverse_string",
    description="Reverse the characters in a string.",
    input_schema={
        "type": "object",
        "properties": {"text": {"type": "string"}},
        "required": ["text"],
    },
)
def reverse_string(text: str) -> str:
    return text[::-1]
```

That's it — the agent can now use it.

---

## Testing

```bash
pytest -q
```

The tool functions are tested directly, and the agent loop is tested against a **fake async client** that scripts a `tool_use` turn followed by a final answer — so the full reasoning cycle is verified without spending API tokens.

---

## Roadmap (Stage 2)

- [ ] **Postgres** — persist conversations and tool-call history
- [ ] **Kafka** — offload long-running tool tasks to async workers
- [ ] **Docker Compose** — one command to run API + Postgres + Kafka
- [ ] Streaming responses (SSE)
- [ ] Per-conversation memory

---

## License

MIT
