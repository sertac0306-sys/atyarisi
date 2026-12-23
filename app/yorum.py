"""Her at için yarış yorumcusu üslubunda kısa Türkçe yorum (kural tabanlı; Claude gerekmez).

Yorumcuların baktığı şeyler sırasıyla: form, mesafe ve pist sicili, değişiklikler (kilo, jokey, handikap puanı,
ara), galop, koşu stili. Katsayı, kural numarası, iç puan ya da kazanma yüzdesi YAZILMAZ (ekranda ayrıca görünüyor).
"""
from __future__ import annotations

import datetime as dt
import re

AYLAR = ["Ocak'ta", "Şubat'ta", "Mart'ta", "Nisan'da", "Mayıs'ta", "Haziran'da", "Temmuz'da", "Ağustos'ta", "Eylül'de",
         "Ekim'de", "Kasım'da", "Aralık'ta"]
YERDE = {"İzmir": "İzmir'de", "Adana": "Adana'da", "Ankara": "Ankara'da", "İstanbul": "İstanbul'da", "Bursa": "Bursa'da",
         "Antalya": "Antalya'da", "Kocaeli": "Kocaeli'nde", "Şanlıurfa": "Şanlıurfa'da", "Elazığ": "Elazığ'da",
         "Diyarbakır": "Diyarbakır'da"}
SEHIR = {"istanbul": "İstanbul", "izmir": "İzmir", "ankara": "Ankara", "bursa": "Bursa", "adana": "Adana",
         "kocaeli": "Kocaeli", "antalya": "Antalya", "sanliurfa": "Şanlıurfa", "elazig": "Elazığ",
         "diyarbakir": "Diyarbakır"}
ZEMIN_AD = {"Kum": "kum", "Çim": "çim", "Sentetik": "sentetik"}
ZEMINDE = {"Kum": "kumda", "Çim": "çimde", "Sentetik": "sentetikte"}
STIL_CUMLE = {"Önde": "önde koştu", "Takip": "öndekileri takip etti", "Geride": "geriden geldi"}


def tr(x: float, n: int = 1) -> str:
    s = f"{x:.{n}f}".replace(".", ",")
    return s[:-2] if s.endswith(",0") else s


def son6(s: str) -> list[str]:
    return ["10+" if x == "0" else x for x in re.findall(r"[KSÇC]?([0-9])", s or "")]


def isim(t: str) -> str:
    t = re.sub(r"\s*AP\s*Apranti\b", " AP", (t or "").strip(), flags=re.I).strip()
    ap = t.endswith(" AP")
    t = t[:-3].strip() if ap else t

    def kelime(w: str) -> str:
        return w[0] + w[1:].replace("I", "ı").replace("İ", "i").lower() if w else w
    m = re.match(r"^((?:[A-ZÇĞİÖŞÜ]{1,3}\.)+)\s*(.*)$", t)
    t = (m.group(1) + " " + " ".join(kelime(w) for w in m.group(2).split())) if m else " ".join(kelime(w) for w in t.split())
    return t.strip() + (" (apranti)" if ap else "")


def _sira(p) -> str:
    return "kazandı" if p == 1 else (f"{p}. oldu" if p else "derece yapamadı")


def _gecmis(name: str, day: dt.date):
    try:
        from .puan import history
        H, _ = history()
        return [e for e in H.get((name or "").strip().upper(), []) if e[0] < day]
    except Exception:
        return []


def _form(r, race, hist) -> list[str]:
    out = []
    if hist:
        e = hist[-1]
        gun = (race.date - e[0]).days
        yer = SEHIR.get(e[7], e[7]) if len(e) > 7 else ""
        out.append(f"Son koşusunda ({gun} gün önce, {yer} {e[2]} m {ZEMIN_AD.get(e[3], e[3])}) {_sira(e[1])}.")
        son = [x[1] for x in hist[-5:]]
        kaz = sum(1 for p in son if p == 1)
        ilk3 = sum(1 for p in son if p and p <= 3)
        if len(son) >= 4:
            if kaz >= 2:
                out.append(f"Son {len(son)} koşusunda {kaz} galibiyeti var, formda.")
            elif ilk3 >= 3:
                out.append(f"Son {len(son)} koşusunun {ilk3}'ünde ilk üçe girdi, istikrarlı.")
            elif not any(p and p <= 5 for p in son):
                out.append(f"Son {len(son)} koşusunda ilk beşe giremedi, formsuz görünüyor.")
        if gun >= 60:
            out.append(f"{gun} günlük aradan dönüyor.")
    else:
        f = son6(r.son6)
        if not f:
            out.append("İlk kez koşacak.")
        else:
            out.append("Son koşusunda " + ("kazandı" if f[-1] == "1" else f"{f[-1]}. oldu") + ".")
    return out


def _sicil(race, hist) -> str | None:
    if not hist or not race.dist:
        return None
    ayni = [e for e in hist if e[3] == race.surface and abs(e[2] - race.dist) <= 100]
    if not ayni:
        if not any(e[3] == race.surface for e in hist):
            z = ZEMINDE.get(race.surface, race.surface)
            return f"{z[0].upper() + z[1:]} ilk koşusu."
        return f"{race.dist} metreye yakın mesafede ilk kez koşuyor."
    if len(ayni) == 1:
        return f"Bu mesafe ve pistteki tek koşusunda {_sira(ayni[0][1])}."
    k = sum(1 for e in ayni if e[1] == 1)
    u = sum(1 for e in ayni if e[1] and e[1] <= 3)
    if k:
        return f"Bu mesafe ve pistte {len(ayni)} koşusunda {k} galibiyeti var."
    if u:
        return f"Bu mesafe ve pistte {len(ayni)} koşusunda {u} kez ilk üçe girdi ama kazanamadı."
    return f"Bu mesafe ve pistte {len(ayni)} koşusunda ilk üçe giremedi."


