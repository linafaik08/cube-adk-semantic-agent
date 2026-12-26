"""Access tests. Start Cube first: docker compose --profile governed up -d"""

import json
import os
from pathlib import Path

import jwt
import pytest
import yaml

from shared.cube_client import USERS, call_cube, create_token

REVENUE_BY_COUNTRY = {"measures": ["sales.revenue"], "dimensions": ["sales.country"]}
VIEWS = Path(__file__).parents[1] / "cube" / "model" / "views"


def get_sql(user_id: str) -> str:
    """Return the SQL that Cube creates, with its parameters."""
    result = call_cube("sql", create_token(user_id), REVENUE_BY_COUNTRY)
    return json.dumps(result)


def test_finance_sees_all_countries():
    sql = get_sql("finance_director")
    assert "order_items" in sql
    assert "France" not in sql


def test_country_manager_sees_only_france():
    sql = get_sql("france_manager")
    assert "WHERE" in sql
    assert "France" in sql


def test_user_without_group_gets_no_data():
    result = call_cube("sql", create_token("no_group"), REVENUE_BY_COUNTRY)
    # Cube returns an error, or it adds a condition that is always false.
    assert "error" in result or "1 = 0" in json.dumps(result)


@pytest.mark.parametrize("token", ["", "not-a-token"])
def test_bad_token_is_refused(token):
    assert "error" in call_cube("sql", token, REVENUE_BY_COUNTRY)


def test_token_with_wrong_secret_is_refused():
    payload = {"cubeCloud": USERS["finance_director"]}
    token = jwt.encode(payload, "wrong-secret-wrong-secret-wrong-secret", algorithm="HS256")
    assert "error" in call_cube("sql", token, REVENUE_BY_COUNTRY)


def test_expired_token_is_refused():
    payload = jwt.decode(
        create_token("finance_director"), options={"verify_signature": False}
    )
    token = jwt.encode({**payload, "exp": 1}, os.environ["CUBEJS_API_SECRET"], algorithm="HS256")
    assert "error" in call_cube("sql", token, REVENUE_BY_COUNTRY)


@pytest.mark.parametrize("path", sorted(VIEWS.glob("*.yml")), ids=lambda path: path.stem)
def test_each_view_has_an_access_policy(path):
    for view in yaml.safe_load(path.read_text())["views"]:
        assert view.get("access_policy"), f"{view['name']} is open to all users"
