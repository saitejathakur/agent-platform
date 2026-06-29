"""Minimal client that exercises the agent API.

Start the server first:
    uvicorn app.main:app --reload

Then run:
    python examples/client.py
"""
import httpx


def main() -> None:
    payload = {
        "message": "What is (15 * 12) + 30, and what's the current time in Tokyo?"
    }
    resp = httpx.post("http://localhost:8000/chat", json=payload, timeout=60)
    resp.raise_for_status()
    data = resp.json()

    print("Answer:\n" + data["answer"])
    print(f"\nModel turns: {data['iterations']}")
    if data["tool_calls"]:
        print("Tool calls:")
        for call in data["tool_calls"]:
            print(f"  - {call['tool']}({call['input']}) -> {call['output']}")


if __name__ == "__main__":
    main()
