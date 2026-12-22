"""Elle / GitHub Actions'tan çalıştırma:
python -m app.cli <sabah|tazele|aksam|isabet|isabet-bildir|export> [YYYY-MM-DD] [--sehir izmir,bursa]
Her işten sonra site/data dosyaları güncellenir."""
import argparse
import datetime as dt
import json
import logging

from . import export, jobs

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
p = argparse.ArgumentParser()
p.add_argument("is_", choices=["sabah", "tazele", "aksam", "isabet", "isabet-bildir", "export"])
p.add_argument("gun", nargs="?")
p.add_argument("--sehir")
a = p.parse_args()
day = dt.date.fromisoformat(a.gun) if a.gun else None
try:
    if a.is_ == "sabah":
        print(jobs.sabah(day, only=a.sehir.split(",") if a.sehir else None))
    elif a.is_ == "tazele":
        jobs.tazele(day)
    elif a.is_ == "aksam":
        jobs.aksam(day)
    elif a.is_ == "isabet-bildir":
        jobs.isabet_bildir(day)
    elif a.is_ == "isabet":
        print(json.dumps(jobs.isabet(day), ensure_ascii=False, indent=1))
finally:
    export.run()
