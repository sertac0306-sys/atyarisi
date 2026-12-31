"""Zamanlanmış işler: sabah programı + kupon, gün içi koşmaz/AGF tazeleme, akşam sonuç + kupon değerlendirme.

Her iş aynı gün için tekrar çalıştırılabilir (idempotent): aynı altılı için ikinci kupon kurulmaz,
var olan kupon yalnız koşmaz at çıkarsa yeni sürümle değiştirilir.
"""
from __future__ import annotations

import datetime as dt
import logging
import re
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
            if getattr(h, 'gny', None):
                r.ganyan_m = h.gny
            if x:
                r.taki, r.sire, r.dam, r.owner, r.son6, r.best_time = x.taki, x.sire, x.dam, x.owner, x.son6, x.best_time
                r.agf_rank = x.agf_rank
            s.add(r)
        out.append(race)
    s.flush()
    return out


def _program(tjk: Tjk, day: dt.date, c: City, cday: csvparse.CsvDay) -> htmlparse.HtmlProgram:
    """Önce tjk.org sayfası (eküri, koşmaz, pist, at kimliği); istek sınırına takılırsa CSV yedeği."""
    try:
        return htmlparse.parse_program(tjk.program_html(day, c))
    except Exception as e:
        log.warning("%s program sayfası alınamadı (%s); CSV ile devam", c.name, e)
        p = htmlparse.program_from_csv(cday, eng.horse_ids())
        p.pist = "bilinmiyor (CSV yedeği)"
        return p


def _galops(tjk: Tjk, day: dt.date, prog: htmlparse.HtmlProgram | None, races: list[Race], city: City) -> dict:
    """Galoplar önce beygir.com/galoplar sayfasından (tek istek, bütün şehirler); o şehir yoksa tjk idman sayfası."""
    from . import galop as G
    from .tjk import beygir
    src = getattr(tjk, "beygir_galop", None)
    try:
        allg = src() if src else beygir.parse(beygir.fetch())
    except Exception as e:
        log.warning("beygir.com galopları alınamadı: %s", e)
        allg = {}
    cg = allg.get(beygir.key(city.name), {})
    out = {}
    hk = {int(h.no): h for h in (prog.races if prog else [])}
    for race in races:
        raw = cg.get(str(race.no))
        if raw is None and race.no in hk and hk[race.no].kod:  # yedek: tjk idman sayfası (yalnız son idman)
            hid = next((h.horse_id for h in hk[race.no].runners if h.horse_id), "")
            try:
                raw = {n: [g] for n, g in htmlparse.parse_galop(tjk.galop_html(hk[race.no].kod, hid, tries=1)).items()}
            except Exception as e:
                log.warning("galop alınamadı (%s R%s): %s", race.city, race.no, e)
                raw = None
        if not raw:
            continue
        d = {}
        for r in race.runners:
            if r.no in raw:
                g = G.summarize(raw[r.no], race.breed, day)
                r.galop, r.galop_puan = g, g.get("puan")
                d[r.no] = g
        out[str(race.no)] = d
    return G.engine_file(out)


def annotate(s, day: dt.date, city: str) -> None:
    """At yorumlarını yazar (kupon bilgisi dahil)."""
    from .yorum import yorum
    cps = s.scalars(select(Coupon).where(Coupon.date == day, Coupon.city == city, Coupon.active.is_(True))).all()
    for race in s.scalars(select(Race).where(Race.date == day, Race.city == city)):
        legs = [c for c in cps if str(race.no) in c.legs]
        order = sorted([r for r in race.runners if not r.scratched], key=lambda r: -(r.p or 0))
        rank = {r.no: i + 1 for i, r in enumerate(order)}
        for r in race.runners:
            k = ""
            if legs:
                ins = [c for c in legs if r.no in c.legs[str(race.no)]]
                k = ("tek" if any(c.tek_race == race.no for c in ins) else "var") if ins else "yok"
            r.yorum = yorum(r, race, rank.get(r.no, len(order)), len(order), k, son_stil(s, r.name, day))
    s.commit()


def _puan_sansi(races: list[Race], city: str) -> None:
    """İzmir dışında (kupon_puan açıkken) uygulamadaki 'Şans' da kuponu kuran puandan gelir: şans ∝ puan^1,3.
    AGF hiçbir yerde kullanılmaz."""
    G = settings.rules()["genel"]
    if not G.get("kupon_puan", True) or city in (G.get("kupon_puan_haric") or ["izmir"]):
        return
    for race in races:
        from . import puan as PU
        at = [r for r in race.runners if not r.scratched and r.puan]
        tot = sum(PU.ham(r.puan) ** 1.3 for r in at) or 1
        for r in race.runners:
            r.p = round(PU.ham(r.puan) ** 1.3 / tot, 4) if (r in at) else None
            r.q_tek = None



def kolon_dar(day: dt.date, city: str, races: list[Race], k: dict) -> dict:
    """Sertaç 28.12 'dar plan' (yalnız rules.yaml genel.kolon_dar şehirleri, ilk: Adana): kuponda 1–3 at olan ayağa,
    puanda ilk 4'te olup kuponda olmayan kolonlu (son 30 gün) atları ekler. Test: Adana tüm dönem +23,8 bin → +60,5 bin."""
    import math
    if city not in (settings.rules()["genel"].get("kolon_dar") or []) or not k or not k.get("legs"):
        return k
    from . import kolon
    byno = {str(r.no): r for r in races}
    eklenen = []
    for leg, v in k["legs"].items():
        r = byno.get(str(leg))
        if r is None or len(v) > 3:
            continue
        at = [h for h in r.runners if not h.scratched]
        sira = {h.no: i + 1 for i, h in enumerate(sorted(at, key=lambda h: -(h.puan or 0)))}
        for h in at:
            if h.no in v or sira[h.no] > 4:
                continue
            if kolon.at(h.name, day, city):
                v.append(h.no); eklenen.append(f"{leg}. koşu {h.no} ({h.name}, puanda {sira[h.no]}.)")
    if eklenen:
        k["komb"] = math.prod(len(x) for x in k["legs"].values())
        k["tekler"] = [int(l) for l, x in k["legs"].items() if len(x) == 1]
        k["tek"] = k["tekler"][0] if k["tekler"] else 0
        k.setdefault("notes", []).insert(0, "Dar plan (kolon): eklendi → " + "; ".join(eklenen))
    return k


