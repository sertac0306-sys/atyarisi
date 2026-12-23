"""Her at için verilerden kurulan kısa Türkçe yorum (kural tabanlı; Claude gerekmez).

İlke: okuyan kişi kural numarası, katsayı ya da iç puan görmez. 3-5 kısa cümle: kupon kararı ve şans, form,
galop, en fazla üç belirleyici etken (yalnız etkisi kayda değer olanlar), kilo/jokey/kulvar.
"""
from __future__ import annotations

import re

AYLAR = ["Ocak'ta", "Şubat'ta", "Mart'ta", "Nisan'da", "Mayıs'ta", "Haziran'da", "Temmuz'da", "Ağustos'ta", "Eylül'de",
         "Ekim'de", "Kasım'da", "Aralık'ta"]
YERDE = {"İzmir": "İzmir'de", "Adana": "Adana'da", "Ankara": "Ankara'da", "İstanbul": "İstanbul'da", "Bursa": "Bursa'da",
         "Antalya": "Antalya'da", "Kocaeli": "Kocaeli'nde", "Şanlıurfa": "Şanlıurfa'da", "Elazığ": "Elazığ'da",
         "Diyarbakır": "Diyarbakır'da"}
PIST = {"K": "kum", "S": "sentetik", "Ç": "çim", "C": "çim"}


def tr(x: float, n: int = 1) -> str:
    s = f"{x:.{n}f}".replace(".", ",")
    return s[:-2] if s.endswith(",0") else s


def son6(s: str) -> list[str]:
    """'K7K9S2S1S2S3' -> ['7','9','2','1','2','3'] (eskiden yeniye; 0 = 10 ve sonrası)."""
    return ["10+" if x == "0" else x for x in re.findall(r"[KSÇC]?([0-9])", s or "")]


def isim(t: str) -> str:
    """'M.A.AKGÖBEK AP' -> 'M.A. Akgöbek (apranti)'; 'ÇERKES ENVER' -> 'Çerkes Enver'."""
    t = (t or "").strip()
    ap = t.endswith(" AP")
    t = t[:-3] if ap else t

    def kelime(w: str) -> str:
        if not w:
            return w
        low = w.replace("I", "ı").replace("İ", "i").lower()
        return w[0] + low[1:]
    m = re.match(r"^((?:[A-ZÇĞİÖŞÜ]{1,3}\.)+)\s*(.*)$", t)
    if m:
        t = m.group(1) + " " + " ".join(kelime(w) for w in m.group(2).split())
    else:
        t = " ".join(kelime(w) for w in t.split())
    return t.strip() + (" (apranti)" if ap else "")


def _tarih(s: str) -> str:
    m = re.match(r"(\d{1,2})\.(\d{1,2})\.\d{4}", s or "")
    return f"{int(m.group(1))} {AYLAR[int(m.group(2)) - 1]}" if m else (s or "")


def _form(r) -> str | None:
    f = son6(r.son6)
    if not f:
        return "İlk kez koşacak."
    son = list(reversed(f))[:3]  # en yenisi başta
    kaz = sum(1 for x in f if x == "1")
    ilk3 = sum(1 for x in f if x in ("1", "2", "3"))
    s = "Son koşusunda " + ("kazandı" if son[0] == "1" else f"{son[0]}. oldu")
    if len(son) > 1:
        s += ", ondan öncekilerde " + " ve ".join(f"{x}." for x in son[1:]) + " oldu"
    s += "."
    if len(f) >= 4:
        if kaz >= 2:
            s += f" Son {len(f)} koşusunda {kaz} galibiyeti var."
        elif ilk3 == 0:
            s += f" Son {len(f)} koşusunda ilk üçe giremedi."
    return s


def _galop(g: dict) -> str:
    if not g or not g.get("tarih"):
        return "Yakın tarihli galop kaydı yok."
    p = g.get("puan")
    seviye = "" if p is None else (" çok iyi" if p >= 65 else " iyi" if p >= 55 else " orta" if p >= 45 else " zayıf")
    hip = g.get("hip") or ""
    s = f"{_tarih(g['tarih'])} {YERDE.get(hip, hip)}".strip()
    if g.get("mesafe") and g.get("sure"):
        s += f" {g['mesafe']} metreyi {tr(g['sure'], 1)} saniyede"
        s += f" {g['caba']} koştu" if g.get("caba") else " koştu"
    else:
        s += " galop yaptı"
    s += f"; bu{seviye} bir galop" if seviye else ""
    if (g.get("gun") or 0) > 21:
        s += f" ve {g['gun']} gün önceydi"
    s += "."
    return s[0].upper() + s[1:]


# Model notlarını sade cümleye çevir. (desen, cümle üretici); katsayı 1'e çok yakınsa yazılmaz.
def _f(note: str) -> float | None:
    m = re.search(r"×\s*([\d.,]+)", note)
    return float(m.group(1).replace(",", ".")) if m else None


