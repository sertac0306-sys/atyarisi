"""Her at için verilerden kurulan kısa Türkçe yorum (kural tabanlı; Claude gerekmez)."""
from __future__ import annotations

import re


def tr(x: float, n: int = 1) -> str:
    return f"{x:.{n}f}".replace(".", ",")


def _yer(ch: str) -> str:
    return "10+" if ch == "0" else ch


def son6(s: str) -> list[str]:
    return [_yer(x) for x in re.findall(r"[KSÇ]?([0-9])", s or "")]


def kisi(t: str) -> str:
    return (t or "").replace(" AP", " (apranti)").strip()


def yorum(r, race, rank: int, n: int, kupon: str) -> str:
    """r: Runner, race: Race, rank: model sırası (1 = en olası), kupon: 'tek' / 'var' / 'yok' / ''"""
    if r.scratched:
        return "Koşmuyor."
    out = []
    if r.p is not None:
        out.append(f"Model şansı %{tr(r.p * 100)} ile koşuda {rank}./{n} sırada; puanı {tr(r.puan)}." if r.puan is not None
                   else f"Model şansı %{tr(r.p * 100)} ile koşuda {rank}./{n} sırada.")
    if kupon == "tek":
        out.append("Kuponda bu ayağın tek atı.")
    elif kupon == "var":
        out.append("Kuponda yer alıyor.")
    elif kupon == "yok":
        out.append("Kupona girmedi.")
    try:
        hp = float(r.hp)
        hps = sorted({float(x.hp) for x in race.runners if (x.hp or "").replace(".", "").isdigit()}, reverse=True)
        out.append(f"Handikap puanı {r.hp}; alandaki {hps.index(hp) + 1}. en yüksek handikap puanı.")
    except (ValueError, TypeError):
        pass
    f = son6(r.son6)
    if f:
        out.append(f"Son koşuları (eskiden yeniye) {'-'.join(f)}; son koşusunda {f[-1]}. oldu.")
    else:
        out.append("Daha önce koşmamış.")
    if r.kg or r.jockey:
        out.append(f"{r.kg} kg ile koşacak, jokeyi {kisi(r.jockey)}.")
    g = r.galop or {}
    if g.get("tarih"):
        parca = f"Son galobu {g['tarih']} tarihinde {g.get('hip') or '?'}" + (f", {g['caba']}" if g.get("caba") else "")
        if g.get("mesafe") and g.get("sure"):
            parca += f", {g['mesafe']} m {tr(g['sure'], 2)} sn"
        if g.get("s400"):
            parca += f", son 400 m {tr(g['s400'], 2)} sn"
        parca += f" (galop puanı {g['puan']})." if g.get("puan") is not None else "."
        if g.get("sayi21") is not None:
            parca += f" Son 21 günde {g['sayi21']} galop yaptı."
        out.append(parca)
    else:
        out.append("Galop kaydı alınamadı.")
    if r.notes:
        out.append("Modelin uyguladığı kurallar: " + "; ".join(r.notes) + ".")
    return " ".join(out)