def _ap_and_puan(races: list[Race]) -> dict:
    ap = {}
    for race in races:
        pu = puan.race_puan([dict(no=r.no, name=r.name, hp=r.hp, kg=r.kg, jockey=r.jockey, galop=r.galop_puan)
                             for r in race.runners], race.date, race.dist, race.surface, race.city,
                             getattr(race, "breed", "") or "")
        for r in race.runners:
            r.puan = pu.get(r.no)
        if race.city == "izmir":  # İzmir motoru (208 bin ayarı) eski 0–200 kesik ölçekle çalışmaya devam eder
            from . import puan as PU
            ap[str(race.no)] = {r.no: dict(puan=(round(min(200.0, PU.ham(r.puan)), 1) if r.puan else r.puan),
                                           galop=None, stil=None) for r in race.runners}
            # Sertaç 25.12: İzmir = 19.11 (208 bin) kurulumu → puan, eski sheetin At Puanları'ndan (varsa)
            if (settings.rules()["sehirler"].get("izmir", {}) or {}).get("puan_kaynak") == "sheet":
                from . import izmir_sheet as IS
                sp = IS.puanlar(race.date).get(int(race.no)) or {}
                if sp:
                    for r in race.runners:
                        v = sp.get(str(r.no))
                        r.puan = v if v is not None else 0.5
                        ap[str(race.no)][r.no] = dict(puan=r.puan if v is not None else 0.5, galop=None, stil=None)
        else:
            ap[str(race.no)] = {r.no: dict(puan=r.puan, galop=None, stil=None) for r in race.runners}
    if races:
        _puan_sansi(races, races[0].city)
    return ap


def _altililar(races: list[Race]) -> list[tuple[str, int]]:
    import re
    out = []
    for r in races:
        for b in r.bets_start or []:
            m = re.search(r"(?:(\d+)\. )?6'LI GANYAN", b)  # başına eküri notu yapışabiliyor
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
            with SessionLocal() as s0:  # bu şehrin BÜTÜN altılılarının kuponu kurulduysa tekrar çekme
                n_kup = len(s0.scalars(select(Coupon.id).where(Coupon.date == day, Coupon.city == c.slug,
                                                               Coupon.active.is_(True))).all())
                eski = s0.scalars(select(Race).where(Race.date == day, Race.city == c.slug)).all()
                n_alt = len(_altililar(eski))
                if n_kup and n_kup >= n_alt:
                    continue
            try:
                ctext = tjk.program_csv(day, c)
                if not ctext:
                    continue
                cday = csvparse.parse(ctext, "program")
                prog = _program(tjk, day, c, cday)
                with SessionLocal() as s:
                    races = _store_program(s, day, c, prog, cday)
                    gal = _galops(tjk, day, prog, races, c)
                    ap = _ap_and_puan(races)
                    work = settings.DATA_DIR / "work" / day.isoformat()
                    agf = prog.agf() if cr.get("agf_kullan", True) else None
                    out = eng.run_canli(day, c.slug, prog.prog_txt(), ap, agf, prog.bilgi(), prog.pist, work, gal)
                    for race in races:
                        K = {a["no"]: a for a in out["kosular"].get(str(race.no), {}).get("atlar", [])}
                        for r in race.runners:
                            a = K.get(r.no) or {}
                            r.p, r.q_tek, r.notes = a.get("p"), a.get("q_tek"), a.get("notlar", [])
                    _puan_sansi(races, c.slug)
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
                        kalan = race_dt(day, first.time) - now()
                        if kalan < dt.timedelta(minutes=R["genel"]["dokunma_dk"]):
                            continue
                        # Sertaç 25.12: sabah ön kupon kurulur, altılıya ~30 dk kala son haline güncellenir (oto → son_hal)
                        erken = kalan > dt.timedelta(minutes=int(R["genel"].get("kupon_dk", 30)) + 10)
                        if erken and not R["genel"].get("on_kupon", True):
                            continue
                        if cr.get("puan_kaynak") == "sheet":
                            from . import izmir_sheet as IS
                            # Sertaç 31.12: İzmir kuponu beklemez; sheet puanı yoksa uygulama puanıyla hemen kurulur,
                            # sheet puanı sonradan gelirse oto bir kez 208 bin modeliyle yeniden kurar
                            if not IS.hazir(day, legs):
                                log.info("%s %s: sheet puanı yok, uygulama puanıyla kuruluyor", c.slug, bet)
                        from . import dislama as DS
                        dis = DS.dislananlar(races, legs) if R["genel"].get("dislama", True) else {}
                        k = eng.build_coupon(day, c.slug, cr.get("motor", "build"), out, work / f"{c.slug}_prog.txt",
                                             ap, dict(prog.bilgi(), dislama=dis), legs)
                        k = kolon_dar(day, c.slug, races, k)
                        if cr.get("puan_kaynak") == "sheet":
                            from . import izmir_sheet as IS
                            k.setdefault("notes", []).insert(0, "Puan: At Yarışı Sistem Takibi / At Puanları (19.11 – 208 bin kurulumu)"
                                                             if IS.hazir(day, legs) else "UYARI: sheet puanı gelmedi, uygulama puanıyla kuruldu")
                        k.setdefault("notes", []).extend(f"Dışlandı: {kk}. koşuda {v['no']} numara (gelmez riski %{round(100 * v['risk'])})"
                                                         for kk, v in dis.items())
                        cp = Coupon(date=day, city=c.slug, bet=bet, first_race=start, first_time=first.time,
                                    legs=k["legs"], tek_race=k["tek"], komb=k["komb"],
                                    cost_tl=k["komb"] * R["genel"]["birim_tl"], cov=k["cov"],
                                    motor=f"{k['motor']} · {puan.VERSION}", shadow=shadow, notes=k["notes"],
                                    detail=dict(dikkat=k.get("dikkat"), bans=k.get("bans"), pist=prog.pist, tekler=k.get("tekler")))
                        if erken and R["genel"].get("son_hal", False):
                            cp.notes = [f"Ön kupon ({now():%H:%M}); ilk ayağa ~{R['genel'].get('kupon_dk', 30)} dk kala son haline güncellenecek"] + list(cp.notes or [])
                        else:
                            cp.detail = dict(cp.detail, son_hal=True)
                        if cr.get("puan_kaynak") == "sheet":
                            from . import izmir_sheet as IS
                            if not IS.hazir(day, legs):
                                cp.detail = dict(cp.detail, sheet_bekle=True)
                                cp.notes = list(cp.notes or []) + ["Sheet puanı gelirse kupon bir kez 208 bin modeliyle yeniden kurulacak (ilk ayağa 20 dk kalana kadar)"]
                        s.add(cp); s.commit(); made.append(cp.id)
                        msgs.append(notify.coupon_text(cp))
                    annotate(s, day, c.slug)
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
            try:
                prog = htmlparse.parse_program(tjk.program_html(day, c, tries=2))
                cday = None
            except Exception as e:  # sayfa yoksa CSV'den yalnız AGF tazelenir (koşmaz bilgisi yok)
                log.warning("tazele %s: %s", slug, e)
                ctext = tjk.program_csv(day, c, fresh=True)
                if not ctext:
                    continue
                cday = csvparse.parse(ctext, "program")
                prog = htmlparse.program_from_csv(cday, eng.horse_ids())
            ts = dt.datetime.utcnow()
            races = _store_program(s, day, c, prog, cday)
            try:
                from . import altig
                MP = altig.paylar(day, slug)
            except Exception as e:  # muhtemellere erişilemezse yalnız AGF kaydedilir
                log.warning("muhtemeller %s: %s", slug, e); MP = {}
            _agf2 = {(int(hr.no), h.no): h.agf2 for hr in prog.races for h in hr.runners if h.agf2 is not None}
            for race in races:
                mp = MP.get(race.no, {})
                for r in race.runners:
                    m = mp.get(r.no) or {}
                    if m:
                        r.m_ikili = m.get("ikili"); r.m_cifte = m.get("cifte")
                    s.add(AgfSnapshot(taken_at=ts, date=day, city=slug, race_no=race.no, no=r.no, agf=r.agf,
                                      agf2=_agf2.get((race.no, r.no)), m_sirali=m.get("sirali"), m_normal=m.get("ikili"), m_cifte=m.get("cifte")))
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
                k = kolon_dar(day, slug, races, k)
                cp.active = False
                new = Coupon(date=day, city=slug, bet=cp.bet, first_race=cp.first_race, first_time=cp.first_time,
                             legs=k["legs"], tek_race=k["tek"], komb=k["komb"],
                             cost_tl=k["komb"] * R["genel"]["birim_tl"], cov=k["cov"], motor=cp.motor,
                             shadow=cp.shadow, is_main=cp.is_main, version=cp.version + 1,
                             notes=[f"ÇIKAN AT {now():%H:%M}: {', '.join(hit)}"] + k["notes"],
                             detail=dict(cp.detail or {}, onceki=cp.legs, tekler=k.get("tekler")))
                s.add(new); s.commit()
                annotate(s, day, slug)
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


