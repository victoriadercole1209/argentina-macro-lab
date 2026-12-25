"""Exporta las tablas Gold (fct_*) a CSV para el dashboard.

El dashboard (Streamlit Cloud) no puede leer los Parquet gitignored
ni el warehouse.duckdb, asique exportamos las tablas finales a CSV
que sí se commitean al repo.
"""

from pathlib import Path
import duckdb


WAREHOUSE = "dbt_project/warehouse.duckdb"
OUT_DIR = Path("dashboard/data")

TABLES = {
    "fct_dolar_vs_inflacion": "ORDER BY mes, tipo_dolar",
    "fct_brecha_cambiaria": "ORDER BY mes",
    "fct_reservas": "ORDER BY fecha",
    "fct_riesgo_pais": "ORDER BY fecha",
    "fct_emae": "ORDER BY mes",
}


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(WAREHOUSE, read_only=True)
    for table, order_by in TABLES.items():
        out_path = OUT_DIR / f"{table}.csv"
        con.execute(
            f"COPY (SELECT * FROM main.{table} {order_by}) "
            f"TO '{out_path}' (HEADER, DELIMITER ',')"
        )
        n = con.execute(f"SELECT COUNT(*) FROM main.{table}").fetchone()[0]
        print(f"Exported {n} rows -> {out_path}")
    con.close()


if __name__ == "__main__":
    main()