"""TJK muhtemelleri (vhs.ebayi.org, tjk.org'un program sayfasındaki "muhtemeller" bağlantısı) ile müşterek havuz payları.

Her koşu için ikili, sıralı ikili ve çifte muhtemel ödemelerinden her atın havuzdaki payını (%) hesaplar:
  ikili  : atın içinde olduğu ikili kombinasyonların payı (1/ödeme ile), toplam %100 olacak şekilde
           (koşuda İKİLİ bahsi yoksa sıralı ikiliden aynı hesap)
  çifte  : bu koşunun ilk ayak olduğu çiftede atın payı
6gneverir.com'daki "Müşterek Normal İkili" ve "Müşterek Çifte" sütunlarıyla aynı hesaptır.
Hata olursa boş döner: AGF/kupon işleri bundan etkilenmez.
"""
from __future__ import annotations

import datetime as dt
import logging
import time
import unicodedata

import requests

log = logging.getLogger(__name__)
MEDYA = "https://vhs-medya.ebayi.org/muhtemeller/s"
CDN = "https://vhs-medya-cdn.ebayi.org/muhtemeller/s"
UA = {"User-Agent": "Mozilla/5.0 atyarisi (kisisel kullanim)", "Referer": "https://vhs.ebayi.org/muhtemeller/"}


def _key(s: str) -> str:
    s = unicodedata.normalize("NFKD", (s or "").replace("ı", "i").replace("İ", "I"))
    return "".join(ch for ch in s if ch.isalnum() and ord(ch) < 128).upper()


def _pay(L: list[dict], mode: str) -> dict[str, float]:
    w: dict[str, float] = {}
    tot = 0.0
    for m in L or []:
        try:
            g = float(str(m.get("G")).replace(",", "."))
        except ValueError:
            continue
        if g <= 0:
            continue
        v = 1 / g; tot += v
        if mode == "ilk":
            w[m["S1"]] = w.get(m["S1"], 0) + v
        else:
            w[m["S1"]] = w.get(m["S1"], 0) + v / 2
            w[m["S2"]] = w.get(m["S2"], 0) + v / 2
    return {k: round(100 * v / tot, 2) for k, v in w.items()} if tot else {}


def paylar(day: dt.date, city_slug: str, ses: requests.Session | None = None) -> dict[int, dict[str, dict]]:
    """{koşu no: {at no: dict(ikili, sirali, cifte, ganyan)}}"""
    ses = ses or requests.Session()
    p = f"{day:%Y/%m/%d}"
    cs = ses.get(f"{MEDYA}/{p}/checksum.json", params={"_": int(time.time())}, headers=UA, timeout=20)
    cs.raise_for_status()
    runs = cs.json().get("runs") or {}
    K = _key(city_slug)
    out: dict[int, dict[str, dict]] = {}
    for rk, hs in runs.items():
        key, _, no = rk.rpartition("-")
        if key != K or not no.isdigit() or len(hs) < 2:
            continue
        r = ses.get(f"{CDN}/{p}/{rk}-full-{hs[1]}.json", headers=UA, timeout=20)
        if r.status_code != 200:
            continue
        B = {b.get("B"): b.get("muhtemeller") for b in (((r.json().get("data") or {}).get("muhtemeller") or {})
                                                         .get("bahisler") or [])}
        ik = _pay(B.get("İKİLİ"), "iki")
        sr = _pay(B.get("SIRALI İKİLİ"), "iki")
        cf = _pay(B.get("ÇİFTE"), "ilk")
        gn = {m["S1"]: m.get("G") for m in (B.get("GANYAN") or [])}
        atlar = set(ik) | set(sr) | set(cf) | set(gn)
        out[int(no)] = {a: dict(ikili=ik.get(a) or sr.get(a), sirali=sr.get(a), cifte=cf.get(a), ganyan=gn.get(a))
                        for a in atlar}
    return out
