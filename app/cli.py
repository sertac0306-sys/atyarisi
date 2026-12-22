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
p.add_argument("is_", choices=["sabah", "tazele", "aksam", "isabet", "isabet-bildir", "export", "teshis"])
p.add_argument("gun", nargs="?")
p.add_argument("--sehir")
a = p.parse_args()
day = dt.date.fromisoformat(a.gun) if a.gun else None
if a.is_ == "teshis":  # bu makineden tjk.org ve CDN'e erişim var mı
    import requests
    from .tjk.client import BASE, CDN
    d = day or jobs.now().date()
    for u in [f"{BASE}/TR/YarisSever/Info/Page/GunlukYarisProgrami",
              f"{CDN}/{d:%Y}/{d.isoformat()}/CSV/GunlukYarisProgrami/{d:%d.%m.%Y}-Adana-GunlukYarisProgrami-TR.csv",
              f"{CDN}/{d:%Y}/{d.isoformat()}/CSV/GunlukYarisProgrami/{d:%d.%m.%Y}-Antalya-GunlukYarisProgrami-TR.csv"]:
        for ua in ("atyarisi-backend/0.1 (kisisel kullanim)", "python-requests"):
            try:
                r = requests.get(u, timeout=30, headers={"User-Agent": ua})
                print(r.status_code, len(r.content), ua, u)
            except Exception as e:
                print("HATA", e, u)
            import time; time.sleep(5)
    raise SystemExit(0)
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
