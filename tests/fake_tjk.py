"""Testler için sahte tjk istemcisi: kayıtlı bir günün program satırlarından tjk.org biçiminde HTML/CSV üretir."""
from __future__ import annotations

import html
import json
from pathlib import Path

from app.settings import ENGINE_DIR
from app.tjk.cities import BY_NAME


def _ids():
    ids = {}
    for ln in (ENGINE_DIR / "yil.txt").read_text(encoding="utf-8").splitlines():
        f = ln.split("|")
        if len(f) >= 13 and f[0] not in ("R",) and not ln.startswith("#") and f[12]:
            ids[f[0]] = f[12]
    return ids


class FakeTjk:
    """prog_json: bültenin prog/<gün>.json biçimi ({races:{'Şehir|k': 'saat · bilgi'}, rows:[...]}).
    starts: {'Adana': [1, 3]} – hangi koşulardan altılı başlıyor. results: {('Adana', k): [no sırası]}"""

    def __init__(self, prog_json: Path, starts: dict, results: dict | None = None, scratched: set | None = None):
        self.d = json.loads(Path(prog_json).read_text(encoding="utf-8"))
        self.starts, self.results, self.scr = starts, results or {}, scratched or set()
        self.ids = _ids()

    def cities_on(self, day):
        return [BY_NAME[n] for n in dict.fromkeys(r["c"] for r in self.d["rows"])]

    def _races(self, city):
        out = {}
        for key, info in self.d["races"].items():
            c, k = key.split("|")
            if c == city:
                out[int(k)] = info
        return dict(sorted(out.items()))

    def program_html(self, day, c, tries=3):
        self._city = c.name
        parts = ['<html><body><div class="conditions-race"><span class="raceWeatherBrown"> Kum: Normal </span></div>']
        for k, info in self._races(c.name).items():
            tm, rest = info.split(" · ", 1)
            rows = [r for r in self.d["rows"] if r["c"] == c.name and r["k"] == str(k)]
            parts.append(f'<div><div class="race-details"><h3>{k}. Koşu {tm}</h3><h3>{html.escape(rest)}</h3></div>'
                         f'<div id="kosubilgisi-{k}"><table><tbody>')
            for r in rows:
                kos = (c.name, k, r["no"]) in self.scr
                hid = self.ids.get(r["at"], "")
                agf = f'%{r["agf"]}({r["agfs"]})' if r["agf"] else ""
                parts.append(
                    f'<tr{" style=\"text-decoration:line-through\"" if kos else ""}>'
                    f'<td class="gunluk-GunlukYarisProgrami-SiraId">{r["no"]}</td>'
                    f'<td class="gunluk-GunlukYarisProgrami-AtAdi"><a href="x?QueryParameter_AtId={hid}">{html.escape(r["at"])}</a></td>'
                    f'<td class="gunluk-GunlukYarisProgrami-Yas">{r["yas"]}</td><td class="gunluk-GunlukYarisProgrami-Kilo">{r["kg"]}</td>'
                    f'<td class="gunluk-GunlukYarisProgrami-JokeAdi">{html.escape(r["jok"])}</td>'
                    f'<td class="gunluk-GunlukYarisProgrami-AntronorAdi">{html.escape(r["ant"])}</td>'
                    f'<td class="gunluk-GunlukYarisProgrami-StartId">{r["st"]}</td><td class="gunluk-GunlukYarisProgrami-Hc">{r["hp"]}</td>'
                    f'<td class="gunluk-GunlukYarisProgrami-AGFORAN">{agf}</td></tr>')
            parts.append("</tbody></table></div></div>")
        return "".join(parts) + "</body></html>"

    def beygir_galop(self):
        return {}

    def galop_html(self, kod, hid, tries=1):
        rows = [r for r in self.d["rows"] if r["c"] == self._city and r["k"] == str(kod)]
        heads = ["At No", "At Adı", "1000", "800", "600", "400", "200", "İ. Tarihi", "Pist", "İ. Türü", "İdman Hipodromu", "-"]
        h = "<table class='tablesorter'><thead><tr>" + "".join(f"<th>{x}</th>" for x in heads) + "</tr></thead><tbody>"
        for i, r in enumerate(rows):
            s400 = f"0.{25 + i % 4}.{(i * 37) % 100:02d}"
            h += (f"<tr><td><b>{r['no']}</b></td><td><a>{r['at']}</a></td><td></td><td></td><td>0.40.10</td><td>{s400}</td><td></td>"
                  f"<td><span>18.12.2026</span></td><td>Kum</td><td>Galop</td><td>{self._city}</td><td>Detay</td></tr>")
        return "<html><body>" + h + "</tbody></table></body></html>"

    def program_csv(self, day, c, fresh=False):
        L = [f"{c.name};(1. Yarış Günü);{day:%d/%m/%Y}"]
        for k, info in self._races(c.name).items():
            tm, rest = info.split(" · ", 1)
            typ = rest.split(" , ")[0]
            dm = rest.split(" , ")[-2] if " , " in rest else ""
            dist, surf = (dm.split()[-2], dm.split()[-1]) if len(dm.split()) >= 2 else ("0", "Kum")
            L.append(f"{k}. Kosu :   {tm};{typ}; x; {dist}m; {surf};;;;Rekor Derece :1.00.00")
            L.append("At No;At İsmi;Yaş;Orijin(Baba);Orijin(Anne);Kilo;Jokey Adı;Sahip Adı;Antrenör Adı;St;AGF;H;Son 6 Yarış;KGS;s20;EnİyiDerece")
            for r in (x for x in self.d["rows"] if x["c"] == c.name and x["k"] == str(k)):
                sire, dam = (r["orj"].split("- ") + [""])[:2]
                L.append(";".join([r["no"], (r["at"] + " " + r["taki"]).strip(), r["yas"], sire, dam.split(" / ")[0],
                                   r["kg"], r["jok"], r["sahip"], r["ant"], r["st"],
                                   f'%{r["agf"]}({r["agfs"]})' if r["agf"] else "", r["hp"],
                                   "".join("K" + ch for ch in r["son6"]), r["kgs"], r["s20"], r["der"]]))
            bets = [f"{i + 1}. 6'LI GANYAN Bu koşudan başlar" for i, s in enumerate(self.starts.get(c.name, [])) if s == k]
            L.append(";".join(bets + ["GANYAN"]))
            L.append("")
        return "\r\n".join(L)

    def results_html(self, day, c):
        parts = ["<html><body>"]
        for k, info in self._races(c.name).items():
            order = self.results.get((c.name, k))
            if not order:
                continue
            tm, rest = info.split(" · ", 1)
            rows = {r["no"]: r for r in self.d["rows"] if r["c"] == c.name and r["k"] == str(k)}
            parts.append(f'<div><div class="race-details"><h3>{k}. Koşu {tm}</h3><h3>{html.escape(rest)}</h3></div>'
                         f'<div id="kosubilgisi-{k}"><table><tbody>')
            for pos, no in enumerate(order, 1):
                r = rows[no]
                parts.append(f'<tr><td class="gunluk-GunlukYarisSonuclari-SONUCNO">{pos}</td>'
                             f'<td class="gunluk-GunlukYarisSonuclari-AtAdi3"><a href="x?QueryParameter_AtId={self.ids.get(r["at"], "")}">{html.escape(r["at"])} ({no})</a></td>'
                             f'<td class="gunluk-GunlukYarisSonuclari-Yas">{r["yas"]}</td><td class="gunluk-GunlukYarisSonuclari-Kilo">{r["kg"]}</td>'
                             f'<td class="gunluk-GunlukYarisSonuclari-JokeAdi">{r["jok"]}</td><td class="gunluk-GunlukYarisSonuclari-AntronorAdi">{r["ant"]}</td>'
                             f'<td class="gunluk-GunlukYarisSonuclari-Derece">1.30.00</td><td class="gunluk-GunlukYarisSonuclari-StartId">{r["st"]}</td>'
                             f'<td class="gunluk-GunlukYarisSonuclari-Fark"></td><td class="gunluk-GunlukYarisSonuclari-GecCikis"></td>'
                             f'<td class="gunluk-GunlukYarisSonuclari-Hc">{r["hp"]}</td></tr>')
            parts.append("</tbody></table></div></div>")
        return "".join(parts) + "</body></html>"

    def results_csv(self, day, c):
        L = [f"{c.name};(1. Yarış Günü);{day:%d/%m/%Y}"]
        any_ = False
        for k, info in self._races(c.name).items():
            order = self.results.get((c.name, k))
            if not order:
                continue
            any_ = True
            tm, rest = info.split(" · ", 1)
            dm = rest.split(" , ")[-2]
            L.append(f"{k}. Kosu :   {tm};{rest.split(' , ')[0]}; x; {dm.split()[-2]}m; {dm.split()[-1]};;;;Rekor Derece :1.00.00")
            L.append("At No;At İsmi;Yaş;Orijin(Baba);Orijin(Anne);Kilo;Jokey Adı;Sahip Adı;Antrenör Adı;St;AGF;H;Derece;Ganyan;Fark")
            rows = {r["no"]: r for r in self.d["rows"] if r["c"] == c.name and r["k"] == str(k)}
            for pos, no in enumerate(order, 1):
                r = rows[no]
                L.append(";".join([str(pos), (r["at"] + " " + r["taki"]).strip(), r["yas"], "S", "D", r["kg"], r["jok"],
                                   r["sahip"], r["ant"], r["st"], "", r["hp"], "1:30.00", "2,00", ""]))
            L.append(f"GANYAN({order[0]}) :2,00 TL")
            L.append("")
        return "\r\n".join(L) if any_ else None
