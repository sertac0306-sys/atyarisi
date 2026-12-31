"""bankocu.net geçmiş program sayfalarını bir kez toplar (test için; Sertaç 31.12 'evet').
Koşu listesi engine/yil.txt'ten; istekler arasında beklenir. Çıktı: data/bankocu/gecmis/<gün>.json"""
import datetime as dt, json, sys, time, requests
from .bankocu import parse, UA, DIR

def main(bas: str, son: str):
    b, e = dt.date.fromisoformat(bas), dt.date.fromisoformat(son)
    races, cur = {}, None
    for ln in open("engine/yil.txt", encoding="utf-8"):
        if ln.startswith("#"):
            d, c = ln[1:].strip().split("|"); cur = (dt.date.fromisoformat(d), c)
        elif ln.startswith("R|") and cur and b <= cur[0] <= e:
            races.setdefault(cur[0], set()).add((cur[1], int(ln.split("|")[1])))
    out = DIR / "gecmis"; out.mkdir(parents=True, exist_ok=True)
    n = 0
    for d in sorted(races):
        f = out / f"{d.isoformat()}.json"
        J = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
        for c, k in sorted(races[d]):
            if f"{c}|{k}" in J:
                continue
            try:
                r = requests.get(f"https://bankocu.net/program/{c}/{d.isoformat()}/{k}", headers=UA, timeout=30)
                if r.status_code == 200:
                    p = parse(r.text)
                    if p["atlar"]:
                        J[f"{c}|{k}"] = p; n += 1
            except Exception as ex:
                print("hata", d, c, k, ex)
            time.sleep(1.2)
        f.write_text(json.dumps(J, ensure_ascii=False), encoding="utf-8")
        print(d, len(J), flush=True)
    print("toplam", n)

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
