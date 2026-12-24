"""tjk.org'un günlük CSV dosyalarını ayrıştırır (medya-cdn.tjk.org, statik dosya).

Program CSV: koşu başlığı, atlar (no, ad+takı, yaş, orijin, kilo, jokey, sahip, antrenör, start, AGF, HP, son 6, KGS, s20, en iyi derece)
ve koşunun altında hangi bahislerin o koşudan başladığı ("1. 6'LI GANYAN Bu koşudan başlar").
Sonuç CSV: bitiş sırasına göre atlar (sıra, ad+takı, ..., derece, ganyan, fark) ve koşunun ikramiye satırı
(GANYAN(3) :7,60 TL, ..., 6'LI GANYAN(1/7/1/2/6/1) :583.273,43 TL ...).
Sonuç CSV'sinde at numarası yoktur: numara program ile ad üzerinden eşleştirilir (bkz. match_name).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

# Ad sütununun sonuna eklenen takı kısaltmaları (tjk "aciklamaFancy" işaretleri).
TAKI = {"KG", "K", "DB", "SK", "SKG", "BB", "GKR", "ÖG", "AG", "KK", "YP", "T", "BG", "TK", "ÇK", "BK", "AP", "SG", "GK"}

RACE_RE = re.compile(r"^(\d+)\. Kosu\s*:\s*(?:[^;]*?\s)?(\d{1,2}[.:]\d{2})\s*;(.*)$")  # adlı koşu: "6. Kosu :  ANAVARZA KOŞUSU 17.00;"
DIST_RE = re.compile(r"(\d{3,4})m\s*;\s*(Kum|Çim|Sentetik)")
AGF_RE = re.compile(r"%\s*([\d.,]+)\s*\((\d+)\)")
BET_START_RE = re.compile(r"^((?:\d+\. )?\d'(?:LI|Lİ|LÜ|LU) GANYAN) Bu koşudan başlar$")


def split_name(s: str) -> tuple[str, list[str]]:
    """'ROCKSTAR KG K' -> ('ROCKSTAR', ['KG','K']). Sondaki takı kısaltmalarını ayırır."""
    toks = s.split()
    taki: list[str] = []
    while len(toks) > 1 and toks[-1] in TAKI:
        taki.insert(0, toks.pop())
    return " ".join(toks), taki


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").strip()).upper()


def match_name(csv_name: str, names: dict[str, str]) -> str | None:
    """CSV'deki 'AD TAKI…' metnini programdaki adlarla ({ad: no}) eşleştirir; en uzun önek kazanır."""
    c = norm(csv_name)
    best = None
    for nm, no in names.items():
        n = norm(nm)
        if c == n or c.startswith(n + " "):
            if best is None or len(n) > len(norm(best[0])):
                best = (nm, no)
    return best[1] if best else None


def _f(x: str) -> float | None:
    x = (x or "").strip().replace(".", "").replace(",", ".") if re.search(r",\d+$", x or "") else (x or "").strip()
    try:
        return float(x)
    except ValueError:
        return None


@dataclass
class CsvRunner:
    no: str
    name: str
    taki: list[str]
    age: str
    sire: str
    dam: str
    kg: str
    jockey: str
    owner: str
    trainer: str
    start: str
    agf: float | None
    agf_rank: int | None
    hp: str
    agf2: float | None = None
    son6: str = ""
    kgs: str = ""
    s20: str = ""
    best_time: str = ""
    # yalnız sonuç CSV'sinde
    pos: int | None = None
    time: str = ""
    ganyan: float | None = None
    fark: str = ""


@dataclass
class CsvRace:
    no: int
    time: str
    header: str          # "SATIŞ 1/DHÖW; 4 ve Yukarı Araplar; ..." (ham)
    type: str            # "SATIŞ 1/DHÖW"
    dist: int
    surface: str
    breed: str          # 'A' Arap, 'I' İngiliz
    runners: list[CsvRunner] = field(default_factory=list)
    bets_start: list[str] = field(default_factory=list)   # ["1. 6'LI GANYAN", "1. ÇİFTE", ...]
    payouts: list[dict] = field(default_factory=list)      # sonuç CSV'sinde


@dataclass
class CsvDay:
    city: str
    date: str  # dd/mm/yyyy
    races: list[CsvRace]


