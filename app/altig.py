"""6gneverir.com'dan müşterek havuz payları: her at için AGF, müşterek sıralı ikili, normal ikili ve çifte (%).

Site her hipodrom için altılı bazında (1. ve 2. AGF tablosu) 6 ayaklık liste verir. Ayaklar koşu numarasına
altılının ilk koşusundan çevrilir. Hata olursa sessizce boş döner: AGF/kupon işleri bundan etkilenmez.
"""
from __future__ import annotations

import datetime as dt
import logging
import unicodedata

import requests

log = logging.getLogger(__name__)
BASE = "https://6gneverir.com/api"
UA = {"User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) "
                    "Version/18.0 Mobile/15E148 Safari/604.1",
      "Referer": "https://6gneverir.com/", "Accept": "application/json"}


def _key(s: str) -> str:
    s = unicodedata.normalize("NFKD", (s or "").replace("ı", "i").replace("İ", "I"))
    return "".join(ch for ch in s if ch.isalnum() and ord(ch) < 128).upper()


def hipodromlar(day: dt.date, ses: requests.Session | None = None) -> dict[str, dict]:
    ses = ses or requests.Session()
    r = ses.get(f"{BASE}/hippodromes", headers=UA, timeout=20)
    r.raise_for_status()
    out = {}
    for h in r.json().get("data") or []:
        if h.get("abroad") or h.get("date") != day.strftime("%d/%m/%Y"):
            continue
        out[_key(h.get("location") or h.get("name"))] = h
    return out


def paylar(day: dt.date, city_slug: str, altili_baslari: list[int], ses: requests.Session | None = None
           ) -> dict[int, dict[str, dict]]:
    """{koşu no: {at no: dict(agf, sirali, normal, cifte)}}. altili_baslari: [1. altılının ilk koşusu, 2.nin ...]."""
    ses = ses or requests.Session()
    H = hipodromlar(day, ses).get(_key(city_slug))
    if not H:
        return {}
    r = ses.get(f"{BASE}/favorites", headers=UA, timeout=20,
                params=dict(date=day.strftime("%d/%m/%Y"), id=H["id"], key=H["key"]))
    r.raise_for_status()
    out: dict[int, dict[str, dict]] = {}
    for ai, alt in enumerate(r.json().get("data") or []):
        if ai >= len(altili_baslari):
            break
        for li, leg in enumerate(alt or []):
            k = altili_baslari[ai] + li
            if k in out:  # iki altılıya giren koşu: ilk altılının tablosu kullanılır
                continue
            out[k] = {str(h["no"]): dict(agf=h.get("favorite_rate"), sirali=h.get("musterek_sirali") or None,
                                         normal=h.get("musterek_normal") or None, cifte=h.get("cifte") or None)
                      for h in (leg.get("horses") or []) if h.get("run", True)}
    return out
