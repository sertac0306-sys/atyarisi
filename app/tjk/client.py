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
from .cities import CITIES, City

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
        self._pcache: dict = {}

    def _get(self, url: str, kind: str, tries: int = 1) -> requests.Response:
        """tries: tjk.org 403/429 verirse kaç kez (60 sn arayla) denenecek. CDN için hep 1."""
        gap = self.min_gap if kind == "tjk" else self.cdn_gap
        with self._lock:
            for attempt in range(tries):
                wait = self._last[kind] + gap - time.monotonic()
                if wait > 0:
                    time.sleep(wait)
                r = self.s.get(url, timeout=60)
                self._last[kind] = time.monotonic()
                if r.status_code not in (403, 429):
                    return r
                if attempt + 1 < tries:
                    log.warning("tjk %s, 60 sn sonra yeniden denenecek", r.status_code)
                    time.sleep(60)
            raise TjkBlocked(f"{url.split('?')[0]} -> HTTP {r.status_code} (istek sınırı / erişim engeli)")

    # --- günün şehirleri ---
    def cities_on(self, day: dt.date) -> list[City]:
        """Günün Türkiye şehirleri: CDN'de o güne ait program CSV'si olan şehirler (tjk.org sayfasına gerek yok)."""
        return [c for c in CITIES if self.program_csv(day, c)]

    # --- HTML sayfaları ---
    def _page(self, kind: str, day: dt.date, c: City, tries: int = 3) -> str:
        url = (f"{BASE}/TR/YarisSever/Info/Sehir/{kind}?SehirId={c.id}"
               f"&QueryParameter_Tarih={quote(day.strftime('%d/%m/%Y'), safe='')}&SehirAdi={quote(c.name)}&Era=today")
        r = self._get(url, "tjk", tries)
        r.raise_for_status()
        return r.text

    def program_html(self, day: dt.date, c: City, tries: int = 3) -> str:
        return self._page("GunlukYarisProgrami", day, c, tries)

    def results_html(self, day: dt.date, c: City) -> str:
        return self._page("GunlukYarisSonuclari", day, c, tries=1)

    def galop_html(self, kosu_kodu: str, at_kodu: str, tries: int = 4) -> str:
        url = f"{BASE}/TR/YarisSever/Info/idmanpisti/Kosu?KosuKodu={kosu_kodu}&Atkodu={at_kodu}"
        r = self._get(url, "tjk", tries=tries)
        r.raise_for_status()
        return r.text

    # --- CSV dosyaları ---
    def _csv(self, kind: str, day: dt.date, c: City) -> str | None:
        url = f"{CDN}/{day:%Y}/{day.isoformat()}/CSV/{kind}/{day:%d.%m.%Y}-{quote(c.name)}-{kind}-TR.csv"
        if kind == "GunlukYarisSonuclari":  # CDN önbelleğini atla (uygulamanın sayfası da böyle okuyor; aksi halde 15-20 dk eski)
            url += f"?t={int(time.time())}"
        r = self._get(url, "cdn")
        if r.status_code == 404:
            return None
        r.raise_for_status()
        return r.content.decode("utf-8-sig", errors="replace")

    def program_csv(self, day: dt.date, c: City, fresh: bool = False) -> str | None:
        key = (day, c.id)
        if fresh or key not in self._pcache:
            self._pcache[key] = self._csv("GunlukYarisProgrami", day, c)
        return self._pcache[key]

    def results_csv(self, day: dt.date, c: City) -> str | None:
        return self._csv("GunlukYarisSonuclari", day, c)