def aksam(day: dt.date | None = None, tjk: Tjk | None = None, final: bool = True) -> None:
    """Sonuçları çeker, motorun geçmiş verisine ekler ve kuponları değerlendirir.
    final=False (canlı): yalnız biten koşuların sırası/ganyanı ve kupon ayakları güncellenir; geçmişe ekleme, bildirim yok."""
    init_db()
    day = day or now().date()
    tjk = tjk or Tjk()
    with _log("aksam" if final else "canli", day) as L, SessionLocal() as s:
        cities = sorted({r.city for r in s.scalars(select(Race).where(Race.date == day))})
        yil, msgs = [], []
        for slug in cities:
            c = BY_SLUG[slug]
            ctext = tjk.results_csv(day, c)
            cday = csvparse.parse(ctext, "sonuc") if ctext else None
            html_res = {}
            if final:
                try:  # sayfa yalnız geç çıkış bilgisi için; alınamazsa sorun değil
                    html_res = {i["no"]: rows for i, rows in htmlparse.parse_results(tjk.results_html(day, c))}
                except Exception as e:
                    log.warning("aksam %s sonuç sayfası: %s", slug, e)
            yil_races = []
            for cr in (cday.races if cday else []):
                race = get_race(s, day, slug, cr.no)
                if race is None or not cr.runners or not any(x.pos for x in cr.runners):
                    continue
                by_no = {r.no: r for r in race.runners}
                names = {r.name: r.no for r in race.runners}
                for x in cr.runners:
                    no = csvparse.match_name(x.name, names)
                    if no and no in by_no:
                        r = by_no[no]
                        r.pos, r.ganyan, r.fark = x.pos, x.ganyan, x.fark
                        r.time = "" if x.time.startswith("Derece") else x.time.replace(":", ".")
                for h in html_res.get(str(cr.no), []):
                    if h.no in by_no:
                        by_no[h.no].late_start = h.late_start
                race.payouts = cr.payouts
                race.finished = any(r.pos == 1 for r in race.runners)
                yil_races.append(race)
            s.commit()
            if yil_races and final:
                L_ = [f"#{day.isoformat()}|{slug}"]
                for race in yil_races:
                    L_.append("|".join(["R", str(race.no), race.type, str(race.dist), race.surface, race.breed]))
                    for r in sorted((r for r in race.runners if r.pos), key=lambda r: r.pos):
                        L_.append("|".join([r.name, r.no, str(r.pos), r.age, r.kg, r.jockey, r.trainer, r.time,
                                            re.sub(r"\D.*", "", r.start or ""), r.fark, r.late_start, r.hp, r.horse_id]))
                yil.append("\n".join(L_) + "\n")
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
        if not final:
            L.msg = "canlı sonuçlar güncellendi"
            return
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


def zenginlestir(day: dt.date | None = None, tjk: Tjk | None = None) -> None:
    """Kuponlara dokunmadan galopları ve at yorumlarını (yeniden) yazar."""
    init_db()
    day = day or now().date()
    tjk = tjk or Tjk()
    with SessionLocal() as s:
        for slug in sorted({r.city for r in s.scalars(select(Race).where(Race.date == day))}):
            c = BY_SLUG[slug]
            races = s.scalars(select(Race).where(Race.date == day, Race.city == slug)).all()
            try:
                prog = htmlparse.parse_program(tjk.program_html(day, c, tries=1))
            except Exception as e:
                log.warning("zenginlestir %s: %s", slug, e)
                prog = None
            _galops(tjk, day, prog, races, c)
            s.commit()
            annotate(s, day, slug)


def canli(day: dt.date | None = None, tjk: Tjk | None = None) -> None:
    """Gün içi: biten koşuların sonuçları, ganyanları ve kupon ayakları (15 dakikada bir)."""
    aksam(day, tjk, final=False)


