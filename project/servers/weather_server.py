"""weather-mcp : weather forecast using the free Open-Meteo API (no API key)."""
import httpx
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("weather-mcp", port=8003, stateless_http=True)

GEO_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"


@mcp.tool()
def get_weather_forecast(city: str, days: int = 5) -> dict:
    """Return the daily weather forecast (max/min temperature in C and rain
    probability in %) for the next `days` days (1 to 16) in a city.
    Use it to choose between outdoor and indoor activities."""
    days = max(1, min(days, 16))
    try:
        geo = httpx.get(GEO_URL, params={"name": city, "count": 1}, timeout=10).json()
        if not geo.get("results"):
            return {"error": f"City '{city}' not found."}
        place = geo["results"][0]
        data = httpx.get(FORECAST_URL, params={
            "latitude": place["latitude"],
            "longitude": place["longitude"],
            "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max",
            "forecast_days": days,
            "timezone": "auto",
        }, timeout=10).json()["daily"]
    except Exception as exc:  # no internet, API down, ...
        return {"city": city, "error": f"Weather service unavailable: {exc}",
                "advice": "Plan a mix of indoor and outdoor activities."}

    forecast = []
    for i, date in enumerate(data["time"]):
        rain = data["precipitation_probability_max"][i] or 0
        forecast.append({
            "date": date,
            "max_c": data["temperature_2m_max"][i],
            "min_c": data["temperature_2m_min"][i],
            "rain_probability_pct": rain,
            "suggestion": "indoor" if rain >= 50 else "outdoor",
        })
    return {"city": place["name"], "country": place.get("country"), "forecast": forecast}


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
