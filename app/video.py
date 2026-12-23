"""Koşu videosunu "izler": tjk video dosyasındaki alt şeritten (at numaraları koşu sırasıyla, renkli kutular)
her atın koşu içindeki yerini okur. Claude gerekmez; OpenCV ile çalışır.

Şerit 854x480 küçük videoda y≈380-399 arasında, en fazla 10 kutu (öndekinden arkaya). Kutu rengi at numarasına
göre sabittir (1 kırmızı, 2 mavi, 3 turuncu ...); iki haneli numaralar ayrıca rakam sayısıyla ayrılır.
Sonuç: her at için erken / orta / son düzlük sırası ve stil (Önde / Takip / Geride).
"""
from __future__ import annotations

import datetime as dt
import logging
import os
import tempfile

import numpy as np
import requests

log = logging.getLogger(__name__)

CX = [int(237 + 55.8 * i) for i in range(10)]
COL = {'1': [40, 28, 234], '2': [185, 20, 3], '3': [22, 136, 225], '4': [50, 158, 35], '5': [3, 1, 2],
       '6': [160, 10, 112], '7': [250, 161, 3], '8': [18, 30, 88], '9': [68, 166, 202], '10': [219, 122, 136],
       '11': [48, 92, 33], '12': [90, 10, 206], '14': [98, 150, 145], '15': [101, 100, 207]}
LIGHT = {'13': [164, 190, 215], '16': [238, 222, 165]}  # açık zeminli kutular (beyaz yazı zor okunur)
COL = {k: np.array(v, float) for k, v in COL.items()}
LIGHT = {k: np.array(v, float) for k, v in LIGHT.items()}


def _cv2():
    import cv2  # isteğe bağlı bağımlılık
    return cv2


def boxes(fr) -> list[dict]:
    cv2 = _cv2()
    out = []
    for cx in CX:
        box = fr[380:399, cx - 18:cx + 18]
        inner = fr[382:397, cx - 16:cx + 16]
        raw = np.median(inner.reshape(-1, 3), 0).astype(float)
        hsv = cv2.cvtColor(box, cv2.COLOR_BGR2HSV)
        wh = ((hsv[..., 1] < 70) & (hsv[..., 2] > 170)).astype(np.uint8)
        light = wh.mean() > 0.45
        nonw = box[wh == 0]
        col = np.median(nonw, 0).astype(float) if len(nonw) else raw
        n, lab, st, cen = cv2.connectedComponentsWithStats(wh, 8)
        comps = [s for s in st[1:] if s[4] >= 6 and 9 <= s[3] <= 19 and s[2] <= 17]
        sat = float(np.median(cv2.cvtColor(inner, cv2.COLOR_BGR2HSV)[..., 1]))
        empty = (not comps and not light) or (sat < 25 and raw.mean() > 225)  # boş/beyaz alan
        out.append(dict(col=col, raw=raw, nd=len(comps), light=light, empty=empty))
    return out


def ident(b: dict, cands: list[str]) -> str | None:
    if b["empty"]:
        return None
    if b["light"]:
        best = sorted((np.abs(b["raw"] - v).sum(), k) for k, v in LIGHT.items() if k in cands)
        return best[0][1] if best and best[0][0] < 90 else None
    pool = [c for c in cands if len(c) == b["nd"]] or list(cands)
    known = sorted((np.abs(b["col"] - COL[c]).sum(), c) for c in pool if c in COL)
    if known and known[0][0] < 90:
        return known[0][1]
    unk = [c for c in pool if c not in COL and c not in LIGHT]
    return unk[0] if len(unk) == 1 else None


def video_url(day: dt.date, city_id: int, race_no: int) -> list[str]:
    yy = day.strftime("%y%m%d")
    return [f"https://video-cdn.tjk.org/videoftp/{day.year}/{m}/{yy}{city_id}{race_no}_m.mp4"
            for m in (f"{day.month:02d}", str(day.month))]


def sequence(path: str, cands: list[str], step: float = 2.0) -> list[tuple[float, list]]:
    cv2 = _cv2()
    cap = cv2.VideoCapture(path)
    fps = cap.get(5) or 25
    n = int(cap.get(7))
    seq = []
    t = 4.0
    while t < n / fps - 0.5:
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(t * fps))
        ok, fr = cap.read()
        if not ok:
            break
        if fr.shape[1] != 854:
            fr = cv2.resize(fr, (854, 480))
        ids = [ident(b, cands) for b in boxes(fr)]
        got = [i for i in ids if i]
        if len(got) >= 3:
            seq.append((t, ids))
        t += step
    cap.release()
    # yarış öncesi şerit numaraları sırayla gösterir (1,2,3,...): onları at
    def asc(ids):
        x = [int(i) for i in ids if i]
        return x == sorted(x) and len(x) >= 4
    while seq and asc(seq[0][1]):
        seq.pop(0)
    return seq


def analyse(seq: list[tuple[float, list]], cands: list[str]) -> dict[str, dict]:
    """her at: erken, orta, son düzlük sırası ('10+' = görünmüyor) ve stil."""
    if len(seq) < 4:
        return {}
    t0, t1 = seq[0][0], seq[-1][0]

    def at(frac):
        tt = t0 + frac * (t1 - t0)
        return min(seq, key=lambda s: abs(s[0] - tt))[1]
    E, M, L = at(0.25), at(0.5), at(0.9)
    nrun = len(cands)
    out = {}
    for c in cands:
        def pos(ids):
            return ids.index(c) + 1 if c in ids else None
        e, m, l_ = pos(E), pos(M), pos(L)
        ev = e or 11
        mv = m or 11
        avg = (ev + mv) / 2
        stil = "Önde" if avg <= max(2, nrun * 0.25) else ("Geride" if avg > min(nrun * 0.65, 9) else "Takip")
        out[c] = dict(erken=e, orta=m, son=l_, stil=stil)
    return out


def watch(day: dt.date, city_id: int, race_no: int, cands: list[str]) -> dict[str, dict] | None:
    """Videoyu indirir, şeridi okur. Video yoksa None."""
    for u in video_url(day, city_id, race_no):
        try:
            r = requests.get(u, timeout=120, stream=True)
            if r.status_code != 200:
                continue
            fd, path = tempfile.mkstemp(suffix=".mp4")
            with os.fdopen(fd, "wb") as f:
                for ch in r.iter_content(1 << 20):
                    f.write(ch)
            try:
                return analyse(sequence(path, cands), cands)
            finally:
                os.remove(path)
        except Exception as e:
            log.warning("video %s: %s", u, e)
    return None
