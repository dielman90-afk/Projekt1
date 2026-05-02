from __future__ import annotations
from pathlib import Path
import yaml


def load_strategies(path: str | Path = "config/strategies.yaml") -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)["strategies"]


def load_watchlist(path: str | Path = "config/watchlist.yaml") -> list[dict]:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)["items"]
