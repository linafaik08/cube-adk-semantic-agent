"""Compare each measure in Cube with SQL that a person wrote.

Start Cube first: docker compose --profile governed up -d
"""

import os
from pathlib import Path

import google.auth
import pytest
from google.cloud import bigquery

from shared.cube_client import call_cube, create_token

pytestmark = pytest.mark.bigquery

CREDENTIALS = Path(__file__).parents[1] / "credentials" / "cube" / "adc.json"

# This query filters the rows first. Cube filters inside each measure.
REFERENCE_SQL = """
WITH items AS (
  SELECT
    order_items.*,
    products.cost,
    products.category,
    IF(users.country = 'España', 'Spain', users.country) AS country,
    FORMAT_TIMESTAMP('%Y', order_items.created_at) AS year
  FROM thelook_frozen.order_items
  JOIN thelook_frozen.products ON products.id = order_items.product_id
  JOIN thelook_frozen.users ON users.id = order_items.user_id
),
valid AS (
  SELECT
    {column} AS name,
    SUM(sale_price) AS revenue,
    COUNT(DISTINCT order_id) AS order_count,
    SUM(sale_price) - SUM(cost) AS profit
  FROM items
  WHERE status IN ('Complete', 'Processing', 'Shipped')
  GROUP BY name
),
returns AS (
  SELECT {column} AS name, AVG(IF(status = 'Returned', 1, 0)) AS return_rate
  FROM items
  WHERE status IN ('Complete', 'Returned')
  GROUP BY name
)
SELECT
  *,
  revenue / order_count AS average_order_value,
  profit / revenue AS profit_margin
FROM valid
FULL JOIN returns USING (name)
"""

SALES_MEASURES = [
    "revenue",
    "order_count",
    "average_order_value",
    "profit",
    "profit_margin",
    "return_rate",
]
CUSTOMER_MEASURES = ["revenue", "order_count", "profit", "profit_margin"]


def run_reference_sql(column: str) -> dict:
    """Return the reference values for each value of the column."""
    credentials, _ = google.auth.load_credentials_from_file(
        CREDENTIALS, scopes=["https://www.googleapis.com/auth/cloud-platform"]
    )
    client = bigquery.Client(os.environ["GCP_PROJECT_ID"], credentials)
    rows = client.query_and_wait(REFERENCE_SQL.format(column=column))
    return {row["name"]: dict(row) for row in rows}


@pytest.mark.parametrize(
    ("view", "dimension", "column", "measures"),
    [
        ("sales", "country", "country", SALES_MEASURES),
        ("sales", "category", "category", SALES_MEASURES),
        ("sales", "created_at.year", "year", SALES_MEASURES),
        ("customers", "country", "country", CUSTOMER_MEASURES),
    ],
)
def test_cube_equals_reference_sql(view, dimension, column, measures):
    query = {
        "measures": [f"{view}.{measure}" for measure in measures],
        "dimensions": [f"{view}.{dimension}"],
    }
    rows = call_cube("load", create_token("finance_director"), query)["data"]
    reference = run_reference_sql(column)

    # Cube returns a year as a full date. The first four characters are the year.
    size = 4 if column == "year" else None
    assert {row[f"{view}.{dimension}"][:size] for row in rows} == set(reference)
    for row in rows:
        expected = reference[row[f"{view}.{dimension}"][:size]]
        for measure in measures:
            value = row[f"{view}.{measure}"]
            value = float(value) if value is not None else None
            assert value == pytest.approx(expected[measure]), (expected["name"], measure)


def test_best_customers_equal_reference_sql():
    query = {
        "measures": ["customers.revenue"],
        "dimensions": ["customers.customer_id"],
        "limit": 5,
    }
    rows = call_cube("load", create_token("finance_director"), query)["data"]
    reference = run_reference_sql("user_id")
    best = sorted((row["revenue"] or 0 for row in reference.values()), reverse=True)[:5]

    assert [float(row["customers.revenue"]) for row in rows] == pytest.approx(best)
    for row in rows:
        customer = reference[int(row["customers.customer_id"])]
        assert float(row["customers.revenue"]) == pytest.approx(customer["revenue"])
