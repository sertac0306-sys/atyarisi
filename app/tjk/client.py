"""tjk.org'dan veri çeken HTTP istemcisi. İstekler arası bekleme kurallıdır (tjk.org istek sınırı koyuyor).

Kaynaklar:
- Günlük program / sonuç sayfaları (HTML): www.tjk.org  → at kimliği, eküri, koşmaz, pist, AGF, geç çıkış
- Günlük program / sonuç CSV dosyaları: medya-cdn.tjk.org (statik dosya) → koşu ve at bilgisi, bahis
  başlangıçları, ganyan ve 6'lı ikramiyeleri
Yalnız herkese açık sayfalar okunur; üyelik, giriş veya ücretli bölüm kullanılmaz.
"""
from __future__ import annotations

import datetime as dt
import logging
import re
import threading
import time
from urllib.parse import quote

import requests

from .. import settings
from .cities import BY_NAME, City

log = logging.getLogger(__name__)
BASE = "https://www.tjk.org"
CDN = "https://medya-cdn.tjk.org/raporftp/TJKPDF"


class TjkBlocked(RuntimeError):
    pass


class Tjk:
    def __init__(self, min_gap_s: float | None = None, cdn_gap_s: float = 2.0):
        r = settings.rules()["genel"]
        self.min_gap = r.get("tjk_istek_arasi_sn", 15) if min_gap_s is None else min_gap_s
        self.cdn_gap = cdn_gap_s
        self.s = requests.Session()
        self.s.headers["User-Agent"] = settings.USER_AGENT
        self._last = {"tjk": 0.0, "cdn": 0.0}
        self._lock = threading.Lock()

    def _get(self, url: str, kind: str) -> requests.Response:
        gap = self.min_gap if kind == "tjk" else self.cdn_gap
        with self._lock:
            wait = self._last[kind] + gap - time.monotonic()
            if wait > 0:
                time.sleep(wait)
            for attempt in range(2):
                r = self.s.get(url, timeout=60)
                self._last[kind] = time.monotonic()
                if r.status_code in (403, 429):
                    if attempt == 0:
                        log.warning("tjk %s, 60 sn bekleniyor", r.status_code)
                        time.sleep(60)
                        continue
                    raise TjkBlocked(f"{url.split('?')[0]} -> HTTP {r.status_code} (erişim engellendi ya da istek sınırı)")
                return r
            return r

    # --- günün şehirleri ---
    def cities_on(self, day: dt.date) -> list[City]:
        url = f"{BASE}/TR/YarisSever/Info/Page/GunlukYarisProgrami?QueryParameter_Tarih={day:%d/%m/%Y}"
        html = self._get(url, "tjk").text
        found = []
        for m in re.finditer(r'SehirId=(\d+)[^"]*"[^>]*>\s*([^<(]+?)\s*\((\d+)\. Y\.G\.\)', html):
            c = BY_NAME.get(m.group(2).strip())
            if c and c not in found:
                found.append(c)
        return found

    # --- HTML sayfaları ---
    def _page(self, kind: str, day: dt.date, c: City) -> str:
        url = (f"{BASE}/TR/YarisSever/Info/Sehir/{kind}?SehirId={c.id}"
               f"&QueryParameter_Tarih={quote(day.strftime('%d/%m/%Y'), safe='')}&SehirAdi={quote(c.name)}&Era=today")
        r = self._get(url, "tjk")
        r.raise_for_status()
        return r.text

    def program_html(self, day: dt.date, c: City) -> str:
        return self._page("GunlukYarisProgrami", day, c)

    def results_html(self, day: dt.date, c: City) -> str:
        return self._page("GunlukYarisSonuclari", day, c)

    # --- CSV dosyaları ---
    def _csv(self, kind: str, day: dt.date, c: City) -> str | None:
        url = f"{CDN}/{day:%Y}/{day.isoformat()}/CSV/{kind}/{day:%d.%m.%Y}-{quote(c.name)}-{kind}-TR.csv"
        r = self._get(url, "cdn")
        if r.status_code == 404:
            return None
        r.raise_for_status()
        return r.content.decode("utf-8-sig", errors="replace")

    def program_csv(self, day: dt.date, c: City) -> str | None:
        return self._csv("GunlukYarisProgrami", day, c)

    def results_csv(self, day: dt.date, c: City) -> str | None:
        return self._csv("GunlukYarisSonuclari", day, c)
