"""Connects LangChain to our 5 MCP servers and loads their tools."""
from langchain_mcp_adapters.client import MultiServerMCPClient

MCP_SERVERS = {
    "travel-search-mcp": {"url": "http://localhost:8001/mcp", "transport": "streamable_http"},
    "finance-mcp":       {"url": "http://localhost:8002/mcp", "transport": "streamable_http"},
    "weather-mcp":       {"url": "http://localhost:8003/mcp", "transport": "streamable_http"},
    "currency-mcp":      {"url": "http://localhost:8004/mcp", "transport": "streamable_http"},
    "calculator-mcp":    {"url": "http://localhost:8005/mcp", "transport": "streamable_http"},
}


async def load_mcp_tools():
    """Ask every MCP server which tools it offers (dynamic discovery)."""
    client = MultiServerMCPClient(MCP_SERVERS)
    return await client.get_tools()
