"""bankocu.net herkese açık program sayfalarından ek bilgi (Sertaç 31.12).
Sitenin robots.txt'i program/at sayfalarına izin veriyor; günde birkaç kez, istekler arasında bekleyerek okunur.
Her at için: koşu stili etiketi, kaçak ve sprint puanı, sabit ganyan (açılış → şimdi), BANKOCU modelinin kazanma olasılığı;
her koşu için tempo tahmini. Stil, bizim video verimiz olmayan atlarda tek kaçak hesabına yedek olarak girer;
geri kalanı test için biriktirilir (puana/kupona girmez)."""
from __future__ import annotations

import datetime as dt
import html
import json
import re
import time

from .settings import DATA_DIR

UA = {"User-Agent": "Mozilla/5.0 (atyarisi kisisel takip)"}
DIR = DATA_DIR / "bankocu"


def _f(x):
    try:
        return float(str(x).replace(".", "").replace(",", ".")) if x is not None else None
    except ValueError:
        return None


def parse(t: str) -> dict:
    t = re.sub(r"<svg.*?</svg>", "", t, flags=re.S)
    out = {"tempo": None, "gruplar": {}, "atlar": {}}
    m = re.search(r"<h2>Tempo tahmini:\s*([^<]+)</h2>", t)
    out["tempo"] = html.unescape(m[1]).strip() if m else None
    m = re.search(r'<ul class="tempo-ozet">(.*?)</ul>', t, re.S)
    if m:
        for lab, rest in re.findall(r"<li><b>(.*?):</b>(.*?)</li>", m[1], re.S):
            lab = re.sub(r"[^\wçğıöşüÇĞİÖŞÜ ()]", "", html.unescape(lab)).strip()
            out["gruplar"][lab] = [int(x) for x in re.findall(r"(\d+)\s+[^,]+", html.unescape(rest))]
    pos = [(m.start(), m[1], html.unescape(m[2]).strip()) for m in re.finditer(r'class="at-ad" href="at/(\d+)[^"]*"[^>]*>([^<]+)</a>', t)]
    for i, (p, aid, ad) in enumerate(pos):
        a = t.rfind("<tr", 0, p)
        nx = t.rfind("<tr", 0, pos[i + 1][0]) if i + 1 < len(pos) else len(t)
        seg = t[a if a >= 0 else p:nx if nx > p else len(t)]
        no = re.findall(r'class="no no-duz[^"]*">(\d+)<', seg)
        if not no:
            continue
        d = out["atlar"].setdefault(no[-1], {"ad": ad, "id": aid})
        s = re.search(r'class="stil-rozet[^"]*" title="([^"]*)"><span class="at-sinyal-metin">([^<]*)<', seg)
        if s:
            ti = html.unescape(s[1])
            d["stil"] = html.unescape(s[2]).strip()
            k = re.search(r"Kaçak puanı (\d+)", ti); sp = re.search(r"Sprint puanı (\d+)", ti)
            d["kacak"] = int(k[1]) if k else None; d["sprint"] = int(sp[1]) if sp else None
        sg = re.search(r"Sabit ganyan ([\d,]+) → ([\d,]+)", seg)
        if sg:
            d["sabit_acilis"], d["sabit"] = _f(sg[1]), _f(sg[2])
        else:
            sg = re.search(r"Sabit ganyan ([\d,]+)\s*:", seg)
            if sg:
                d["sabit"] = _f(sg[1])
        mo = re.search(r"kazanma olasılığını %(\d+)", seg)
        if mo:
            d["bankocu_p"] = int(mo[1])
        pu = re.search(r"([\d,]+)/100 BANKOCU puanıyla", seg)
        if pu:
            d["bankocu_puan"] = _f(pu[1])
    return out


def topla(day: dt.date, kosular: list[tuple[str, int]], bekle: float = 1.5) -> int:
    """kosular: [(şehir slug, koşu no)] → data/bankocu/<gün>.json (her çağrıda saatli ek kayıt)."""
    import requests
    DIR.mkdir(parents=True, exist_ok=True)
    f = DIR / f"{day.isoformat()}.json"
    J = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    from zoneinfo import ZoneInfo
    saat = dt.datetime.now(ZoneInfo("Europe/Istanbul")).strftime("%H:%M")
    n = 0
    for city, k in kosular:
        try:
            r = requests.get(f"https://bankocu.net/program/{city}/{day.isoformat()}/{k}", headers=UA, timeout=30)
            if r.status_code != 200:
                continue
            p = parse(r.text)
            if not p["atlar"]:
                continue
            J.setdefault(f"{city}|{k}", {})[saat] = p; n += 1
        except Exception:
            continue
        time.sleep(bekle)
    f.write_text(json.dumps(J, ensure_ascii=False), encoding="utf-8")
    return n


def son(day: dt.date, city: str, k: int) -> dict | None:
    f = DIR / f"{day.isoformat()}.json"
    if not f.exists():
        return None
    v = json.loads(f.read_text(encoding="utf-8")).get(f"{city}|{k}") or {}
    return v[max(v)] if v else None
