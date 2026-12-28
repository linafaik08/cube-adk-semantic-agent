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


def load(user_id: str, query: dict) -> dict:
    """Run a query as one user and return the full response."""
    return call_cube("load", create_token(user_id), query)


# The "sql" endpoint does not check hidden measures, so these tests use "load".
@pytest.mark.bigquery
@pytest.mark.parametrize("measure", ["profit", "profit_margin"])
@pytest.mark.parametrize("view", ["sales", "customers"])
@pytest.mark.parametrize(
    ("user_id", "allowed"),
    [
        ("finance_director", True),
        ("support_agent", False),
        ("france_manager", False),
        ("no_group", False),
    ],
)
def test_only_finance_sees_profit(user_id, allowed, view, measure):
    result = load(user_id, {"measures": [f"{view}.{measure}"]})
    if allowed:
        assert "error" not in result
    else:
        assert "hidden member" in result["error"]


@pytest.mark.bigquery
@pytest.mark.parametrize(
    ("user_id", "masked"),
    [("finance_director", True), ("france_manager", True), ("support_agent", False)],
)
def test_only_support_sees_emails(user_id, masked):
    query = {"dimensions": ["customers.customer_id", "customers.email"], "limit": 20}
    rows = load(user_id, query)["data"]
    assert len(rows) == 20
    for row in rows:
        assert (row["customers.email"] == "***") == masked
        assert masked or "@" in row["customers.email"]


@pytest.mark.bigquery
def test_filter_does_not_reveal_a_masked_email():
    query = {"dimensions": ["customers.customer_id", "customers.email"], "limit": 1}
    email = load("support_agent", query)["data"][0]["customers.email"]
    email_filter = {"member": "customers.email", "operator": "equals", "values": [email]}
    search = {"dimensions": ["customers.customer_id"], "filters": [email_filter]}
    assert load("support_agent", search)["data"]
    assert load("finance_director", search)["data"] == []


@pytest.mark.bigquery
def test_access_rules_apply_to_the_pre_aggregation():
    finance = load("finance_director", REVENUE_BY_COUNTRY)
    france = load("france_manager", REVENUE_BY_COUNTRY)
    assert finance["usedPreAggregations"] and france["usedPreAggregations"]
    assert len(finance["data"]) > 1
    assert [row["sales.country"] for row in france["data"]] == ["France"]
    assert "hidden member" in load("no_group", REVENUE_BY_COUNTRY)["error"]


@pytest.mark.bigquery
@pytest.mark.parametrize("view", ["sales", "customers"])
def test_country_manager_gets_only_french_rows(view):
    query = {"measures": [f"{view}.revenue"], "dimensions": [f"{view}.country"]}
    rows = load("france_manager", query)["data"]
    assert [row[f"{view}.country"] for row in rows] == ["France"]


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
