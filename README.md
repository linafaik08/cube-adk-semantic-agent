# A Governed Semantic Layer with Cube, BigQuery and Google ADK

- Author: [Lina Faik](https://www.linkedin.com/in/lina-faik/)
- Series: [The AI Practitioner](https://aipractitioner.substack.com/)
- Creation date: December 2026

## Objective

Two teams calculate the revenue. One team includes cancelled orders, the other does not.
The two numbers are different. An AI agent that writes its own SQL can add a third number.

This repo shows a solution: a **semantic layer**. You write each definition and each access
rule one time, in [Cube](https://cube.dev). An AI agent then asks Cube for "revenue by country".
Cube writes the SQL, applies the access rules and returns the result.

**One question, four answers.** Four users ask the agent: *"Who are our 5 best customers, with
their email and their profit?"*

| User | Customers | Email | Profit |
|---|---|---|---|
| Finance director | All countries | `***` | Visible |
| Support agent | All countries | Visible | Refused |
| France manager | France only | `***` | Refused |
| User without a group | Refused | Refused | Refused |

The access rules are in Cube, not in the prompt. A user cannot change them with a message.

## How it works

```mermaid
flowchart TB
    user["User"] --> session["ADK session<br/>contains the user identity"]

    subgraph adk["Google ADK agents"]
        semantic["semantic_agent<br/>selects measures"]
        sqlagent["sql_agent<br/>writes its own SQL"]
    end

    subgraph cube["Cube Core (Docker)"]
        auth["Check the token<br/>and find the group"]
        policy["Access rules<br/>rows, columns, masks"]
        model["Definitions<br/>views and cubes"]
        store[("Cube Store<br/>daily summary")]
    end

    bigquery[("BigQuery<br/>thelook_frozen")]

    session --> semantic
    session --> sqlagent
    semantic -->|"question + signed token"| auth
    auth --> policy --> model
    model -->|"summary available"| store
    model -->|"generated SQL"| bigquery
    bigquery -->|"refresh worker"| store
    sqlagent -->|"SQL, no Cube rules"| bigquery
```

1. The session contains the user identity. The model cannot see or change it.
2. The tool creates a signed token with the group and the country of the user.
3. The model selects measures and dimensions, for example `sales.revenue` by `sales.country`.
4. Cube checks the token, applies the access rules and writes the SQL.
5. The agent gives the result and tells the user about the limits.

`sql_agent` is only for comparison. It has the same definitions, but it writes its own SQL.

## Cube words

| Word | Meaning | Example |
|---|---|---|
| Cube | The description of one table | `order_items` |
| Measure | A number that Cube calculates | `revenue` |
| Dimension | A property to group or filter the data | `country` |
| View | The measures and dimensions that users can query | `sales`, `customers` |
| Access policy | Who can see which rows and columns | France only |
| Pre-aggregation | A summary that Cube calculates in advance | revenue for each day |

## Where to find each part

Read the files in this order:

| Step | File | Content |
|---|---|---|
| 1 | [`cube/model/cubes/order_items.yml`](cube/model/cubes/order_items.yml) | The definitions: revenue, profit, return rate |
| 2 | [`cube/model/views/customers.yml`](cube/model/views/customers.yml) | The access rules for each group |
| 3 | [`cube/cube.py`](cube/cube.py) | How Cube reads the groups from the token |
| 4 | [`shared/cube_client.py`](shared/cube_client.py) | The demo users, the token and the call to Cube |
| 5 | [`agents/semantic_agent/agent.py`](agents/semantic_agent/agent.py) | The agent and its two tools |
| 6 | [`agents/sql_agent/agent.py`](agents/sql_agent/agent.py) | The agent for comparison |

Other folders: `infra/` creates the Google Cloud resources, `tests/` checks the numbers and
the access rules, and `evals/` compares the agents.

The notebook [`notebooks/walkthrough.ipynb`](notebooks/walkthrough.ipynb) shows the main code and
its results, in the order of the article. You can read it on GitHub without an installation.

## Results

We asked 15 questions to three agents, 5 times each. The semantic layer contains the data for
10 questions. The table shows the number of correct answers.

| Agent | In the semantic layer (10) | Not in the semantic layer (5) |
|---|---|---|
| `semantic_agent` | 50 of 50 | Declined 25 of 25, as expected |
| `sql_agent`, with the definitions from Cube | 50 of 50 | 20 of 25 |
| `sql_agent_no_definitions` | 27 of 50 | 25 of 25 |

- **Accuracy:** the definitions make the difference, not the method. Without them, the SQL is
  valid, but the agent uses other rules. For example, it counts cancelled orders.
- **A definition can cause an error:** the 5 wrong answers of `sql_agent` are for one question.
  It used the date of the item from the definitions. The reference uses the date of the order.
- **Cost:** for the 10 questions in the semantic layer, `semantic_agent` used a median of 16 seconds
  and 8,800 tokens. `sql_agent` used 41 seconds and 40,100 tokens. Without the definitions, the
  SQL agent used 61 seconds and 64,300 tokens.
- **Governance:** 10 access cases, 5 times each, gave no leak. This is a small test, not a proof.

## Quick start

You need Docker, [uv](https://docs.astral.sh/uv/), a Google Cloud project and a Gemini API key.

1. Set up Google Cloud and the `.env` file: [`docs/01_gcp_setup.md`](docs/01_gcp_setup.md).
   Also set `GOOGLE_API_KEY` in `.env`.
2. Start Cube and run the tests. Wait about one minute after the first start.

   ```bash
   uv sync
   docker compose --profile governed up -d
   uv run pytest
   ```

3. Start the agents.

   ```bash
   uv run adk web agents
   ```

4. In a second terminal, create a session for one user. The demo has no login page.

   ```bash
   curl -X POST localhost:8000/apps/semantic_agent/users/user/sessions/france \
     -H "Content-Type: application/json" -d '{"user_id": "france_manager"}'
   ```

5. Open <http://localhost:8000/dev-ui/?app=semantic_agent&session=france&userId=user>
   and ask a question. The other users are in `shared/cube_client.py`.
   Do not use the "New Session" button. It creates a session without a user,
   and the agent then has no access to the data.

To stop Cube: `docker compose --profile governed down`.

## Limits

- **The demo does not check who you are.** You select a user without a password. The demo
  shows that a message cannot change the access rules. In production, use a real login.
- **Cube does not protect BigQuery.** A person with direct access to BigQuery does not use
  the Cube rules. Control this access with Google Cloud permissions.
- **Cube answers only what is in the model.** For other questions, the agent says that it
  cannot answer.
- **Your numbers can be different.** Your copy of the public dataset can be more recent.

## More information

- [Governance: users, masks and access rules](docs/02_governance.md)
- [Notebook: the main code and its results](notebooks/walkthrough.ipynb)
- [Evaluation: questions, grades and commands](evals/README.md)
