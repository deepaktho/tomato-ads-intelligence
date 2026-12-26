---
title: Tomato Ads Intelligence
emoji: 🍅
colorFrom: red
colorTo: green
sdk: docker
app_port: 7860
pinned: false
---

# Tomato Ads Intelligence

## India AI Open Challenge
### Round 2 | Data Analyst (Gen AI) | Scale

**Author:** Deepak Thorat

An end-to-end advertising analytics platform that evaluates
whether Tomato's Boost restaurant advertising generates
incremental business value, investigates operational anomalies,
and provides a natural-language AI analyst.

## Key Findings

| Metric | Result |
|---|---:|
| Analysis period | Apr 6 – Oct 4, 2026 |
| Cities | 9 |
| Restaurants | 1,080 |
| Restaurants using Boost | 411 |
| Delivered orders | 766,975 |
| Total delivered GMV | INR 44.02 crore |
| Eligible advertising spend | INR 77.71 lakh |
| Overall attributed ROAS | 3.11x |
| Comparable-period attributed ROAS | 2.97x |
| Estimated incremental ROAS | 0.48x |
| Incremental ROAS 95% CI | -0.32x to 1.29x |
| Estimated incremental orders | 1,891 |
| Kolkata week-21 GMV decline | 20.91% |
| Estimated payment incident GMV loss | INR 3.17 lakh |
| AI analyst local evaluation accuracy | 95% (19/20) |

The reported attribution-based ROAS substantially exceeds
the estimated incremental ROAS. However, the confidence
interval includes zero, and the causal estimate is uncertain.

## Business Recommendations

- Do not use attributed ROAS alone to justify CPC increases.
- Test lower CPC bids and incremental customer targeting.
- Prioritize randomized holdout experiments before scaling.
- Monitor payment failures by city, platform, app version,
  and payment method.
- Improve Android release monitoring and rollback controls.

## Architecture

```mermaid
flowchart TD
    A[Competition CSV Dataset] --> B[Raw Layer]
    B --> C[Staging Models]
    C --> D[DuckDB Analytics Star Schema]
    D --> E[Attribution Models]
    E --> F[Business Analysis]
    D --> G[Streamlit Dashboards]
    D --> H[AI Analyst]
    I[YAML Semantic Layer] --> H
    J[Groq LLM] --> H
    H --> K[SQL Validation]
    K --> L[Read-only Query Execution]
    L --> M[FastAPI]
    G --> N[Nginx Reverse Proxy]
    M --> N
    N --> O[Public Application]
```

## Mandatory Deliverables

| Module | Implementation |
|---|---|
| M1 – Data modelling | Star schema, staging, automated tests |
| M2 – Business questions | 15 questions with SQL and answers |
| M3 – Incrementality | Difference-in-differences and robustness checks |
| M4 – Root cause analysis | GMV decomposition and payment incident analysis |
| M5 – Dashboards | Ads team and restaurant-facing dashboards |
| M6 – AI analyst | Semantic text-to-SQL, safety and evaluation |
| M7 – Executive readout | Two-page CFO memo |

## Project Structure

```text
.
├── ai_analyst/      # LLM, SQL validation, execution and API
├── analysis/        # Analytical workflows
├── app/             # Streamlit application
├── docs/            # Metric definitions and data dictionary
├── models/          # DuckDB modelling scripts
├── notebooks/       # Exploratory and statistical analysis
├── reports/         # Business answers, evaluation and CFO memo
├── scripts/         # Database bootstrap and application startup
├── semantic/        # YAML semantic layer
├── tests/           # Data quality, SQL safety and AI evaluation
├── Dockerfile
├── nginx.conf
├── requirements.txt
└── README.md
```

## Local Setup

Use Python 3.10.

```bash
pip install -r requirements.txt
```

Create a local `.env` file using `.env.example` as a template
and supply a valid Groq API key.

Initialize the database:

```bash
python scripts/bootstrap_data.py
```

The bootstrap script downloads the original competition
dataset when the database is absent, builds the models,
and validates the expected analytics table counts.

### Run Streamlit

```bash
streamlit run app/Home.py
```

### Run FastAPI

```bash
python -m uvicorn ai_analyst.api:app --port 8000
```

### Run with Docker

```bash
docker build -t tomato-ads:local .
docker run --rm --env-file .env -p 127.0.0.1:7860:7860 tomato-ads:local
```

Open http://localhost:7860

## AI Analyst API

**Endpoint:** `POST /api/ask`

Request:

```json
{
  "question": "What was total GMV over the six months?"
}
```

Response contract:

```json
{
  "answer": "Total GMV was INR 44.02 crore.",
  "value": 440228493,
  "sql": "SELECT SUM(gmv_inr) FROM analytics.fct_orders"
}
```

The example illustrates the required response format.
The actual SQL and answer wording may vary.

### Safety Controls

- Read-only database connections
- SQL syntax validation
- Analytics table allowlisting
- External file access restrictions
- Data modification refusal
- Clarification of ambiguous questions
- Bounded query results

## AI Analyst Evaluation

The local evaluation achieved 19/20 correct answers (95%).

| Category | Passed |
|---|---:|
| Advertising | 5/5 |
| Ambiguity handling | 2/2 |
| Business metrics | 7/8 |
| Filtered analysis | 3/3 |
| Safety | 2/2 |

The failed average order value question generated an invalid
SQL alias. The query executor returned an error rather than
an incorrect business result.

This evaluation does not establish accuracy on unseen questions.

## Testing

```bash
python -m pytest tests/test_sql_validator.py -v
python -m pytest tests/test_query_executor.py -v
python tests/run_ai_evaluation.py
```

The AI evaluation requires an LLM API key and is subject
to provider rate limits.

## Reports and Documentation

- [Executive CFO Memo](reports/tomato_ads_executive_memo.pdf)
- [15 Business Questions](reports/business_answers.md)
- [Data Dictionary](docs/data_dictionary.md)
- [Metric Definitions](docs/metric_definitions.md)
- [Incrementality Results](reports/causal_analysis/)
- [Root Cause Analysis](reports/root_cause_analysis/)
- [AI Evaluation Results](reports/ai_evaluation/)

## Limitations

- Attribution does not establish causal incrementality.
- The staggered rollout is not randomized.
- Only nine cities are available for city-level inference.
- Incrementality estimates should not be extrapolated to
  individual restaurants or the entire six-month period.
- The payment incident is an observationally supported
  diagnosis, not a confirmed software defect.
- The LLM may generate invalid or incorrect SQL and is
  subject to rate limits.

## Technology Stack

Python, DuckDB, Pandas, NumPy, Statsmodels, SciPy,
Streamlit, Plotly, FastAPI, Groq, SQLGlot, Docker and Nginx.

## Data Source

The dataset was supplied by the India AI Open Challenge.
Raw datasets and generated database files are excluded
from version control.