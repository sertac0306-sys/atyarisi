"""Gölge dönem karşılaştırması: Google Sheet'teki (Claude'un kurduğu) kupon ile backend kuponu.

Sheet'in 'Kuponlar' sekmesi CSV olarak okunur (SHEET_CSV_URL; sheet 'bağlantıya sahip olan görüntüleyebilir'
olmalı). Her backend kuponu için aynı tarih + şehir + bahisteki sheet kuponu bulunur; iki kuponun ayakları aynı
sonuçlara göre (eküri kuralı MA 220 dahil) değerlendirilir ve kupon kaydının detail['sheet'] alanına yazılır.
"""
from __future__ import annotations

import csv
import datetime as dt
import io
import logging
import os
import re
import unicodedata

import requests
from sqlalchemy import select

from .db import Coupon, SessionLocal, get_race, init_db

log = logging.getLogger(__name__)
SHEET_CSV_URL = os.environ.get("SHEET_CSV_URL", "")  # GitHub sırrı: 'Web'de yayınla' ile alınan Kuponlar CSV bağlantısı


def _k(s: str) -> str:
    s = (s or "").replace("İ", "I").replace("ı", "i")
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c)).lower().strip()


def leg_horses(cell: str) -> list[str]:
    """'9 (3) - 7 (4)   6 kazandı' / '8-3-4' / "'1" -> ['9','7'] / ['8','3','4'] / ['1']"""
    cell = re.split(r"\s{3,}", (cell or "").strip().lstrip("'"))[0]
    out = []
    for seg in re.split(r"\s+-\s+|-(?![^(]*\))", cell):
        m = re.match(r"\s*(\d+)", seg)
        if m:
            out.append(m.group(1))
    return out


def sheet_rows(text: str) -> list[dict]:
    rows = list(csv.reader(io.StringIO(text)))
    out = []
    for r in rows[1:]:
        r = r + [""] * 19
        if not re.match(r"\d{4}-\d{2}-\d{2}", r[0].strip()):
            continue
        out.append(dict(date=r[0].strip(), city=_k(r[1]), bet=_k(r[2]), legs=[leg_horses(c) for c in r[3:9]],
                        status=r[11], kuran=r[14], not_=r[15], seri=r[17]))
    return out


def _pick(cands: list[dict]) -> dict | None:
    """Aynı altılı için birden çok satır varsa: OYNANACAK > Revize/REVİZYON > Claude (bulut değil) > son satır."""
    if not cands:
        return None
    for f in (lambda r: "OYNANACAK" in r["not_"], lambda r: "Revize" in r["not_"] or "REVİZYON" in r["not_"],
              lambda r: "bulut" not in r["kuran"]):
        c = [r for r in cands if f(r)]
        if c:
            return c[0]
    return cands[0]


def run(day: dt.date, text: str | None = None) -> int:
    init_db()
    if text is None:
        if not SHEET_CSV_URL:
            log.warning("SHEET_CSV_URL tanımlı değil; karşılaştırma atlandı")
            return 0
        try:
            r = requests.get(SHEET_CSV_URL, timeout=60)
            r.raise_for_status()
            text = r.content.decode("utf-8-sig")
        except Exception as e:
            log.warning("sheet okunamadı (bağlantı paylaşımı açık mı?): %s", e)
            return 0
    try:
        import json
        from .settings import ROOT
        (ROOT / "docs" / "data" / "sheet_kuponlar.json").write_text(
            json.dumps(sheet_history(text), ensure_ascii=False), encoding="utf-8")
    except Exception as e:
        log.warning("sheet geçmişi yazılamadı: %s", e)
    rows = [r for r in sheet_rows(text) if r["date"] == day.isoformat()]
    n = 0
    with SessionLocal() as s:
        for cp in s.scalars(select(Coupon).where(Coupon.date == day, Coupon.active.is_(True))):
            sh = _pick([r for r in rows if r["city"] == _k(cp.city) and r["bet"] == _k(cp.bet)])
            if not sh or not all(sh["legs"]):
                continue
            ks = sorted(cp.legs, key=int)
            legs = {k: v for k, v in zip(ks, sh["legs"])}
            tek = next((int(k) for k, v in legs.items() if len(v) == 1), None)
            res, done = {}, True
            for k, picks in legs.items():
                race = get_race(s, day, cp.city, int(k))
                w = {r.no for r in race.runners if r.pos == 1} if race else set()
                if not w:
                    done = False
                    continue
                won = bool(w & set(picks))
                if not won:  # MA 220 eküri
                    for grp in race.ekuri or []:
                        g = set(grp if isinstance(grp, list) else [grp])
                        if w & g and set(picks) & g:
                            won = True
                res[k] = won
            ayni = sum(1 for k in ks if set(legs[k]) == set(cp.legs[k]))
            cp.detail = dict(cp.detail or {}, sheet=dict(legs=legs, tek=tek, hits=sum(res.values()) if done else None,
                                                          sonuc=res, ayni_ayak=ayni, ayni_tek=tek == cp.tek_race))
            n += 1
        s.commit()
    return n


def _num(x):
    try:
        return float(str(x).replace(".", "").replace(",", "."))
    except ValueError:
        return None


def sheet_history(text: str) -> list[dict]:
    """Sheetteki bütün kuponlar (aynı altılı için tek satır, _pick kuralıyla): uygulamadaki 'Tüm kuponlar' sekmesi için."""
    G: dict = {}
    for r in list(csv.reader(io.StringIO(text)))[1:]:
        r = r + [""] * 19
        if not re.match(r"\d{4}-\d{2}-\d{2}", r[0].strip()):
            continue
        G.setdefault((r[0].strip(), r[1], r[2]), []).append(dict(
            date=r[0].strip(), city=r[1], bet=r[2], raw=r[3:9], komb=r[9], cost=r[10], status=r[11], m=r[12], n=r[13],
            kuran=r[14], not_=r[15], seri=r[17]))
    out = []
    for rows in G.values():
        p = _pick(rows)
        st = p["status"] if p["status"] in ("Tuttu", "Yattı") else ("Bekliyor" if "Bekl" in p["status"] else p["status"])
        legs = [leg_horses(c) for c in p["raw"]]
        lr = {}
        if st in ("Tuttu", "Yattı"):
            for i, c in enumerate(p["raw"]):
                ek = "eküri" in c and "✓" in c
                lr[str(i + 1)] = {"won": ("(1)" in c) or ek or (st == "Tuttu" and "kazandı" not in c)}
        m = re.match(r"\s*(\d)/(\d)", p["m"])
        hits = int(m.group(1)) if m else (sum(x["won"] for x in lr.values()) if lr else None)
        pm = re.match(r"\s*([\d.,]+)", p["n"])
        out.append(dict(date=p["date"], city=_k(p["city"]).replace(" ", ""), bet=p["bet"],
                        legs={str(i + 1): l for i, l in enumerate(legs)}, tekler=[i + 1 for i, l in enumerate(legs) if len(l) == 1],
                        komb=_num(p["komb"]), cost_tl=_num(p["cost"]), status=st, hits=hits,
                        payout_tl=(_num(pm.group(1)) if st == "Tuttu" and pm else 0), leg_results=lr,
                        is_main="Ana" in p["seri"], kaynak="sheet",
                        odeme_text=(re.search(r"\(([^()]*(?:ödedi|devretti|çıkmadı)[^()]*)\)", p["n"]) or [None, None])[1]))
    return out
