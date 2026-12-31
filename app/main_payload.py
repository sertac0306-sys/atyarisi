"""API ve statik dışa aktarımın ortak JSON biçimi."""
import datetime as dt

from sqlalchemy import text
from sqlalchemy.orm import object_session

from .db import Coupon, Race


def agf_seri(r: Race) -> dict:
    """Gün içi seyir: {at no: [[saat (TR), agf, müşterek ikili, müşterek çifte], ...]} (yalnız değiştiği anlar + son)."""
    s = object_session(r)
    if s is None:
        return {}
    out: dict = {}
    try:
        rows = s.execute(text("SELECT taken_at, no, agf, m_normal, m_cifte FROM agf_snapshot WHERE date = :d AND city = :c AND race_no = :k "
                              "ORDER BY taken_at"), dict(d=r.date.isoformat(), c=r.city, k=r.no)).all()
    except Exception:
        return {}
    for ta, no, agf, ik, cf in rows:
        if agf is None and ik is None:
            continue
        ta = ta if isinstance(ta, dt.datetime) else dt.datetime.fromisoformat(str(ta))
        t = (ta + dt.timedelta(hours=3)).strftime("%H:%M")
        if r.time and t > r.time.replace(".", ":"):
            continue  # koşu başladıktan sonraki kayıtlar grafiğe girmez
        L = out.setdefault(no, [])
        v = (agf, ik, cf)
        if L and L[-1][1] == v:
            L[-1][2] = t  # aynı değerler sürüyor: bitiş saatini uzat
        else:
            L.append([t, v, t])
    return {no: [[x[0], *x[1]] for x in L] + ([[L[-1][2], *L[-1][1]]] if L and L[-1][2] != L[-1][0] else [])
            for no, L in out.items()}


def coupon_dict(c: Coupon) -> dict:
    return dict(id=c.id, date=c.date.isoformat(), city=c.city, bet=c.bet, first_race=c.first_race,
                first_time=c.first_time, legs=c.legs, tek_race=c.tek_race, komb=c.komb, cost_tl=c.cost_tl,
                cov=c.cov, motor=c.motor, shadow=c.shadow, is_main=c.is_main, status=c.status, hits=c.hits,
                leg_results=c.leg_results, payout_tl=c.payout_tl, notes=c.notes, version=c.version,
                dikkat=(c.detail or {}).get("dikkat"), odeme_text=(c.detail or {}).get("odeme_text"), odeme=(c.detail or {}).get("odeme"), sheet=(c.detail or {}).get("sheet"), dislama=(c.detail or {}).get("dislama_golge"), onceki=(c.detail or {}).get("onceki"), tekler=(c.detail or {}).get("tekler") or [c.tek_race], kacak_golge=(c.detail or {}).get("kacak_golge"), nihai=(c.detail or {}).get("son_kontrol"), sabit_eklenen=(c.detail or {}).get("sabit_eklenen"))


def _kolon(name, day, city):
    try:
        from . import kolon
        return kolon.at(name, day, city)
    except Exception:
        return []


def _ekuri_map(r: Race) -> dict:
    """no -> aynı eküri grubundaki numaralar (kendisi dahil). Eküride bilet ortaktır: grubun AGF'si toplanır."""
    m = {}
    for g in (getattr(r, "ekuri", None) or []):
        gg = [str(x) for x in (g if isinstance(g, (list, tuple)) else [g])]
        for x in gg:
            m[x] = gg
    return m


def _kesin_gelmez(r: Race) -> set:
    """Sertaç 28.12 onayı: AGF payı < %2 VE bizim puan şansımız (puan^1,3 payı) < %2 → 'kesin gelmez'.
    Ağu–Ara testi: koşu başı ~0,6 at, %99,3 gelmedi. Yalnız programdaki etiket; kupona girmez. Elazığ hariç (zayıf)."""
    from . import puan as PU
    if r.city in ("elazig",):
        return set()
    at = [h for h in r.runners if not h.scratched]
    if any(h.agf is None for h in at) or sum(h.agf or 0 for h in at) < 80:
        return set()
    tot = sum(PU.ham(h.puan or 0.5) ** 1.3 for h in at) or 1
    E = _ekuri_map(r); A = {h.no: h.agf or 0 for h in at}; Pz = {h.no: PU.ham(h.puan or 0.5) ** 1.3 / tot for h in at}
    grp = lambda no: E.get(str(no), [str(no)])
    return {h.no for h in at if sum(A.get(x, 0) for x in grp(h.no)) < 2 and sum(Pz.get(x, 0) for x in grp(h.no)) < 0.02}


