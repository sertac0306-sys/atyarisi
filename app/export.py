"""Veritabanını statik JSON dosyalarına döker (docs/data). Sunucusuz kurulumda uygulama bu dosyaları okur.
Kullanım: python -m app.export [gün sayısı, varsayılan 14]"""
from __future__ import annotations

import datetime as dt
import json
import sys

from sqlalchemy import select

from . import jobs, settings
from .db import Coupon, Race, SessionLocal, init_db
from .main_payload import coupon_dict, race_dict

SITE = settings.ROOT / "docs" / "data"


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
        # Tüm kuponlar (bütün günler): uygulamadaki "Tüm kuponlar" sekmesi
        allc = s.scalars(select(Coupon).where(Coupon.active.is_(True))
                         .order_by(Coupon.date.desc(), Coupon.first_time)).all()
        rows = []
        for c in allc:
            d = coupon_dict(c)
            rows.append(dict(date=c.date.isoformat(), city=c.city, bet=c.bet, first_time=c.first_time, legs=d["legs"],
                             tekler=d.get("tekler"), komb=c.komb, cost_tl=c.cost_tl, status=c.status, hits=c.hits,
                             payout_tl=c.payout_tl, leg_results=c.leg_results or {}, is_main=c.is_main,
                             shadow=c.shadow, version=c.version, odeme_text=(c.detail or {}).get("odeme_text"), odeme=(c.detail or {}).get("odeme"),
                             sheet=(c.detail or {}).get("sheet")))
        (SITE / "kuponlar.json").write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
        try:
            from . import kolon
            (SITE / "kolon_ozet.json").write_text(json.dumps(kolon.ozet(s, today), ensure_ascii=False), encoding="utf-8")
        except Exception as e:  # istatistik eksik kalsa da dışa aktarım sürsün
            print("kolon özeti yazılamadı:", e)
        try:
            from . import surpriz
            (SITE / "surpriz_ozet.json").write_text(json.dumps(surpriz.ozet(s, today), ensure_ascii=False), encoding="utf-8")
        except Exception as e:
            print("sürpriz özeti yazılamadı:", e)
    (SITE / "index.json").write_text(json.dumps(dict(dates=dates, guncel=jobs.now().isoformat()), ensure_ascii=False),
                                     encoding="utf-8")


if __name__ == "__main__":
    run(int(sys.argv[1]) if len(sys.argv) > 1 else 14)
