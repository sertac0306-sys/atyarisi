"""Eski atmodel paketini (engine/) çağırır: canli.py olasılıkları ve kupon_kur kupon kurucusu.

engine/ klasöründeki dosyalar Claude'la geliştirilen MA kurallarını içerir ve olduğu gibi kullanılır.
Bu modül yalnız girdi dosyalarını hazırlar, canli.py'yi ayrı süreçte çalıştırır ve kuponu kurar.
"""
from __future__ import annotations

import datetime as dt
import importlib
import json
import math
from . import settings
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from .settings import ENGINE_DIR


def run_canli(day: dt.date, city: str, prog_txt: str, ap: dict, agf: dict | None, bilgi: dict, pist: str,
              workdir: Path, galop: dict | None = None) -> dict:
    workdir.mkdir(parents=True, exist_ok=True)
    f = {k: workdir / f"{city}_{k}" for k in ("prog.txt", "ap.json", "agf.json", "bilgi.json", "out.json")}
    f["prog.txt"].write_text(prog_txt, encoding="utf-8")
    f["ap.json"].write_text(json.dumps(ap, ensure_ascii=False), encoding="utf-8")
    f["agf.json"].write_text(json.dumps(agf or {}), encoding="utf-8")
    f["bilgi.json"].write_text(json.dumps(bilgi, ensure_ascii=False), encoding="utf-8")
    pist_kisa = (pist.split(":")[-1] or "Normal").strip() or "Normal"
    cmd = [sys.executable, "canli.py", "--date", day.isoformat(), "--city", city, "--prog", str(f["prog.txt"]),
           "--ap", str(f["ap.json"]), "--bilgi", str(f["bilgi.json"]), "--pist", pist_kisa, "--out", str(f["out.json"])]
    if agf:
        cmd += ["--agf", str(f["agf.json"])]
    if galop:
        gp = workdir / f"{city}_galop.json"
        gp.write_text(json.dumps(galop, ensure_ascii=False), encoding="utf-8")
        cmd += ["--galop", str(gp)]
    r = subprocess.run(cmd, cwd=ENGINE_DIR, capture_output=True, text=True, timeout=300)
    if r.returncode != 0:
        raise RuntimeError(f"canli.py hata ({city}): {r.stderr[-1500:]}")
    return json.loads(f["out.json"].read_text(encoding="utf-8"))


def _kupon_kur(day: dt.date):
    os.environ["KUPON_DAY"] = day.isoformat()
    if str(ENGINE_DIR) not in sys.path:
        sys.path.insert(0, str(ENGINE_DIR))
    import kupon_kur  # noqa: E402
    if getattr(kupon_kur, "DAY", None) != day:
        kupon_kur = importlib.reload(kupon_kur)
    return kupon_kur


def butce_genislik(P: dict, legs: list[str], budget: int, tek_ok: set, maxw: int = 8, max_tek: int = 3,
                   min_tek: int = 1):
    """Kombinasyon sayısı budget'ı geçmeden kapsama çarpımını (∏ ayakta seçilen atların olasılık toplamı) en yükselten
    ayak genişlikleri. P[k] = olasılıklar büyükten küçüğe. Tek (1 at) yalnız tek_ok'taki ayaklarda; en az 1, en çok max_tek."""
    import itertools
    cum = {k: [sum(P[k][:w]) for w in range(1, min(maxw, len(P[k])) + 1)] for k in legs}
    best = None
    rngs = [range(1 if k in tek_ok else 2, len(cum[k]) + 1) for k in legs]
    for ws in itertools.product(*rngs):
        if math.prod(ws) > budget:
            continue
        nt = sum(1 for w in ws if w == 1)
        if not min_tek <= nt <= max_tek:
            continue
        cov = math.prod(cum[k][w - 1] for k, w in zip(legs, ws))
        if best is None or cov > best[0]:
            best = (cov, dict(zip(legs, ws)))
    return best


