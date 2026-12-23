"""yenibeygir.com koşu galop sayfalarından (binici kilosu dahil) geçmiş galopları toplar.
Kullanım: python scripts/galop_kg_arsiv.py 2026-06-01 2026-06-30 cikti.csv
Koşu listesi engine/yil.txt'den gelir. Yalnız koşudan önceki 45 gün içindeki galoplar yazılır.
"""
import csv, datetime as dt, os, re, sys, time
import requests
from bs4 import BeautifulSoup

UA = {"User-Agent": "Mozilla/5.0 (atyarisi arastirma)"}


def kosular(d0, d1):
    day = city = None
    seen = set()
    for l in open("engine/yil.txt", encoding="utf-8"):
        if l.startswith("#"):
            day, city = l[1:].strip().split("|")
        elif l.startswith("R|") and d0 <= day <= d1:
            no = l.split("|")[1]
            if (day, city, no) not in seen:
                seen.add((day, city, no))
                yield day, city, no


def sayi(td):
    s = td.get_text(strip=True)
    return s


def parse(html, day):
    soup = BeautifulSoup(html, "lxml")
    t = soup.select_one("table.at_Galoplar")
    if not t:
        return []
    out, no, at = [], None, None
    lim = dt.date.fromisoformat(day)
    for tr in t.select("tbody tr"):
        g = tr.select_one("td.g")
        if g:
            n = g.select_one(".atno"); a = g.select_one(".atisimlink")
            no = n.get_text(strip=True) if n else None
            at = a.get_text(strip=True) if a else None
            continue
        tds = tr.find_all("td")
        if len(tds) < 12 or not no:
            continue
        m = re.match(r"(\d\d)\.(\d\d)\.(\d{4})", tds[0].get_text(strip=True))
        if not m:
            continue
        gd = dt.date(int(m[3]), int(m[2]), int(m[1]))
        if not (0 < (lim - gd).days <= 45):
            continue
        cal = tds[10].get_text(strip=True)
        out.append([no, at, gd.isoformat(), tds[1].get_text(strip=True), tds[2].get_text(strip=True),
                    tds[3].get_text(" ", strip=True)] + [tds[i].get_text(strip=True) for i in range(4, 10)]
                   + [cal, tds[11].get_text(" ", strip=True)])
    return out


def main(d0, d1, outp):
    s = requests.Session(); s.headers.update(UA)
    f = open(outp, "w", newline="", encoding="utf-8"); w = csv.writer(f)
    w.writerow(["tarih", "sehir", "kosu", "no", "at", "g_tarih", "g_sehir", "kg", "binici",
                "s400", "s600", "s800", "s1000", "s1200", "s1400", "calisma", "pist"])
    ok = bad = 0
    for day, city, no in kosular(d0, d1):
        d = dt.date.fromisoformat(day)
        url = f"https://yenibeygir.com/{d:%d-%m-%Y}/{city}/{no}/galoplar"
        for deneme in range(3):
            try:
                r = s.get(url, timeout=30)
                if r.status_code == 429:
                    time.sleep(20); continue
                break
            except Exception:
                time.sleep(5); r = None
        if r is None or r.status_code != 200:
            bad += 1; print("yok", url, getattr(r, "status_code", None), flush=True)
        else:
            rows = parse(r.text, day); ok += 1
            for x in rows:
                w.writerow([day, city, no] + x)
            f.flush()
        time.sleep(1.2)
    print("sayfa", ok, "yok", bad)


if __name__ == "__main__":
    main(*sys.argv[1:4])
