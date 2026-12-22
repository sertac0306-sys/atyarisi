"""Ortam değişkenlerinden ayarlar (.env.example'a bakın)."""
from __future__ import annotations

import os
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
ENGINE_DIR = Path(os.environ.get("ENGINE_DIR", ROOT / "engine"))
DATA_DIR = Path(os.environ.get("DATA_DIR", ROOT / "data"))
DATABASE_URL = os.environ.get("DATABASE_URL", f"sqlite:///{DATA_DIR / 'atyarisi.db'}")
TZ = os.environ.get("TZ_NAME", "Europe/Istanbul")
API_KEY = os.environ.get("API_KEY", "")          # boşsa yazma uçları kapalı
NTFY_URL = os.environ.get("NTFY_URL", "")        # ör. https://ntfy.sh/sertac-atyarisi-xxxx
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN", "")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "")
EXPO_TOKENS = [t for t in os.environ.get("EXPO_PUSH_TOKENS", "").split(",") if t]
USER_AGENT = os.environ.get("USER_AGENT", "atyarisi-backend/0.1 (kisisel kullanim)")

DATA_DIR.mkdir(parents=True, exist_ok=True)


def rules() -> dict:
    with open(Path(os.environ.get("RULES_FILE", ROOT / "config" / "rules.yaml")), encoding="utf-8") as f:
        return yaml.safe_load(f)
