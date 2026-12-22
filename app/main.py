"""API + zamanlayıcı. Çalıştırma: uvicorn app.main:app --host 0.0.0.0 --port 8000"""
from __future__ import annotations

import datetime as dt
import logging
import os
import threading
from pathlib import Path

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from fastapi import FastAPI, Header, HTTPException
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select

from . import export, jobs, notify, settings
from .db import Coupon, JobLog, Race, SessionLocal, get_race, init_db
from .main_payload import coupon_dict as _coupon_dict, race_dict

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
init_db()
app = FastAPI(title="At yarışı backend", version="0.1")
sched = BackgroundScheduler(timezone=settings.TZ)


def _x(fn):
    """İşi çalıştırır, ardından uygulamanın veri dosyalarını günceller."""
    def run(**kw):
        try:
            fn(**kw)
        finally:
            export.run()
    return run


if os.environ.get("SCHEDULER", "1") == "1":
    sched.add_job(_x(jobs.sabah), CronTrigger(hour=10, minute=30), id="sabah", misfire_grace_time=3600)
    sched.add_job(_x(jobs.sabah), CronTrigger(hour=12, minute=5), id="sabah2", misfire_grace_time=1800)  # geç yayımlanan program
    sched.add_job(_x(jobs.tazele), CronTrigger(hour="11-22", minute="10,40"), id="tazele", misfire_grace_time=600)
    sched.add_job(_x(jobs.aksam), CronTrigger(hour=23, minute=40), id="aksam", misfire_grace_time=3600)
    sched.add_job(jobs.isabet_bildir, CronTrigger(hour=0, minute=40), id="isabet", misfire_grace_time=3600)
    sched.start()


@app.get("/")
def root():
    return {"ok": True, "zaman": jobs.now().isoformat()}


@app.get("/api/gun/{day}")
def gun(day: dt.date):
    with SessionLocal() as s:
        races = s.scalars(select(Race).where(Race.date == day).order_by(Race.city, Race.no)).all()
        cps = s.scalars(select(Coupon).where(Coupon.date == day, Coupon.active.is_(True))
                        .order_by(Coupon.first_time)).all()
        return dict(date=day.isoformat(),
                    sehirler=sorted({r.city for r in races}),
                    kosular=[dict(city=r.city, no=r.no, time=r.time, type=r.type, dist=r.dist, surface=r.surface,
                                  pist=r.pist, finished=r.finished) for r in races],
                    kuponlar=[_coupon_dict(c) for c in cps])


@app.get("/api/kosu/{day}/{city}/{no}")
def kosu(day: dt.date, city: str, no: int):
    with SessionLocal() as s:
        r = get_race(s, day, city, no)
        if not r:
            raise HTTPException(404, "koşu yok")
        return race_dict(r)


@app.get("/api/kuponlar")
def kuponlar(bas: dt.date, son: dt.date):
    with SessionLocal() as s:
        cps = s.scalars(select(Coupon).where(Coupon.date >= bas, Coupon.date <= son, Coupon.active.is_(True))
                        .order_by(Coupon.date, Coupon.first_time)).all()
        return [_coupon_dict(c) for c in cps]


@app.get("/api/isabet/{day}")
def isabet(day: dt.date):
    return jobs.isabet(day)


@app.get("/api/isler")
def isler(limit: int = 30):
    with SessionLocal() as s:
        rows = s.scalars(select(JobLog).order_by(JobLog.id.desc()).limit(limit)).all()
        return [dict(job=r.job, date=r.date and r.date.isoformat(), started=r.started_at.isoformat(),
                     finished=r.finished_at and r.finished_at.isoformat(), ok=r.ok, message=r.message[-2000:])
                for r in rows]


@app.post("/api/is/{job}")
def run_job(job: str, day: dt.date | None = None, x_api_key: str = Header(default="")):
    if not settings.API_KEY or x_api_key != settings.API_KEY:
        raise HTTPException(403, "API anahtarı gerekli")
    fn = {"sabah": _x(jobs.sabah), "tazele": _x(jobs.tazele), "aksam": _x(jobs.aksam)}.get(job)
    if not fn:
        raise HTTPException(404, "iş yok")
    threading.Thread(target=fn, kwargs=dict(day=day), daemon=True).start()
    return {"basladi": job, "gun": (day or jobs.now().date()).isoformat()}


# Uygulama: docs/ klasörü (statik). Veri dosyaları her işten sonra app.export ile güncellenir.
(settings.ROOT / "docs" / "data").mkdir(parents=True, exist_ok=True)
app.mount("/app", StaticFiles(directory=settings.ROOT / "docs", html=True), name="site")