def _degisim(r, hist) -> list[str]:
    if not hist:
        return []
    e = hist[-1]
    out = []
    try:
        kg = float(str(r.kg).replace(",", ".").split()[0])
        if e[4] is not None and abs(kg - e[4]) >= 1.5:
            out.append(f"son koşusuna göre {tr(abs(kg - e[4]))} kg {'fazla' if kg > e[4] else 'hafif'} taşıyor")
    except (ValueError, TypeError, IndexError):
        pass
    nj = lambda x: re.sub(r"\s*AP(\s*Apranti)?$", "", re.sub(r"\s*AP\s*Apranti\b", "", (x or "").strip(), flags=re.I)).strip()
    jk = nj(r.jockey)
    if jk and e[5] and jk != nj(e[5]):
        out.append(f"jokeyi değişti (önceki koşuda {isim(e[5])})")
    try:
        hp = float(r.hp)
        if e[6] is not None and abs(hp - e[6]) >= 4:
            out.append(f"handikap puanı {tr(e[6], 0)} iken {tr(hp, 0)} oldu")
    except (ValueError, TypeError):
        pass
    return out


def _galop(g: dict) -> str:
    if not g or not g.get("tarih"):
        return "Yakın tarihli galop kaydı yok."
    p = g.get("puan")
    seviye = "" if p is None else ("çok iyi" if p >= 65 else "iyi" if p >= 55 else "orta" if p >= 45 else "zayıf")
    m = re.match(r"(\d{1,2})\.(\d{1,2})\.\d{4}", g["tarih"])
    ne = f"{int(m.group(1))} {AYLAR[int(m.group(2)) - 1]}" if m else g["tarih"]
    hip = g.get("hip") or ""
    s = f"Son galobu {ne} {YERDE.get(hip, hip)}".strip()
    if g.get("mesafe") and g.get("sure"):
        s += f": {g['mesafe']} m {tr(g['sure'], 1)} sn"
        if g.get("s400"):
            s += f", son 400 m {tr(g['s400'], 1)}"
        if g.get("caba"):
            s += f", {g['caba']}"
    s += f" ({seviye})." if seviye else "."
    if (g.get("gun") or 0) > 21:
        s += f" {g['gun']} gündür galop yapmamış."
    return s


def _stil(gecmis: list[str]) -> str | None:
    if not gecmis:
        return None
    from collections import Counter
    c = Counter(gecmis).most_common(1)[0]
    if len(gecmis) >= 2 and c[1] >= 2:
        return f"Son {len(gecmis)} koşusunun {c[1]}'inde {STIL_CUMLE[c[0]]}."
    return f"Son koşusunda {STIL_CUMLE[gecmis[0]]}."


def _bu_kosu(r) -> str | None:
    if not getattr(r, "stil", None) or not r.pos:
        return None
    y = lambda x: f"{x}." if x else "10. sıradan geride"
    return f"Bu koşuda başta {y(r.erken)}, ortada {y(r.orta)}, son düzlükte {y(r.son_duzluk)} sıradaydı; {r.pos}. bitirdi."


def _hiz(r, race) -> str | None:
    """Son 3 koşunun en iyi hız derecesi (aynı hipodrom, mesafe, pist ve ırkın normal derecesine göre) ve alandaki yeri."""
    from . import puan
    d = getattr(race, "date", None)
    if not d:
        return None
    z = puan.hiz(r.name, d)
    if z is None:
        return None
    alan = [x for x in (puan.hiz(o.name, d) for o in race.runners if not o.scratched) if x is not None]
    sira = 1 + sum(1 for x in alan if x > z + 1e-9)
    if z >= 1:
        t = "o koşuların normal derecesinden belirgin hızlı"
    elif z >= 0.3:
        t = "o koşuların normal derecesinden biraz hızlı"
    elif z > -0.3:
        t = "o koşuların normal derecesi civarında"
    else:
        t = "o koşuların normal derecesinden yavaş"
    ek = ""
    if len(alan) >= 4:
        ek = "; alanın en hızlı dereceli atı" if sira == 1 else "; alandaki en hızlı üç dereceden biri" if sira <= 3 else \
             "; alanın en yavaş dereceli atlarından" if sira > len(alan) - 2 else ""
    return f"Son 3 koşusundaki en iyi derecesi {t}{ek}."


def yorum(r, race, rank: int, n: int, kupon: str, gecmis: list[str] | None = None) -> str:
    """r: Runner, race: Race. rank/n/kupon eski imza için duruyor; ekranda ayrıca gösterildiği için yoruma girmiyor."""
    if r.scratched:
        return "Koşmuyor."
    hist = _gecmis(r.name, race.date) if getattr(race, "date", None) else []
    out = []
    bk = _bu_kosu(r)
    if bk:
        out.append(bk)
    out += _form(r, race, hist)
    sc = _sicil(race, hist)
    if sc:
        out.append(sc)
    dg = _degisim(r, hist)
    if dg:
        s = "; ".join(dg)
        out.append(s[0].upper() + s[1:] + ".")
    try:
        hps = sorted({float(x.hp) for x in race.runners if re.fullmatch(r"\d+(\.\d+)?", (x.hp or "").strip())},
                     reverse=True)
        if len(hps) > 3 and float(r.hp) == hps[0]:
            out.append("Alanın en yüksek handikap puanlı atı.")
    except (ValueError, TypeError):
        pass
    try:
        hz = _hiz(r, race)
    except Exception:
        hz = None
    if hz:
        out.append(hz)
    out.append(_galop(r.galop or {}))
    st = _stil(gecmis or [])
    if st:
        out.append(st)
    return " ".join(out)
