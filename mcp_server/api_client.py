# mcp_server/api_client.py
import httpx
import os
from dotenv import load_dotenv

load_dotenv()

AERODATABOX_BASE_URL = "https://prod.api.market/api/v1/aedbx/aerodatabox"
AERODATABOX_API_KEY = os.getenv("AERODATABOX_API_KEY")
print(f"API Key loaded: {AERODATABOX_API_KEY[:10]}..." if AERODATABOX_API_KEY else "API Key is None!")
async def resolve_airport(city: str) -> dict:
    """Resolves a city name to airport information"""
    if not AERODATABOX_API_KEY:
        return {"error": "API key not configured"}

    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"{AERODATABOX_BASE_URL}/airports/search/term",
            params={"q": city, "limit": 1},
            headers={"x-api-market-key": AERODATABOX_API_KEY}
        )
        try:
            response.raise_for_status()
        except httpx.HTTPStatusError as e:
            return {"error": str(e)}
        
        data = response.json()
        
        if not data.get("items"):
            return {"error": f"Airport is not found: {city}"}
        
        airport = data["items"][0]
        return {
            "iata": airport.get("iata"),
            "icao": airport.get("icao"),
            "name": airport.get("name"),
            "city": airport.get("municipalityName"),
            "country": airport.get("countryCode")
        }

async def get_flights(code_type: str, code: str, direction: str,
                     from_local: str, to_local: str) -> dict:
    """Retrieves flights from/to an airport"""
    if not AERODATABOX_API_KEY:
        return {"error": "API key not configured"}

    if direction not in ["departures", "arrivals"]:
        return {"error": "Direction must be either 'departures' or 'arrivals'"}

    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"{AERODATABOX_BASE_URL}/flights/airports/{code_type}/{code}/{from_local}/{to_local}",
            headers={"x-api-market-key": AERODATABOX_API_KEY}
        )
        try:
            response.raise_for_status()
        except httpx.HTTPStatusError as e:
            return {"error": str(e)}
        
        data = response.json()
        
        if not data.get(direction):
            return {"error": f"No {direction} found for airport code: {code}"}
        return {direction: data[direction]}

async def get_flight_status(flight_number: str, date: str) -> dict:
    """Retrieves flight status by number and date"""
    if not AERODATABOX_API_KEY:
        return {"error": "API key not configured"}

    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"{AERODATABOX_BASE_URL}/flights/number/{flight_number}/{date}",
            headers={"x-api-market-key": AERODATABOX_API_KEY}
        )
        try:
            response.raise_for_status()
        except httpx.HTTPStatusError as e:
            return {"error": str(e)}
        
        data = response.json()
        
        if not data:
            return {"error": f"There's no flight for: {flight_number} on {date}"}
        return {"status": data}