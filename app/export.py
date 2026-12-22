"""Veritabanını statik JSON dosyalarına döker (site/data). Sunucusuz kurulumda uygulama bu dosyaları okur.
Kullanım: python -m app.export [gün sayısı, varsayılan 14]"""
from __future__ import annotations

import datetime as dt
import json
import sys

from sqlalchemy import select

from . import jobs, settings
from .db import Coupon, Race, SessionLocal, init_db
from .main_payload import coupon_dict, race_dict

SITE = settings.ROOT / "site" / "data"


def run(days: int = 14) -> None:
    init_db()
    SITE.mkdir(parents=True, exist_ok=True)
    today = jobs.now().date()
    dates = []
    with SessionLocal() as s:
        for i in range(days):
            day = today - dt.timedelta(days=i)
            races = s.scalars(select(Race).where(Race.date == day).order_by(Race.city, Race.no)).all()
            if not races:
                continue
            cps = s.scalars(select(Coupon).where(Coupon.date == day, Coupon.active.is_(True))
                            .order_by(Coupon.first_time)).all()
            payload = dict(date=day.isoformat(), kuponlar=[coupon_dict(c) for c in cps],
                           kosular={f"{r.city}|{r.no}": race_dict(r) for r in races},
                           isabet=jobs.isabet(day))
            (SITE / f"{day.isoformat()}.json").write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
            dates.append(day.isoformat())
    (SITE / "index.json").write_text(json.dumps(dict(dates=dates, guncel=jobs.now().isoformat()), ensure_ascii=False),
                                     encoding="utf-8")


if __name__ == "__main__":
    run(int(sys.argv[1]) if len(sys.argv) > 1 else 14)
