"""İzmir puanı: 208 bin (19.11) kurulumu – 'At Yarışı Sistem Takibi' sheetinin At Puanları sekmesi (Sertaç 25.12).
Sheet 'bağlantıya sahip herkes' açık; Google'ın CSV çıkışıyla kimlik doğrulamadan okunur."""
from __future__ import annotations
import csv, io, logging, datetime as dt
import requests

log = logging.getLogger(__name__)
SHEET_ID = "1wouVl7exfjLeLXtfpvFLINCNMWYgjTunJQyNxvZ2WJ8"
_CACHE: dict = {}


def puanlar(day: dt.date, sehir: str = "İzmir") -> dict[int, dict[str, float]]:
    """{koşu: {no: puan}} – o gün o şehir için sheetteki At Puanları puanları (yoksa boş)."""
    key = (day, sehir)
    if key in _CACHE:
        return _CACHE[key]
    q = f"select A,B,C,D,F where A='{day.isoformat()}' and B='{sehir}'"
    url = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/gviz/tq"
    out: dict[int, dict[str, float]] = {}
    try:
        r = requests.get(url, params=dict(tqx="out:csv", sheet="At Puanları", tq=q), timeout=30)
        r.raise_for_status()
        for row in csv.reader(io.StringIO(r.text)):
            if len(row) < 5 or row[0] != day.isoformat():
                continue
            try:
                out.setdefault(int(float(row[2])), {})[str(row[3]).strip().split(".")[0]] = float(str(row[4]).replace(",", "."))
            except ValueError:
                continue
    except Exception as e:  # ağ / sheet hatası: boş döner, çağıran yedeğe geçer
        log.warning("izmir sheet okunamadı: %s", e)
        return {}
    if out:
        _CACHE[key] = out
    return out


def hazir(day: dt.date, legs: list[int], sehir: str = "İzmir") -> bool:
    P = puanlar(day, sehir)
    return all(P.get(int(k)) for k in legs)
