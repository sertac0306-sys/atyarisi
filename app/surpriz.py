"""Sürpriz işaretleri (Sertaç 28.12). Ağu–Ara testi, ganyanı 8+ atlar: aşağıdaki 5 işaretten 3+ taşıyan uzak ihtimal atlar
piyasanın beklediğinin ~1,5 katı kazandı (iki dönemde de). Bilgi amaçlı; kupon kuralı değildir."""
from __future__ import annotations
import datetime as dt, re
from . import kolon

ARTI = ["puanda ilk 4", "son 3 koşudan birini kazanmış", "jokey bu atla kazanmış", "mesafe 100–300 m kısalıyor",
        "son 60 günde 4+ koşu", "hızı yüksek"]
# v2 (Sertaç 28.12 'daha detaylı incele'): 6 artı − 6 eksi; ★ SÜRPRİZ = uzak ihtimal ve net ≥ 3.
# Test (ganyan 8+): net ≥3 → Ağu–8 Eki 1,75 kat, 9 Eki–21 Ara 1,39 kat piyasa; İzmir ve Kocaeli'de işe yaramadı.
HIZ_YUKSEK, HIZ_DUSUK = 0.211, -0.389
_JK = None
_ILK = None


def _jokey_orani(jk: str, day: dt.date) -> float:
    global _JK
    if _JK is None:
        races, _, _ = kolon._index()
        _JK = {}
        for r in races:
            for h in r["h"]:
                _JK.setdefault((h.get("jk") or "").strip().upper(), []).append((r["d"], h["pos"] == 1))
    L = [w for d, w in _JK.get((jk or "").strip().upper(), []) if day - dt.timedelta(days=90) <= d < day]
    return (sum(L) + 1) / (len(L) + 10)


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


def isaretler(name: str, jockey: str, age: str, day: dt.date, dist: int, puan_sira: int, hiz: float | None = None,
              hp_geri: float | None = None) -> tuple[list, list]:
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
    if hiz is not None and hiz >= HIZ_YUKSEK:
        arti.append(ARTI[5])
    if hiz is not None and hiz <= HIZ_DUSUK:
        eksi.append("hızı düşük")
    if jockey and _jokey_orani(jockey, day) < 0.05:
        eksi.append("jokeyin son 90 gün kazanma oranı düşük")
    if hp_geri is not None and hp_geri >= 26:
        eksi.append(f"handikap puanı alanın en yükseğinden {int(hp_geri)} geride")
    return arti, eksi


def _antr_ilk(tr: str, day: dt.date) -> tuple[int, int]:
    """Antrenörün ilk kez koşan atlarının (geçmişte) deneme ve ilk 3 sayısı."""
    global _ILK
    if _ILK is None:
        races, _, _ = kolon._index()
        _ILK, seen = {}, set()
        for r in races:
            for h in r["h"]:
                if h["n"] not in seen:
                    seen.add(h["n"])
                    _ILK.setdefault((h.get("tr") or "").strip().upper(), []).append((r["d"], h["pos"] is not None and h["pos"] <= 3))
    L = [t for d, t in _ILK.get((tr or "").strip().upper(), []) if d < day]
    return len(L), sum(L)


def ilk_kosu_bilgi(name: str, jockey: str, trainer: str, day: dt.date, galop_sira: int | None) -> list | None:
    """İlk kez koşan at için bilgi satırları (sürpriz puanına sayılmaz; testte güvenilir işaret çıkmadı)."""
    if _gecmis(name, day):
        return None
    out = ["ilk kez koşuyor: geçmişe dayalı işaretler hesaplanamaz"]
    n, t3 = _antr_ilk(trainer, day)
    if n >= 5:
        out.append(f"antrenörün ilk koşucuları {n} denemede %{round(100 * t3 / n)} ilk 3" + (" (iyi)" if t3 / n >= 0.35 else ""))
    if jockey:
        out.append(f"jokeyin son 90 gün kazanma oranı %{round(100 * _jokey_orani(jockey, day))}")
    if galop_sira:
        out.append(f"galobu alanda {galop_sira}. sırada")
    return out


