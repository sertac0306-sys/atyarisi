"""Galop (idman) verisi: tjk 'idmanpisti' sayfasından koşudaki atların son idmanı ve basit galop puanı.

Galop puanı (0-100, 50 ortalama): son 400 m süresi, galobun yapıldığı hipodrom + ırk ortalamasına göre
(engine/galop_std.json: ortalama, standart sapma). 50 + 10 × z; idman 21 günden eskiyse −8, 60 günden eskiyse −15.
Not: Eski sistemdeki çaba (rahat/çalışarak) düzeltmesi bu sayfada olmadığı için uygulanmaz.
"""
from __future__ import annotations

import datetime as dt
import json
from functools import lru_cache

from .settings import ENGINE_DIR
from .tjk.htmlparse import sec


@lru_cache
def _std() -> dict:
    p = ENGINE_DIR / "galop_std.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def summarize(g: dict, breed: str, day: dt.date) -> dict:
    """Ham idman satırını özetler ve galop puanını hesaplar."""
    irk = "İngiliz" if breed == "I" else "Arap"
    times = {int(k): sec(v) for k, v in (g.get("sureler") or {}).items() if sec(v)}
    s400 = times.get(400)
    mesafe = max(times) if times else None
    try:
        tarih = dt.datetime.strptime(g.get("tarih", ""), "%d.%m.%Y").date()
        gun = (day - tarih).days
    except ValueError:
        tarih, gun = None, None
    hip = g.get("hip", "")
    puan = None
    st = _std().get(f"{hip}|{irk}")
    if s400 and st:
        z = (st[0] - s400) / st[1]
        puan = 50 + 10 * max(-2.5, min(2.5, z))
        if gun is not None and gun > 60:
            puan -= 15
        elif gun is not None and gun > 21:
            puan -= 8
        puan = round(max(5, min(95, puan)))
    return dict(hip=hip, irk=irk, s400=s400, mesafe=mesafe, sure=times.get(mesafe) if mesafe else None,
                tarih=g.get("tarih", ""), gun=gun, pist=g.get("pist", ""), tur=g.get("tur", ""), puan=puan)


def engine_file(galops: dict[str, dict[str, dict]]) -> dict:
    """canli.py --galop girdisi: {koşu: {no: {hip, irk, s400, mesafe, sure}}}"""
    return {k: {n: {x: v[x] for x in ("hip", "irk", "s400", "mesafe", "sure")} for n, v in d.items() if v.get("s400")}
            for k, d in galops.items()}