def piyasa_harman(day: dt.date | None = None) -> list[int]:
    """Sertaç 24.12: ilk ayaktan 20-40 dakika önce kupon, bizim şansla o anki AGF harmanlanarak yeniden kurulur.
    şans ∝ bizim^a × AGF^b (a=0,2 b=0,9; 268 altılılık testte 5+ bilme %11 → %20). İzmir hariç (İzmir'de AGF yok).
    Eski kupon silinmez, pasif olur (sürüm +1); detail['onceki'] sabahki ayakları tutar."""
    import math
    from . import puan as PU
    init_db()
    day = day or now().date()
    R = settings.rules(); G = R["genel"]
    if not G.get("piyasa_harman", True):
        return []
    a, b = float(G.get("harman_a", 0.2)), float(G.get("harman_b", 0.9))
    lo, hi = dt.timedelta(minutes=G["dokunma_dk"]), dt.timedelta(minutes=int(G.get("harman_dk", 40)))
    budget = int(G.get("max_tl", 180) / G["birim_tl"] + 1e-9)
    made = []
    with SessionLocal() as s:
        for cp in s.scalars(select(Coupon).where(Coupon.date == day, Coupon.active.is_(True),
                                                 Coupon.status == "Bekliyor")).all():
            istisna = f"{cp.city}|{day.isoformat()}|{cp.bet}" in (G.get("harman_ekle") or [])
            if (cp.city in (G.get("harman_haric") or ["izmir"]) and not istisna) or (cp.detail or {}).get("harman"):
                continue
            kalan = race_dt(day, cp.first_time) - now()
            if not (lo < kalan <= hi):
                continue
            legs = [str(k) for k in range(cp.first_race, cp.first_race + 6)]
            P, order, ok = {}, {}, True
            for k in legs:
                race = get_race(s, day, cp.city, int(k))
                at = [r for r in (race.runners if race else []) if not r.scratched and r.puan]
                if not at or any(r.agf is None for r in at):
                    ok = False; break
                po = {r.no: PU.ham(r.puan) ** 1.3 for r in at}; t1 = sum(po.values())
                qa = {r.no: max(r.agf, 0.3) for r in at}; t2 = sum(qa.values())
                v = {n: a * math.log(po[n] / t1) + b * math.log(qa[n] / t2) for n in po}
                m = max(v.values()); e = {n: math.exp(x - m) for n, x in v.items()}; z = sum(e.values())
                gr = race.ekuri or []
                gr = [set(map(str, g)) for g in gr] if gr and isinstance(gr[0], list) else ([set(map(str, gr))] if gr else [])
                sec = []
                for n in sorted(e, key=lambda n: -e[n]):
                    if any(n in g and any(x in g for x in sec) for g in gr):
                        continue
                    sec.append(n)
                order[k] = sec; P[k] = [e[n] / z for n in sec]
            if not ok:
                continue
            best = eng.butce_genislik(P, legs, budget, set(legs), max_tek=int(G.get("max_tek", 1)),
                                      min_tek=int(G.get("min_tek", 1)))
            W = best[1]
            L = {k: order[k][: W[k]] for k in legs}
            tekler = sorted(int(k) for k, v in L.items() if len(v) == 1)
            tek = max(tekler, key=lambda k: P[str(k)][0]) if tekler else None
            cp.active = False
            komb = math.prod(len(v) for v in L.values())
            new = Coupon(date=day, city=cp.city, bet=cp.bet, first_race=cp.first_race, first_time=cp.first_time,
                         legs=L, tek_race=tek, komb=komb, cost_tl=komb * G["birim_tl"], cov=best[0],
                         motor=f"piyasa harmanı (bizim^{a} × AGF^{b}) · {PU.VERSION}", shadow=cp.shadow,
                         is_main=cp.is_main, version=cp.version + 1,
                         notes=[f"Koşuya {int(kalan.total_seconds() // 60)} dk kala AGF ile harmanlandı ({now():%H:%M})"],
                         detail=dict(cp.detail or {}, onceki=cp.legs, tekler=tekler, harman=True,
                                     harman_saat=f"{now():%H:%M}"))
            s.add(new); s.commit(); made.append(new.id)
            annotate(s, day, cp.city)
    return made


def dislama_golge(day: dt.date | None = None) -> int:
    """Sertaç 24.12: bugünkü kuponlarda dışlama uygulansaydı ne olurdu (başlamış kuponlar dahil, karşılaştırma için).
    Dışlanan birinci at kuponda varsa çıkarılır, yerine puan sırasında ayakta olmayan ilk at girer (genişlik aynı)."""
    from . import dislama as DS
    init_db()
    day = day or now().date()
    n = 0
    with SessionLocal() as s:
        for cp in s.scalars(select(Coupon).where(Coupon.date == day, Coupon.active.is_(True))).all():
            lg = list(range(cp.first_race, cp.first_race + 6))
            races = [get_race(s, day, cp.city, k) for k in lg]
            races = [r for r in races if r]
            dis = DS.dislananlar(races, lg)
            legs = {}
            for k, v in (cp.legs or {}).items():
                d = dis.get(k)
                if d and d["no"] in v:
                    race = get_race(s, day, cp.city, int(k))
                    sira = [r.no for r in sorted([r for r in race.runners if not r.scratched and r.puan],
                                                 key=lambda r: -r.puan)]
                    yeni = [x for x in v if x != d["no"]]
                    ek = next((x for x in sira if x not in v), None)
                    legs[k] = yeni + ([ek] if ek else [])
                else:
                    legs[k] = list(v)
            cp.detail = dict(cp.detail or {}, dislama_golge=dict(legs=legs, dislanan=dis, saat=f"{now():%H:%M}"))
            n += 1
        s.commit()
    return n


def yeniden(day: dt.date | None, sehir: str, tjk: Tjk | None = None, bets: list[str] | None = None,
            son_hal: bool = False) -> list[int]:
    """Sertaç'ın isteğiyle bir şehrin bugünkü kuponlarını güncel kurallarla yeniden kurar.
    İlk ayağına 20 dakikadan az kalan altılıya dokunulmaz. Eski kupon silinmez, pasif olur (sürüm +1)."""
    init_db()
    day = day or now().date()
    tjk = tjk or Tjk()
    R = settings.rules()
    c = BY_SLUG[sehir]
    cr = R["sehirler"].get(sehir, {})
    made = []
    with _log("yeniden", day) as L, SessionLocal() as s:
        try:
            prog = htmlparse.parse_program(tjk.program_html(day, c, tries=2)); cday = None
        except Exception as e:
            log.warning("yeniden %s: %s", sehir, e)
            cday = csvparse.parse(tjk.program_csv(day, c, fresh=True), "program")
            prog = htmlparse.program_from_csv(cday, eng.horse_ids())
        races = _store_program(s, day, c, prog, cday)
        s.commit()
        ap = _ap_and_puan(races)
        work = settings.DATA_DIR / "work" / day.isoformat()
        agf = prog.agf() if cr.get("agf_kullan", True) else None
        out = eng.run_canli(day, sehir, prog.prog_txt(), ap, agf, prog.bilgi(), prog.pist, work)
        for cp in s.scalars(select(Coupon).where(Coupon.date == day, Coupon.city == sehir,
                                                 Coupon.active.is_(True), Coupon.status == "Bekliyor")).all():
            if race_dt(day, cp.first_time) - now() < dt.timedelta(minutes=R["genel"]["dokunma_dk"]):
                continue
            if bets is not None and cp.bet not in bets:
                continue
            from . import dislama as DS
            lg = list(range(cp.first_race, cp.first_race + 6))
            dis = DS.dislananlar(races, lg) if R["genel"].get("dislama", True) else {}
            k = eng.build_coupon(day, sehir, cr.get("motor", "build"), out, work / f"{sehir}_prog.txt", ap,
                                 dict(prog.bilgi(), dislama=dis), lg)
            k = kolon_dar(day, sehir, races, k)
            if cr.get("puan_kaynak") == "sheet":
                from . import izmir_sheet as IS
                k.setdefault("notes", []).insert(0, "Puan: At Yarışı Sistem Takibi / At Puanları (19.11 – 208 bin kurulumu)"
                                                 if IS.hazir(day, lg) else "UYARI: sheet puanı gelmedi, uygulama puanıyla kuruldu")
            k.setdefault("notes", []).extend(f"Dışlandı: {kk}. koşuda {v['no']} numara (gelmez riski %{round(100 * v['risk'])})"
                                             for kk, v in dis.items())
            cp.active = False
            new = Coupon(date=day, city=sehir, bet=cp.bet, first_race=cp.first_race, first_time=cp.first_time,
                         legs=k["legs"], tek_race=k["tek"], komb=k["komb"],
                         cost_tl=k["komb"] * R["genel"]["birim_tl"], cov=k["cov"],
                         motor=f"{k['motor']} · {puan.VERSION}", shadow=cp.shadow, is_main=cp.is_main,
                         version=cp.version + 1,
                         notes=[(f"Son hal {now():%H:%M} (ilk ayağa ~{R['genel'].get('kupon_dk', 30)} dk kala güncellendi"
                                 + ("; ön kuponla aynı" if k["legs"] == cp.legs else "; ön kupondan farklı") + ")") if son_hal
                                else f"Yeniden kuruldu {now():%H:%M} (en çok {cr.get('max_tl') or R['genel'].get('max_tl')} TL)"] + k["notes"],
                         detail=dict(cp.detail or {}, onceki=cp.legs, tekler=k.get("tekler"), son_hal=son_hal or (cp.detail or {}).get("son_hal")))
            s.add(new); s.commit(); made.append(new.id)
        annotate(s, day, sehir)
        L.msg = f"{len(made)} kupon yeniden kuruldu"
    return made


