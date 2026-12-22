"""Formülle hesaplanan mackolik puanı (v0).

Eski düzende At Puanları'ndaki 0-200 puanı her sabah Claude yazıyordu. Backend'de bunun yerine geçici olarak
bulut yedeğinin kullandığı formül kullanılır: handikap puanı %55 + son 4 koşu formu %45, ×1,5.
Bu puan yalnız 'puan' modundaki şehirlerde (Ankara, Kocaeli, Antalya, İzmir vb.) ve İstanbul/Adana karışımında
olasılığa girer; Bursa ve Şanlıurfa şehir modelinde puan ağırlığı 0'dır.
DİKKAT: Bu bir model değişikliğidir; config/rules.yaml'daki `puan_motoru` gölge modda başlar.
"""
from __future__ import annotations

import re

PLACE_PTS = {"1": 100, "2": 80, "3": 65, "4": 50, "5": 40, "6": 30, "7": 20, "8": 15, "9": 10, "0": 5}
RECENT_W = [0.4, 0.3, 0.2, 0.1]
VERSION = "puan-v0.1 (HP %55 + form %45, x1,5; galop ağırlığı 0,75)"


def form_score(son6: str) -> float | None:
    """'K0K9K7K5K3K5' -> son 4 koşu (en sağdaki en yeni) ağırlıklı puan, 0-100."""
    places = re.findall(r"[KSÇ]?([0-9])", son6 or "")
    if not places:
        return None
    last = list(reversed(places))[:4]
    ws = RECENT_W[: len(last)]
    return sum(PLACE_PTS[p] * w for p, w in zip(last, ws)) / sum(ws)


def race_puan(runners: list[dict]) -> dict[str, float]:
    """runners: [{no, hp, son6, galop}] -> {no: puan 0-200}.
    Galop puanı varsa eski sistemdeki gibi: Δ = koşunun en yüksek puanı × (galop − 50) / 100 × 0,75."""
    hps = {}
    for r in runners:
        try:
            hps[r["no"]] = float(str(r.get("hp") or "").replace(",", "."))
        except ValueError:
            pass
    lo, hi = (min(hps.values()), max(hps.values())) if hps else (0, 0)
    out = {}
    for r in runners:
        if r["no"] in hps:
            hs = 50.0 if hi == lo else 100 * (hps[r["no"]] - lo) / (hi - lo)
        else:
            hs = 30.0
        fs = form_score(r.get("son6", ""))
        fs = 40.0 if fs is None else fs
        out[r["no"]] = 1.5 * (0.55 * hs + 0.45 * fs)
    top = max(out.values(), default=0)
    for r in runners:
        g = r.get("galop")
        if g is not None:
            out[r["no"]] += top * (g - 50) / 100 * 0.75
    return {k: round(max(0.0, min(200.0, v)), 1) for k, v in out.items()}
