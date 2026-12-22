"""Zamanlanmış işler: sabah programı + kupon, gün içi koşmaz/AGF tazeleme, akşam sonuç + kupon değerlendirme.

Her iş aynı gün için tekrar çalıştırılabilir (idempotent): aynı altılı için ikinci kupon kurulmaz,
var olan kupon yalnız koşmaz at çıkarsa yeni sürümle değiştirilir.
"""
from __future__ import annotations

import datetime as dt
import logging
import traceback
from zoneinfo import ZoneInfo

from sqlalchemy import select

from . import engine as eng
from . import notify, puan, settings
from .db import AgfSnapshot, Coupon, JobLog, Race, Runner, SessionLocal, get_race, init_db
from .tjk import csvparse, htmlparse
from .tjk.cities import BY_SLUG, City
from .tjk.client import Tjk

log = logging.getLogger(__name__)
TZ = ZoneInfo(settings.TZ)


def now() -> dt.datetime:
    return dt.datetime.now(TZ)


def race_dt(day: dt.date, hhmm: str) -> dt.datetime:
    h, m = hhmm.replace(":", ".").split(".")
    return dt.datetime(day.year, day.month, day.day, int(h), int(m), tzinfo=TZ)


def _log(job: str, day: dt.date | None):
    class L:
        def __enter__(self):
            with SessionLocal() as s:
                self.row = JobLog(job=job, date=day)
                s.add(self.row); s.commit()
            return self

        def __exit__(self, et, ev, tb):
            with SessionLocal() as s:
                r = s.get(JobLog, self.row.id)
                r.finished_at = dt.datetime.utcnow(); r.ok = et is None
                r.message = (getattr(self, "msg", "") or "") + ("\n" + "".join(traceback.format_exception(et, ev, tb))
                                                                 if et else "")
                s.commit()
            return False
    return L()


# ---------------------------------------------------------------- program
def _store_program(s, day: dt.date, c: City, prog: htmlparse.HtmlProgram, cday: csvparse.CsvDay | None) -> list[Race]:
    csv_races = {r.no: r for r in (cday.races if cday else [])}
    out = []
    for hr in prog.races:
        no = int(hr.no)
        cr = csv_races.get(no)
        race = get_race(s, day, c.slug, no) or Race(date=day, city=c.slug, no=no)
        if cr:  # CSV'den gelen alanlar; gün içi tazelemede (CSV yok) korunur
            race.time, race.header, race.bets_start = cr.time, cr.header, cr.bets_start
        elif not race.time:
            race.time, race.header, race.bets_start = hr.time, "", []
        race.type, race.dist, race.surface, race.breed = hr.type, int(hr.dist or 0), hr.surface, hr.breed
        race.pist, race.ekuri = prog.pist, hr.ekuri
        s.add(race); s.flush()
        cmap = {x.no: x for x in (cr.runners if cr else [])}
        have = {r.no: r for r in race.runners}
        for i, h in enumerate(hr.runners):
            r = have.get(h.no) or Runner(race=race, no=h.no)
            x = cmap.get(h.no)
            r.sort, r.name, r.horse_id, r.age, r.kg = i, h.name, h.horse_id, h.age, h.kg
            r.jockey, r.trainer, r.start, r.hp, r.scratched = h.jockey, h.trainer, h.start, h.hp, h.scratched
            r.agf = h.agf if h.agf is not None else (x.agf if x else None)
            if x:
                r.taki, r.sire, r.dam, r.owner, r.son6, r.best_time = x.taki, x.sire, x.dam, x.owner, x.son6, x.best_time
                r.agf_rank = x.agf_rank
            s.add(r)
        out.append(race)
    s.flush()
    return out


def _ap_and_puan(races: list[Race]) -> dict:
    ap = {}
    for race in races:
        pu = puan.race_puan([dict(no=r.no, hp=r.hp, son6=r.son6) for r in race.runners])
        for r in race.runners:
            r.puan = pu.get(r.no)
        ap[str(race.no)] = {r.no: dict(puan=r.puan, galop=None, stil=None) for r in race.runners}
    return ap


def _altililar(races: list[Race]) -> list[tuple[str, int]]:
    import re
    out = []
    for r in races:
        for b in r.bets_start or []:
            m = re.match(r"(?:(\d+)\. )?6'LI GANYAN", b)
            if m:
                out.append((f"{m.group(1)}. altılı" if m.group(1) else "altılı", r.no))
    return out


