"""Geçmiş günlerin koşu videolarını izler (şeritten stil) ve CSV'ye yazar.
Kullanım: python scripts/arsiv_izle.py 2026-10-12 2026-10-18 cikti.csv
Çıktı sütunları: tarih,sehir,kosu,no,at,erken,orta,son,stil,bitis,kosan
"""
import csv
import datetime as dt
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import video  # noqa: E402
from app.tjk import csvparse  # noqa: E402
from app.tjk.cities import CITIES  # noqa: E402
from app.tjk.client import Tjk  # noqa: E402


def main(bas, son, out):
    tjk = Tjk(min_gap_s=1, cdn_gap_s=0.3)
    d0, d1 = dt.date.fromisoformat(bas), dt.date.fromisoformat(son)
    new = not os.path.exists(out)
    f = open(out, "a", newline="", encoding="utf-8")
    w = csv.writer(f)
    if new:
        w.writerow(["tarih", "sehir", "kosu", "no", "at", "erken", "orta", "son", "stil", "bitis", "kosan"])
    day = d0
    while day <= d1:
        for c in CITIES:
            try:
                pt, rt = tjk.program_csv(day, c), tjk.results_csv(day, c)
            except Exception as e:
                print(day, c.slug, "csv hata", e, flush=True)
                continue
            if not pt or not rt:
                continue
            prog, res = csvparse.parse(pt, "program"), csvparse.parse(rt, "sonuc")
            rmap = {r.no: r for r in res.races}
            for pr in prog.races:
                rr = rmap.get(pr.no)
                if not rr:
                    continue
                names = {x.name: x.no for x in pr.runners}
                fin = {}
                for x in rr.runners:
                    no = names.get(x.name) or csvparse.match_name(x.name, names)
                    if no and x.pos:
                        fin[no] = x.pos
                cands = [x.no for x in pr.runners if x.no in fin]
                if len(cands) < 3:
                    continue
                t = time.time()
                try:
                    st = video.watch(day, c.id, pr.no, cands)
                except Exception as e:
                    print(day, c.slug, pr.no, "video hata", e, flush=True)
                    st = None
                if not st:
                    print(day, c.slug, pr.no, "video yok", flush=True)
                    continue
                for x in pr.runners:
                    v = st.get(x.no)
                    if v:
                        w.writerow([day.isoformat(), c.slug, pr.no, x.no, x.name, v["erken"] or "", v["orta"] or "",
                                    v["son"] or "", v["stil"], fin.get(x.no, ""), len(cands)])
                f.flush()
                print(day, c.slug, pr.no, "ok %.0fs" % (time.time() - t), flush=True)
        day += dt.timedelta(days=1)
    f.close()


if __name__ == "__main__":
    main(*sys.argv[1:4])
