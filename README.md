# Argentina Macro Lab

[![Daily pipeline](https://github.com/victoriadercole1209/argentina-macro-lab/actions/workflows/pipeline.yml/badge.svg)](https://github.com/victoriadercole1209/argentina-macro-lab/actions/workflows/pipeline.yml)
[![Python 3.11](https://img.shields.io/badge/python-3.11-blue.svg)](https://www.python.org/)
[![dbt](https://img.shields.io/badge/dbt-1.10-orange.svg)](https://www.getdbt.com/)
[![DuckDB](https://img.shields.io/badge/DuckDB-1.1-yellow.svg)](https://duckdb.org/)
[![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://argentina-macro-lab.streamlit.app)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

> **Did the dollar (official, blue, MEP and CCL) beat inflation in Argentina in recent years, and how much purchasing power was gained or lost by saving in each alternative?**

An Argentine macroeconomic data pipeline that combines **Data Engineering** (ingestion, modeling, quality and automation), **Analytics** (KPIs and visualization) and **Data Science / Business Analytics** (purchasing power simulator) to answer a concrete business question.

## 🔗 Live Demo

👉 **[Open the live dashboard](https://argentina-macro-lab.streamlit.app)**

Interactive dashboard featuring:
- KPIs for dollar vs. inflation by exchange rate type
- Monthly real return chart (did the dollar beat inflation?)
- **Purchasing power simulator** with macro context (country risk & EMAE at start vs. latest)
- Cross-indicator correlation matrix (monthly)
- BCRA international reserves (daily, USD millions)
- Country risk (EMBI+ Argentina, basis points)
- EMAE — Monthly Economic Activity Estimator (INDEC)
- Historical exchange rate gap (blue, MEP, CCL vs. official)

---

## 1. The question this project answers

In an economy with high inflation and multiple exchange rates, the decision "what should I save in?" has a real impact on people's wealth. This project aims to answer with data:

- Which type of dollar beat inflation in each period?
- How much purchasing power was gained or lost by saving in pesos vs. in each dollar?
- How did the exchange rate gap evolve and how does it relate to real returns?
- How did BCRA international reserves and country risk evolve alongside FX and inflation?
- How did economic activity (EMAE) evolve during these periods?

The goal is not just to build a pipeline: it is to **enable a decision** with auditable data.

---

## 2. Architecture

```mermaid
flowchart LR
    A[Public APIs<br/>ArgentinaDatos · BCRA · datos.gob.ar] --> B[Ingestion<br/>Python + requests]
    B --> C[Bronze<br/>Raw Parquet]
    C --> D[Silver<br/>dbt + DuckDB]
    D --> E[Gold<br/>Star schema<br/>facts and dimensions]
    E --> F[Streamlit<br/>Dashboard + simulator]
    F --> G[End user]

    H[GitHub Actions<br/>daily cron + pytest] --> B
    H --> D
    H --> F
```

- **Bronze:** raw Parquet snapshots by source and run date.
- **Silver:** dbt models that cast types, remove duplicates and validate with data quality tests.
- **Gold:** fact tables ready for consumption (`fct_dolar_vs_inflacion`, `fct_brecha_cambiaria`, `fct_reservas`, `fct_riesgo_pais`, `fct_emae`).
- **Consumption:** Streamlit dashboard with KPIs, reserves, country risk, EMAE, correlation matrix and a purchasing power simulator.

---

## 3. Data sources

| Source | What it provides | Endpoint |
|---|---|---|
| **ArgentinaDatos** | Historical dollar quotes, monthly inflation, country risk | `api.argentinadatos.com/v1/...` |
| **BCRA API** | International reserves (series ID 1) | `api.bcra.gob.ar/estadisticas/v4.0/Monetarias/1` |
| **datos.gob.ar (INDEC)** | EMAE — Monthly Economic Activity Estimator | `apis.datos.gob.ar/series/api/series/?ids=143.3_NO_PR_2004_A_21` |

---

## 4. Tech stack

| Layer | Tool | Why |
|---|---|---|
| Ingestion | Python + `requests` + `pandas` | Simple, reproducible |
| Storage | DuckDB + Parquet | Local OLAP, zero infrastructure |
| Transformation | dbt | Lineage, tests, documentation |
| Visualization | Streamlit + Plotly | Interactive dashboard |
| Automation | GitHub Actions | Daily cron, visible failures |
| Testing | pytest | Unit tests for ingestion and idempotency |
| Container | Docker | Portable deploy alternative |
| Environment | Python 3.11 + venv | Reproducible on any machine |

---

## 5. Metrics and KPIs calculated

- **Monthly dollar variation** by type (official, blue, MEP, CCL).
- **Monthly inflation** (CPI).
- **Real return:** dollar variation − period inflation.
- **Exchange rate gap:** (parallel dollar / official dollar − 1) × 100.
- **BCRA international reserves:** daily series in USD millions.
- **Country risk:** EMBI+ Argentina in basis points.
- **EMAE:** Monthly Economic Activity Estimator (INDEC).
- **Cross-indicator correlations:** monthly correlation matrix across dollar, inflation, FX gap, reserves, country risk and EMAE.
- **Purchasing power simulator:** amount invested + start date → current value in each alternative, with macro context (risk & EMAE at start vs. latest).

---

## 6. Key Findings

With 651 monthly records (4 exchange rates × ~163 months since 2011), 192 monthly gap observations, 7,774 daily country risk observations, 1,000 daily BCRA reserve observations and 272 monthly EMAE observations:

- **November 2026:** inflation was 1.50%. All four dollar types beat it: blue (+3.87%, real +2.37%), CCL (+5.15%, real +3.65%), MEP (+5.01%, real +3.51%) and official (+2.83%, real +1.33%).
- **October 2026:** inflation was 2.20%. Blue dollar rose only +0.36% (real return −1.84%), while CCL barely matched it (−0.27% real). Saving in blue that month lost purchasing power against inflation.
- **Simulator (Jan 2024 → Nov 2026):** cumulative inflation was **204.4%**. $100,000 invested in Jan 2024 had the following real returns: **Pesos −67.2%**, **Blue −53.8%**, **CCL −52.8%**, **MEP −53.8%**, **Official −37.7%**. In purchasing power, $100,000 of Jan 2024 equals **$32,850** today.
- **Latest month (December 2026):** real return is `NULL` until INDEC publishes CPI the following month — handled gracefully by the pipeline and shown as `NaN` in the dashboard.
- **EMAE source limitation:** the official datos.gob.ar EMAE series `143.3_NO_PR_2004_A_21` currently ends in **August 2026**. The dashboard shows this clearly and will update automatically when the source publishes newer months.
- **Cross-indicator correlations:** monthly changes (MoM) are used to avoid spurious correlation from trends; the common window is shown with its `n`.

---

## 7. Roadmap

- [x] **Phase 0** — Define the business question and architecture.
- [x] **Phase 1** — Local environment, repo structure and `.gitignore`.
- [x] **Phase 2** — Ingestion of ArgentinaDatos and BCRA into Bronze (Parquet).
- [x] **Phase 3** — dbt + DuckDB modeling (Silver and Gold) with data quality tests.
- [x] **Phase 4** — Automation with GitHub Actions (daily cron).
- [x] **Phase 5** — Streamlit dashboard with KPIs and simulator.
- [x] **Phase 6** — Final documentation, findings and public deployment.
- [x] **Phase 7** — Add BCRA reserves chart and MIT license.
- [x] **Phase 8** — Add country risk (EMBI+) and EMAE indicators.
- [x] **Phase 9** — Add Dockerfile for portable deployment.
- [x] **Phase 10** — Add unit tests (pytest), correlation matrix and CI badges.

---

## 8. How to run it locally

```bash
git clone https://github.com/victoriadercole1209/argentina-macro-lab.git
cd argentina-macro-lab

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python -m pytest -v
python ingestion/ingest.py
cd dbt_project && dbt build --profiles-dir . && cd ..
python scripts/export_dashboard_data.py
streamlit run dashboard/app.py
```

## 8b. Docker

```bash
docker build -t argentina-macro-lab .
docker run -p 8501:8501 argentina-macro-lab
# Open http://localhost:8501
```

---

## 9. Repository structure

```
argentina-macro-lab/
├─ README.md
├─ LICENSE
├─ Dockerfile
├─ .dockerignore
├─ requirements.txt
├─ config.yaml
├─ .gitignore
├─ ingestion/
│  ├─ __init__.py
│  └─ ingest.py
├─ tests/
│  └─ test_ingest.py
├─ dbt_project/
│  ├─ dbt_project.yml
│  ├─ profiles.yml
│  └─ models/
│     ├─ staging/
│     │  ├─ stg_dolares.sql
│     │  ├─ stg_inflacion.sql
│     │  ├─ stg_reservas.sql
│     │  ├─ stg_riesgo_pais.sql
│     │  └─ stg_emae.sql
│     ├─ marts/
│     │  ├─ fct_dolar_vs_inflacion.sql
│     │  ├─ fct_brecha_cambiaria.sql
│     │  ├─ fct_reservas.sql
│     │  ├─ fct_riesgo_pais.sql
│     │  └─ fct_emae.sql
│     └─ schema.yml
├─ scripts/
│  └─ export_dashboard_data.py
├─ dashboard/
│  ├─ app.py
│  └─ data/
└─ .github/
   └─ workflows/
      └─ pipeline.yml
```

---

## 10. Design decisions

- **DuckDB instead of a cloud warehouse:** small volume, no cost, no credentials.
- **dbt for transformations:** tests, lineage and documentation in versioned SQL.
- **Idempotency:** each run overwrites the Parquet for its date (covered by pytest).
- **Bronze/Silver/Gold separation:** reprocess without hitting APIs, isolate data quality issues.
- **CSV export for dashboard:** Streamlit Cloud cannot read gitignored Parquet/DuckDB; CI exports Gold tables to CSV and commits them back (`[skip ci]`).
- **Dockerfile:** portable deploy alternative — works on any container host.
- **pytest in CI:** ingestion logic and idempotency are tested on every workflow run.
- **Staging deduplication:** daily Parquet snapshots are deduplicated in dbt staging with `filename=true` and `row_number() over (partition by ... order by filename desc)`, so local reruns never duplicate rows.
- **Staging deduplication:** daily Parquet snapshots are deduplicated in dbt staging with `filename=true` and `row_number() over (partition by ... order by filename desc)`, so local reruns never duplicate rows.

---

## 11. Project status

✅ **Completed end-to-end.** All phases (0–10) done: ingestion, dbt modeling with tests, unit tests, daily automation, public dashboard with reserves, country risk, EMAE and correlations, Docker and documentation.

---

## License

This project is licensed under the [MIT License](LICENSE).

---

## Author

**Victoria Dercole** — [@victoriadercole1209](https://github.com/victoriadercole1209)

Portfolio project focused on Data Engineering + Analytics applied to Argentine economic data.
