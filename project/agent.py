"""The coordinator agent: LLM + tools discovered from the MCP servers."""
import asyncio
import sys
import time

from langchain.agents import create_agent

from llm import get_llm
from mcp_client import load_mcp_tools

SYSTEM_PROMPT = """You are a travel planning agent.
You can search destinations, estimate budgets, check the weather,
convert currencies and do exact calculations. Use tools when needed.

Rules:
1. Always call search_destination to get real attractions.
2. Always call estimate_budget to get the cost. Use travelers=1 unless the
   user gives another number. If the user gives a maximum budget, choose the
   style ('budget', 'mid', 'luxury') that fits.
3. Call get_weather_forecast when the plan has outdoor activities.
   Put outdoor activities on dry days and indoor activities on rainy days.
4. If the user mentions EUR, MAD or any currency other than USD, you MUST call
   convert_currency on the total. Never convert money yourself.
5. Call calculate whenever you add or multiply numbers. Never guess a sum.
6. Never ask the user a question. If a detail is missing, choose a sensible
   default and always write the complete plan.

Write the final answer in this format:
- A day-by-day itinerary with exactly the number of days requested
- The budget breakdown
- A short weather note
- The very last line, exactly: TOTAL_COST_USD: <number>
"""


def to_text(content) -> str:
    """Tool results / messages can be a string or a list of blocks."""
    if isinstance(content, str):
        return content
    return "\n".join(b.get("text", "") for b in content if isinstance(b, dict))


def extract_steps(messages) -> list[dict]:
    """Exercise 1: list every tool call (name, arguments, result)."""
    results = {m.tool_call_id: to_text(m.content)
               for m in messages if m.type == "tool"}
    steps = []
    for m in messages:
        if m.type == "ai":
            for call in m.tool_calls:
                steps.append({"tool": call["name"], "args": call["args"],
                              "result": results.get(call["id"], "")})
    return steps


def describe(message) -> list[str]:
    """Short human-readable text for one new message (live progress)."""
    if message.type == "ai" and message.tool_calls:
        return [f"Calling tool {c['name']}({c['args']})" for c in message.tool_calls]
    if message.type == "ai":
        return ["Final answer written"]
    if message.type == "tool":
        return [f"Got result from {message.name}"]
    return []


async def build_agent():
    tools = await load_mcp_tools()  # discovered at runtime from the servers
    return create_agent(get_llm(), tools, system_prompt=SYSTEM_PROMPT)


async def _stream(agent, messages, notify):
    """Run the agent step by step and report each new message."""
    seen = len(messages)
    state = None
    async for state in agent.astream({"messages": messages}, stream_mode="values"):
        new_messages = state["messages"][seen:]
        seen = len(state["messages"])
        for m in new_messages:
            for text in describe(m):
                notify(text)
    return state["messages"]


async def run_travel_agent(user_request: str, agent=None, on_event=None) -> dict:
    agent = agent or await build_agent()
    notify = on_event or (lambda text: None)
    notify("The LLM is reading the request and choosing tools...")
    messages = await _stream(
        agent, [{"role": "user", "content": user_request}], notify)

    # Small models sometimes stop with an EMPTY final answer: ask once more.
    if not to_text(messages[-1].content).strip():
        notify("Empty answer: asking the model to write the plan")
        messages = await _stream(agent, messages + [{
            "role": "user",
            "content": "Now write the final travel plan using the tool results "
                       "above. Follow the required format."}], notify)

    return {"output": to_text(messages[-1].content),
            "steps": extract_steps(messages)}


if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or \
        "Plan a 5-day trip to Barcelona with an estimated budget and suggested activities."
    start = time.time()
    answer = asyncio.run(run_travel_agent(
        question, on_event=lambda t: print(f"[{time.time() - start:5.0f}s] {t}")))
    print("\n" + answer["output"])
    print(f"\nDone in {time.time() - start:.0f} s")
