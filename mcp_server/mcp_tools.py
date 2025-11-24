# mcp_server/mcp_tools.py
from fastmcp import FastMCP
from mcp_server.api_client import (
    resolve_airport as _resolve_airport,
    get_flights as _get_flights,
    get_flight_status as _get_flight_status
)

mcp = FastMCP("FlightTracking")

@mcp.tool()
async def resolve_airport(city: str) -> dict:
    """Resolves a city name to airport information"""
    return await _resolve_airport(city)

@mcp.tool()
async def get_flights(code_type: str, code: str, direction: str,
                     from_local: str, to_local: str) -> dict:
    """Retrieves flights from/to an airport"""
    return await _get_flights(code_type, code, direction, from_local, to_local)

@mcp.tool()
async def get_flight_status(flight_number: str, date: str) -> dict:
    """Retrieves flight status"""
    return await _get_flight_status(flight_number, date)

if __name__ == "__main__":
    mcp.run()