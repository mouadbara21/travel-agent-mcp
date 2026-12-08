"""travel-search-mcp : gives attractions and activities for a destination."""
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("travel-search-mcp", port=8001, stateless_http=True)

# Small local "database" so the lab works even without internet.
DESTINATIONS = {
    "barcelona": {
        "outdoor": ["Park Guell", "Barceloneta beach", "Montjuic hill and castle",
                    "Walk on La Rambla", "Bunkers del Carmel viewpoint"],
        "indoor": ["Sagrada Familia", "Picasso Museum", "Casa Batllo",
                   "La Boqueria market", "Camp Nou museum"],
    },
    "paris": {
        "outdoor": ["Eiffel Tower", "Seine river cruise", "Montmartre walk",
                    "Luxembourg Gardens"],
        "indoor": ["Louvre Museum", "Musee d'Orsay", "Galeries Lafayette",
                   "Sainte-Chapelle"],
    },
    "marrakech": {
        "outdoor": ["Jemaa el-Fnaa square", "Majorelle Garden",
                    "Day trip to the Atlas mountains", "Menara gardens"],
        "indoor": ["Bahia Palace", "Ben Youssef Madrasa", "Hammam experience",
                   "Souks of the medina"],
    },
    "rome": {
        "outdoor": ["Colosseum and Roman Forum", "Trevi Fountain",
                    "Piazza Navona", "Trastevere walk"],
        "indoor": ["Vatican Museums", "Sistine Chapel", "Pantheon",
                   "Borghese Gallery"],
    },
}


@mcp.tool()
def search_destination(destination: str) -> dict:
    """Return tourist attractions and activities for a destination city.
    Activities are split into 'outdoor' and 'indoor' so the agent can
    adapt the plan to the weather."""
    key = destination.strip().lower()
    if key in DESTINATIONS:
        return {"destination": destination, **DESTINATIONS[key]}
    return {
        "destination": destination,
        "note": "City not in the local database, generic ideas returned.",
        "outdoor": ["Old town walking tour", "Main park", "City viewpoint"],
        "indoor": ["National museum", "Local food market", "Cooking class"],
    }


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
