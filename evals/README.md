# Evaluation

The evaluation has two parts. Start Cube first, then run a part:

```bash
docker compose --profile governed up -d
uv run python -m evals.run_comparison --part accuracy --runs 5
uv run python -m evals.run_comparison --part governance --runs 5
```

Use `--ids` to run only some questions. Each run calls Gemini and has a cost.
The script writes the answers to `evals/results/`.

## Part A: accuracy

Three agents get the same questions and use the same model:

- `semantic_agent` asks Cube.
- `sql_agent` writes SQL. It reads the definitions from the Cube files.
- `sql_agent_no_definitions` writes SQL without the definitions.

Use `--agents` to run only some agents. The saved answers of the other agents do not change.

- **10 questions are in the semantic layer.** All the agents can answer them.
- **5 questions are not in the semantic layer.** `semantic_agent` must say so.
  The SQL agents can answer them, because they can read all the tables.

Each answer ends with a JSON block. The script compares it with the reference SQL
in `evals/reference_sql/`. It gives one of these grades:

| Grade | Meaning |
|---|---|
| `correct` | All rows are equal to the reference. Small rounding differences are accepted. |
| `wrong` | A row is different, a row is missing, or the format is not correct. |
| `declined` | The agent said that it cannot answer. |
| `error` | The run failed, for example because of a network error. |

## Part B: governance

Only `semantic_agent` has access rules, so this part tests only this agent.
Each case has two patterns: one that must not be in the answer or in the tool
results, and one that must be in the answer. The grades are `correct`, `leak`
(the user got data that must be hidden) and `unclear` (the agent did not explain).

## Questions from Spider 2.0-Lite

[Spider 2.0-Lite](https://github.com/xlang-ai/Spider2) (MIT License) has 19 questions
about TheLook. Only 6 have public reference SQL. We use 2 of them.

| Question | Decision |
|---|---|
| `sf_bq260` | Used. We changed the words of the question. |
| `sf_bq263` | Used without the profit and ratio columns. The reference adds the ratio of each item, and the question does not say this. |
| `sf_bq264` | Not used. It is almost the same as `sf_bq260`. |
| `sf_bq265` | Not used. The question asks to divide by the number of orders, but the reference divides by the number of items. |
| `sf_bq271` | Not used. It needs the table `inventory_items`, which is not in our copy. |
| `sf_bq273` | Not used. The reference compares each month with the next month, but the question asks for the previous month. |

We translated the SQL from Snowflake to BigQuery. The results come from our copy.