def sabah(day: dt.date | None = None, tjk: Tjk | None = None, only: list[str] | None = None) -> list[int]:
    """Günün programını çeker, olasılıkları hesaplar ve her altılıya bir kupon kurar."""
    init_db()
    day = day or now().date()
    tjk = tjk or Tjk()
    R = settings.rules()
    shadow = R["genel"].get("puan_motoru", "golge") != "canli"
    made = []
    with _log("sabah", day) as L:
        try:
            cities = tjk.cities_on(day)
        except Exception as e:  # erişim sorunu "yarış yok" sanılmasın
            notify.send(f"Sabah işi çalışmadı {day:%d.%m}", f"tjk.org'a ulaşılamadı: {e}", priority="high")
            raise
        msgs = []
        for c in cities:
            cr = R["sehirler"].get(c.slug, {})
            if not cr.get("aktif", True) or (only and c.slug not in only):
                continue
            with SessionLocal() as s0:  # bu şehrin kuponları zaten kurulduysa tekrar çekme (ikinci sabah çalışması)
                if s0.scalar(select(Coupon.id).where(Coupon.date == day, Coupon.city == c.slug).limit(1)):
                    continue
            try:
                prog = htmlparse.parse_program(tjk.program_html(day, c))
                ctext = tjk.program_csv(day, c)
                cday = csvparse.parse(ctext, "program") if ctext else None
                with SessionLocal() as s:
                    races = _store_program(s, day, c, prog, cday)
                    ap = _ap_and_puan(races)
                    work = settings.DATA_DIR / "work" / day.isoformat()
                    agf = prog.agf() if cr.get("agf_kullan", True) else None
                    out = eng.run_canli(day, c.slug, prog.prog_txt(), ap, agf, prog.bilgi(), prog.pist, work)
                    for race in races:
                        K = {a["no"]: a for a in out["kosular"].get(str(race.no), {}).get("atlar", [])}
                        for r in race.runners:
                            a = K.get(r.no) or {}
                            r.p, r.q_tek, r.notes = a.get("p"), a.get("q_tek"), a.get("notlar", [])
                    s.commit()
                    for bet, start in _altililar(races):
                        legs = list(range(start, start + 6))
                        if not all(get_race(s, day, c.slug, k) for k in legs):
                            continue
                        old = s.scalar(select(Coupon).where(Coupon.date == day, Coupon.city == c.slug,
                                                            Coupon.bet == bet, Coupon.active.is_(True)))
                        first = get_race(s, day, c.slug, start)
                        if old:
                            continue  # aynı altılıya ikinci kupon kurulmaz
                        if race_dt(day, first.time) - now() < dt.timedelta(minutes=R["genel"]["dokunma_dk"]):
                            continue
                        k = eng.build_coupon(day, c.slug, cr.get("motor", "build"), out, work / f"{c.slug}_prog.txt",
                                             ap, prog.bilgi(), legs)
                        cp = Coupon(date=day, city=c.slug, bet=bet, first_race=start, first_time=first.time,
                                    legs=k["legs"], tek_race=k["tek"], komb=k["komb"],
                                    cost_tl=k["komb"] * R["genel"]["birim_tl"], cov=k["cov"],
                                    motor=f"{k['motor']} · {puan.VERSION}", shadow=shadow, notes=k["notes"],
                                    detail=dict(dikkat=k.get("dikkat"), bans=k.get("bans"), pist=prog.pist))
                        s.add(cp); s.commit(); made.append(cp.id)
                        msgs.append(notify.coupon_text(cp))
            except Exception as e:
                log.exception("sabah %s", c.slug)
                msgs.append(f"{c.name}: HATA – {e}")
        with SessionLocal() as s:
            cs = s.scalars(select(Coupon).where(Coupon.date == day, Coupon.active.is_(True))).all()
            if cs:
                best = max(cs, key=lambda x: x.cov)
                for x in cs:
                    x.is_main = x.id == best.id
                s.commit()
        L.msg = f"{len(made)} kupon"
        if msgs:
            notify.send(f"Günün kuponları {day:%d.%m}", "\n\n".join(msgs))
        elif not cities:
            notify.send(f"{day:%d.%m}", "Bugün Türkiye'de yarış yok.", priority="low")
    return made


