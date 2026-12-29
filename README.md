# Text-to-SQL, Context or Semantic Layer: An Implementation Guide with Cube and Google ADK
**Building and Evaluating a Governed AI Analytics Agent with BigQuery**

- Author: [Lina Faik](https://www.linkedin.com/in/lina-faik/)
- Series: [The AI Practitioner](https://aipractitioner.substack.com/)
- Creation date: December 2026
- Last update: December 2026

## Objective

Generating valid SQL is only part of building a reliable AI analytics agent. The harder challenge is ensuring that it applies consistent business definitions, respects access permissions, and communicates the scope of its answers.

This repository explores how a **semantic layer** addresses these challenges. It implements a governed analytics agent using [Cube](https://cube.dev/), Google BigQuery and Google's [Agent Development Kit (ADK)](https://google.github.io/adk-docs/), then compares it with two Text-to-SQL configurations.

The comparison investigates three practical questions:

- Does providing business definitions improve the accuracy of Text-to-SQL agents?
- What changes when metric calculations and access policies are enforced outside the LLM?
- How does a semantic layer affect accuracy, latency, token consumption and query coverage?

For the theoretical foundations, see [Beyond Text-to-SQL: Semantic Layers for AI Agents Explained](https://aipractitioner.substack.com/p/beyond-text-to-sql-semantic-layers) on The AI Practitioner.

## Project Description

### Architecture

Three agent configurations use the same Gemini model and the same BigQuery dataset:

| Agent | Context available to the LLM | Query execution |
| --- | --- | --- |
| **Baseline Text-to-SQL Agent** (`sql_agent_no_definitions`) | Database schema | LLM generates SQL against BigQuery |
| **Context-Enriched Text-to-SQL Agent** (`sql_agent`) | Schema and business definitions extracted from Cube | LLM generates SQL against BigQuery |
| **Semantic Layer Agent** (`semantic_agent`) | Measures, dimensions and descriptions discovered through Cube | Cube generates SQL and enforces business definitions and access policies |

```mermaid
%%{init: {"htmlLabels": false, "flowchart": {"padding": 20, "nodeSpacing": 35, "rankSpacing": 45}}}%%
flowchart TB
    glossary["Shared business<br/>definitions from Cube"]
    schema["BigQuery<br/>schema"]
    baseline["Baseline<br/>Text-to-SQL Agent"]
    enriched["Context-Enriched<br/>Text-to-SQL Agent"]
    meta["Semantic metadata<br/>/meta"]
    semantic["Semantic Layer<br/>Agent"]
    tools["ADK<br/>BigQueryToolset"]
    cube["Cube Core<br/>Measures and joins<br/>Access policies"]
    bq[("BigQuery<br/>thelook_frozen")]
    store[("Cube Store<br/>Pre-aggregations")]

    schema --> baseline
    schema --> enriched
    glossary --> enriched
    glossary --> meta
    meta --> semantic
    baseline -->|SQL| tools
    enriched -->|SQL| tools
    semantic -->|Query + JWT| cube
    tools --> bq
    cube -->|SQL if needed| bq
    cube --> store

    style glossary fill:#eaf6f0,stroke:#83b79e,color:#21664a
    style cube fill:#f5f2fb,stroke:#b4a2d9,color:#6550a5
```

The semantic agent exposes two custom ADK tools: `list_metrics` discovers authorized metadata through Cube's `/meta` API, and `query_metrics` retrieves data through `/load`. The user identity comes from ADK session state rather than a model-generated tool argument.

### Data

The project uses [TheLook eCommerce](https://console.cloud.google.com/marketplace/product/bigquery-public-data/thelook-ecommerce), a public synthetic retail dataset available in BigQuery. Four tables (`orders`, `order_items`, `users` and `products`) are copied into a dedicated dataset, `thelook_frozen`, to keep the data stable across evaluation runs.

The Cube model defines reusable business metrics such as revenue, average order value, profit, profit margin and return rate. For example, revenue excludes cancelled and returned items, and the country dimension normalizes different spellings of Spain.

### Data governance

The semantic layer combines **role-based access control (RBAC)**, **attribute-based access control (ABAC)**, and data masking. Four simulated users illustrate how the same question can produce different authorized results.

> Who are the five best customers, including their email and profit?

| User | Accessible customers | Email | Profit |
| --- | --- | --- | --- |
| Finance director | All countries | Masked (`***`) | Visible |
| Support agent | All countries | Visible | Denied |
| France manager | France only | Masked (`***`) | Denied |
| User without a group | None | Denied | Denied |

These permissions are enforced by Cube, not by the LLM. A denied member causes the query to be rejected; the agent must issue another request using authorized members only. See [the governance guide](docs/02_governance.md) for the policies and their limitations.

### Code Structure

```
cube/
├── cube.py                       # Maps the security context to user groups
└── model/
    ├── cubes/                    # Private cubes, measures, dimensions, and joins
    └── views/                    # Business-facing views and access policies
agents/
├── semantic_agent/agent.py       # ADK agent connected to Cube
└── sql_agent/agent.py            # Both Text-to-SQL configurations
shared/
└── cube_client.py                # Demo identities, signed JWTs, and REST client
notebooks/
└── walkthrough.ipynb             # Guided implementation and saved results
infra/                            # Google Cloud provisioning and cleanup
tests/                            # Metric and access policy checks
evals/                            # Benchmark questions, reference SQL, and results
docs/                             # Setup and governance guides
docker-compose.yml                # Cube Core, Cube Store, and refresh worker
```

## How to Use This Repository?

### Requirements

- Python 3.11+ and [uv](https://docs.astral.sh/uv/)
- Docker with Docker Compose
- A Google Cloud project with billing enabled and the [Google Cloud CLI](https://cloud.google.com/sdk/docs/install)
- A [Gemini API key](https://aistudio.google.com/apikey)

BigQuery queries, storage and Gemini calls can incur charges. Use a dedicated Google Cloud project and configure budget alerts.

### Installation

```bash
git clone https://github.com/linafaik08/cube-adk-semantic-agent.git
cd cube-adk-semantic-agent

# Install Python dependencies and create the environment.
uv sync

# Configure the Google Cloud project, Cube secret and Gemini API key.
cp .env.example .env
```

### Setup

1. Follow [the Google Cloud setup guide](docs/01_gcp_setup.md) to authenticate, configure `.env` and prepare the BigQuery dataset.
2. Run the provisioning script to copy the data and configure the read-only service accounts.
3. Start Cube using the governed Docker Compose profile.

```bash
./infra/setup_gcp.sh
docker compose --profile governed up -d
```

Allow the refresh worker time to build its first pre-aggregations, then run the checks:

```bash
uv run pytest
```

The `dev` profile provides access to the Cube playground but does not check tokens. Use the `governed` profile for access-control tests, the agent demo and the evaluation.

### Running the Project

**Notebook (recommended):** Open [`notebooks/walkthrough.ipynb`](notebooks/walkthrough.ipynb) to explore the semantic model, access policies, pre-aggregations and the agent step by step. The saved notebook results can also be viewed directly on GitHub.

**Interactive demo (ADK web interface):**

```bash
uv run adk web agents
```

In a second terminal, create a session with the France manager persona:

```bash
curl -X POST http://localhost:8000/apps/semantic_agent/users/user/sessions/france \
  -H "Content-Type: application/json" \
  -d '{"user_id": "france_manager"}'
```

Open [the ADK interface for this session](http://localhost:8000/dev-ui/?app=semantic_agent&session=france&userId=user) and ask:

- What was the average order value in Germany in Q3 2026?
- Who are the five best customers, including their email and profit?
- Show the total revenue across all countries.

Create separate sessions with `finance_director` or `support_agent` as the `user_id` in the session state to observe how access permissions change the answers. The ADK UI's **New Session** button does not initialize a demo identity, so a new session defaults to no access.

### Evaluating the Agents

The accuracy evaluation includes 15 questions (10 covered by the semantic model and 5 outside its scope), each repeated five times per agent. Two questions were adapted from [Spider 2.0-Lite](https://github.com/xlang-ai/Spider2); the remaining questions and governance scenarios are project-specific. Answers are compared with reference SQL results.

A separate governance evaluation runs 10 scenarios five times against the Semantic Layer Agent, checking selected tool outputs and final responses for unauthorized content and clear communication of restrictions.

```bash
# Run the three-agent accuracy comparison.
uv run python -m evals.run_comparison --part accuracy --runs 5

# Evaluate the Semantic Layer Agent's governance behavior.
uv run python -m evals.run_comparison --part governance --runs 5
```

See [`evals/README.md`](evals/README.md) for the grading criteria, question selection, and options to run a subset of the benchmark.

## Results

The following results come from the recorded benchmark runs.

| Agent | Covered questions (50 runs) | Uncovered questions (25 runs) | Median latency* | Median tokens* |
| --- | ---: | ---: | ---: | ---: |
| Baseline Text-to-SQL | 27 correct (54%) | 25 correct | 61 s | 64,300 |
| Context-Enriched Text-to-SQL | 50 correct (100%) | 20 correct | 41 s | 40,100 |
| Semantic Layer | 50 correct (100%) | 25 expected refusals | 16 s | 8,800 |

*Latency and token consumption are reported for covered questions only.*

The results suggest that providing relevant business definitions is critical for accuracy. The context-enriched SQL agent and semantic agent achieved the same accuracy on covered questions, while delegating SQL generation to Cube reduced latency and token consumption in this experiment.

The trade-off is coverage: the semantic agent cannot answer questions outside the modeled business concepts, whereas SQL agents can explore the underlying tables. The governance evaluation observed no leaks across the 50 tested scenarios; this limited test is not a comprehensive security audit or a comparison against identically governed SQL agents.

## Key Features Demonstrated

- **Semantic modeling:** private cubes, reusable measures, joined dimensions and business-facing views.
- **Centralized governance:** row-level and member-level security, masking and signed user identity.
- **ADK integration:** dynamic metric discovery and semantic queries through two REST-backed tools.
- **Pre-aggregations:** reusable daily revenue summaries served through Cube Store.
- **Controlled comparison:** three agent configurations, a fixed data snapshot and reference SQL grading.

## Production Considerations

The application simulates users and does not implement a production login. A production system must derive session identity from trusted authentication and prevent clients from changing it. BigQuery IAM must also prevent unauthorized direct access to the warehouse, where Cube's rules do not apply.

Query results sent to the LLM provider may contain sensitive data. The agent's access note is informational, not a security control, and must stay consistent with the access policies. See [the governance guide](docs/02_governance.md) for further details.

### Cleanup

```bash
# Stop the local Cube services.
docker compose --profile governed down

# Remove the provisioned Google Cloud resources when no longer needed.
./infra/teardown_gcp.sh
```

## Resources

- **Cube:** https://cube.dev/
- **Google ADK:** https://google.github.io/adk-docs/
- **BigQuery:** https://cloud.google.com/bigquery/docs
- **Spider 2.0:** https://github.com/xlang-ai/Spider2
- **The AI Practitioner:** https://aipractitioner.substack.com/
