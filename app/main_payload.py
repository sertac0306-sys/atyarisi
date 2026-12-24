"""API ve statik dışa aktarımın ortak JSON biçimi."""
import datetime as dt

from sqlalchemy import select
from sqlalchemy.orm import object_session

from .db import AgfSnapshot, Coupon, Race


def agf_seri(r: Race) -> dict:
    """Gün içi AGF değişimi: {at no: [[saat (TR), agf], ...]} (yalnız değiştiği anlar + son değer)."""
    s = object_session(r)
    if s is None:
        return {}
    out: dict = {}
    for a in s.scalars(select(AgfSnapshot).where(AgfSnapshot.date == r.date, AgfSnapshot.city == r.city,
                                                 AgfSnapshot.race_no == r.no).order_by(AgfSnapshot.taken_at)):
        if a.agf is None:
            continue
        t = (a.taken_at + dt.timedelta(hours=3)).strftime("%H:%M")
        if r.time and t > r.time.replace(".", ":"):
            continue  # koşu başladıktan sonraki kayıtlar grafiğe girmez
        L = out.setdefault(a.no, [])
        if L and L[-1][1] == a.agf:
            L[-1][2] = t  # aynı değer sürüyor: bitiş saatini uzat
        else:
            L.append([t, a.agf, t])
    return {no: [[x[0], x[1]] for x in L] + ([[L[-1][2], L[-1][1]]] if L and L[-1][2] != L[-1][0] else [])
            for no, L in out.items()}


def coupon_dict(c: Coupon) -> dict:
    return dict(id=c.id, date=c.date.isoformat(), city=c.city, bet=c.bet, first_race=c.first_race,
                first_time=c.first_time, legs=c.legs, tek_race=c.tek_race, komb=c.komb, cost_tl=c.cost_tl,
                cov=c.cov, motor=c.motor, shadow=c.shadow, is_main=c.is_main, status=c.status, hits=c.hits,
                leg_results=c.leg_results, payout_tl=c.payout_tl, notes=c.notes, version=c.version,
                dikkat=(c.detail or {}).get("dikkat"), odeme_text=(c.detail or {}).get("odeme_text"), odeme=(c.detail or {}).get("odeme"), sheet=(c.detail or {}).get("sheet"), tekler=(c.detail or {}).get("tekler") or [c.tek_race])


def race_dict(r: Race) -> dict:
    return dict(city=r.city, no=r.no, time=r.time, type=r.type, dist=r.dist, surface=r.surface, pist=r.pist,
                header=r.header, ekuri=r.ekuri, payouts=r.payouts, finished=r.finished, agf_seri=agf_seri(r),
                atlar=[dict(no=h.no, ad=h.name, jokey=h.jockey, kilo=h.kg, hp=h.hp, son6=h.son6, agf=h.agf,
                            puan=h.puan, p=h.p, q_tek=h.q_tek, notlar=h.notes, kosmaz=h.scratched,
                            sira=h.pos, derece=h.time, ganyan=h.ganyan, ganyan_m=h.ganyan_m, erken=h.erken, orta=h.orta, son_duzluk=h.son_duzluk, stil=h.stil, galop=h.galop, galop_puan=h.galop_puan,
                            yorum=h.yorum, jokey_tam=h.jockey, antrenor=h.trainer, baba=h.sire, anne=h.dam,
                            yas=h.age, kulvar=h.start, taki=h.taki)
                       for h in sorted(r.runners, key=lambda x: -(x.p or 0))])
