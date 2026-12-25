# Argentina Macro Lab

> **Did the dollar (official, blue, MEP and CCL) beat inflation in Argentina in recent years, and how much purchasing power was gained or lost by saving in each alternative?**

An Argentine macroeconomic data pipeline that combines **Data Engineering** (ingestion, modeling, quality and automation), **Analytics** (KPIs and visualization) and **Data Science / Business Analytics** (purchasing power simulator) to answer a concrete business question.

## 🔗 Live Demo

👉 **[Open the live dashboard](https://argentina-macro-lab.streamlit.app)**

Interactive dashboard featuring:
- KPIs for dollar vs. inflation by exchange rate type
- Monthly real return chart (did the dollar beat inflation?)
- **Purchasing power simulator** ("how much would I have today if I invested $X in date Y?")
- BCRA international reserves (daily, USD millions)
- Historical exchange rate gap (blue, MEP, CCL vs. official)

---

## 1. The question this project answers

In an economy with high inflation and multiple exchange rates, the decision "what should I save in?" has a real impact on people's wealth. This project aims to answer with data:

- Which type of dollar beat inflation in each period?
- How much purchasing power was gained or lost by saving in pesos vs. in each dollar?
- How did the exchange rate gap evolve and how does it relate to real returns?
- How did BCRA international reserves evolve alongside FX and inflation?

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
    H --> F
```

**Layers (Medallion architecture):**

- **Bronze:** raw snapshots from each API in Parquet, partitioned by source and run date. No transformations.
- **Silver:** dbt models that cast types, remove duplicates, apply *forward fill* for holidays and validate with data quality tests.
- **Gold:** star schema with dimensions and fact tables (`fct_dolar_vs_inflacion`, `fct_brecha_cambiaria`, `fct_reservas`) ready for consumption.
- **Consumption:** interactive dashboard with KPIs, reserves chart and a purchasing power simulator.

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

## 5. Metrics and KPIs calculated

- **Monthly dollar variation** by type (official, blue, MEP, CCL).
- **Monthly inflation** (CPI).
- **Real return:** dollar variation − period inflation.
- **Exchange rate gap:** (parallel dollar / official dollar − 1) × 100.
- **Cumulative real return** by dollar type over a time window.
- **BCRA international reserves:** daily series in USD millions.
- **Purchasing power simulator:** amount invested + start date → current value in each alternative.

---

## 6. Key Findings

With 651 monthly records (4 exchange rates × ~163 months since 2011), 193 monthly gap observations and daily BCRA reserves:

- **November 2026:** inflation was 1.50%. All four dollar types beat it: blue (+3.87%, real +2.37%), CCL (+5.15%, real +3.65%), MEP (+5.01%, real +3.51%) and official (+2.83%, real +1.33%).
- **October 2026:** inflation was 2.20%. Blue dollar rose only +0.36% (real return −1.84%), while CCL barely matched it (−0.27% real). Saving in blue that month lost purchasing power against inflation.
- **Latest month (December 2026):** real return is `NULL` until INDEC publishes CPI the following month — handled gracefully by the pipeline and shown as `NaN` in the dashboard.
- **Exchange rate gap and reserves:** the dashboard tracks blue/official, MEP/official and CCL/official gaps monthly since 2011 alongside daily BCRA reserves.

---

## 7. Roadmap

- [x] **Phase 0** — Define the business question and architecture (this README).
- [x] **Phase 1** — Local environment, repo structure and `.gitignore`.
- [x] **Phase 2** — Ingestion of ArgentinaDatos and BCRA into Bronze (Parquet).
- [x] **Phase 3** — dbt + DuckDB modeling (Silver and Gold) with data quality tests.
- [x] **Phase 4** — Automation with GitHub Actions (daily cron).
- [x] **Phase 5** — Streamlit dashboard with KPIs and simulator.
- [x] **Phase 6** — Final documentation, findings and public deployment.
- [x] **Phase 7** — Add BCRA reserves chart and MIT license.

---

## 8. How to run it locally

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
cd dbt_project && dbt build --profiles-dir . && cd ..

# 5. Export dashboard data (CSVs)
python scripts/export_dashboard_data.py

# 6. Launch the dashboard
streamlit run dashboard/app.py
```

---

## 9. Repository structure

```
argentina-macro-lab/
├─ README.md
├─ LICENSE
├─ requirements.txt
├─ config.yaml
├─ .gitignore
├─ ingestion/
│  └─ ingest.py                  # API ingestion → Bronze (Parquet)
├─ dbt_project/
│  ├─ dbt_project.yml
│  ├─ profiles.yml
│  └─ models/
│     ├─ staging/                # Silver: cleaning and validation
│     │  ├─ stg_dolares.sql
│     │  ├─ stg_inflacion.sql
│     │  └─ stg_reservas.sql
│     ├─ marts/                  # Gold: facts and dimensions
│     │  ├─ fct_dolar_vs_inflacion.sql
│     │  ├─ fct_brecha_cambiaria.sql
│     │  └─ fct_reservas.sql
│     └─ schema.yml              # Data quality tests
├─ scripts/
│  └─ export_dashboard_data.py   # Export Gold tables → CSV for dashboard
├─ dashboard/
│  ├─ app.py                     # Streamlit + Plotly
│  └─ data/                      # Auto-generated CSVs (committed by CI)
└─ .github/
   └─ workflows/
      └─ pipeline.yml            # Daily cron: ingest + dbt + export + commit
```

---

## 10. Design decisions

- **DuckDB instead of a cloud warehouse:** data volume is small (daily and monthly series), DuckDB offers local OLAP with no cost or credentials, and the `.duckdb` file is versioned as a CI artifact.
- **dbt for transformations:** provides tests, lineage and automatic documentation, and makes business logic auditable in versioned SQL.
- **Idempotency in ingestion:** each run overwrites the Parquet file for its date, so re-running the pipeline never duplicates data.
- **Bronze/Silver/Gold separation:** allows reprocessing without hitting the APIs again and isolates data quality issues in the Silver layer.
- **CSV export for dashboard:** Streamlit Cloud cannot read gitignored Parquet/DuckDB files, so the CI workflow exports Gold tables to CSV and commits them back (`[skip ci]`) — keeping the dashboard always up to date without manual intervention.

---

## 11. Project status

✅ **Completed end-to-end.** All phases (0–7) done: ingestion, dbt modeling with tests, daily automation, public dashboard with BCRA reserves and documentation.

---

## License

This project is licensed under the [MIT License](LICENSE).

---

## Author

**Victoria Dercole** — [@victoriadercole1209](https://github.com/victoriadercole1209)

Portfolio project focused on Data Engineering + Analytics applied to Argentine economic data.