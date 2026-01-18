import os
import httpx
from pydantic import BaseModel
from mcp.server.fastmcp import FastMCP
from dotenv import load_dotenv

load_dotenv()

mcp = FastMCP("Bike System MCP")
BASE_URL = "http://localhost:8080/api/ride"

class CreateRideInput(BaseModel):
    ride_id: str
    user_id: int
    km: float

@mcp.tool()
async def create_ride(input: CreateRideInput) -> dict:
    """Create a ride via MCP protocol"""
    token = os.environ.get("TOKEN", "")
    if not token:
        return {"result": "Set TOKEN env var (Keycloak access token with scope ride:write)."}

    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.post(
            f"{BASE_URL}/create_ride",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "ride_id": input.ride_id,
                "user_id": input.user_id,
                "distance_km": input.km
            }
        )
        return {"result": str(resp.json())}

class FinishRideInput(BaseModel):
    ride_id: str
    user_id: int
    km: float
    simulate_error: bool = False

@mcp.tool()
async def finish_ride(input: FinishRideInput) -> dict:
    """Finish a ride via MCP protocol"""
    token = os.environ.get("TOKEN", "")
    if not token:
        return {"result": "Set TOKEN env var (Keycloak access token with scope ride:write)."}

    async with httpx.AsyncClient(timeout=10) as client:
        r = await client.post(
            f"{BASE_URL}/finish_ride",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "ride_id": input.ride_id,
                "user_id": input.user_id,
                "distance_km": input.km,
                "simulate_error": input.simulate_error,
            },
        )
        return {"result": str(r.json())}

if __name__ == "__main__":
    mcp.run()
