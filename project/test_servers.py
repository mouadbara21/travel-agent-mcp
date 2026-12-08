"""Test the MCP servers WITHOUT any LLM: list tools and call some of them."""
import asyncio

from mcp_client import load_mcp_tools


async def main():
    tools = await load_mcp_tools()
    print(f"{len(tools)} tools discovered:")
    for t in tools:
        print(f"  - {t.name}: {t.description.splitlines()[0]}")

    by_name = {t.name: t for t in tools}
    print("\nestimate_budget ->",
          await by_name["estimate_budget"].ainvoke({"destination": "Barcelona", "days": 5}))
    print("\ncalculate ->",
          await by_name["calculate"].ainvoke({"expression": "180*5 + 250"}))
    print("\nconvert_currency ->",
          await by_name["convert_currency"].ainvoke(
              {"amount": 900, "from_currency": "USD", "to_currency": "MAD"}))
    print("\nget_weather_forecast ->",
          await by_name["get_weather_forecast"].ainvoke({"city": "Barcelona", "days": 3}))


asyncio.run(main())
