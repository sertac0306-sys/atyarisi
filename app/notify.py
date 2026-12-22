"""Telefona bildirim. Üç kanal desteklenir; ayarlanan her kanala gönderilir:
- ntfy (en kolay: telefona ntfy uygulamasını kurup NTFY_URL'deki konuya abone olun)
- Telegram bot (TELEGRAM_TOKEN + TELEGRAM_CHAT_ID)
- Expo push (ileride kendi uygulaman için: EXPO_PUSH_TOKENS)
"""
from __future__ import annotations

import logging

import requests

from . import settings

log = logging.getLogger(__name__)


def send(title: str, body: str, priority: str = "default", tags: str = "horse_racing") -> None:
    if settings.NTFY_URL:
        try:
            requests.post(settings.NTFY_URL, data=body.encode("utf-8"), timeout=20,
                          headers={"Title": title.encode("utf-8"), "Priority": priority, "Tags": tags})
        except Exception as e:  # bildirim hatası işi durdurmaz
            log.warning("ntfy: %s", e)
    if settings.TELEGRAM_TOKEN and settings.TELEGRAM_CHAT_ID:
        try:
            requests.post(f"https://api.telegram.org/bot{settings.TELEGRAM_TOKEN}/sendMessage", timeout=20,
                          json={"chat_id": settings.TELEGRAM_CHAT_ID, "text": f"{title}\n\n{body}"})
        except Exception as e:
            log.warning("telegram: %s", e)
    if settings.EXPO_TOKENS:
        try:
            requests.post("https://exp.host/--/api/v2/push/send", timeout=20,
                          json=[{"to": t, "title": title, "body": body[:1000]} for t in settings.EXPO_TOKENS])
        except Exception as e:
            log.warning("expo: %s", e)
    if not (settings.NTFY_URL or settings.TELEGRAM_TOKEN or settings.EXPO_TOKENS):
        log.info("BILDIRIM (kanal ayarlı değil): %s | %s", title, body)


def coupon_text(c) -> str:
    legs = " / ".join(("(T) " if int(k) == c.tek_race else "") + "-".join(v) for k, v in c.legs.items())
    tag = "GÖLGE · " if c.shadow else ""
    return (f"{tag}{c.city.title()} {c.bet} · ilk ayak {c.first_time}\n{legs}\n"
            f"{c.komb} komb. · {c.cost_tl:,.2f} TL · tahmini isabet %{c.cov * 100:.2f}")