def son_kontrol(day: dt.date | None = None) -> list[int]:
    """Nihai kupon (Sertaç 31.12): ilk ayağa `son_kontrol_dk` (45) dk kala bir kez çalışır.
    Kupondaki at puanda 2–5. sıradaysa, son AGF'si %5'in altındaysa ve AGF'si sabahki ilk kayda göre düştüyse kupondan çıkarılır
    (24–30.12 testinde böyle 61 atın hiçbiri kazanmadı). Ayak boş kalacaksa dokunulmaz; at eklenmez."""
    day = day or now().date()
    G = settings.rules()["genel"]
    dk = int(G.get("son_kontrol_dk", 45))
    made = []
    with SessionLocal() as s:
        for cp in s.scalars(select(Coupon).where(Coupon.date == day, Coupon.active.is_(True), Coupon.status == "Bekliyor")).all():
            if (cp.detail or {}).get("son_kontrol"):
                continue
            kalan = race_dt(day, cp.first_time) - now()
            if not (dt.timedelta(minutes=G["dokunma_dk"]) < kalan <= dt.timedelta(minutes=dk)):
                continue
            ikinci = cp.bet.startswith("2")
            legs = {k: list(v) for k, v in cp.legs.items()}
            cik = []
            for k, v in cp.legs.items():
                race = get_race(s, day, cp.city, int(k))
                if not race:
                    continue
                H = sorted([r for r in race.runners if not r.scratched], key=lambda r: -(r.p or 0))
                rk = {r.no: i for i, r in enumerate(H, 1)}
                sn = s.scalars(select(AgfSnapshot).where(AgfSnapshot.date == day, AgfSnapshot.city == cp.city,
                                                         AgfSnapshot.race_no == int(k)).order_by(AgfSnapshot.taken_at)).all()
                ilk, son = {}, {}
                for a in sn:
                    val = (a.agf2 if ikinci and a.agf2 is not None else a.agf)
                    if val is None:
                        continue
                    ilk.setdefault(a.no, val); son[a.no] = val
                for no in v:
                    if 2 <= rk.get(no, 0) <= 5 and no in son and no in ilk and son[no] < 5 and son[no] < ilk[no] \
                            and len(legs[k]) > 1:
                        legs[k].remove(no)
                        cik.append(f"{k}. koşu {no} (puanda {rk[no]}., AGF %{ilk[no]:.1f} → %{son[no]:.1f})")
            if not cik:
                cp.detail = dict(cp.detail or {}, son_kontrol=now().strftime("%H:%M"))
                cp.notes = list(cp.notes or []) + [f"Nihai kupon {now():%H:%M}: son kontrolde değişiklik yok"]
                s.commit(); continue
            import math
            komb = math.prod(len(x) for x in legs.values())
            tekler = [k for k, x in legs.items() if len(x) == 1]
            cp.active = False
            new = Coupon(date=day, city=cp.city, bet=cp.bet, first_race=cp.first_race, first_time=cp.first_time,
                         legs=legs, tek_race=int(tekler[0]) if tekler else cp.tek_race, komb=komb,
                         cost_tl=komb * G["birim_tl"], cov=cp.cov, motor=cp.motor, shadow=cp.shadow, is_main=cp.is_main,
                         version=cp.version + 1,
                         notes=[f"Nihai kupon {now():%H:%M}: AGF'si düşen zayıf atlar çıkarıldı → " + "; ".join(cik)] + list(cp.notes or []),
                         detail=dict(cp.detail or {}, onceki=cp.legs, son_kontrol=now().strftime("%H:%M"), son_kontrol_cikan=cik))
            s.add(new); s.commit(); made.append(new.id)
            try:
                annotate(s, day, cp.city)
            except Exception as e:
                log.warning("son kontrol annotate: %s", e)
    return made


def kacak_golge(day: dt.date | None = None) -> int:
    """İzmir gölge kuponu (Sertaç 31.12): kupona alanın tek kaçağı eklenseydi ne olurdu. Gerçek kupon değişmez;
    ilk ayağa 20 dk kalana kadar (son hal) yazılır ve sonuçla karnede karşılaştırılır."""
    import math
    from . import stil
    day = day or now().date()
    G = settings.rules()["genel"]
    n = 0
    with SessionLocal() as s:
        for cp in s.scalars(select(Coupon).where(Coupon.date == day, Coupon.active.is_(True), Coupon.status == "Bekliyor",
                                                 Coupon.city.in_(G.get("kacak_golge", ["izmir"])))).all():
            if race_dt(day, cp.first_time) - now() < dt.timedelta(minutes=G["dokunma_dk"]):
                continue
            legs, ek = {k: list(v) for k, v in cp.legs.items()}, []
            for k in cp.legs:
                race = get_race(s, day, cp.city, int(k))
                if not race:
                    continue
                for no in sorted(stil.tek_kacak(s, race)):
                    if no not in legs[k]:
                        legs[k].append(no); ek.append(f"{k}. koşu {no} {next((r.name for r in race.runners if r.no == no), '')}")
            komb = math.prod(len(v) for v in legs.values())
            g = dict(legs=legs, eklenen=ek, komb=komb, cost=komb * G["birim_tl"], saat=now().strftime("%H:%M"))
            if (cp.detail or {}).get("kacak_golge") != g:
                cp.detail = dict(cp.detail or {}, kacak_golge=g); n += 1
        s.commit()
    return n


