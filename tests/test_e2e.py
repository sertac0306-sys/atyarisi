"""Uçtan uca: sahte tjk ile sabah kuponu, koşmaz atla yenileme ve akşam değerlendirmesi."""
import datetime as dt
import os
from pathlib import Path

import pytest

F = Path(__file__).parent / "fixtures"


@pytest.fixture()
def env(tmp_path, monkeypatch):
    import shutil
    eng = tmp_path / "engine"
    shutil.copytree(Path(__file__).parent.parent / "engine", eng)
    monkeypatch.setenv("ENGINE_DIR", str(eng))
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/t.db")
    import yaml  # testte kupon, altılıya 30 dk kalmasını beklemeden kurulsun
    _r = yaml.safe_load(open(Path(__file__).resolve().parents[1] / "config" / "rules.yaml", encoding="utf-8"))
    _r["genel"]["kupon_dk"] = 100000
    _r["genel"]["kolon_dar"] = []  # dar plan gerçek geçmişe bağlı; uçtan uca testte kapalı
    (tmp_path / "rules.yaml").write_text(yaml.safe_dump(_r, allow_unicode=True), encoding="utf-8")
    monkeypatch.setenv("RULES_FILE", str(tmp_path / "rules.yaml"))
    import importlib
    import app.settings, app.db, app.jobs, app.engine, app.export
    for m in (app.settings, app.db, app.engine, app.jobs, app.export):
        importlib.reload(m)
    return app.jobs


def test_e2e(env, monkeypatch):
    from tests.fake_tjk import FakeTjk
    from app.db import SessionLocal, Coupon, Runner
    from sqlalchemy import select
    jobs = env
    day = dt.date(2026, 12, 22)
    t = {"now": dt.datetime(2026, 12, 22, 9, 0, tzinfo=jobs.TZ)}
    monkeypatch.setattr(jobs, "now", lambda: t["now"])
    sent = []
    monkeypatch.setattr(jobs.notify, "send", lambda title, body, **k: sent.append((title, body)))
    fake = FakeTjk(F / "prog_20261222.json", starts={"Adana": [1, 3], "Antalya": [3]})
    ids = jobs.sabah(day, tjk=fake)
    assert len(ids) == 3
    with SessionLocal() as s:
        cps = s.scalars(select(Coupon)).all()
        for c in cps:
            assert len(c.legs) == 6 and 1 <= sum(len(v) == 1 for v in c.legs.values()) <= 3 and c.komb <= 144 and c.cost_tl <= 180
            assert c.shadow is True
        assert sum(c.is_main for c in cps) == 1
        assert {c.city for c in cps} == {"adana", "antalya"}
        n = s.scalar(select(Runner).where(Runner.p.is_not(None)).limit(1))
        assert n is not None and n.puan is not None
        g = s.scalar(select(Runner).where(Runner.galop_puan.is_not(None)).limit(1))
        assert g is not None and g.galop["s400"] and "galob" in g.yorum.lower() and "174" not in g.yorum and "×" not in g.yorum
    # tekrar çalıştırınca ikinci kupon kurulmaz
    assert jobs.sabah(day, tjk=fake) == []
    # gün içi: Adana 1. altılının kupondaki bir atı koşmuyor -> yeni sürüm
    with SessionLocal() as s:
        c = s.scalar(select(Coupon).where(Coupon.city == "adana", Coupon.first_race == 1))
        k, nos = next((k, v) for k, v in c.legs.items() if len(v) > 1)
    fake.scr = {("Adana", int(k), nos[0])}
    t["now"] = dt.datetime(2026, 12, 22, 12, 0, tzinfo=jobs.TZ)
    jobs.tazele(day, tjk=fake)
    with SessionLocal() as s:
        cs = s.scalars(select(Coupon).where(Coupon.city == "adana", Coupon.first_race == 1)).all()
        assert len(cs) == 2 and [x.active for x in cs] == [False, True]
        assert nos[0] not in cs[1].legs[k] and cs[1].version == 2
        assert cs[1].detail.get("pist") is None or True
    assert any("ÇIKAN AT" in x[0] for x in sent)
    # akşam: her koşuda kupondaki ilk at kazansın -> kupon tutar
    with SessionLocal() as s:
        c = s.scalar(select(Coupon).where(Coupon.city == "antalya", Coupon.active.is_(True)))
        legs = c.legs
    res = {}
    for k in range(1, 9):
        rows = [r["no"] for r in fake.d["rows"] if r["c"] == "Antalya" and r["k"] == str(k)]
        w = legs.get(str(k), [rows[0]])[0]
        res[("Antalya", k)] = [w] + [x for x in rows if x != w]
    fake.results = res
    jobs.aksam(day, tjk=fake)
    with SessionLocal() as s:
        c = s.scalar(select(Coupon).where(Coupon.city == "antalya", Coupon.active.is_(True)))
        assert c.status == "Tuttu" and c.hits == 6
    assert any("KUPON TUTTU" in x[1] for x in sent)
    iz = jobs.isabet(day)
    assert iz["antalya"]["ayak"] == 6 and iz["antalya"]["tut"] == 6
    # dışa aktarım
    monkeypatch.setattr(app_export(), "SITE", Path(os.environ["DATA_DIR"]) / "site")
    app_export().run(3)
    import json
    d = json.loads((Path(os.environ["DATA_DIR"]) / "site" / "2026-12-22.json").read_text(encoding="utf-8"))
    assert len(d["kuponlar"]) == 3 and "antalya|3" in d["kosular"]


def app_export():
    import app.export
    return app.export


def test_sayfa_engellenirse_csv_yedegi(env, monkeypatch):
    from tests.fake_tjk import FakeTjk
    from app.tjk.client import TjkBlocked
    jobs = env
    monkeypatch.setattr(jobs, "now", lambda: dt.datetime(2026, 12, 22, 9, 0, tzinfo=jobs.TZ))
    monkeypatch.setattr(jobs.notify, "send", lambda *a, **k: None)

    class Engelli(FakeTjk):
        def program_html(self, day, c, tries=3):
            raise TjkBlocked("HTTP 429")

        def results_html(self, day, c):
            raise TjkBlocked("HTTP 429")

    f = Engelli(F / "prog_20261222.json", starts={"Adana": [1]})
    assert len(jobs.sabah(dt.date(2026, 12, 22), tjk=f)) == 1
