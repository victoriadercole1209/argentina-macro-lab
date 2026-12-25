"""
Argentina Macro Lab — Ingesta de datos (capa Bronze).

Trae datos de APIs públicas (ArgentinaDatos, BCRA) y los guarda
como Parquet en data/bronze/<fuente>/<tabla>/<fecha>.parquet.

- Reintentos con backoff exponencial (tenacity)
- Logging estructurado
- Idempotencia: el archivo del dia se sobrescribe al re-ejecutar
"""

import logging
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import requests
import yaml
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)


# ---------- Configuracion y logging ----------

def load_config() -> dict:
    with open("config.yaml", "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def setup_logging(config: dict) -> logging.Logger:
    logging.basicConfig(
        level=config["logging"]["level"],
        format=config["logging"]["format"],
    )
    return logging.getLogger("ingest")


# ---------- HTTP con reintentos ----------

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    retry=retry_if_exception_type((requests.RequestException, ValueError)),
    reraise=True,
)
def fetch_json(url: str, timeout: int = 30):
    response = requests.get(url, timeout=timeout)
    response.raise_for_status()
    return response.json()


# ---------- Persistencia ----------

def save_parquet(df: pd.DataFrame, out_dir: Path, run_date: str) -> Path:
    """Guarda df como Parquet, particionado por fecha de corrida.

    Idempotente: re-ejecutar el mismo dia sobrescribe el archivo.
    """
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{run_date}.parquet"
    df.to_parquet(out_path, index=False)
    return out_path


# ---------- Ingesta por fuente ----------

def ingest_argentinadatos_dolares(config, run_date, logger) -> Path:
    src = config["sources"]["argentinadatos"]
    url = f"{src['base_url']}{src['endpoints']['dolares']}"
    logger.info("Fetching ArgentinaDatos dolares: %s", url)
    data = fetch_json(url, timeout=src["timeout_seconds"])
    df = pd.DataFrame(data)
    out_dir = Path(config["paths"]["bronze_dir"]) / "argentinadatos" / "dolares"
    out_path = save_parquet(df, out_dir, run_date)
    logger.info("Saved %d rows -> %s", len(df), out_path)
    return out_path


def ingest_argentinadatos_inflacion(config, run_date, logger) -> Path:
    src = config["sources"]["argentinadatos"]
    url = f"{src['base_url']}{src['endpoints']['inflacion']}"
    logger.info("Fetching ArgentinaDatos inflacion: %s", url)
    data = fetch_json(url, timeout=src["timeout_seconds"])
    df = pd.DataFrame(data)
    out_dir = Path(config["paths"]["bronze_dir"]) / "argentinadatos" / "inflacion"
    out_path = save_parquet(df, out_dir, run_date)
    logger.info("Saved %d rows -> %s", len(df), out_path)
    return out_path


def ingest_bcra_reservas(config, run_date, logger) -> Path:
    src = config["sources"]["bcra"]
    series_id = src["series"]["reservas_id"]
    hasta = date.today()
    desde = hasta - timedelta(days=365 * 5)  # ultimos 5 anios
    url = (
        f"{src['base_url']}{src['endpoints']['reservas']}"
        f"?Desde={desde.isoformat()}&Hasta={hasta.isoformat()}"
    )
    logger.info("Fetching BCRA reservas: %s", url)
    payload = fetch_json(url, timeout=src["timeout_seconds"])
    results = payload.get("results") or []
    if not results:
        raise ValueError("BCRA returned no results")
    detalle = results[0].get("detalle") or []
    df = pd.DataFrame(detalle)
    df["series_id"] = series_id
    out_dir = Path(config["paths"]["bronze_dir"]) / "bcra" / "reservas"
    out_path = save_parquet(df, out_dir, run_date)
    logger.info("Saved %d rows -> %s", len(df), out_path)
    return out_path


# ---------- Orquestacion ----------

def main():
    config = load_config()
    logger = setup_logging(config)
    run_date = date.today().isoformat()
    logger.info("=== Start ingestion run %s ===", run_date)

    results = {}
    for name, fn in [
        ("argentinadatos_dolares", ingest_argentinadatos_dolares),
        ("argentinadatos_inflacion", ingest_argentinadatos_inflacion),
        ("bcra_reservas", ingest_bcra_reservas),
    ]:
        try:
            results[name] = str(fn(config, run_date, logger))
        except Exception as exc:
            logger.error("FAILED %s: %s", name, exc)
            results[name] = f"ERROR: {exc}"

    logger.info("=== End ingestion run %s ===", run_date)
    for name, res in results.items():
        logger.info("  %s -> %s", name, res)

    if any(v.startswith("ERROR") for v in results.values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()