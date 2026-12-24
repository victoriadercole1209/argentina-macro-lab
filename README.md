# Argentina Macro Lab

> **Did the dollar (official, blue, MEP and CCL) beat inflation in Argentina in recent years, and how much purchasing power was gained or lost by saving in each alternative?**

An Argentine macroeconomic data pipeline that combines **Data Engineering** (ingestion, modeling, quality and automation), **Analytics** (KPIs and visualization) and **Data Science / Business Analytics** (purchasing power simulator) to answer a concrete business question.

---

## 1. The question this project answers

In an economy with high inflation and multiple exchange rates, the decision "what should I save in?" has a real impact on people's wealth. This project aims to answer with data:

- Which type of dollar beat inflation in each period?
- How much purchasing power was gained or lost by saving in pesos vs. in each dollar?
- How did the exchange rate gap evolve and how does it relate to real returns?

The goal is not just to build a pipeline: it is to **enable a decision** with auditable data.

---

## 2. Architecture

```mermaid
flowchart LR
    A[Public APIs<br/>ArgentinaDatos · BCRA] --> B[Ingestion<br/>Python + requests]
    B --> C[Bronze<br/>Raw Parquet]
    C --> D[Silver<br/>dbt + DuckDB<br/>cleaning and validation]
    D --> E[Gold<br/>Star schema<br/>facts and dimensions]
    E --> F[Streamlit<br/>Dashboard + simulator]
    F --> G[End user]

    H[GitHub Actions<br/>daily cron] --> B
    H --> D
```

**Layers (Medallion architecture):**

- **Bronze:** raw snapshots from each API in Parquet, partitioned by source and run date. No transformations.
- **Silver:** dbt models that cast types, remove duplicates, apply *forward fill* for holidays and validate with data quality tests.
- **Gold:** star schema with dimensions (`dim_date`, `dim_fx_type`) and fact tables (`fct_fx_daily`, `fct_macro_daily`) ready for consumption.
- **Consumption:** interactive dashboard with KPIs and a purchasing power simulator.

---

## 3. Data sources

All sources are public, free and require no API key.

| Source | What it provides | Endpoint |
|---|---|---|
| **ArgentinaDatos** | Historical dollar quotes (official, blue, MEP, CCL) and monthly inflation | `https://api.argentinadatos.com/v1/cotizaciones/dolares`<br/>`https://api.argentinadatos.com/v1/finanzas/indices/inflacion` |
| **BCRA API** | International reserves (series ID 1) | `https://api.bcra.gob.ar/estadisticas/v4.0/Monetarias/1` |

---

## 4. Tech stack

| Layer | Tool | Why |
|---|---|---|
| Ingestion | Python + `requests` + `pandas` | Simple, reproducible, no heavy dependencies |
| Storage | DuckDB + Parquet | Local OLAP, zero infrastructure, very fast for this volume |
| Transformation | dbt | Lineage, tests, documentation and model versioning |
| Visualization | Streamlit + Plotly | Interactive dashboard without writing frontend |
| Automation | GitHub Actions | Daily cron, visible failures, no servers |
| Environment | Python 3.11 + venv | Reproducible on any machine |

---

## 5. Metrics and KPIs to be calculated

- **Monthly dollar variation** by type (official, blue, MEP, CCL).
- **Monthly inflation** (CPI).
- **Real return:** dollar variation − period inflation.
- **Exchange rate gap:** (parallel dollar / official dollar − 1) × 100.
- **Cumulative real return** by dollar type over a time window.
- **Purchasing power simulator:** amount invested + start date → current value in each alternative.

---

## 6. Roadmap

- [x] **Phase 0** — Define the business question and architecture (this README).
- [ ] **Phase 1** — Local environment, repo structure and `.gitignore`.
- [ ] **Phase 2** — Ingestion of ArgentinaDatos and BCRA into Bronze (Parquet).
- [ ] **Phase 3** — dbt + DuckDB modeling (Silver and Gold) with data quality tests.
- [ ] **Phase 4** — Automation with GitHub Actions (daily cron).
- [ ] **Phase 5** — Streamlit dashboard with KPIs and simulator.
- [ ] **Phase 6** — Final documentation, findings and public deployment.

---

## 7. How to run it locally

> _Section under construction — will be completed as phases progress._

```bash
# 1. Clone the repo
git clone https://github.com/victoriadercole1209/argentina-macro-lab.git
cd argentina-macro-lab

# 2. Create environment and install dependencies
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 3. Run ingestion
python ingestion/ingest.py

# 4. Run dbt models and tests
cd dbt_project && dbt build

# 5. Launch the dashboard
streamlit run dashboard/app.py
```

---

## 8. Repository structure

```
argentina-macro-lab/
├─ README.md
├─ requirements.txt
├─ config.yaml
├─ .gitignore
├─ ingestion/
│  └─ ingest.py              # API ingestion → Bronze (Parquet)
├─ dbt_project/
│  ├─ dbt_project.yml
│  ├─ profiles.yml
│  └─ models/
│     ├─ staging/            # Silver: cleaning and validation
│     ├─ marts/              # Gold: facts and dimensions
│     └─ schema.yml          # Data quality tests
├─ dashboard/
│  └─ app.py                 # Streamlit + Plotly
└─ .github/
   └─ workflows/
      └─ pipeline.yml        # Daily cron: ingestion + dbt build
```

---

## 9. Design decisions

- **DuckDB instead of a cloud warehouse:** data volume is small (daily and monthly series), DuckDB offers local OLAP with no cost or credentials, and the `.duckdb` file is versioned as a CI artifact.
- **dbt for transformations:** provides tests, lineage and automatic documentation, and makes business logic auditable in versioned SQL.
- **Idempotency in ingestion:** each run overwrites the Parquet file for its date, so re-running the pipeline never duplicates data.
- **Bronze/Silver/Gold separation:** allows reprocessing without hitting the APIs again and isolates data quality issues in the Silver layer.

---

## 10. Project status

🚧 **Under construction.** Phase 0 completed. Next milestone: Phase 1 (environment and structure).

---

## Author

**Victoria Dercole** — [@victoriadercole1209](https://github.com/victoriadercole1209)

Portfolio project focused on Data Engineering + Analytics applied to Argentine economic data.
