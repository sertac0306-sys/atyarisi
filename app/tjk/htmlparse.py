"""tjk.org günlük program ve sonuç sayfalarını ayrıştırır.

Bu modül eski tarayıcı betiklerinin (atmodel/tjk_program.js ve tjk_sonuc.js) birebir Python karşılığıdır;
CSV'de olmayan bilgileri verir: at kimliği (AtId), eküriler, koşmayan atlar, pist durumu ve sonuçlarda geç çıkış.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from bs4 import BeautifulSoup

WS = re.compile(r"\s+")


def _t(el) -> str:
    return WS.sub(" ", el.get_text(" ") if el is not None else "").strip()


def _race_details(kd):
    p = kd.find_previous_sibling()
    while p is not None and "race-details" not in (p.get("class") or []):
        p = p.find_previous_sibling()
    return _t(p) if p is not None else ""


RD_RE = re.compile(r"^(\d+)\. Koşu (\S+) (.+?) ,")
DM_RE = re.compile(r"(\d{3,4}) (Kum|Çim|Sentetik)")


@dataclass
class HtmlRunner:
    no: str
    name: str
    horse_id: str
    age: str
    kg: str
    jockey: str
    trainer: str
    start: str
    hp: str
    scratched: bool
    agf: float | None = None
    agf2: float | None = None  # iki altılıya giren koşuda 2. altılının AGF tablosu
    taki: list[str] = field(default_factory=list)
    gny: float | None = None  # tjk programındaki muhtemel ganyan


@dataclass
class HtmlRace:
    no: str
    time: str
    type: str
    dist: str
    surface: str
    breed: str
    runners: list[HtmlRunner] = field(default_factory=list)
    ekuri: list[list[str]] = field(default_factory=list)
    kod: str = ""   # tjk koşu kodu (galop sayfası için)


@dataclass
class HtmlProgram:
    pist: str
    races: list[HtmlRace]

    @property
    def kosmaz(self) -> list[str]:
        return [f"{r.no}-{h.no}" for r in self.races for h in r.runners if h.scratched]

    def prog_txt(self) -> str:
        """Motorun (engine/canli.py) beklediği prog.txt metni."""
        out = []
        for r in self.races:
            out.append("|".join(["R", r.no, r.type, r.dist or "0", r.surface, r.breed]))
            for h in r.runners:
                out.append("|".join([h.name, h.no, h.age, h.kg, h.jockey, h.trainer, h.start, h.hp, h.horse_id,
                                     "K" if h.scratched else ""]))
        return "\n".join(out) + "\n"

    def agf(self) -> dict:
        return {r.no: {h.no: h.agf for h in r.runners if h.agf is not None} for r in self.races
                if any(h.agf is not None for h in r.runners)}

    def bilgi(self) -> dict:
        ek = {}
        for r in self.races:
            if r.ekuri:
                ek[r.no] = r.ekuri[0] if len(r.ekuri) == 1 else r.ekuri
        return dict(pist=self.pist, ekuri=ek, kosmaz=self.kosmaz)


def _gny(t: str) -> float | None:
    m = re.search(r"\d+(?:[.,]\d+)?", t or "")
    if not m:
        return None
    v = float(m.group().replace(",", "."))
    return v if 0 < v < 999 else None


def parse_program(html: str) -> HtmlProgram:
    soup = BeautifulSoup(html, "lxml")
    races = []
    all_ek = soup.select("span.tablo-ekuri")
    for ki, kd in enumerate(soup.select("div[id^=kosubilgisi]")):
        rd = _race_details(kd)
        m = RD_RE.match(rd)
        if not m:
            continue
        dm = DM_RE.search(rd)
        breed = "I" if "İngiliz" in rd else ("A" if "Arap" in rd else "")
        race = HtmlRace(no=m.group(1), time=m.group(2), type=m.group(3).strip(), dist=dm.group(1) if dm else "",
                        surface=dm.group(2) if dm else "", breed=breed,
                        kod=(re.search(r"(\d+)$", kd.get("id") or "") or [None, ""])[1])
        ek_el = kd.select_one("span.tablo-ekuri") or (all_ek[ki] if ki < len(all_ek) else None)
        # birden fazla eküri grubu olabilir: "[(1)A,(3)B,] eküridir.[(4)C],(9)D],] eküridir."
        gruplar = [re.findall(r"\((\d+)\)", g) for g in re.split(r"ek[üu]r[iü]dir\.?", _t(ek_el), flags=re.I)] \
            if ek_el is not None else []
        race.ekuri = [g for g in gruplar if len(g) > 1]
        for tr in kd.select("table tbody tr"):
            def c(n):
                return tr.select_one(f"td.gunluk-GunlukYarisProgrami-{n}")
            atc = c("AtAdi")
            if atc is None:
                continue
            a0 = atc.find("a")
            nm_full = _t(a0 if a0 is not None else atc)
            nm = re.sub(r"\((\d+|Koşmaz)\).*$", "", nm_full, flags=re.I).strip()
            hid = (re.search(r"AtId=(\d+)", (a0.get("href") or "")) or [None, ""])[1] if a0 is not None else ""
            style = " ".join([" ".join(tr.get("class") or []), tr.get("style") or "", atc.get("style") or ""])
            scratched = bool(re.search(r"Koşmaz", tr.get_text(), re.I) or re.search(r"kosmaz|line-through", style, re.I))
            agc = c("AGFORAN")
            # AGF'yi ondalıklı title'dan oku; iki altılıya giren koşuda hücrede 1. ve 2. altılı tabloları ayrı durur
            agv = []
            for a in (agc.find_all("a") if agc is not None else []):
                mm = re.search(r"%\s*([\d,.]+)", a.get("title") or "") or re.search(r"%\s*([\d,.]+)", _t(a))
                if mm:
                    agv.append(float(mm.group(1).replace(",", ".")))
            if not agv:
                mm = re.search(r"%\s*([\d,.]+)", _t(agc))
                agv = [float(mm.group(1).replace(",", "."))] if mm else []
            race.runners.append(HtmlRunner(
                no=_t(c("SiraId")), name=nm, horse_id=hid or "", age=_t(c("Yas")),
                kg=_t(c("Kilo")).replace("Fazla Kilo", "").strip(), jockey=re.sub(r"\s*AP\s*Apranti\b", " AP", _t(c("JokeAdi"))),
                trainer=_t(c("AntronorAdi")), start=_t(c("StartId")), hp=_t(c("Hc")), scratched=scratched,
                agf=agv[0] if agv else None, agf2=agv[1] if len(agv) > 1 else None,
                taki=[_t(s) for s in atc.select("span.aciklamaFancy")],
                gny=_gny(_t(c("Gny")))))
        races.append(race)
    pist_el = soup.select_one("div.conditions-race span.raceWeatherBrown")
    return HtmlProgram(pist=_t(pist_el), races=races)


@dataclass
class HtmlResult:
    no: str
    name: str
    pos: str
    age: str
    kg: str
    jockey: str
    trainer: str
    time: str
    start: str
    fark: str
    late_start: str
    hp: str
    horse_id: str


def parse_results(html: str) -> list[tuple[dict, list[HtmlResult]]]:
    """[(koşu bilgisi, [sonuçlar])]. Koşu bilgisi: no, type, dist, surface, breed."""
    soup = BeautifulSoup(html, "lxml")
    out = []
    for kd in soup.select("div[id^=kosubilgisi]"):
        rd = _race_details(kd)
        m = re.match(r"^(\d+)\. Koşu \S+ (.+?) ,", rd)
        if not m:
            continue
        dm = DM_RE.search(rd)
        info = dict(no=m.group(1), type=m.group(2).strip(), dist=dm.group(1) if dm else "",
                    surface=dm.group(2) if dm else "", breed="I" if "İngiliz" in rd else ("A" if "Arap" in rd else ""))
        rows = []
        tb = kd.find("table")
        for tr in (tb.select("tbody tr") if tb is not None else []):
            def c(n):
                return tr.select_one(f"td.gunluk-GunlukYarisSonuclari-{n}")
            atc = c("AtAdi3")
            if atc is None:
                continue
            a0 = atc.find("a")
            nm_full = _t(a0 if a0 is not None else atc)
            no = (re.search(r"\((\d+)\)", nm_full) or [None, ""])[1]
            hid = (re.search(r"AtId=(\d+)", (a0.get("href") or "")) or [None, ""])[1] if a0 is not None else ""
            rows.append(HtmlResult(no=no, name=re.sub(r"\(\d+\).*$", "", nm_full).strip(), pos=_t(c("SONUCNO")),
                                   age=_t(c("Yas")), kg=_t(c("Kilo")).replace("Fazla Kilo", "").strip(),
                                   jockey=_t(c("JokeAdi")), trainer=_t(c("AntronorAdi")), time=_t(c("Derece")),
                                   start=_t(c("StartId")), fark=_t(c("Fark")), late_start=_t(c("GecCikis")),
                                   hp=_t(c("Hc")), horse_id=hid or ""))
        out.append((info, rows))
    return out


def yil_lines(date_iso: str, slug: str, results) -> str:
    """Sonuçları motorun yil.txt biçimine çevirir (eski tjk_sonuc.js çıktısıyla aynı)."""
    lines = [f"#{date_iso}|{slug}"]
    for info, rows in results:
        lines.append("|".join(["R", info["no"], info["type"], info["dist"], info["surface"], info["breed"]]))
        for h in rows:
            lines.append("|".join([h.name, h.no, h.pos, h.age, h.kg, h.jockey, h.trainer, h.time, h.start, h.fark,
                                   h.late_start, h.hp, h.horse_id]))
    return "\n".join(lines) + "\n" if len(lines) > 1 else ""


def program_from_csv(cday, hid_by_name: dict[str, str]) -> HtmlProgram:
    """tjk.org sayfası alınamadığında program CSV'sinden aynı yapıyı kurar.
    Eksikler: eküri, koşmaz ve pist bilgisi yok; at kimliği adla (motor geçmişinden) eşleştirilir."""
    races = []
    for r in cday.races:
        race = HtmlRace(no=str(r.no), time=r.time, type=r.type, dist=str(r.dist or 0), surface=r.surface,
                        breed=r.breed)
        for x in r.runners:
            race.runners.append(HtmlRunner(no=x.no, name=x.name, horse_id=hid_by_name.get(x.name, ""), age=x.age,
                                           kg=x.kg, jockey=x.jockey, trainer=x.trainer, start=x.start, hp=x.hp,
                                           scratched=False, agf=x.agf, agf2=x.agf2, taki=x.taki))
        races.append(race)
    return HtmlProgram(pist="", races=races)


def parse_galop(html: str) -> dict[str, dict]:
    """tjk 'idmanpisti/Kosu' sayfası: koşudaki her atın son idmanı. {at no: {mesafeler, tarih, pist, tur, hip}}"""
    soup = BeautifulSoup(html, "lxml")
    t = soup.select_one("table.tablesorter") or soup.find("table")
    if t is None:
        return {}
    heads = [_t(th) for th in t.select("thead th")]
    out = {}
    for tr in t.select("tbody tr"):
        tds = [_t(td) for td in tr.find_all("td")]
        if len(tds) < len(heads) - 1 or not tds[0].strip().isdigit():
            continue
        row = dict(zip(heads, tds))
        times = {h: row[h] for h in heads if h.isdigit() and row.get(h)}
        out[tds[0].strip()] = dict(sureler=times, tarih=row.get("İ. Tarihi", ""), pist=row.get("Pist", ""),
                                   tur=row.get("İ. Türü", ""), hip=row.get("İdman Hipodromu", ""))
    return out


def sec(t: str) -> float | None:
    """'0.45.90' -> 45.9, '1.01.50' -> 61.5"""
    m = re.match(r"(\d+)\.(\d+)\.(\d+)$", (t or "").strip())
    return int(m.group(1)) * 60 + int(m.group(2)) + int(m.group(3)) / 100 if m else None
