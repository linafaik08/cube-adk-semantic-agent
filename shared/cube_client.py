"""Create tokens and send queries to Cube."""

import os
import time
from datetime import datetime, timedelta, timezone

import httpx
import jwt
from dotenv import load_dotenv

load_dotenv()

CUBE_API_URL = os.getenv("CUBE_API_URL", "http://localhost:4000/cubejs-api/v1")

# The demo has no login page. These users replace a real identity provider.
USERS = {
    "finance_director": {"groups": ["finance"], "userAttributes": {}},
    "france_manager": {
        "groups": ["country_manager"],
        "userAttributes": {"country": "France"},
    },
    "no_group": {"groups": [], "userAttributes": {}},
}


def create_token(user_id: str) -> str:
    """Create a signed token for one user.

    Cube reads the token to find the groups and the country of the user.
    """
    # A short life decreases the risk if a person steals the token.
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=5)
    payload = {"cubeCloud": USERS[user_id], "exp": expires_at}
    return jwt.encode(payload, os.environ["CUBEJS_API_SECRET"], algorithm="HS256")


def call_cube(endpoint: str, token: str, query: dict | None = None) -> dict:
    """Send one request to Cube and return the JSON response.

    Cube returns "Continue wait" when a query is not complete.
    The function then sends the same request again, for 60 seconds maximum.
    """
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        response = httpx.request(
            "POST" if query else "GET",
            f"{CUBE_API_URL}/{endpoint}",
            headers={"Authorization": token},
            json={"query": query} if query else None,
            timeout=30,
        )
        result = response.json()
        if result.get("error") != "Continue wait":
            return result
    return {"error": "Cube did not answer in 60 seconds."}