# ---------------------------------------------------------------- gün içi
def tazele(day: dt.date | None = None, tjk: Tjk | None = None) -> None:
    """Koşmaz atları ve AGF'yi tazeler; kupondaki at koşmazsa (ilk ayağa 20 dk'dan fazla varsa) kuponu yeniler."""
    init_db()
    day = day or now().date()
    tjk = tjk or Tjk()
    R = settings.rules()
    with _log("tazele", day), SessionLocal() as s:
        cities = sorted({r.city for r in s.scalars(select(Race).where(Race.date == day, Race.finished.is_(False)))})
        for slug in cities:
            c = BY_SLUG[slug]
            prog = htmlparse.parse_program(tjk.program_html(day, c))
            ts = dt.datetime.utcnow()
            races = _store_program(s, day, c, prog, None)
            for race in races:
                for r in race.runners:
                    s.add(AgfSnapshot(taken_at=ts, date=day, city=slug, race_no=race.no, no=r.no, agf=r.agf))
            s.commit()
            scr = set(prog.kosmaz)
            for cp in s.scalars(select(Coupon).where(Coupon.date == day, Coupon.city == slug,
                                                     Coupon.active.is_(True), Coupon.status == "Bekliyor")):
                hit = [f"{k}-{n}" for k, v in cp.legs.items() for n in v if f"{k}-{n}" in scr]
                if not hit:
                    continue
                if race_dt(day, cp.first_time) - now() < dt.timedelta(minutes=R["genel"]["dokunma_dk"]):
                    cp.notes = cp.notes + [f"koşmaz {','.join(hit)} – ilk ayağa 20 dk'dan az, değiştirilmedi"]
                    s.commit()
                    notify.send(f"ÇIKAN AT – {c.name} {cp.bet}", f"{', '.join(hit)} koşmuyor. Kupon artık "
                                f"değiştirilmez; TJK kuralına göre yerine o ayağın en çok oynanan atı sayılır.")
                    continue
                cr = R["sehirler"].get(slug, {})
                ap = _ap_and_puan(races)
                work = settings.DATA_DIR / "work" / day.isoformat()
                agf = prog.agf() if cr.get("agf_kullan", True) else None
                out = eng.run_canli(day, slug, prog.prog_txt(), ap, agf, prog.bilgi(), prog.pist, work)
                k = eng.build_coupon(day, slug, cr.get("motor", "build"), out, work / f"{slug}_prog.txt", ap,
                                     prog.bilgi(), list(range(cp.first_race, cp.first_race + 6)))
                cp.active = False
                new = Coupon(date=day, city=slug, bet=cp.bet, first_race=cp.first_race, first_time=cp.first_time,
                             legs=k["legs"], tek_race=k["tek"], komb=k["komb"],
                             cost_tl=k["komb"] * R["genel"]["birim_tl"], cov=k["cov"], motor=cp.motor,
                             shadow=cp.shadow, is_main=cp.is_main, version=cp.version + 1,
                             notes=[f"ÇIKAN AT {now():%H:%M}: {', '.join(hit)}"] + k["notes"],
                             detail=dict(cp.detail or {}, onceki=cp.legs))
                s.add(new); s.commit()
                notify.send(f"ÇIKAN AT – {c.name} {cp.bet}", f"{', '.join(hit)} koşmuyor; kupon yenilendi.\n\n"
                            + notify.coupon_text(new), priority="high")


# ---------------------------------------------------------------- sonuçlar
def _winners(race: Race) -> set[str]:
    return {r.no for r in race.runners if r.pos == 1}


def _ekuri_of(race: Race, no: str) -> set[str]:
    out = set()
    for grp in race.ekuri or []:
        g = grp if isinstance(grp, list) else [grp]
        if no in g:
            out |= set(g)
    return out - {no}


def evaluate(s, cp: Coupon) -> None:
    """Kuponu sonuçlara göre değerlendirir. MA 220: kazananın eküri ortağı kupondaysa ayak tutmuş sayılır."""
    res, hits, done = {}, 0, True
    for k, picks in cp.legs.items():
        race = get_race(s, cp.date, cp.city, int(k))
        w = _winners(race) if race else set()
        if not w:
            done = False
            continue
        won = bool(w & set(picks))
        via = None
        if not won:
            for x in w:
                e = _ekuri_of(race, x) & set(picks)
                if e:
                    won, via = True, sorted(e)[0]
        res[k] = dict(winner=sorted(w), won=won, ekuri=via)
        hits += won
    cp.leg_results, cp.hits = res, hits
    if not done:
        return
    cp.status = "Tuttu" if hits == len(cp.legs) else "Yattı"
    last = get_race(s, cp.date, cp.city, max(int(k) for k in cp.legs))
    name = cp.bet.replace("altılı", "6'LI GANYAN")  # "1. altılı" -> "1. 6'LI GANYAN"
    for p in (last.payouts if last else []):
        if p["bet"] in (name, "6'LI GANYAN") and p.get("amount"):
            cp.detail = dict(cp.detail or {}, odeme=p["amount"], odeme_text=p["text"])
            cp.payout_tl = round(p["amount"] * settings.rules()["genel"]["birim_tl"], 2) if cp.status == "Tuttu" else 0.0


