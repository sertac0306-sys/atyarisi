"""Sertaç 24.12: "birinci atımız gelmez" dışlaması.

Her koşu için, bizim puan sıramızdaki birinci atın kazanamama riskini tahmin eder (AGF kullanılmaz).
Risk config/dislama.json'daki eşiği (0,8) aşarsa o at kupona yazılmaz. Model 3.035 koşudan öğrenildi;
testte risk ≥ 0,8 olan koşularda birinci at %84-87 oranında gerçekten kazanamadı.
"""
from __future__ import annotations

import json
import math
import re
from functools import lru_cache

from .settings import ROOT


@lru_cache
def _model():
    f = ROOT / "config" / "dislama.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else None


def _tip(t: str) -> str:
    T = (t or "").upper().replace("İ", "I")
    if "MAIDEN" in T:
        return "maiden"
    if "SATIS" in T or "SATIŞ" in T:
        return "satis"
    if re.search(r"\bKV\b|KV-|\bG ?[123]\b|GRUP|ULS", T):
        return "kv_grup"
    if "HANDIKAP" in T:
        return "handikap"
    if "ŞARTLI" in (t or "").upper() or "SARTLI" in T:
        return "sartli"
    return "diger"


def risk(race, puanlar: dict[str, float]) -> tuple[float, str] | None:
    """(risk, birinci atın no'su) ya da None. puanlar: {no: ekrandaki puan} (koşmayanlar hariç)."""
    M = _model()
    if not M or len(puanlar) < 4:
        return None
    from . import puan as PU
    runs = [r for r in race.runners if not r.scratched and r.no in puanlar]
    F = PU.features([dict(no=r.no, name=r.name, hp=r.hp, kg=r.kg, jockey=r.jockey,
                          galop=r.galop_puan) for r in runs],
                    race.date, int(race.dist or 0), race.surface or "")
    ham = {n: PU.ham(p) ** 1.3 for n, p in puanlar.items()}; t = sum(ham.values())
    p = sorted(((v / t, n) for n, v in ham.items()), reverse=True)
    ps = [x[0] for x in p]; n = len(ps)
    ent = -sum(x * math.log(x) for x in ps if x > 0) / math.log(n)
    col = lambda k: [F[r.no][k] for r in runs if r.no in F]
    def sd(v):
        m = sum(v) / len(v); return (sum((x - m) ** 2 for x in v) / len(v)) ** 0.5
    tp = _tip(race.type)
    surf = race.surface or ""
    d = int(race.dist or 0)
    f = dict(n=n, ent_biz=ent, top4_biz=sum(ps[:4]), p1=ps[0], gap=ps[0] - ps[1], hp_sd=sd(col("hpz")),
             maiden=sum(col("maiden")) / n, ara60=sum(col("ara60")) / n, hiz_sd=sd(col("hiz")),
             galopsuz=sum(col("gmiss")) / n, form_ort=sum(col("form")) / n, handikap=float(tp == "handikap"),
             maiden_k=float(tp == "maiden"), sartli=float(tp == "sartli"), kv=float(tp == "kv_grup"),
             arap=float((race.breed or "") == "A"), cim=float("Çim" in surf), sentetik=float("Sentetik" in surf),
             uzun=float(d >= 1900), kisa=float(0 < d <= 1200),
             logit_bizim1=math.log(max(1e-3, 1 - ps[0]) / max(1e-3, ps[0])))
    z = [(f[k] - M["mu"][i]) / M["sd"][i] for i, k in enumerate(M["cols"])]
    s = M["w"][0] + sum(w * x for w, x in zip(M["w"][1:], z))
    return 1 / (1 + math.exp(-s)), p[0][1]


def dislananlar(races, legs: list[int]) -> dict[str, dict]:
    """{koşu no: {no, risk}} — eşiği aşan koşularda dışlanacak birinci at."""
    M = _model()
    if not M:
        return {}
    from . import settings
    haric = settings.rules()["genel"].get("dislama_haric") or []
    out = {}
    for race in races:
        if race.no not in legs or race.city in haric:
            continue
        pu = {r.no: r.puan for r in race.runners if not r.scratched and r.puan}
        r = risk(race, pu)
        if r and r[0] >= M.get("esik", 0.8):
            out[str(race.no)] = dict(no=r[1], risk=round(r[0], 3))
    return out
