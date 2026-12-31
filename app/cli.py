"""Elle / GitHub Actions'tan çalıştırma:
python -m app.cli <sabah|tazele|aksam|isabet|isabet-bildir|export> [YYYY-MM-DD] [--sehir izmir,bursa]
Her işten sonra docs/data dosyaları güncellenir."""
import argparse
import datetime as dt
import json
import logging

from . import export, jobs

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
p = argparse.ArgumentParser()
p.add_argument("is_", choices=["sabah", "tazele", "aksam", "isabet", "isabet-bildir", "export", "teshis", "zenginlestir", "karsilastir", "canli", "yeniden", "oto", "izle", "altig", "dislama", "ham", "doldur", "bildirim-test", "hizli"])
p.add_argument("gun", nargs="?")
p.add_argument("--sehir")
a = p.parse_args()
day = dt.date.fromisoformat(a.gun) if a.gun else None
if a.is_ == "hizli":  # yarış saatlerinde oto arası hafif tur: sonuçlar, nihai kupon, bildirimler (Sertaç 31.12)
    d = day or jobs.now().date()
    for f in (jobs.canli, jobs.son_kontrol, jobs.sabit_ek, jobs.nihai_bildir, jobs.sonuc_bildir):
        try:
            f(d)
        except Exception as e:
            print(f.__name__, "hata", e)
    raise SystemExit(0)
if a.is_ == "bildirim-test":
    import requests
    from . import settings as _st
    r = requests.post(f"https://ntfy.sh/{_st.rules()['genel']['ntfy_konu']}", data="Deneme: nihai kupon bildirimleri bu kanaldan gelecek.".encode("utf-8"),
                      headers={"Title": "At yarışı uygulaması".encode("utf-8"), "Tags": "horse"}, timeout=20)
    print("ntfy", r.status_code); raise SystemExit(0)
if a.is_ == "doldur":  # motor geçmişinde eksik günleri doldur: gun'den düne kadar, yil.txt'de olmayan her gün için program + sonuç
    import datetime as _dt
    from .settings import ENGINE_DIR
    d0 = day or jobs.now().date() - _dt.timedelta(days=7)
    have = {ln[1:11] for ln in (ENGINE_DIR / "yil.txt").read_text(encoding="utf-8").splitlines() if ln.startswith("#")}
    d = d0
    while d < jobs.now().date():
        if d.isoformat() not in have:
            try:
                jobs.sabah(d); jobs.aksam(d); print("dolduruldu", d)
            except Exception as e:
                print("hata", d, e)
        d += _dt.timedelta(days=1)
    raise SystemExit(0)
if a.is_ == "ham":  # bankocu.net sayfalarının ham hâli (ayrıştırıcı geliştirmek için, geçici)
    import pathlib, requests
    d = (day or jobs.now().date()).isoformat()
    out = pathlib.Path("docs/data/_ham"); out.mkdir(parents=True, exist_ok=True)
    for ad, u in [("program", f"https://bankocu.net/program/izmir/{d}/1"), ("idman", "https://bankocu.net/idman.php"),
                  ("gizli", "https://bankocu.net/gizli.php"), ("surpriz", "https://bankocu.net/surpriz.php"),
                  ("agf", "https://bankocu.net/agf.php"), ("sabit", "https://bankocu.net/sabit.php"),
                  ("deger", "https://bankocu.net/deger.php"), ("sanssiz", "https://bankocu.net/sanssiz.php"),
                  ("hipodrom", "https://bankocu.net/hipodrom/izmir"), ("program_liste", "https://bankocu.net/program.php?h=IZMIR")]:
        try:
            r = requests.get(u, timeout=30, headers={"User-Agent": "Mozilla/5.0 (atyarisi; kisisel kullanim)"})
            (out / f"{ad}.html").write_text(r.text, encoding="utf-8"); print(ad, r.status_code, len(r.text))
        except Exception as e:
            print(ad, "HATA", e)
    raise SystemExit(0)
if a.is_ == "dislama":
    print("gölge kupon:", jobs.dislama_golge(day))
    from . import export
    export.run()
    raise SystemExit(0)
if a.is_ == "altig":  # muhtemeller (müşterek pay) erişim testi
    from . import altig
    d = day or jobs.now().date()
    for c in (a.sehir or "izmir,antalya").split(","):
        try:
            P = altig.paylar(d, c); print(c, len(P), {r: sorted(v.items())[:3] for r, v in list(P.items())[:2]})
        except Exception as e:
            print("HATA", c, repr(e))
    raise SystemExit(0)
if a.is_ == "teshis":  # bu makineden tjk.org ve CDN'e erişim var mı
    import requests
    from .tjk.client import BASE, CDN
    d = day or jobs.now().date()
    for u in [f"{BASE}/TR/YarisSever/Info/Page/GunlukYarisProgrami",
              f"{BASE}/TR/YarisSever/Info/Page/GunlukYarisProgrami?QueryParameter_Tarih={d:%d/%m/%Y}",
              f"{BASE}/TR/YarisSever/Info/Sehir/GunlukYarisProgrami?SehirId=1&QueryParameter_Tarih={d:%d}%2F{d:%m}%2F{d:%Y}&SehirAdi=Adana&Era=today",
              f"{BASE}/TR/YarisSever/Info/Sehir/GunlukYarisSonuclari?SehirId=4&QueryParameter_Tarih=21%2F12%2F2026&SehirAdi=Bursa&Era=today"]:
        for ua in ("atyarisi-backend/0.1 (kisisel kullanim)",):
            try:
                r = requests.get(u, timeout=30, headers={"User-Agent": ua})
                print(r.status_code, len(r.content), ua, u)
            except Exception as e:
                print("HATA", e, u)
            import time; time.sleep(15)
    raise SystemExit(0)
try:
    if a.is_ == "sabah":
        print(jobs.sabah(day, only=a.sehir.split(",") if a.sehir else None))
    elif a.is_ == "tazele":
        jobs.tazele(day)
    elif a.is_ == "aksam":
        jobs.aksam(day)
    elif a.is_ == "izle":
        print(jobs.izle(day, limit=30))
    elif a.is_ == "oto":
        print(jobs.oto())
    elif a.is_ == "canli":
        jobs.canli(day)
    elif a.is_ == "yeniden":
        if a.sehir:
            print(jobs.yeniden(day, a.sehir))
        else:  # şehir verilmezse: bugün bekleyen kuponu olan bütün şehirler (ilk ayağa 20 dk'dan az kalanlara dokunulmaz)
            from sqlalchemy import select as _sel
            from .db import Coupon, SessionLocal
            with SessionLocal() as s:
                d = day or jobs.now().date()
                cs = sorted({c.city for c in s.scalars(_sel(Coupon).where(Coupon.date == d, Coupon.active.is_(True),
                                                                            Coupon.status == "Bekliyor"))})
            for c in cs:
                print(c, jobs.yeniden(day, c))
    elif a.is_ == "karsilastir":
        from . import karsilastir
        print(karsilastir.run(day or dt.date.today()))
    elif a.is_ == "zenginlestir":
        jobs.zenginlestir(day)
    elif a.is_ == "isabet-bildir":
        jobs.isabet_bildir(day)
    elif a.is_ == "isabet":
        print(json.dumps(jobs.isabet(day), ensure_ascii=False, indent=1))
finally:
    export.run()