def _race_header(m: re.Match) -> CsvRace:
    no, tm, rest = int(m.group(1)), m.group(2).replace(":", "."), m.group(3)
    parts = [p.strip() for p in rest.split(";")]
    dm = DIST_RE.search(rest)
    breed = "I" if "İngiliz" in rest else ("A" if "Arap" in rest else "")
    return CsvRace(no=no, time=tm, header=rest.strip(";").strip(), type=parts[0] if parts else "",
                   dist=int(dm.group(1)) if dm else 0, surface=dm.group(2) if dm else "", breed=breed)


PAYOUT_RE = re.compile(
    r"(?P<bet>(?:\d+\. )?[0-9A-ZÇĞİÖŞÜ' ]+?)\((?P<combo>[^)]*)\)\s*:\s*(?P<val>.*?)(?=, (?:\d+\. )?[0-9A-ZÇĞİÖŞÜ' ]+\(|$)")


def parse_payouts(line: str) -> list[dict]:
    out = []
    for m in PAYOUT_RE.finditer(line.strip()):
        val = m.group("val").strip().rstrip(",")
        amt = None
        mm = re.match(r"([\d.]+,\d+) TL", val)
        if mm:
            amt = float(mm.group(1).replace(".", "").replace(",", "."))
        out.append(dict(bet=m.group("bet").strip(), combo=m.group("combo"), text=val, amount=amt,
                        carried=("Bilen çıkmamıştır" in val)))
    return out


def parse(text: str, kind: str = "program") -> CsvDay:
    """kind: 'program' veya 'sonuc'."""
    text = text.lstrip("\ufeff")
    lines = text.replace("\r\n", "\n").split("\n")
    head = lines[0].split(";")
    day = CsvDay(city=head[0].strip(), date=head[-1].strip(), races=[])
    cur: CsvRace | None = None
    in_rows = False
    for ln in lines[1:]:
        m = RACE_RE.match(ln.strip())
        if m:
            cur = _race_header(m)
            day.races.append(cur)
            in_rows = False
            continue
        if cur is None or not ln.strip():
            continue
        if ln.startswith("At No;"):
            in_rows = True
            continue
        cells = ln.split(";")
        if in_rows and cells[0].strip().isdigit() and len(cells) >= 12:
            name, taki = split_name(cells[1])
            ams = AGF_RE.findall(cells[10]); am = AGF_RE.search(cells[10])
            r = CsvRunner(no=cells[0].strip(), name=name, taki=taki, age=re.sub(r"\s+", " ", cells[2]).strip(),
                          sire=cells[3].strip(), dam=cells[4].strip(), kg=cells[5].strip(), jockey=cells[6].strip(),
                          owner=cells[7].strip(), trainer=cells[8].strip(), start=cells[9].strip(),
                          agf=float(am.group(1).replace(",", ".")) if am else None,
                          agf_rank=int(am.group(2)) if am else None, hp=cells[11].strip(),
                          agf2=float(ams[1][0].replace(",", ".")) if len(ams) > 1 else None)
            if kind == "program":
                r.son6, r.kgs, r.s20 = (cells + [""] * 16)[12:15]
                r.best_time = (cells + [""] * 16)[15].strip()
            else:
                r.pos = int(r.no)
                r.no = ""  # sonuç CSV'sinde ilk sütun bitiş sırasıdır
                r.time = (cells + [""] * 15)[12].strip()
                r.ganyan = _f((cells + [""] * 15)[13])
                r.fark = (cells + [""] * 15)[14].strip()
            cur.runners.append(r)
            continue
        if in_rows:
            in_rows = False
        if kind == "program" and "Bu koşudan başlar" in ln:
            for c in cells:
                bm = BET_START_RE.match(c.strip())
                if bm:
                    cur.bets_start.append(bm.group(1))
                elif c.strip().endswith("Bu koşudan başlar"):
                    cur.bets_start.append(c.strip().replace(" Bu koşudan başlar", ""))
        elif kind == "sonuc" and re.search(r"\w\([^)]*\)\s*:", ln):
            cur.payouts = parse_payouts(ln)
    return day


def altili_starts(day: CsvDay) -> list[tuple[str, int]]:
    """[('1. altılı', 1), ('2. altılı', 3)] – programdaki 6'lı ganyan başlangıç koşuları."""
    out = []
    for r in day.races:
        for b in r.bets_start:
            m = re.search(r"(?:(\d+)\. )?6'LI GANYAN", b)
            if m:
                out.append((f"{m.group(1)}. altılı" if m.group(1) else "altılı", r.no))
    return out
