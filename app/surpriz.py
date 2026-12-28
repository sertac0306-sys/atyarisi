"""Sürpriz işaretleri (Sertaç 28.12). Ağu–Ara testi, ganyanı 8+ atlar: aşağıdaki 5 işaretten 3+ taşıyan uzak ihtimal atlar
piyasanın beklediğinin ~1,5 katı kazandı (iki dönemde de). Bilgi amaçlı; kupon kuralı değildir."""
from __future__ import annotations
import datetime as dt, re
from . import kolon

ARTI = ["puanda ilk 4", "son 3 koşudan birini kazanmış", "jokey bu atla kazanmış", "mesafe 100–300 m kısalıyor",
        "son 60 günde 4+ koşu"]


def _gecmis(name: str, day: dt.date):
    races, _, hist = kolon._index()
    n = kolon.csvparse.norm((name or "").strip().upper())
    out = []
    for d, i in hist.get(n, []):
        if d < day:
            r = races[i]
            h = next((x for x in r["h"] if x["n"] == n), None)
            if h:
                out.append((d, r, h))
    return out


def isaretler(name: str, jockey: str, age: str, day: dt.date, dist: int, puan_sira: int) -> tuple[list, list]:
    past = _gecmis(name, day)
    arti, eksi = [], []
    if puan_sira and puan_sira <= 4:
        arti.append(ARTI[0])
    if past:
        if any(h["pos"] == 1 for _, _, h in past[-3:]):
            arti.append(ARTI[1])
        jk = (jockey or "").strip().upper()
        if jk and any(h["pos"] == 1 and (h.get("jk") or "").strip().upper() == jk for _, _, h in past):
            arti.append(ARTI[2])
        d0 = past[-1][1].get("dist") or 0
        if dist and d0 and -300 < dist - d0 <= -100:
            arti.append(ARTI[3])
        s60 = sum(1 for d, _, _ in past if (day - d).days <= 60)
        if s60 >= 4:
            arti.append(ARTI[4])
        if (day - past[-1][0]).days > 60:
            eksi.append(f"{(day - past[-1][0]).days} gün ara")
        if s60 <= 1:
            eksi.append("son 60 günde en çok 1 koşu")
    m = re.match(r"(\d+)", age or "")
    if m and int(m[1]) >= 6:
        eksi.append(f"{m[1]} yaşında")
    return arti, eksi
