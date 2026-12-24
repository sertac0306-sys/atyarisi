from pathlib import Path
from app.tjk import csvparse, htmlparse

F = Path(__file__).parent / "fixtures"


def test_program_csv():
    d = csvparse.parse((F / "adana_program_20261222.csv").read_text(encoding="utf-8"), "program")
    assert d.city == "Adana" and d.date == "22/12/2026"
    r = d.races[0]
    assert (r.no, r.time, r.dist, r.surface, r.breed) == (1, "14.30", 1800, "Kum", "A")
    assert r.type == "SATIŞ 1/DHÖW"
    assert len(r.runners) == 12
    h = r.runners[2]
    assert (h.no, h.name, h.taki, h.agf, h.agf_rank, h.hp) == ("3", "ROCKSTAR", ["KG", "K"], 19.26, 2, "85")
    assert r.runners[3].name == "KAŞEMUM KARA"
    assert "1. 6'LI GANYAN" in r.bets_start and "1. ÇİFTE" in r.bets_start
    assert csvparse.altili_starts(d) == [("1. altılı", 1)]


def test_result_csv_and_payouts():
    d = csvparse.parse((F / "bursa_sonuc_20261221.csv").read_text(encoding="utf-8"), "sonuc")
    r1 = d.races[0]
    assert r1.runners[0].pos == 1 and r1.runners[0].name == "CROWN JEWEL" and r1.runners[0].ganyan == 7.6
    assert r1.payouts[0] == dict(bet="GANYAN", combo="3", text="7,60 TL", amount=7.6, carried=False)
    p7 = {p["bet"]: p for p in d.races[1].payouts}
    assert p7["6'LI GANYAN"]["amount"] == 583273.43 and p7["6'LI GANYAN"]["combo"] == "1/7/1/2/6/1"
    assert p7["7'Lİ GANYAN"]["carried"] is True
    assert csvparse.match_name("BEYLERİNBEYİ DB SKG SK", {"BEYLERİNBEYİ": "2", "BEY": "9"}) == "2"


def test_program_html():
    p = htmlparse.parse_program((F / "program_ornek.html").read_text(encoding="utf-8"))
    assert p.pist == "Kum: Normal"
    assert [r.no for r in p.races] == ["1", "2"]
    r = p.races[0]
    assert (r.type, r.dist, r.surface, r.breed) == ("SATIŞ 1/DHÖW", "1800", "Kum", "A")
    assert r.runners[0].horse_id == "101866" and r.runners[0].name == "ASIL OĞUL"
    assert r.runners[2].scratched and r.runners[2].name == "ROCKSTAR" and r.runners[2].kg == "59,5"
    assert p.kosmaz == ["1-3"]
    assert p.bilgi()["ekuri"] == {"1": ["2", "3"]}
    assert p.agf() == {"1": {"1": 3.6, "2": 2.0}, "2": {"1": 58.4}}
    assert p.races[1].runners[0].agf2 == 61.25 and p.races[0].runners[0].agf2 is None
    first = p.prog_txt().splitlines()[:2]
    assert first == ["R|1|SATIŞ 1/DHÖW|1800|Kum|A", "ASIL OĞUL|1|5y k a|59,5|K.C.ABİŞ AP|A.DİNÇ|1|50|101866|"]


def test_results_html_to_yil():
    res = htmlparse.parse_results((F / "sonuc_ornek.html").read_text(encoding="utf-8"))
    info, rows = res[0]
    assert info["no"] == "1" and rows[0].no == "3" and rows[1].late_start == "1,5 Boy"
    y = htmlparse.yil_lines("2026-12-21", "bursa", res).splitlines()
    assert y[0] == "#2026-12-21|bursa" and y[1] == "R|1|Handikap 16 /H2|1800|Kum|I"
    assert y[2] == "CROWN JEWEL|3|1|3y d d|58|Y.GÖKÇE|D.ERGİN|1.57.61|1|Yarım Boy||61|555"