def ozet(session, today: dt.date, days: int = 30) -> dict:
    """Son N gün: ★ SÜRPRİZ ve İŞARET etiketli atların sonuçları (etiket yarış sonu AGF'siyle yeniden hesaplanır)."""
    from sqlalchemy import select
    from .db import Race
    from .main_payload import _surpriz
    races = session.scalars(select(Race).where(Race.date >= today - dt.timedelta(days=days), Race.date <= today,
                                               Race.finished.is_(True))).all()
    T = {k: [0, 0, 0.0] for k in ("surpriz", "isaret", "uzak_diger", "deger", "orta_diger")}
    kaz = []
    for r in races:
        at = [h for h in r.runners if not h.scratched]
        if not any(h.pos == 1 for h in at):
            continue
        S = _surpriz(r)
        for h in at:
            i = S.get(h.no) or {}
            g = i.get("deger") or {}
            if g.get("orta") and not g.get("kapali"):
                k2 = "deger" if g.get("etiket") else "orta_diger"; w2 = h.pos == 1
                T[k2][0] += 1; T[k2][1] += int(w2); T[k2][2] += (h.ganyan or 0) if w2 else 0
                if w2 and k2 == "deger":
                    kaz.append(dict(tarih=r.date.strftime("%d.%m"), sehir=kolon.SEHIR.get(r.city, r.city), kosu=r.no, no=h.no,
                                    ad=h.name, ganyan=h.ganyan, etiket="deger", net=g.get("net"), arti=g.get("arti")))
            if not i.get("uzak") or i.get("kapali"):
                continue
            k = "surpriz" if i.get("surpriz") else ("isaret" if i.get("isaret2") else "uzak_diger")
            w = h.pos == 1
            T[k][0] += 1; T[k][1] += int(w); T[k][2] += (h.ganyan or 0) if w else 0
            if w and k != "uzak_diger":
                kaz.append(dict(tarih=r.date.strftime("%d.%m"), sehir=kolon.SEHIR.get(r.city, r.city), kosu=r.no, no=h.no,
                                ad=h.name, ganyan=h.ganyan, etiket=k, net=i.get("net"), arti=i.get("arti")))
    g = sorted({r.date for r in races})
    return dict(bas=g[0].strftime("%d.%m") if g else "", son=g[-1].strftime("%d.%m") if g else "",
                kosu=len(races), tablo=T, kazananlar=kaz[::-1])


# ---------- DEĞER (Sertaç 29.12): orta fiyatlı atlar (AGF yaklaşık %8–22, ganyan ~4,5–12) ----------
# Test (Ağu–Ara, ganyan 4,5–12): net ≥2 → 1,29 kat piyasa (1. yarı 1,38 · 2. yarı 1,23). İstanbul, üst handikap ve satışta kapalı.
BUYUK = {"istanbul", "ankara", "izmir", "bursa", "adana", "kocaeli"}


def tip(t: str) -> str:
    T = (t or "").upper().replace("İ", "I")
    if "MAIDEN" in T: return "maiden"
    if "SATIS" in T or "SATIŞ" in T: return "satis"
    if re.search(r"\bKV\b|KV-|\bG ?[123]\b|GRUP|ULS", T): return "kv_grup"
    m = re.search(r"HANDIKAP\s*(\d+)", T)
    if m: return "handikap_ust" if int(m[1]) >= 17 else "handikap_alt"
    if "ŞARTLI" in (t or "").upper() or "SARTLI" in T: return "sartli"
    if "HANDIKAP" in T: return "handikap_alt"
    return "diger"


def deger(name: str, day: dt.date, city: str, puan_sira: int, hiz: float | None, hp: float | None) -> tuple[list, list]:
    past = _gecmis(name, day)
    a, e = [], []
    if puan_sira == 1: a.append("puanda 1.")
    if kolon.at(name, day, city): a.append("son 30 günde kolonu var")
    if past and past[-1][1]["c"] in BUYUK and city not in BUYUK: a.append("büyük hipodromdan küçüğe iniyor")
    if hiz is not None and hiz >= 0.183: a.append("hızı yüksek")
    if not past:
        e.append("ilk koşu")
    else:
        if (day - past[-1][0]).days > 60: e.append("60+ gün ara")
        h0 = past[-1][2].get("hp")
        if hp is not None and h0 is not None and hp - h0 >= 2: e.append(f"handikap puanı {int(hp - h0)} arttı")
    return a, e
