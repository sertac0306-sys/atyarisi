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


def butce_genislik(P: dict, legs: list[str], budget: int, tek_ok: set, maxw: int = 8, max_tek: int = 3):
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
        if not 1 <= nt <= max_tek:
            continue
        cov = math.prod(cum[k][w - 1] for k, w in zip(legs, ws))
        if best is None or cov > best[0]:
            best = (cov, dict(zip(legs, ws)))
    return best


def build_coupon(day: dt.date, city: str, motor: str, out: dict, prog_path: Path, ap: dict, bilgi: dict,
                 legs: list[int]) -> dict:
    """Bir altılı kuponu kurar. Dönen sözlük: legs{koşu:[no]}, tek, tekler, komb, cov, motor, notes, dikkat.
    Bütçe: rules.yaml genel.max_tl (Sertaç 22.12: en çok 200 TL; gerekirse birden fazla tek)."""
    G = settings.rules()["genel"]
    budget = int(G.get("max_tl", 360) / G["birim_tl"] + 1e-9)
    max_tek = int(G.get("max_tek", 1))
    K = _kupon_kur(day)
    legs_s = [str(k) for k in legs]
    if motor == "build_su":
        carpan = K.izm_carpan(day, str(prog_path))
        r = K.build_su(out, ap, legs_s, bilgi, carpan=carpan, budget=budget)
        notes = [f"çarpan {k}: {v}" for k, v in (r.get("carpan") or {}).items()]
        return dict(legs=r["legs"], tek=int(r["tek"]), tekler=[int(r["tek"])], komb=r["komb"], cov=r["cov"],
                    motor=r["motor"] + f" · en çok {budget} komb.", notes=notes, dikkat={})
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