def test_galop_html():
    html = """<table class="tablesorter"><thead><tr><th>At No</th><th>At Adı</th><th>800</th><th>600</th><th>400</th><th>200</th>
    <th>İ. <br>Tarihi</th><th>Pist </th><th>İ. <br>Türü</th><th>İdman <br>Hipodromu</th><th>-</th></tr></thead><tbody>
    <tr><td><b> 3 </b></td><td><a> ROCKSTAR</a></td><td></td><td> 0.42.20 </td><td> 0.27.40 </td><td></td>
    <td><span>20.12.2026</span></td><td> Kum<span> - </span> İç </td><td> Galop </td><td> Ankara </td><td>Detay</td></tr></tbody></table>"""
    g = htmlparse.parse_galop(html)
    assert g["3"]["sureler"] == {"600": "0.42.20", "400": "0.27.40"} and g["3"]["hip"] == "Ankara"
    assert g["3"]["tarih"] == "20.12.2026" and g["3"]["tur"] == "Galop"
    from app import galop
    import datetime as dt
    s = galop.summarize(g["3"], "A", dt.date(2026, 12, 22))
    assert s["s400"] == 27.4 and s["mesafe"] == 600 and s["gun"] == 2 and 50 <= s["puan"] <= 95


def test_beygir_galop():
    from app.tjk import beygir
    from app import galop
    import datetime as dt
    g = beygir.parse((F / "beygir_galop.html").read_text(encoding="utf-8"))
    a = g["ADANA"]["1"]["1"]
    assert len(a) == 2 and a[0]["sureler"] == {"400": "0.30.00", "600": "0.45.90"} and a[0]["caba"] == "ÇR" and a[0]["hip"] == "Adana"
    m = galop.summarize(g["ADANA"]["1"]["5"], "A", dt.date(2026, 12, 22))
    assert m["tarih"] == "20.12.2026" and m["s400"] == 29.5 and m["mesafe"] == 800 and m["sayi21"] == 2 and m["caba"] == "rahat"
    assert 5 <= m["puan"] <= 95
    old = galop.summarize(a, "A", dt.date(2026, 12, 22))
    assert old["sayi21"] == 0 and old["puan"] < m["puan"]
    assert beygir.key("Şanlıurfa") == "SANLIURFA" and beygir.key("İstanbul") == "ISTANBUL"


def test_puan_v1():
    from app import puan
    import datetime as dt
    rs = [dict(no="1", name="MEGA STAR", hp="90", kg="58,5", jockey="M.S.ÇELİK", galop=60),
          dict(no="2", name="YOK BOYLE AT", hp="30", kg="59", jockey="X", galop=None)]
    p = puan.race_puan(rs, dt.date(2026, 12, 22), 1300, "Kum")
    assert set(p) == {"1", "2"} and p["1"] > p["2"] and all(1 <= v <= 200 for v in p.values())


def test_karsilastir_ayak():
    from app.karsilastir import leg_horses, sheet_rows
    assert leg_horses("'8-1-6-11") == ["8", "1", "6", "11"]
    assert leg_horses("9 (3) - 7 (4) - 1 (1) - 10 (9)") == ["9", "7", "1", "10"]
    assert leg_horses("5 (3)   6 kazandı") == ["5"]
    assert leg_horses("7 (4, eküri: 4 birinci ✓) - 3 (9) - 8 (12)") == ["7", "3", "8"]
    rows = sheet_rows('Tarih,Şehir,Bahis,A1,A2,A3,A4,A5,A6\n2026-12-22,Adana,1. altılı,8-3-4,1,8-1-6-11,3-14-8,9-2,10-7-5-9,288,360,Bekliyor,,,Claude,Not,G,Deneme\n')
    assert rows[0]["city"] == "adana" and rows[0]["legs"][1] == ["1"]


def test_adli_kosu_basligi():
    from app.tjk.csvparse import RACE_RE
    assert RACE_RE.match("6. Kosu :  ANAVARZA KOŞUSU 17.00;G 3/DHT").groups()[:2] == ("6", "17.00")


def test_video_analiz():
    from app import video
    seq = [(t, ids) for t, ids in [(10, ["1", "2", "3", "4"]), (20, ["3", "1", "2", "4"]), (30, ["3", "2", "1", "4"]),
                                   (40, ["2", "3", "4", "1"]), (50, ["2", "4", "3", "1"])]]
    r = video.analyse(seq, ["1", "2", "3", "4"])
    assert r["3"]["stil"] == "Önde" and r["1"]["son"] == 4
