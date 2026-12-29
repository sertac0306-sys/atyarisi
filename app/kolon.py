"""Kolon formu (Sertaç 25.12): atın son 30 gündeki koşularında, o koşudan SONRA kazanan rakiplerinin önünde
ya da en çok 0,6 sn arkasında bitirmesi. Bilgi amaçlıdır; kupon kuralı değildir (testte kuponu iyileştirmedi).
Testte: doğu/küçük hipodromdan gelen kolon büyük hipodromda yanıltıcı (0,60 kat) → ayrıca işaretlenir."""
from __future__ import annotations
import collections, datetime as dt, re
from .settings import ENGINE_DIR
from .tjk import csvparse

BUYUK = {"istanbul", "ankara", "izmir", "bursa", "adana", "kocaeli"}
SEHIR = {"istanbul": "İstanbul", "ankara": "Ankara", "izmir": "İzmir", "bursa": "Bursa", "adana": "Adana",
         "kocaeli": "Kocaeli", "antalya": "Antalya", "sanliurfa": "Şanlıurfa", "elazig": "Elazığ", "diyarbakir": "Diyarbakır"}
_IDX = None


def _sec(t):
    m = re.match(r"(\d+)\.(\d+)\.(\d+)", t or "")
    return int(m[1]) * 60 + int(m[2]) + int(m[3]) / 100 if m else None


def _hp(x):
    try: return float(str(x).replace(",", "."))
    except Exception: return None


def _index():
    global _IDX
    if _IDX is not None:
        return _IDX
    races, wins, hist = [], collections.defaultdict(list), collections.defaultdict(list)
    cur = R = None
    for ln in (ENGINE_DIR / "yil.txt").read_text(encoding="utf-8").splitlines():
        if ln.startswith("#"):
            d, c = ln[1:].split("|"); cur = (dt.date.fromisoformat(d), c); continue
        if ln.startswith("R|"):
            f = ln.split("|"); R = dict(d=cur[0], c=cur[1], k=int(f[1] or 0), dist=int(f[3] or 0) if len(f) > 3 and f[3].isdigit() else 0, h=[]); races.append(R); continue
        p = ln.split("|")
        if len(p) < 13 or R is None:
            continue
        R["h"].append(dict(n=csvparse.norm(p[0].strip().upper()), ad=p[0].strip(),
                           pos=int(p[2]) if p[2].isdigit() else None, t=_sec(p[7]), jk=p[5].strip(), tr=p[6].strip(), hp=_hp(p[11])))
    for i, r in enumerate(races):
        for h in r["h"]:
            hist[h["n"]].append((r["d"], i))
            if h["pos"] == 1:
                wins[h["n"]].append((r["d"], r["c"]))
    _IDX = (races, wins, hist)
    return _IDX


def at(name: str, day: dt.date, city: str, back: int = 30, last: int = 4) -> list[dict]:
    races, wins, hist = _index()
    n = csvparse.norm((name or "").strip().upper())
    out, seen = [], set()
    for d, i in [(d, i) for d, i in hist.get(n, []) if d < day and (day - d).days <= back][-last:]:
        r = races[i]; me = next((h for h in r["h"] if h["n"] == n), None)
        if not me or me["pos"] is None:
            continue
        for h in r["h"]:
            if h["n"] == n or h["pos"] is None or h["n"] in seen:
                continue
            later = [w for w in wins.get(h["n"], []) if d < w[0] < day]
            if not later:
                continue
            if me["pos"] < h["pos"]:
                rel = "önünde bitirdi"
            elif me["t"] and h["t"] and me["t"] - h["t"] <= 0.6:
                rel = f"{me['t'] - h['t']:.1f} sn arkasında bitirdi".replace(".", ",")
            else:
                continue
            seen.add(h["n"])
            out.append(dict(rakip=h["ad"], tarih=d.strftime("%d.%m"), sehir=SEHIR.get(r["c"], r["c"]), kosu=r["k"],
                            bizim=me["pos"], onun=h["pos"], rel=rel,
                            sonra=[f"{w[0]:%d.%m} {SEHIR.get(w[1], w[1])}" for w in later][:2],
                            dogu_buyuk=(r["c"] not in BUYUK and city in BUYUK)))
    return out


def ozet(session, today: dt.date, days: int = 30) -> dict:
    """Son N gün: kolonlu atların sonuçları (uygulamadaki Kolon sekmesi istatistiği)."""
    from sqlalchemy import select
    from .db import Coupon, Race
    from . import puan as PU
    races = session.scalars(select(Race).where(Race.date >= today - dt.timedelta(days=days), Race.date < today + dt.timedelta(days=1),
                                               Race.finished.is_(True))).all()
    legs = {}
    for c in session.scalars(select(Coupon).where(Coupon.date >= today - dt.timedelta(days=days), Coupon.active.is_(True))).all():
        for k, v in (c.legs or {}).items():
            legs.setdefault((c.date, c.city, int(k)), set()).update(str(x) for x in v)
    T = collections.defaultdict(lambda: [0, 0])
    kaz = []
    for r in races:
        H = [h for h in r.runners if not h.scratched]
        if not any(h.pos == 1 for h in H):
            continue
        rk = {h.no: i + 1 for i, h in enumerate(sorted(H, key=lambda h: -(h.puan or 0)))}
        kup = legs.get((r.date, r.city, int(r.no)), set())
        for h in H:
            k = at(h.name, r.date, r.city)
            w = h.pos == 1
            keys = ["kolonlu" if k else "kolonsuz"]
            if k and rk[h.no] >= 5:
                keys.append("kolonlu_5")
            if k and rk[h.no] <= 4:
                keys.append("kolonlu_ilk4")
            if k and rk[h.no] >= 5 and h.no not in kup:
                keys.append("kolonlu_5_kupondisi")
            if k and h.no not in kup:
                keys.append("kolonlu_kupondisi")
            if not k and rk[h.no] >= 5:
                keys.append("kolonsuz_5")
            for key in keys:
                T[key][0] += 1; T[key][1] += int(w)
            if k and w:
                kaz.append(dict(tarih=r.date.strftime("%d.%m"), sehir=SEHIR.get(r.city, r.city), kosu=r.no, no=h.no, ad=h.name,
                                sira=rk[h.no], ganyan=h.ganyan, kolon=len(k), kupon=h.no in kup,
                                kanit=f"{k[0]['tarih']} {k[0]['sehir']}: {k[0]['rakip']} atının " + ("önünde bitirdi" if "önünde" in k[0]["rel"] else k[0]["rel"])
                                      + f"; o at sonra {k[0]['sonra'][0]} kazandı"))
    gunler = sorted({r.date for r in races})
    return dict(bas=gunler[0].strftime("%d.%m") if gunler else "", son=gunler[-1].strftime("%d.%m") if gunler else "",
                kosu=len({r.id for r in races}), tablo={k: v for k, v in T.items()}, kazananlar=kaz[::-1])
