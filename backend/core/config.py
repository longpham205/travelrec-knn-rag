"""Đọc backend/configs/default.yaml; các khoá trong `paths` được đổi thành Path tuyệt đối."""

from pathlib import Path

import yaml
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG = ROOT / "backend" / "configs" / "default.yaml"


def load_config(path: Path | None = None) -> dict:
    load_dotenv(ROOT / ".env")
    with open(path or DEFAULT_CONFIG, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    cfg["paths"] = {name: ROOT / p for name, p in cfg["paths"].items()}
    return cfg