def _puan_kuponu(ap: dict, bilgi: dict, legs: list[str], budget: int, max_tek: int, min_tek: int) -> dict:
    """23.12 (Sertaç onayı): kupon doğrudan puanla kurulur. Şans ∝ puan^1,3; eski MA çarpanları ve AGF'li tek kuralı yok.
    Koşmayan atlar çıkar; aynı eküriden yalnız puanı en yüksek at ayağa girebilir."""
    km = set((bilgi or {}).get("kosmaz", []))
    ek = (bilgi or {}).get("ekuri", {}) or {}
    P, order = {}, {}
    for k in legs:
        at = [(no, v.get("puan")) for no, v in (ap.get(k) or {}).items() if v.get("puan") and f"{k}-{no}" not in km]
        at.sort(key=lambda x: -x[1])
        gr = ek.get(k) or []
        gr = [set(map(str, g)) for g in gr] if gr and isinstance(gr[0], list) else ([set(map(str, gr))] if gr else [])
        from . import puan as PU
        at = [(no, PU.ham(pu)) for no, pu in at]
        dis = ((bilgi or {}).get("dislama") or {}).get(k)  # Sertaç 24.12: "birinci atımız gelmez"
        if dis:
            pex = sum(x[1] ** 1.3 for x in at if x[0] == dis["no"]) / (sum(x[1] ** 1.3 for x in at) or 1)
            at = [x for x in at if x[0] != dis["no"]]
        sec, tot = [], sum(x[1] ** 1.3 for x in at) or 1
        if dis:  # kalan atların toplam şansı = risk (birinci at gelmezse kazanan bunlardan biri)
            tot = tot / dis["risk"]
        for no, pu in at:
            if any(no in g and any(s_ in g for s_, _ in sec) for g in gr):
                continue
            sec.append((no, pu ** 1.3 / tot))
        order[k] = [n for n, _ in sec]; P[k] = [p for _, p in sec]
    best = butce_genislik(P, legs, budget, set(legs), max_tek=max_tek, min_tek=min_tek)
    W = best[1]
    legs_out = {k: order[k][: W[k]] for k in legs}
    tekler = sorted(int(k) for k, v in legs_out.items() if len(v) == 1)
    tek = max(tekler, key=lambda k: P[str(k)][0]) if tekler else None
    notes = [f"{len(tekler)} tek: " + ", ".join(f"R{k} {legs_out[str(k)][0]}" for k in tekler)] if len(tekler) > 1 else []
    return dict(legs=legs_out, tek=tek, tekler=tekler, komb=math.prod(len(v) for v in legs_out.values()), cov=best[0],
                motor=f"puan kuponu (şans ∝ puan^1,3) · en çok {budget} komb.", notes=notes, dikkat={}, bans={})