def sabit_ek(day: dt.date | None = None) -> list[int]:
    """Sertaç 31.12 ('izmire ekleyelim kesin'): nihai kupon anında (ilk ayağa 45–20 dk) kupon dışındaki atlardan
    önde koşan (bankocu kaçak puanı ≥65) ve sabit ganyanı açılıştan %40+ düşenler kupona eklenir.
    Test (151 altılı): 6/6 3→5, ortalama kupon 180→290 TL; kârın çoğu 19.11 İzmir 208 bin kuponundan."""
    import math
    from . import bankocu
    from .stil import _n
    day = day or now().date()
    G = settings.rules()["genel"]
    dk = int(G.get("son_kontrol_dk", 45))
    made = []
    with SessionLocal() as s:
        for cp in s.scalars(select(Coupon).where(Coupon.date == day, Coupon.active.is_(True), Coupon.status == "Bekliyor",
                                                 Coupon.city.in_(G.get("sabit_ek", ["izmir"])))).all():
            if (cp.detail or {}).get("sabit_ek"):
                continue
            kalan = race_dt(day, cp.first_time) - now()
            if not (dt.timedelta(minutes=G["dokunma_dk"]) < kalan <= dt.timedelta(minutes=dk)):
                continue
            try:
                bankocu.topla(day, [(cp.city, int(k)) for k in cp.legs], bekle=1.0)
            except Exception as e:
                log.warning("sabit_ek bankocu: %s", e)
            legs, ek = {k: list(v) for k, v in cp.legs.items()}, []
            for k in cp.legs:
                race = get_race(s, day, cp.city, int(k))
                b = (bankocu.son(day, cp.city, int(k)) or {}).get("atlar") or {}
                if not race or not b:
                    continue
                nm = {_n(r.name): r.no for r in race.runners if not r.scratched}
                for a in b.values():
                    no = nm.get(_n(a.get("ad")))
                    ac, sb = a.get("sabit_acilis"), a.get("sabit")
                    if no and no not in legs[k] and (a.get("kacak") or 0) >= 65 and ac and sb and (ac - sb) / ac >= 0.4:
                        legs[k].append(no); ek.append(f"{k}. koşu {no} {a.get('ad')} (kaçak {a.get('kacak')}, sabit {ac:g} → {sb:g})")
            if not ek:
                cp.detail = dict(cp.detail or {}, sabit_ek=now().strftime("%H:%M"))
                s.commit(); continue
            komb = math.prod(len(v) for v in legs.values())
            cp.active = False
            new = Coupon(date=day, city=cp.city, bet=cp.bet, first_race=cp.first_race, first_time=cp.first_time,
                         legs=legs, tek_race=cp.tek_race if len(legs.get(str(cp.tek_race), [])) == 1 else None, komb=komb,
                         cost_tl=komb * G["birim_tl"], cov=cp.cov, motor=cp.motor, shadow=cp.shadow, is_main=cp.is_main,
                         version=cp.version + 1,
                         notes=[f"Nihai kupon {now():%H:%M}: önde koşan ve sabit ganyanı %40+ düşen at eklendi → " + "; ".join(ek)] + list(cp.notes or []),
                         detail=dict(cp.detail or {}, onceki=cp.legs, sabit_ek=now().strftime("%H:%M"), sabit_eklenen=ek))
            s.add(new); s.commit(); made.append(new.id)
    return made


def nihai_bildir(day: dt.date | None = None) -> int:
    """Nihai kupon hazır olunca bildirim (Sertaç 31.12: mail): repodaki günlük 'Nihai kuponlar' konusuna yorum yazılır;
    GitHub bunu repo sahibine e-posta ile iletir. Ayrıca SMTP bilgisi tanımlıysa doğrudan e-posta atılır."""
    import os
    import requests
    day = day or now().date()
    G = settings.rules()["genel"]
    n = 0
    with SessionLocal() as s:
        for cp in s.scalars(select(Coupon).where(Coupon.date == day, Coupon.active.is_(True))).all():
            d = cp.detail or {}
            if d.get("bildirildi") or not d.get("son_kontrol"):
                continue
            if cp.city in G.get("sabit_ek", []) and not d.get("sabit_ek"):
                continue
            legs = " / ".join("-".join(v) for k, v in sorted(cp.legs.items(), key=lambda x: int(x[0])))
            body = (f"{BY_SLUG[cp.city].name} {cp.bet} – nihai kupon ({now():%H:%M}), ilk ayak {cp.first_time}\n\n"
                    f"{legs}\n\n{cp.komb} kombinasyon · {cp.cost_tl:.0f} TL\n\n" + "\n".join(f"- {x}" for x in (cp.notes or [])[:4])
                    + "\n\nhttps://sertac0306-sys.github.io/atyarisi/\n\n@sertac0306-sys")
            ok = False
            tok, repo = os.environ.get("GITHUB_TOKEN"), os.environ.get("GITHUB_REPOSITORY")
            if tok and repo:
                try:
                    H = {"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json"}
                    title = f"Nihai kuponlar {day:%d.%m.%Y}"
                    q = requests.get(f"https://api.github.com/repos/{repo}/issues", headers=H, params={"state": "open", "per_page": 30}, timeout=20).json()
                    num = next((i["number"] for i in q if i.get("title") == title), None)
                    if num is None:
                        num = requests.post(f"https://api.github.com/repos/{repo}/issues", headers=H,
                                            json={"title": title, "body": "Uygulamanın nihai kuponları (ilk ayağa 45 dk kala)."}, timeout=20).json()["number"]
                    r = requests.post(f"https://api.github.com/repos/{repo}/issues/{num}/comments", headers=H, json={"body": body}, timeout=20)
                    ok = r.status_code < 300
                except Exception as e:
                    log.warning("nihai bildirim (github): %s", e)
            try:  # ntfy.sh telefon bildirimi (Sertaç 31.12: mail dışında, kurulumsuz)
                topic = G.get("ntfy_konu")
                if topic:
                    r = requests.post(f"https://ntfy.sh/{topic}", data=body.replace("@sertac0306-sys", "").strip().encode("utf-8"),
                                      headers={"Title": f"Nihai kupon: {BY_SLUG[cp.city].name} {cp.bet} ({cp.first_time})".encode("utf-8"),
                                               "Tags": "horse", "Click": "https://sertac0306-sys.github.io/atyarisi/"}, timeout=20)
                    ok = ok or r.status_code < 300
            except Exception as e:
                log.warning("nihai bildirim (ntfy): %s", e)
            if os.environ.get("SMTP_PASS"):
                try:
                    import smtplib
                    from email.mime.text import MIMEText
                    m = MIMEText(body, "plain", "utf-8")
                    m["Subject"] = f"Nihai kupon: {BY_SLUG[cp.city].name} {cp.bet} ({cp.first_time})"
                    m["From"] = m["To"] = os.environ.get("MAIL_TO", "sertac0306@gmail.com")
                    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30) as sm:
                        sm.login(m["From"], os.environ["SMTP_PASS"]); sm.send_message(m)
                    ok = True
                except Exception as e:
                    log.warning("nihai bildirim (smtp): %s", e)
            if ok:
                cp.detail = dict(d, bildirildi=now().strftime("%H:%M")); n += 1
        s.commit()
    return n


