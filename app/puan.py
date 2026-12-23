"""Formülle hesaplanan mackolik puanı (v1).

v1: 12.10–16.12 arasındaki 517 koşuda (At Puanları + sonuçlar) koşu içi lojit ile uydurulmuş ağırlıklar
(config/puan_v1.json). Zaman bloklu 5 katlı çapraz doğrulamada Claude'un elle verdiği puandan biraz daha iyi:
log-olabilirlik −1,969 (Claude −2,008), favori kazanma %29,2 (%26,7), kazanan ilk 3'te %61,5 (%60,5), ilk 4'te %70,4 (%71,4).
Özellikler: handikap puanı (koşu içi z), son 4 koşu formu, hiç koşmamış, koşu sayısı, ara, 60+ gün ara, son koşu 1./2-3.,
son 6 koşuda galibiyet ve ilk 3, galop puanı, galop yok, jokeyin son 90 gün kazanma oranı, aynı zemin ve ±200 m'de ilk 3 oranı, kilo.
Puan = 60 × exp(skor / 1,3) – böylece puan^1,3 olasılıkla orantılıdır; 1-200 arasında sınırlanır.
"""
from __future__ import annotations

import collections
import datetime as dt
import json
import math
import re
from functools import lru_cache

from .settings import ENGINE_DIR, ROOT

VERSION = "puan-v1 (uydurulmuş lojit, 517 koşu)"
PTS = {1: 100, 2: 80, 3: 65, 4: 50, 5: 40, 6: 30, 7: 20, 8: 15, 9: 10}


@lru_cache
def _model():
    return json.loads((ROOT / "config" / "puan_v1.json").read_text(encoding="utf-8"))


@lru_cache
def history():
    """engine/yil.txt'den at geçmişi ve jokey kazanma kayıtları."""
    H, J = collections.defaultdict(list), collections.defaultdict(list)
    cur = R = None
    for ln in (ENGINE_DIR / "yil.txt").read_text(encoding="utf-8").splitlines():
        if ln.startswith("#"):
            d, c = ln[1:].split("|"); cur = (dt.date.fromisoformat(d), c); continue
        if ln.startswith("R|"):
            f = ln.split("|"); R = (int(f[3] or 0), f[4]); continue
        p = ln.split("|")
        if len(p) < 13 or cur is None:
            continue
        pos = int(p[2]) if p[2].isdigit() else None
        H[p[0].strip().upper()].append((cur[0], pos, R[0], R[1], _f(p[4]), p[5].strip(), _f(p[11]), cur[1]))
        J[p[5].split(" AP")[0].strip()].append((cur[0], pos == 1))
    for v in H.values():
        v.sort(key=lambda x: x[0])
    return H, J


def _f(x):
    try:
        return float(str(x).replace(",", ".").split("+")[0].strip())
    except (ValueError, TypeError):
        return None


def race_puan(runners: list[dict], day: dt.date | None = None, dist: int = 0, surface: str = "",
              city: str = "") -> dict[str, float]:
    """runners: [{no, name, hp, kg, jockey, galop}] -> {no: puan}. Şehrin kendi ağırlıkları varsa onlar kullanılır."""
    M = _model(); K = M["K"]
    W = (M.get("sehirler") or {}).get(city, {}).get("w") or M["w"]
    H, J = history()
    day = day or dt.date.today()
    hps = [_f(r.get("hp")) for r in runners if _f(r.get("hp")) is not None]
    mu = sum(hps) / len(hps) if hps else 0
    sd = (sum((h - mu) ** 2 for h in hps) / len(hps)) ** 0.5 if len(hps) > 1 else 1
    sd = sd or 1
    kgs = [_f(r.get("kg")) for r in runners if _f(r.get("kg"))]
    kgm = sum(kgs) / len(kgs) if kgs else 0
    out = {}
    for r in runners:
        hist = [e for e in H.get((r.get("name") or "").strip().upper(), []) if e[0] < day]
        h4 = hist[-4:]; ws = [0.4, 0.3, 0.2, 0.1][: len(h4)]
        form = sum(PTS.get(e[1], 5) * w for e, w in zip(reversed(h4), ws)) / sum(ws) if h4 else 40
        hp = _f(r.get("hp"))
        ara = (day - hist[-1][0]).days if hist else 0
        last = hist[-1][1] if hist else None
        jk = (r.get("jockey") or "").split(" AP")[0].strip()
        jl = [w for d, w in J.get(jk, []) if 0 < (day - d).days <= 90]
        same = [e for e in hist if e[3] == surface and abs(e[2] - dist) <= 200]
        g = r.get("galop")
        x = dict(hpz=(hp - mu) / sd if hp is not None else -1, form=form / 100, maiden=float(not hist),
                 lnp=math.log1p(len(hist)), ara=min(ara, 200) / 100, ara60=float(ara >= 60), last1=float(last == 1),
                 last23=float(last in (2, 3)), win6=sum(1 for e in hist[-6:] if e[1] == 1),
                 top6=sum(1 for e in hist[-6:] if e[1] and e[1] <= 3) / 6,
                 g=((g if g is not None else 50) - 50) / 10, gmiss=float(g is None),
                 jr=(sum(jl) + 0.9) / (len(jl) + 10) * 10,
                 s3=(sum(1 for e in same if e[1] and e[1] <= 3) + 0.6) / (len(same) + 2),
                 kg=((_f(r.get("kg")) or kgm) - kgm) / 2)
        s = sum(W[i] * (x[k] - M["mu"][i]) / M["sd"][i] for i, k in enumerate(K))
        out[r["no"]] = round(max(1.0, min(200.0, 60 * math.exp(s / 1.3))), 1)
    return out


def form_score(son6: str) -> float | None:
    """'K0K9K7K5K3K5' -> son 4 koşu (en sağdaki en yeni) ağırlıklı puan, 0-100 (bilgi amaçlı)."""
    places = re.findall(r"[KSÇ]?([0-9])", son6 or "")
    if not places:
        return None
    last = list(reversed(places))[:4]
    ws = [0.4, 0.3, 0.2, 0.1][: len(last)]
    return sum(PTS.get(int(p) or 10, 5) * w for p, w in zip(last, ws)) / sum(ws)
