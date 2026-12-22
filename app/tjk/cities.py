"""TJK şehir kimlikleri. SehirId tjk.org adreslerinde, slug motor (engine) dosyalarında kullanılır."""
from dataclasses import dataclass


@dataclass(frozen=True)
class City:
    id: int
    name: str   # tjk.org'daki adı (SehirAdi)
    slug: str   # motorun kullandığı küçük harfli ad


CITIES = [
    City(1, "Adana", "adana"),
    City(2, "İzmir", "izmir"),
    City(3, "İstanbul", "istanbul"),
    City(4, "Bursa", "bursa"),
    City(5, "Ankara", "ankara"),
    City(6, "Şanlıurfa", "sanliurfa"),
    City(7, "Elazığ", "elazig"),
    City(8, "Diyarbakır", "diyarbakir"),
    City(9, "Kocaeli", "kocaeli"),
    City(10, "Antalya", "antalya"),
]
BY_ID = {c.id: c for c in CITIES}
BY_NAME = {c.name: c for c in CITIES}
BY_SLUG = {c.slug: c for c in CITIES}