def aksam(day: dt.date | None = None, tjk: Tjk | None = None) -> None:
    """Sonuçları çeker, motorun geçmiş verisine ekler ve kuponları değerlendirir."""
    init_db()
    day = day or now().date()
    tjk = tjk or Tjk()
    with _log("aksam", day) as L, SessionLocal() as s:
        cities = sorted({r.city for r in s.scalars(select(Race).where(Race.date == day))})
        yil, msgs = [], []
        for slug in cities:
            c = BY_SLUG[slug]
            res = htmlparse.parse_results(tjk.results_html(day, c))
            ctext = tjk.results_csv(day, c)
            cday = csvparse.parse(ctext, "sonuc") if ctext else None
            csv_r = {r.no: r for r in (cday.races if cday else [])}
            for info, rows in res:
                race = get_race(s, day, slug, int(info["no"]))
                if race is None or not rows:
                    continue
                by_no = {r.no: r for r in race.runners}
                for h in rows:
                    r = by_no.get(h.no)
                    if r is None:
                        continue
                    r.pos = int(h.pos) if h.pos.isdigit() else None
                    r.time, r.fark, r.late_start = h.time, h.fark, h.late_start
                cr = csv_r.get(race.no)
                if cr:
                    race.payouts = cr.payouts
                    names = {r.name: r.no for r in race.runners}
                    for x in cr.runners:
                        no = csvparse.match_name(x.name, names)
                        if no and no in by_no:
                            by_no[no].ganyan = x.ganyan
                race.finished = any(r.pos == 1 for r in race.runners)
            s.commit()
            yil.append(htmlparse.yil_lines(day.isoformat(), slug, res))
            for cp in s.scalars(select(Coupon).where(Coupon.date == day, Coupon.city == slug, Coupon.active.is_(True))):
                evaluate(s, cp)
                if cp.status in ("Tuttu", "Yattı"):
                    lost = [f"R{k}: {v['winner'][0]} kazandı" for k, v in cp.leg_results.items() if not v["won"]]
                    head = "KUPON TUTTU" if cp.status == "Tuttu" else f"{cp.hits}/6"
                    msgs.append(f"{'GÖLGE · ' if cp.shadow else ''}{c.name} {cp.bet}: {head}"
                                + (f" · {cp.payout_tl:,.2f} TL" if cp.payout_tl else "")
                                + (f" · {cp.detail.get('odeme_text')}" if cp.detail.get("odeme_text") else "")
                                + ("\n" + "; ".join(lost) if lost else ""))
            s.commit()
        added = eng.append_results("".join(yil)) if any(yil) else 0
        L.msg = f"{len(msgs)} kupon değerlendirildi, geçmişe {added} gün-şehir eklendi"
        if msgs:
            notify.send(f"Sonuçlar {day:%d.%m}", "\n\n".join(msgs),
                        priority="high" if any("TUTTU" in m for m in msgs) else "default")


def isabet(day: dt.date | None = None) -> dict:
    """Günün ayak ve tek isabeti, şehir şehir (aynı koşu iki altılıda varsa bir kez sayılır)."""
    init_db()
    day = day or (now().date() - dt.timedelta(days=1))
    with SessionLocal() as s:
        out = {}
        for cp in s.scalars(select(Coupon).where(Coupon.date == day, Coupon.active.is_(True),
                                                 Coupon.status.in_(["Tuttu", "Yattı"]))):
            o = out.setdefault(cp.city, dict(seen=set(), ayak=0, tut=0, tek=0, tektut=0))
            for k, v in cp.leg_results.items():
                if k in o["seen"]:
                    continue
                o["seen"].add(k); o["ayak"] += 1; o["tut"] += v["won"]
                if int(k) == cp.tek_race:
                    o["tek"] += 1; o["tektut"] += v["won"]
        for o in out.values():
            o.pop("seen")
        return out


def isabet_bildir(day: dt.date | None = None) -> None:
    day = day or (now().date() - dt.timedelta(days=1))
    t = isabet(day)
    if not t:
        return
    lines = [f"{c.title()}: ayak {o['tut']}/{o['ayak']} · tek {o['tektut']}/{o['tek']}" for c, o in sorted(t.items())]
    a = sum(o["ayak"] for o in t.values()); w = sum(o["tut"] for o in t.values())
    lines.append(f"TÜMÜ: ayak {w}/{a} (%{100 * w / max(a, 1):.0f})")
    notify.send(f"İsabet {day:%d.%m}", "\n".join(lines), priority="low")