def _surpriz(r: Race) -> dict:
    try:
        from . import surpriz as SP
        at = [h for h in r.runners if not h.scratched]
        sira = {h.no: i + 1 for i, h in enumerate(sorted(at, key=lambda h: -(h.puan or 0)))}
        out = {}
        from . import puan as PU
        try:
            F = PU.features([dict(no=h.no, name=h.name, hp=h.hp, kg=h.kg, jockey=h.jockey, galop=getattr(h, "galop_puan", None))
                             for h in at], r.date, r.dist or 0, r.surface or "")
        except Exception:
            F = {}
        def _f(x):
            try: return float(str(x).replace(",", "."))
            except Exception: return None
        hps = [_f(h.hp) for h in at if _f(h.hp) is not None]
        for h in at:
            hg = (max(hps) - _f(h.hp)) if hps and _f(h.hp) is not None else None
            a, e = SP.isaretler(h.name, h.jockey, h.age, r.date, r.dist or 0, sira[h.no], (F.get(h.no) or {}).get("hiz"), hg)
            E = _ekuri_map(r); grp = E.get(str(h.no), [str(h.no)])
            agf_g = sum((x.agf or 0) for x in at if str(x.no) in grp) if h.agf is not None else None
            uzak = agf_g is not None and agf_g < 11   # eküride grubun toplam AGF'si
            # DEĞER: orta fiyatlı at (grup AGF %8–22), net ≥2; İstanbul, üst handikap, satış kapalı
            da, de = SP.deger(h.name, r.date, r.city, sira[h.no], (F.get(h.no) or {}).get("hiz"), _f(h.hp))
            orta = agf_g is not None and 8 <= agf_g <= 22
            dkapali = r.city == "istanbul" or SP.tip(r.type or "") in ("handikap_ust", "satis")
            dg = dict(arti=da, eksi=de, net=len(da) - len(de), orta=orta, kapali=dkapali, etiket=(not dkapali) and orta and len(da) - len(de) >= 2)
            kapali = r.city in ('izmir', 'kocaeli')  # testte bu şehirlerde işe yaramadı (1,0 / 0,9 kat)
            gs = sorted([x.galop_puan for x in at if getattr(x, "galop_puan", None)], reverse=True)
            gsira = (gs.index(h.galop_puan) + 1) if getattr(h, "galop_puan", None) in gs else None
            ilk = SP.ilk_kosu_bilgi(h.name, h.jockey, getattr(h, "trainer", None) or "", r.date, gsira)
            out[h.no] = dict(arti=a, eksi=e, net=len(a) - len(e), ilk=ilk, deger=dg, uzak=uzak, kapali=kapali, surpriz=(not kapali) and uzak and len(a) - len(e) >= 3, isaret2=(not kapali) and uzak and len(a) - len(e) == 2, ekuri_agf=(round(agf_g, 1) if len(grp) > 1 and agf_g is not None else None))
        return out
    except Exception:
        return {}


def race_dict(r: Race) -> dict:
    KG = _kesin_gelmez(r)
    try:
        from sqlalchemy.orm import object_session
        from . import stil as _stil
        TK = _stil.tek_kacak(object_session(r), r)
    except Exception:
        TK = set()
    SPZ = _surpriz(r)
    return dict(city=r.city, no=r.no, time=r.time, type=r.type, dist=r.dist, surface=r.surface, pist=r.pist,
                header=r.header, ekuri=r.ekuri, payouts=r.payouts, finished=r.finished, agf_seri=agf_seri(r),
                atlar=[dict(no=h.no, ad=h.name, jokey=h.jockey, kilo=h.kg, hp=h.hp, son6=h.son6, agf=h.agf,
                            puan=h.puan, p=h.p, q_tek=h.q_tek, notlar=h.notes, kosmaz=h.scratched,
                            sira=h.pos, derece=h.time, m_ikili=h.m_ikili, m_cifte=h.m_cifte, ganyan=h.ganyan, ganyan_m=h.ganyan_m, erken=h.erken, orta=h.orta, son_duzluk=h.son_duzluk, stil=h.stil, galop=h.galop, galop_puan=h.galop_puan,
                            yorum=h.yorum, jokey_tam=h.jockey, antrenor=h.trainer, baba=h.sire, anne=h.dam,
                            yas=h.age, kulvar=h.start, taki=h.taki, kolon=_kolon(h.name, r.date, r.city), kesin_gelmez=h.no in KG, isaret=SPZ.get(h.no), tek_kacak=h.no in TK)
                       for h in sorted(r.runners, key=lambda x: -(x.p or 0))])