def _etkenler(notes: list[str]) -> list[str]:
    out = []
    for n in notes or []:
        f = _f(n)
        guclu = f is not None and abs(f - 1) >= 0.07
        if "aynı mesafe/pist derecesi koşuda 1" in n:
            out.append("bu mesafe ve pistte alandaki en iyi dereceye sahip")
        elif re.search(r"\bhız 1\b", n) and guclu:
            out.append("son koşularındaki hız alanın en iyisi")
        elif "sentetikte galibiyeti var" in n:
            out.append("sentetik pistte kazanmışlığı var")
        elif "son koşuya göre" in n and "kg" in n:
            m = re.search(r"([+-]\d+(?:[.,]\d+)?) kg", n)
            if m:
                kg = float(m.group(1).replace(",", "."))
                out.append(f"son koşusuna göre {tr(abs(kg))} kg {'fazla' if kg > 0 else 'az'} taşıyor")
        elif "karma koşuda dişi" in n:
            out.append("erkeklerle koşan bir dişi")
        elif n.startswith("174 jokey") and guclu:
            out.append("jokeyi bu sezon iyi kazanıyor" if f > 1 else "jokeyinin kazanma oranı düşük")
        elif n.startswith("174 antrenör") and guclu:
            out.append("antrenörü formda" if f > 1 else "antrenörünün atları son dönemde az kazanıyor")
        elif "60" in n and "ara" in n and "gün" in n:
            out.append("uzun aradan dönüyor")
        elif "ilk koşu" in n and "İzmir" in n:
            out.append("İzmir'de ilk kez koşuyor")
        elif "pist değişti" in n:
            out.append("pist değiştiriyor")
    seen, res = set(), []
    for x in out:
        if x not in seen:
            seen.add(x); res.append(x)
    return res[:3]


STIL_CUMLE = {"Önde": "önde koştu", "Takip": "öndekileri takip etti", "Geride": "geriden geldi"}


def _stil(gecmis: list[str]) -> str | None:
    if not gecmis:
        return None
    from collections import Counter
    c = Counter(gecmis).most_common(1)[0]
    if len(gecmis) >= 2 and c[1] >= 2:
        return f"Son {len(gecmis)} koşusunun {c[1]}'inde {STIL_CUMLE[c[0]]}."
    return f"Son koşusunda {STIL_CUMLE[gecmis[0]]}."


def _bu_kosu(r) -> str | None:
    """Koşu bittiyse videodan okunan seyir."""
    if not getattr(r, "stil", None) or not r.pos:
        return None
    y = lambda x: f"{x}." if x else "10. sıradan geride"
    return (f"Bu koşuda başta {y(r.erken)}, ortada {y(r.orta)}, son düzlükte {y(r.son_duzluk)} sıradaydı ve "
            f"{r.pos}. bitirdi.")


def yorum(r, race, rank: int, n: int, kupon: str, gecmis: list[str] | None = None) -> str:
    """r: Runner, race: Race, rank: model sırası (1 = en olası), kupon: 'tek' / 'var' / 'yok' / ''"""
    if r.scratched:
        return "Koşmuyor."
    out = []
    sans = f"%{tr(r.p * 100, 0)}" if r.p is not None else None
    if rank == 1:
        bas = f"Koşunun favorisi; kazanma şansı {sans}." if sans else "Koşunun favorisi."
    elif sans:
        bas = f"Kazanma şansı {sans}, koşuda {rank}. sırada."
    else:
        bas = ""
    if kupon == "tek":
        bas += " Kuponda bu ayağın tek atı."
    elif kupon == "var":
        bas += " Kuponda."
    elif kupon == "yok" and rank <= 3:
        bas += " Şansı olmasına rağmen kupona sığmadı."
    if bas.strip():
        out.append(bas.strip())
    bk = _bu_kosu(r)
    if bk:
        out.append(bk)
    fm = _form(r)
    if fm:
        out.append(fm)
    st = _stil(gecmis or [])
    if st:
        out.append(st)
    try:
        hp = float(r.hp)
        hps = sorted({float(x.hp) for x in race.runners if re.fullmatch(r"\d+(\.\d+)?", (x.hp or "").strip())},
                     reverse=True)
        if hps and hp == hps[0]:
            out.append("Alanın en yüksek handikap puanlı atı.")
    except (ValueError, TypeError):
        pass
    e = _etkenler(r.notes)
    if e:
        s = "; ".join(e)
        out.append(s[0].upper() + s[1:] + ".")
    out.append(_galop(r.galop or {}))
    bilgi = []
    if r.kg:
        bilgi.append(f"{r.kg.split()[0].replace('.', ',')} kg")
    if r.jockey:
        bilgi.append(f"jokey {isim(r.jockey)}")
    if r.start:
        k = re.sub(r"\D.*", "", r.start)
        if k:
            bilgi.append(f"{k}. kulvar")
    if bilgi:
        b = ", ".join(bilgi)
        out.append(b[0].upper() + b[1:] + ".")
    return " ".join(out)