def sonuc_bildir(day: dt.date | None = None) -> int:
    """Sertaç 31.12: biten her koşunun kazananı ganyanıyla ve kuponlarımızın durumu ntfy'ye gönderilir (bir kez)."""
    import json as _j
    import requests
    day = day or now().date()
    topic = settings.rules()["genel"].get("ntfy_konu")
    if not topic:
        return 0
    f = settings.DATA_DIR / "bildirim" / f"{day.isoformat()}.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    sent = set(_j.loads(f.read_text(encoding="utf-8"))) if f.exists() else set()
    n = 0
    with SessionLocal() as s:
        cps = s.scalars(select(Coupon).where(Coupon.date == day, Coupon.active.is_(True))).all()
        for r in s.scalars(select(Race).where(Race.date == day).order_by(Race.time)).all():
            key = f"{r.city}|{r.no}"
            w = [h for h in r.runners if h.pos == 1]
            if key in sent or not w or not w[0].ganyan:
                continue
            h = w[0]
            sat = []
            for cp in cps:
                if cp.city != r.city or str(r.no) not in cp.legs:
                    continue
                lr = (cp.leg_results or {}).get(str(r.no)) or {}
                won = lr.get("won") if lr else (h.no in cp.legs[str(r.no)])
                bit = [k for k, v in (cp.leg_results or {}).items() if v]
                tut = sum(1 for k, v in (cp.leg_results or {}).items() if v and v.get("won"))
                durum = "yattı" if any(v and v.get("won") is False for v in (cp.leg_results or {}).values()) else "devam"
                sat.append(f"{cp.bet}: {'✓' if won else '✗'} ({tut}/{len(bit)} ayak, {durum})")
            ikinci = sorted([x for x in r.runners if x.pos in (2, 3)], key=lambda x: x.pos)
            body = (f"{h.no} {h.name} kazandı · ganyan {h.ganyan:.2f}".replace(".", ",")
                    + ("\n" + ", ".join(f"{x.pos}. {x.no} {x.name}" for x in ikinci) if ikinci else "")
                    + ("\n" + "\n".join(sat) if sat else ""))
            try:
                rr = requests.post(f"https://ntfy.sh/{topic}", data=body.encode("utf-8"),
                                   headers={"Title": f"{BY_SLUG[r.city].name} {r.no}. koşu ({r.time})".encode("utf-8"),
                                            "Tags": "checkered_flag", "Click": "https://sertac0306-sys.github.io/atyarisi/"}, timeout=20)
                if rr.status_code < 300:
                    sent.add(key); n += 1
            except Exception as e:
                log.warning("sonuç bildirimi: %s", e)
    f.write_text(_j.dumps(sorted(sent)), encoding="utf-8")
    return n


def _ran(job: str, day: dt.date, since: dt.datetime | None = None) -> bool:
    with SessionLocal() as s:
        q = select(JobLog).where(JobLog.job == job, JobLog.date == day, JobLog.ok.is_(True))
        if since:
            q = q.where(JobLog.started_at >= since)
        return s.scalars(q).first() is not None


