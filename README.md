# At yarışı backend (sunucusuz, ücretsiz)

Her gün tjk.org'dan programı ve sonuçları kendi kendine toplar, mevcut modelle (engine/, eski atmodel paketi)
olasılıkları hesaplar, her altılıya bir kupon kurar, koşmaz atları izler, akşam sonuçları işler ve telefona bildirim
gönderir. Claude'a ya da bir bilgisayara bağlı değildir. Maliyet: 0 TL.

## Nasıl çalışır
| Saat (TR) | İş | Ne yapar |
|---|---|---|
| 10:30 ve 12:05 | `sabah` | Günün şehirleri → program (HTML + CSV) → puan-v0 → canli.py → kupon. Kuponu olan şehir ikinci kez kurulmaz. |
| 12:10–22:10 saat başı | `tazele` | Koşmaz ve AGF. Kupondaki at koşmazsa ve ilk ayağa 20 dk'dan fazla varsa kupon yeni sürümle kurulur. |
| 23:40 | `aksam` | Sonuçlar + ikramiyeler → kuponlar Tuttu/Yattı (eküri kuralı MA 220) → motor geçmişine (yil.txt) eklenir. |
| 00:40 | `isabet-bildir` | Dünün ayak ve tek isabeti, şehir şehir. |

- Çalıştırıcı: **GitHub Actions** (`.github/workflows/isler.yml`). Özel repo kotası ayda 2.000 dakika; tahmini kullanım ~1.000 dk.
- Veri: `data/atyarisi.db` (SQLite) ve `site/data/*.json`, her işten sonra repoya yazılır.
- Uygulama: `site/` (tek sayfa, telefonda "Ana ekrana ekle").
- Bildirim: ntfy, Telegram veya Expo (hepsi ücretsiz).
- Kurallar: `config/rules.yaml` (birim fiyat, 20 dk kuralı, şehir motorları, İzmir'de AGF yok).

## Önemli: puan-v0 ve gölge mod
Eski düzende At Puanları'ndaki 0-200 puanı Claude yazıyordu. Burada formülle hesaplanıyor (`app/puan.py`:
handikap puanı %55 + son 4 koşu formu %45). Bu bir model değişikliği olduğu için `rules.yaml` içinde
`puan_motoru: golge` ile başlar: kuponlar "GÖLGE" etiketiyle gelir. Eski sistemle bir süre karşılaştırıp onaylanınca
`canli` yapılır. Bursa ve Şanlıurfa'da şehir modelinde puan ağırlığı zaten 0'dır.

## Kurulum (bir kez, ~15 dakika)
1. GitHub'da **özel (private)** bir repo aç (ör. `atyarisi`) ve bu klasörü oraya gönder.
2. Bildirim: telefona **ntfy** uygulamasını kur, uzun ve tahmin edilemez bir konu adına abone ol
   (ör. `sertac-altili-7f3k9q`). Repo → Settings → Secrets and variables → Actions → `NTFY_URL` =
   `https://ntfy.sh/sertac-altili-7f3k9q`. (İstersen Telegram için `TELEGRAM_TOKEN` ve `TELEGRAM_CHAT_ID`.)
3. Repo → Actions → "isler" → **Run workflow** → `is: sabah`. Bitince bildirim gelmeli ve
   `site/data/` altında bugünün dosyası oluşmalı.
   - **tjk.org GitHub'dan erişimi engellerse** (403/zaman aşımı): Mac'te `bash scripts/mac_kur.sh`
     çalıştır; aynı işler Mac açıkken launchd ile çalışır ve sonuçları repoya gönderir. GitHub'daki
     zamanlamayı da `isler.yml`'deki `schedule` satırlarını silerek kapat.
4. Uygulama: **Cloudflare Pages** (ücretsiz) → Create → Connect to Git → bu repo → Build command boş,
   Output directory `site`. Her push'ta güncellenir. Sadece senin görmen için Cloudflare Zero Trust →
   Access ile e-posta korumalı yap (50 kullanıcıya kadar ücretsiz).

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
