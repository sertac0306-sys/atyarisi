"""beygir.com/galoplar sayfasından günün galopları (TJK kaynaklı; at başına son 10 çalışma, çaba kodu dahil).

Sayfa sunucuda oluşturulur; tek istekle o günün bütün hipodromlarını verir. /api/ yolları robots.txt'de
kapalı olduğu için kullanılmaz; yalnız herkese açık /galoplar sayfası okunur.
"""
from __future__ import annotations

import re
import unicodedata

import requests
from bs4 import BeautifulSoup

from .. import settings

URL = "https://www.beygir.com/galoplar"
HIP = {"ADA": "Adana", "ANK": "Ankara", "URF": "Şanlıurfa", "ELZ": "Elazığ", "DİY": "Diyarbakır", "DIY": "Diyarbakır",
       "DBK": "Diyarbakır", "İST": "İstanbul", "IST": "İstanbul", "İZM": "İzmir", "IZM": "İzmir", "BUR": "Bursa",
       "KOC": "Kocaeli", "ANT": "Antalya"}


def key(s: str) -> str:
    s = s.replace("İ", "I").replace("ı", "i")
    return "".join(ch for ch in unicodedata.normalize("NFKD", s) if not unicodedata.combining(ch)).upper().strip()


def fetch() -> str:
    r = requests.get(URL, timeout=60, headers={"User-Agent": settings.USER_AGENT})
    r.raise_for_status()
    return r.text


def parse(html: str) -> dict:
    """{şehir anahtarı (ADANA): {koşu no: {at no: [kayıt, ...]}}} – kayıtlar yeniden eskiye."""
    soup = BeautifulSoup(html, "lxml")
    out: dict = {}
    for sec in soup.select("section[data-gallop-venue-panel]"):
        venue = key(sec.get("data-gallop-venue-panel", ""))
        for rp in sec.select("[data-gallop-race-panel]"):
            k = rp.get("data-gallop-race-panel", "").strip()
            for grp in rp.select("details.gallop-group"):
                no = (grp.select_one(".gallop-number") or grp).get_text(strip=True)
                recs = []
                for tr in grp.select("tr.gallop-record"):
                    t = tr.select_one("time")
                    splits = {}
                    for td in tr.select("td.gallop-split"):
                        m = re.match(r"(\d+)", td.get("data-label", ""))
                        v = td.get_text(strip=True)
                        if m and re.match(r"\d+\.\d+\.\d+$", v):
                            splits[m.group(1)] = v
                    city = (tr.select_one("td.gallop-city") or tr).get_text(strip=True)
                    recs.append(dict(tarih=t.get("datetime", "") if t else "", hip=HIP.get(city, city), sureler=splits,
                                     tur=(tr.select_one("td.gallop-workout-type") or tr).get_text(strip=True),
                                     caba=(tr.select_one("td.gallop-work-type") or tr).get_text(strip=True),
                                     zemin=(tr.select_one("td.gallop-ground") or tr).get_text(strip=True)))
                if no.isdigit():
                    out.setdefault(venue, {}).setdefault(k, {})[no] = recs
    return out
