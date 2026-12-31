"""Koşu stili ve tek kaçak (Sertaç 31.12).
Stil, uygulamanın yarış videolarından çıkardığı Önde / Takip / Geride bilgisidir (data/stil_arsiv.csv + Runner.stil).
Tek kaçak: son 3 koşusunun en az yarısında önde koşan, alanda bu durumdaki tek at. 20.10–21.12 testinde
puanın beklediğinin 1,34 katı kazandı (iki dönemde 1,35 / 1,31); alt handikapta işe yaramadığı için orada gösterilmez.
bankocu.net ile karşılaştırmada (31.12, 6 koşu) önde/geride ayrımında ters düşen at olmadı."""
from __future__ import annotations

import csv
import datetime as dt
import re
from functools import lru_cache

from sqlalchemy import select

from .settings import ROOT
from .tjk import csvparse


def _n(s):
    s = (s or "").strip().replace("i", "İ").replace("ı", "I")
    return csvparse.norm(s.upper())


@lru_cache
def _arsiv():
    out = {}
    f = ROOT / "data" / "stil_arsiv.csv"
    if f.exists():
        for r in csv.DictReader(open(f, encoding="utf-8")):
            out.setdefault(_n(r["at"]), []).append((r["tarih"], r["stil"]))
    return out


def alt_handikap(tip: str) -> bool:
    u = (tip or "").upper().replace("İ", "I")
    m = re.search(r"HANDIKAP\s*(\d+)", u)
    return bool(m and int(m[1]) < 17)


def gecmis(s, name: str, day: dt.date, n: int = 3) -> list[str]:
    from .db import Race, Runner
    v = list(_arsiv().get(_n(name), []))
    q = select(Race.date, Runner.stil).join(Runner, Runner.race_id == Race.id).where(Runner.name == name, Runner.stil.isnot(None), Race.date < day)
    v += [(str(d), st) for d, st in s.execute(q).all()]
    v = sorted({(d, st) for d, st in v if d < day.isoformat()})
    return [st for _, st in v[-n:]]


def tek_kacak(s, race) -> set[str]:
    if alt_handikap(race.type or ""):
        return set()
    on = []
    try:
        from . import bankocu
        bk = {_n(v.get("ad")): v for v in ((bankocu.son(race.date, race.city, race.no) or {}).get("atlar") or {}).values()}
    except Exception:
        bk = {}
    for r in race.runners:
        if r.scratched:
            continue
        g = gecmis(s, r.name, race.date)
        if g:
            if sum(x == "Önde" for x in g) / len(g) >= 0.5:
                on.append(r.no)
        else:  # video verimiz yoksa bankocu.net stil etiketi (31.12)
            if "kaçak" in ((bk.get(_n(r.name)) or {}).get("stil") or "").lower():
                on.append(r.no)
    return set(on) if len(on) == 1 else set()
