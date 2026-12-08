"""finance-mcp : estimates the cost of a trip in USD."""
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("finance-mcp", port=8002, stateless_http=True)

# Average cost per person per day in USD (hotel + food + transport + visits)
DAILY_COST = {
    "barcelona": {"budget": 90, "mid": 180, "luxury": 400},
    "paris": {"budget": 110, "mid": 220, "luxury": 500},
    "marrakech": {"budget": 50, "mid": 100, "luxury": 250},
    "rome": {"budget": 95, "mid": 190, "luxury": 420},
}
DEFAULT_COST = {"budget": 80, "mid": 160, "luxury": 350}


@mcp.tool()
def estimate_budget(destination: str, days: int, travelers: int = 1,
                    style: str = "mid") -> dict:
    """Estimate the total travel cost in USD.
    style must be 'budget', 'mid' or 'luxury'. Use 'budget' to make a trip cheaper."""
    style = style.lower()
    if style not in ("budget", "mid", "luxury"):
        style = "mid"
    per_day = DAILY_COST.get(destination.strip().lower(), DEFAULT_COST)[style]
    total = per_day * days * travelers
    return {
        "destination": destination,
        "days": days,
        "travelers": travelers,
        "style": style,
        "cost_per_person_per_day_usd": per_day,
        "breakdown_usd": {
            "accommodation": round(total * 0.45),
            "food": round(total * 0.25),
            "local_transport": round(total * 0.10),
            "activities": round(total * 0.20),
        },
        "total_usd": total,
        "note": "Flights are not included.",
    }


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
