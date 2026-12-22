# At yarışı backend (sunucusuz, ücretsiz)

Her gün tjk.org'dan programı ve sonuçları kendi kendine toplar, mevcut modelle (engine/, eski atmodel paketi)
olasılıkları hesaplar, her altılıya bir kupon kurar, koşmaz atları izler, akşam sonuçları işler ve telefona bildirim
gönderir. Claude'a ya da bir bilgisayara bağlı değildir. Maliyet: 0 TL.

## Nasıl çalışır
| Saat (TR) | İş | Ne yapar |
|---|---|---|
| 10:00 ve 12:05 | `sabah` | Günün şehirleri → program (CSV + sayfa) → galoplar → puan-v0.1 → canli.py → kupon → at yorumları. Kuponu olan şehir ikinci kez kurulmaz. |
| 12:10–22:10 saat başı | `tazele` | Koşmaz ve AGF. Kupondaki at koşmazsa ve ilk ayağa 20 dk'dan fazla varsa kupon yeni sürümle kurulur. |
| 23:40 | `aksam` | Sonuçlar + ikramiyeler → kuponlar Tuttu/Yattı (eküri kuralı MA 220) → motor geçmişine (yil.txt) eklenir. |
| 00:40 | `isabet-bildir` | Dünün ayak ve tek isabeti, şehir şehir. |

- Çalıştırıcı: **GitHub Actions** (`.github/workflows/isler.yml`). Özel repo kotası ayda 2.000 dakika; tahmini kullanım ~1.000 dk.
- Veri: `data/atyarisi.db` (SQLite) ve `docs/data/*.json`, her işten sonra repoya yazılır.
- Uygulama: `docs/` (tek sayfa), GitHub Pages ile https://sertac0306-sys.github.io/atyarisi/ adresinde. Telefonda "Ana Ekrana Ekle".
- Bildirim: isteğe bağlı (ntfy, Telegram veya Expo); ayarlanmazsa gönderilmez.
- Kurallar: `config/rules.yaml` (birim fiyat, 20 dk kuralı, şehir motorları, İzmir'de AGF yok).

## Önemli: puan-v1 ve gölge mod
Eski düzende At Puanları'ndaki 0-200 puanı Claude yazıyordu. Burada formülle hesaplanıyor (`app/puan.py`, ağırlıklar
`config/puan_v1.json`): 12.10–16.12 arasındaki 517 koşuya uydurulmuş koşu içi lojit. Zaman bloklu çapraz doğrulamada
Claude'un puanıyla başa baş, biraz daha iyi (log-olabilirlik −1,969'a −2,008; favori %29,2'ye %26,7). Bu bir model değişikliği olduğu için `rules.yaml` içinde
`puan_motoru: golge` ile başlar: kuponlar "GÖLGE" etiketiyle gelir. Eski sistemle bir süre karşılaştırıp onaylanınca
`canli` yapılır. Bursa ve Şanlıurfa'da şehir modelinde puan ağırlığı zaten 0'dır.

## Kurulum durumu
- Repo: herkese açık, GitHub Actions açık (işler `.github/workflows/isler.yml`).
- Uygulama: Settings → Pages → "Deploy from a branch" → `main` / `/docs`.
- tjk.org sayfaları GitHub sunucularına sık sık 429 (istek sınırı) veriyor. Bu yüzden veri önce
  medya-cdn.tjk.org'daki CSV dosyalarından alınır; sayfa alınamazsa eküri, koşmaz ve pist bilgisi o çalıştırmada eksik kalır.
  Sorun büyürse aynı işler Mac'te `bash scripts/mac_kur.sh` ile çalıştırılabilir.

## Yerelde çalıştırma
```bash
pip install -r requirements.txt
(cd engine && python build.py)
python -m app.cli sabah            # ya da: tazele / aksam / isabet / isabet-bildir / export
python -m pytest -q                # testler (sahte tjk ile uçtan uca dahil)
uvicorn app.main:app --port 8000   # isteğe bağlı: API + zamanlayıcı + uygulama (/app)
```

## Veri kaynakları
- `www.tjk.org` günlük program ve sonuç sayfaları (yalnız herkese açık sayfalar; istekler 15 sn arayla).
- `medya-cdn.tjk.org` günlük program/sonuç CSV dosyaları (bahis başlangıçları, ganyan ve 6'lı ikramiyeleri).
Kullanım şartlarını kontrol etmek ve istek sıklığını düşük tutmak kullanıcının sorumluluğundadır.

## Bilinen eksikler (v0.1)
- Galop, koşu stili ve kan hattı henüz toplanmıyor (puan-v0 ve motor bunlarsız çalışır; stil yasakları uygulanamaz).
- Model katsayılarının yeniden eğitimi otomatik değil; ayda bir elle (Claude ile) yapılır.
- Koşmaz kontrolü saat başı; ilk ayaktan hemen önceki değişiklik kaçabilir.
