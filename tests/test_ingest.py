"""Unit tests for the ingestion module."""

import logging
from pathlib import Path

import pandas as pd

from ingestion import ingest


def test_save_parquet_is_idempotent(tmp_path):
    """Running the same date twice overwrites the file instead of duplicating."""
    df1 = pd.DataFrame({"fecha": ["2024-01-01"], "valor": [1.0]})
    df2 = pd.DataFrame({"fecha": ["2024-01-01", "2024-01-02"], "valor": [2.0, 3.0]})

    out1 = ingest.save_parquet(df1, tmp_path / "dolares", "2026-12-25")
    out2 = ingest.save_parquet(df2, tmp_path / "dolares", "2026-12-25")

    assert out1 == out2
    assert out1.exists()
    files = list((tmp_path / "dolares").glob("*.parquet"))
    assert len(files) == 1
    loaded = pd.read_parquet(out1)
    assert len(loaded) == 2


def test_config_has_required_sources():
    """config.yaml must define all three data sources."""
    cfg = ingest.load_config()
    assert "sources" in cfg
    for name in ("argentinadatos", "bcra", "datos_gob_ar"):
        assert name in cfg["sources"]


def test_ingest_argentinadatos_dolares_mocked(monkeypatch, tmp_path):
    """Ingestion builds a valid Parquet from mocked API data."""
    fake_data = [
        {"casa": "blue", "compra": 1000.0, "venta": 1010.0, "fecha": "2026-12-24"},
        {"casa": "oficial", "compra": 900.0, "venta": 950.0, "fecha": "2026-12-24"},
    ]
    monkeypatch.setattr(
        ingest, "fetch_json", lambda url, timeout=30: fake_data
    )
    cfg = {
        "paths": {"bronze_dir": str(tmp_path)},
        "sources": {
            "argentinadatos": {
                "base_url": "https://example.com",
                "endpoints": {"dolares": "/dolares"},
                "timeout_seconds": 5,
            }
        },
    }
    logger = logging.getLogger("test")
    out = ingest.ingest_argentinadatos_dolares(cfg, "2026-12-25", logger)

    assert Path(out).exists()
    df = pd.read_parquet(out)
    assert len(df) == 2
    assert "casa" in df.columns
    assert "venta" in df.columns