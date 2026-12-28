# Governance

This page tells who can see which data, and where the rules are.

## Who can see what

| User | Group | Rows | Profit and margin | Customer email |
|---|---|---|---|---|
| `finance_director` | `finance` | All countries | Visible | Masked |
| `support_agent` | `support` | All countries | Refused | Visible |
| `france_manager` | `country_manager` | France only | Refused | Masked |
| `no_group` | none | None | Refused | Refused |

The rules are in the `access_policy` section of each file in `cube/model/views`.
Cube applies them to each query. The agent cannot change them.

**The `/v1/sql` endpoint is different.** It returns the SQL text, not the data.
In Cube v1.8.47, it also returns the SQL of a hidden measure, such as profit.
A user can thus read the formula, but `/v1/load` refuses to return the values.

## Refused or masked

Each view has two lists for each group:

- **`member_level` gives full access.** The user sees the real values.
- **`member_masking` gives masked access.** The user sees `***`, not the email.
- **A member in no list is refused.** Cube returns an error.

**Always group customers by `customer_id`, not by email only.** There are two reasons:

- **A masked email is the same for all customers.** Cube merges them into one row.
- **Some customers have the same real email.** In one test, the agent grouped by email
  for the support user. It merged different customers and gave a wrong "best customer".

The `ai_context` text of the `customers` view now gives this rule to the agent.
It is an instruction, not a protection, so the model can still ignore it.

A filter does not reveal a masked email. Cube compares the filter with `***`.

The emails in TheLook are synthetic. With real data, remember that the agent sends
its query results to the model provider. This includes the emails that support sees.

## The access rules apply to the pre-aggregation

A pre-aggregation is a small summary that Cube calculates in advance.
`daily_revenue` contains the revenue for each day, country and category.
Cube uses it for a query such as "revenue by country", and does not query BigQuery.
The France manager still gets France only. A test checks this rule.

The refresh worker builds the summary after the first start.
Until then, these queries return "No pre-aggregation partitions were built yet".
Wait about one minute, then try again.

## The agent must tell the user about the limits

Cube adds the access filter to the SQL, but its response does not tell about it.
In our first test, the France manager asked for the revenue by country.
The agent gave the revenue of France and wrote "Explicit filters applied: None".
The number was correct, but a reader could think that it was the company total.

**The solution is an access note.** Each tool returns the data and a short text:

> Results are limited to France. Profit data and customer emails are hidden.

The function `describe_access` in `shared/cube_client.py` writes this note.
It reads the user from the session, so the model cannot change it.
The agent instruction tells the model to repeat the limit in its answer.

**Know the difference between the note and the rule:**

- **The access policy protects the data.** Cube applies it to each query.
- **The access note only informs the user.** The model can forget to repeat it.

If you change an access policy, change `describe_access` too.
The two texts are separate, and Cube does not compare them.

## Rules for the data

- **Spain has two names in the source.** A few customers have the country `España`.
  The `users` cube changes this value to `Spain`. Without this rule, a manager
  for Spain does not see these customers.
- **Some orders have a date in the future.** TheLook contains synthetic data.
  Use a fixed end date when you compare periods.
- **Revenue does not include cancelled and returned items.** The number of orders,
  the average order value and the profit use the same rule.
- **The return rate uses delivered items only.** It divides the returned items by
  the items with the status `Complete` or `Returned`.