def build_coupon(day: dt.date, city: str, motor: str, out: dict, prog_path: Path, ap: dict, bilgi: dict,
                 legs: list[int]) -> dict:
    """Bir altılı kuponu kurar. Dönen sözlük: legs{koşu:[no]}, tek, tekler, komb, cov, motor, notes, dikkat.
    Bütçe: rules.yaml genel.max_tl (Sertaç 22.12: en çok 200 TL; gerekirse birden fazla tek)."""
    G = settings.rules()["genel"]
    budget = int(((settings.rules()["sehirler"].get(city, {}) or {}).get("max_tl") or G.get("max_tl", 360)) / G["birim_tl"] + 1e-9)
    max_tek = int(G.get("max_tek", 1))
    K = _kupon_kur(day)
    legs_s = [str(k) for k in legs]
    if motor == "build_su":
        import copy
        ap = copy.deepcopy(ap)
        for k, dis in ((bilgi or {}).get("dislama") or {}).items():
            if k in ap and dis["no"] in ap[k]:
                ap[k][dis["no"]]["puan"] = 0.5
        carpan = (K.izm_carpan(day.isoformat() if hasattr(day, "isoformat") else str(day), str(prog_path))
                  if (settings.rules()["sehirler"].get(city, {}) or {}).get("carpan", True) else None)
        r = K.build_su(out, ap, legs_s, bilgi, carpan=carpan, budget=budget)
        notes = [f"çarpan {k}: {v}" for k, v in (r.get("carpan") or {}).items()]
        return dict(legs=r["legs"], tek=int(r["tek"]), tekler=[int(r["tek"])], komb=r["komb"], cov=r["cov"],
                    motor=(r["motor"] if carpan else "MA 211 su doldurma (19.11, çarpansız)") + f" · en çok {budget} komb.", notes=notes, dikkat={})
    if G.get("kupon_puan", True) and city not in (G.get("kupon_puan_haric") or ["izmir"]):
        return _puan_kuponu(ap, bilgi, legs_s, budget, max_tek, int(G.get("min_tek", 1)))
    shape = K.shape_for(city)
    r = K.build(out, str(prog_path), ap, bilgi, legs_s, shape, city=city)
    notes = [f"R{k}: {v}" for k, v in r.get("notes", {}).items()]
    bans = {k: i["ban"] for k, i in r["info"].items() if i.get("ban")}
    legs_out, tekler = r["legs"], [int(r["tek"])]
    if math.prod(len(v) for v in legs_out.values()) > budget or max_tek > 1:
        # Şehir modelinin olasılıkları ve at sırası aynen; yalnız ayak genişlikleri bütçeye göre yeniden seçilir.
        # Tek: MA tek yasağı olmayan ayaklar (hepsi yasaklıysa modelin seçtiği zayıf tek).
        info = r["info"]
        ok = {k for k in legs_s if not info[k].get("ban")} or {str(r["tek"])}
        order = {k: sorted(info[k]["P"], key=lambda n: -info[k]["P"][n]) for k in legs_s}
        P = {k: [info[k]["P"][n] for n in order[k]] for k in legs_s}
        best = butce_genislik(P, legs_s, budget, ok, max_tek=max_tek)
        if best:
            W = best[1]
            new = {}
            for k in legs_s:
                cur = [n for n in legs_out[k] if n in info[k]["P"]]
                rest = [n for n in order[k] if n not in cur]
                new[k] = (cur + rest)[: W[k]] if W[k] >= len(cur) else cur[: W[k]]
            legs_out = new
            tekler = sorted(int(k) for k, v in new.items() if len(v) == 1)
            r["cov"] = best[0]
            if len(tekler) > 1:
                notes.append(f"{len(tekler)} tek: " + ", ".join(f"R{k} {new[str(k)][0]}" for k in tekler))
    komb = math.prod(len(v) for v in legs_out.values())
    tek = max(tekler, key=lambda k: r["info"][str(k)]["P"][legs_out[str(k)][0]])
    if r.get("zayif"):
        notes.append("zayıf tek (bütün ayaklar tek yasağına takıldı)")
    return dict(legs=legs_out, tek=int(tek), tekler=tekler, komb=komb, cov=r["cov"],
                motor=f"canli.py + kupon_kur.build · en çok {budget} komb. ({G.get('max_tl')} TL)", notes=notes,
                dikkat={k: [list(x) for x in v] for k, v in r.get("dikkat", {}).items()}, bans=bans)


def append_results(yil_text: str) -> int:
    """Sonuçları engine/yil.txt'ye ekler (olan gün-şehir blokları atlanır) ve races.pkl'yi yeniden kurar."""
    y = ENGINE_DIR / "yil.txt"
    have = {ln.strip() for ln in y.read_text(encoding="utf-8").splitlines() if ln.startswith("#")}
    blocks, cur = [], None
    for ln in yil_text.splitlines():
        if ln.startswith("#"):
            cur = None if ln.strip() in have else [ln]
            if cur:
                blocks.append(cur)
        elif cur is not None and ln.strip():
            cur.append(ln)
    blocks = [b for b in blocks if len(b) > 2]
    if blocks:
        with y.open("a", encoding="utf-8") as f:
            for b in blocks:
                f.write("\n".join(b) + "\n")
        subprocess.run([sys.executable, "build.py"], cwd=ENGINE_DIR, check=True, capture_output=True)
    return len(blocks)


_HID: dict | None = None


def horse_ids() -> dict[str, str]:
    """At adı -> tjk at kimliği (motor geçmişindeki en son kayıt)."""
    global _HID
    if _HID is None:
        _HID = {}
        for ln in (ENGINE_DIR / "yil.txt").read_text(encoding="utf-8").splitlines():
            f = ln.split("|")
            if len(f) >= 13 and not ln.startswith(("#", "R|")) and f[12]:
                _HID[f[0]] = f[12]
    return _HID
