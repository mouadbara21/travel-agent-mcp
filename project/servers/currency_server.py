"""currency-mcp : converts money between currencies (free API, no key)."""
import httpx
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("currency-mcp", port=8004, stateless_http=True)

RATES_URL = "https://open.er-api.com/v6/latest/{base}"
# Backup rates (1 USD = x) used only if the API cannot be reached.
BACKUP_FROM_USD = {"USD": 1.0, "EUR": 0.92, "MAD": 9.9, "GBP": 0.79, "JPY": 150.0}


@mcp.tool()
def convert_currency(amount: float, from_currency: str, to_currency: str) -> dict:
    """Convert an amount of money from one currency to another.
    Use ISO codes like USD, EUR, MAD, GBP."""
    src, dst = from_currency.upper(), to_currency.upper()
    try:
        data = httpx.get(RATES_URL.format(base=src), timeout=10).json()
        rate = data["rates"][dst]
        source = "open.er-api.com (live)"
    except Exception:
        if src not in BACKUP_FROM_USD or dst not in BACKUP_FROM_USD:
            return {"error": f"Cannot convert {src} to {dst} right now."}
        rate = BACKUP_FROM_USD[dst] / BACKUP_FROM_USD[src]
        source = "backup rates (approximate)"
    return {
        "amount": amount, "from": src, "to": dst,
        "rate": round(rate, 4),
        "converted_amount": round(amount * rate, 2),
        "source": source,
    }


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