def oto(tjk: Tjk | None = None) -> str:
    """Tek giriş noktası: 10-15 dakikada bir çağrılır, saate göre ne gerekiyorsa onu yapar (Türkiye saati).
    09:30-13:00 sabah (kuponu olan şehir atlanır) · 11:00-23:59 canlı sonuçlar, saatte bir koşmaz/AGF ·
    23:30-02:00 günün akşam işi (bir kez) ve karşılaştırma. Zamanlayıcı geç kalsa ya da bir çağrıyı atlasa da iş kaybolmaz."""
    t = now()
    day, hm = t.date(), t.hour * 60 + t.minute
    tjk = tjk or Tjk()
    done = []
    if hm < 120:  # gece yarısından sonra: dünün akşam işi yapılmadıysa
        y = day - dt.timedelta(days=1)
        try:
            izle(y, limit=12)
        except Exception as e:
            log.warning("oto izle: %s", e)
        if not _ran("aksam", y):
            aksam(y, tjk); done.append(f"aksam {y}")
            try:
                from . import karsilastir
                karsilastir.run(y)
            except Exception as e:
                log.warning("karşılaştırma: %s", e)
        return ", ".join(done) or "yapılacak iş yok"
    # program/puan sabah bir kez (saatte bir yenilenir); kupon ise altılıya ~30 dk kala kurulur
    kupon_vakti = False
    if hm >= 9 * 60 + 30:
        with SessionLocal() as s0:
            rs = s0.scalars(select(Race).where(Race.date == day)).all()
            kup = {(c.city, c.bet) for c in s0.scalars(select(Coupon).where(Coupon.date == day,
                                                                          Coupon.active.is_(True))).all()}
            by = {}
            for r in rs:
                by.setdefault(r.city, []).append(r)
            G_ = settings.rules()["genel"]
            for city, L in by.items():
                for bet, st in _altililar(L):
                    fr = next((r for r in L if r.no == st), None)
                    if fr and (city, bet) not in kup:
                        k = race_dt(day, fr.time) - now()
                        # kupon eksikse: ilk ayağa 90 dk kalınca (İzmir sheet yedeği) her oto çalışmasında yeniden dene
                        if dt.timedelta(minutes=G_["dokunma_dk"]) < k <= dt.timedelta(minutes=max(int(G_.get("kupon_dk", 30)) + 10, 95)):
                            kupon_vakti = True
    # ön kuponu ilk ayağa ~30 dk kala son haline getir (bir kez) — Sertaç 25.12 11:04: kapalı, kupon sabah kurulur ve kalır
    if hm >= 9 * 60 + 30 and settings.rules()["genel"].get("son_hal", False):
        G_ = settings.rules()["genel"]
        with SessionLocal() as s0:
            bek = {}
            for cp in s0.scalars(select(Coupon).where(Coupon.date == day, Coupon.active.is_(True),
                                                      Coupon.status == "Bekliyor")).all():
                k = race_dt(day, cp.first_time) - now()
                if not (cp.detail or {}).get("son_hal") and \
                        dt.timedelta(minutes=G_["dokunma_dk"]) < k <= dt.timedelta(minutes=int(G_.get("kupon_dk", 30)) + 10):
                    bek.setdefault(cp.city, []).append(cp.bet)
        for city, bets in bek.items():
            try:
                yeniden(day, city, tjk, bets=bets, son_hal=True); done.append(f"son hal {city} {','.join(bets)}")
            except Exception as e:
                log.exception("oto son hal %s: %s", city, e)
    # İzmir: uygulama puanıyla kurulan kupon, sheet puanı gelince bir kez yeniden kurulur (Sertaç 31.12)
    if hm >= 9 * 60 + 30 and (settings.rules()["sehirler"].get("izmir", {}) or {}).get("puan_kaynak") == "sheet":
        try:
            from . import izmir_sheet as IS
            G_ = settings.rules()["genel"]
            with SessionLocal() as s0:
                bek = []
                for cp in s0.scalars(select(Coupon).where(Coupon.date == day, Coupon.city == "izmir",
                                                          Coupon.active.is_(True), Coupon.status == "Bekliyor")).all():
                    if (cp.detail or {}).get("sheet_bekle") and race_dt(day, cp.first_time) - now() > dt.timedelta(minutes=G_["dokunma_dk"]) \
                            and IS.hazir(day, list(range(cp.first_race, cp.first_race + 6))):
                        bek.append(cp.bet)
            if bek:
                yeniden(day, "izmir", tjk, bets=bek); done.append(f"izmir sheet {','.join(bek)}")
        except Exception as e:
            log.exception("oto izmir sheet: %s", e)
    sabah_saati = 9 * 60 + 30 <= hm <= 13 * 60 and not _ran("sabah", day, since=dt.datetime.utcnow() - dt.timedelta(minutes=55))
    if kupon_vakti or sabah_saati:
        try:
            sabah(day, tjk); done.append("sabah" + (" (kupon vakti)" if kupon_vakti else ""))
        except Exception as e:  # sabah hatası günün geri kalanını durdurmasın
            log.exception("oto sabah: %s", e); done.append(f"sabah HATA {e}")
    if hm >= 9 * 60 + 40 and settings.rules()["genel"].get("son_kontrol", True):
        try:
            m = son_kontrol(day)
            if m:
                done.append(f"nihai kupon {len(m)}")
        except Exception as e:
            log.exception("oto son kontrol: %s", e)
        try:
            m = sabit_ek(day)
            if m:
                done.append(f"sabit ek {len(m)}")
        except Exception as e:
            log.exception("oto sabit ek: %s", e)
        try:
            nihai_bildir(day)
        except Exception as e:
            log.exception("oto nihai bildirim: %s", e)
        try:  # bankocu.net program sayfaları: saatte bir, bitmemiş koşular (31.12)
            from . import bankocu
            import json as _j
            f = bankocu.DIR / f"{day.isoformat()}.json"
            son_saat = max((max(v) for v in _j.loads(f.read_text(encoding="utf-8")).values()), default="00:00") if f.exists() else "00:00"
            if (t.hour * 60 + t.minute) - (int(son_saat[:2]) * 60 + int(son_saat[3:])) >= 55:
                with SessionLocal() as s0:
                    ks = [(r.city, r.no) for r in s0.scalars(select(Race).where(Race.date == day)).all()
                          if race_dt(day, r.time) > now() and not any(h.pos for h in r.runners)]
                if ks:
                    done.append(f"bankocu {bankocu.topla(day, ks)}")
        except Exception as e:
            log.exception("oto bankocu: %s", e)
        try:
            kacak_golge(day)
        except Exception as e:
            log.exception("oto kaçak gölge: %s", e)
    if hm >= 9 * 60 + 40:  # AGF ve müşterek payların gün içi seyri sabahtan itibaren kaydedilir
        if not _ran("tazele", day, since=dt.datetime.utcnow() - dt.timedelta(minutes=9)):  # koşmaz, AGF, muhtemeller
            try:
                tazele(day, tjk); done.append("tazele")
            except Exception as e:
                log.exception("oto tazele: %s", e)
    if hm >= 9 * 60 + 40:
        try:
            h = piyasa_harman(day)
            if h:
                done.append(f"harman {len(h)}")
        except Exception as e:
            log.exception("oto harman: %s", e)
    if hm >= 11 * 60:
        canli(day, tjk); done.append("canlı")
        try:
            k = sonuc_bildir(day)
            if k:
                done.append(f"sonuç bildirimi {k}")
        except Exception as e:
            log.warning("sonuç bildirimi: %s", e)
        try:
            dislama_golge(day)
        except Exception as e:
            log.warning("dışlama gölge: %s", e)
        try:
            k = izle(day)
            if k:
                done.append(f"video {k}")
        except Exception as e:
            log.warning("oto izle: %s", e)
    if hm >= 23 * 60 + 30 and not _ran("aksam", day):
        aksam(day, tjk); done.append("aksam")
        try:
            from . import karsilastir
            karsilastir.run(day)
        except Exception as e:
            log.warning("karşılaştırma: %s", e)
    return ", ".join(done) or "yapılacak iş yok"


def izle(day: dt.date | None = None, limit: int = 6) -> int:
    """Biten koşuların videosunu izler: her atın erken/orta/son düzlük sırası ve stili (app/video.py)."""
    from . import video
    init_db()
    day = day or now().date()
    n = 0
    with SessionLocal() as s:
        races = s.scalars(select(Race).where(Race.date == day, Race.video.is_(None))).all()
        for race in sorted(races, key=lambda r: (r.city, r.no)):
            if n >= limit:
                break
            if not any(r.pos for r in race.runners):
                continue  # henüz bitmedi
            c = BY_SLUG.get(race.city)
            cands = [r.no for r in race.runners if not r.scratched]
            try:
                res = video.watch(day, c.id, race.no, cands)
            except Exception as e:
                log.warning("izle %s %s: %s", race.city, race.no, e)
                res = None
            n += 1
            if res is None:
                # video henüz yayımlanmamış olabilir: 3 saat sonra hâlâ yoksa vazgeç
                if now() - race_dt(day, race.time or "00.00") > dt.timedelta(hours=3):
                    race.video = "yok"
                s.commit()
                continue
            for r in race.runners:
                v = res.get(r.no)
                if v:
                    r.erken, r.orta, r.son_duzluk, r.stil = v["erken"], v["orta"], v["son"], v["stil"]
            race.video = "okundu"
            s.commit()
            annotate(s, day, race.city)
    return n


def son_stil(s, name: str, before: dt.date) -> list[str]:
    """Atın önceki koşularındaki stil etiketleri (en yenisi başta)."""
    q = (select(Runner.stil).join(Race).where(Runner.name == name, Runner.stil.is_not(None), Race.date < before)
         .order_by(Race.date.desc()).limit(3))
    return [x for x in s.scalars(q).all()]
