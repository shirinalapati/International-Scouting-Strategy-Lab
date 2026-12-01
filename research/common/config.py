"""Project paths and configuration loading."""

from __future__ import annotations

import tomllib
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = ROOT / "config" / "project.toml"

DATA = ROOT / "data"
RAW = DATA / "raw"            # cached source responses (never committed)
INTERIM = DATA / "interim"    # parsed but unvalidated tables (never committed)
PROCESSED = DATA / "processed"  # analytical datasets
SAMPLE = DATA / "sample"      # small committed examples of each schema
REPORTS = ROOT / "reports"
FIGURES = REPORTS / "figures"
APP_DATA = ROOT / "app" / "public" / "data"

for _p in (RAW, INTERIM, PROCESSED, SAMPLE, FIGURES):
    _p.mkdir(parents=True, exist_ok=True)


@lru_cache(maxsize=1)
def load_config() -> dict:
    with CONFIG_PATH.open("rb") as fh:
        return tomllib.load(fh)
