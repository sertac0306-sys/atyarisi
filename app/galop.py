"""Galop (idman) verisi ve galop puanı.

Kaynak: beygir.com/galoplar (TJK kaynaklı, son 10 çalışma ve çaba kodu); alınamazsa tjk 'idmanpisti' sayfası (yalnız son idman).
Galop puanı (0-100, 50 ortalama) eski sistemdeki formüle göre, son 400 m ölçüsüyle (engine/galop_std.json,
galobun yapıldığı hipodrom + ırk ortalaması ve standart sapması):
  z = (ortalama − son 400) / sapma + çaba düzeltmesi (ÇR +1,07 · R −0,01 · HÇ −0,06 · Ç −0,12 · Z −0,12 · T −0,23)
  puan = 50 + 8 × z(son 21 günün en son galobu) + 6 × (son 21 günün en iyi son-400 z'si)
         + sayı düzeltmesi (21 günde galop yok −8, 1 galop −6, 2-3 galop 0, 4+ +5) − 15 (son galop 60 günden eskiyse)
  5 ile 95 arasında sınırlanır.
"""
from __future__ import annotations

import datetime as dt
import json
from functools import lru_cache

from .settings import ENGINE_DIR
from .tjk.htmlparse import sec

CABA = {"ÇR": 1.07, "R": -0.01, "HÇ": -0.06, "Ç": -0.12, "Z": -0.12, "T": -0.23}
CABA_AD = {"ÇR": "çok rahat", "R": "rahat", "HÇ": "hafif çalışarak", "Ç": "çalışarak", "Z": "zorlanarak", "T": "tutularak"}


@lru_cache
def _std() -> dict:
    p = ENGINE_DIR / "galop_std.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def _date(s: str) -> dt.date | None:
    for f in ("%Y-%m-%d", "%d.%m.%Y"):
        try:
            return dt.datetime.strptime(s, f).date()
        except (ValueError, TypeError):
            pass
    return None


def _clip(x: float) -> float:
    return max(-2.5, min(2.5, x))


def summarize(recs: list[dict] | dict, breed: str, day: dt.date) -> dict:
    """recs: bir atın idman kayıtları (yeniden eskiye) ya da tek kayıt. Özet + galop puanı döner."""
    if isinstance(recs, dict):
        recs = [recs]
    irk = "İngiliz" if breed == "I" else "Arap"
    rows = []
    for r in recs:
        d = _date(r.get("tarih", ""))
        if d is None or d >= day:
            continue
        times = {int(k): sec(v) for k, v in (r.get("sureler") or {}).items() if sec(v)}
        rows.append(dict(r, d=d, times=times, s400=times.get(400)))
    rows.sort(key=lambda r: r["d"], reverse=True)
    if not rows:
        return dict(puan=None, sayi21=0, irk=irk)
    last = next((r for r in rows if r["s400"]), rows[0])
    gun = (day - last["d"]).days
    mesafe = max(last["times"]) if last["times"] else None

    def z(r):
        st = _std().get(f"{r.get('hip')}|{irk}")
        return (st[0] - r["s400"]) / st[1] if st and r["s400"] else None

    son21 = [r for r in rows if (day - r["d"]).days <= 21]
    puan = None
    zl = z(last)
    if zl is not None:
        zl += CABA.get(last.get("caba", ""), 0)
        z4 = [z(r) for r in son21 if z(r) is not None]
        n = len(son21)
        puan = 50 + 8 * _clip(zl if gun <= 21 else 0) + 6 * _clip(max(z4) if z4 else 0)
        puan += -8 if n == 0 else -6 if n == 1 else 5 if n >= 4 else 0
        if gun > 60:
            puan -= 15
        puan = round(max(5, min(95, puan)))
    return dict(hip=last.get("hip", ""), irk=irk, s400=last["s400"], mesafe=mesafe,
                sure=last["times"].get(mesafe) if mesafe else None, tarih=last["d"].strftime("%d.%m.%Y"), gun=gun,
                pist=last.get("zemin") or last.get("pist", ""), tur=last.get("tur", ""),
                caba=CABA_AD.get(last.get("caba", ""), last.get("caba", "")), sayi21=len(son21), puan=puan,
                liste=[dict(tarih=r["d"].strftime("%d.%m"), hip=r.get("hip", ""),
                            mesafe=max(r["times"]) if r["times"] else None,
                            sure=r["times"].get(max(r["times"])) if r["times"] else None, s400=r["s400"],
                            caba=CABA_AD.get(r.get("caba", ""), r.get("caba", "")), pist=r.get("zemin") or r.get("pist", ""))
                       for r in rows[:6]])


def engine_file(galops: dict[str, dict[str, dict]]) -> dict:
    """canli.py --galop girdisi: {koşu: {no: {hip, irk, s400, mesafe, sure}}}"""
    return {k: {n: {x: v[x] for x in ("hip", "irk", "s400", "mesafe", "sure")} for n, v in d.items() if v.get("s400")}
            for k, d in galops.items()}
