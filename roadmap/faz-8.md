# Faz 8: Sahibinden Parser (Playwright Destekli)

## 1. Amaç ve Kapsam
Bu faz, JavaScript ile render edilen ve standart HTTP istemcilerini engelleyen Sahibinden ilan sayfalarını `playwright.async_api` (headless Chromium) kullanarak tarayan `SahibindenScraper` sınıfını uygular.

## 2. Etkilenen / Oluşturulan Dosyalar ve Sorumlulukları

| Dosya | Bileşenler | Sorumluluk |
| :--- | :--- | :--- |
| `app/scrapers/sahibinden.py` | `SahibindenScraper`, `scrape()`, `_first_text()`, `_extract_image()` | Headless Chromium oturumu yönetimi, ilan başlığı/fiyatı/durumu/görseli çıkarımı ve Playwright hata yakalama. |

## 3. Detaylı Uygulama Adımları (TODO)
- [x] `SahibindenScraper(BaseScraper)` sınıfı `platform = "sahibinden"` ile oluşturuldu.
- [x] `from playwright.async_api import async_playwright` importu `try/except ImportError` içine alınarak Playwright kurulu olmayan ortamlarda çökme engellendi.
- [x] `p.chromium.launch(headless=True)` ve `browser.new_context(user_agent=..., locale="tr-TR", viewport={"width": 1366, "height": 768})` ile gerçekçi tarayıcı bağlamı açıldı.
- [x] `page.goto(url, wait_until="domcontentloaded", timeout=25000)` ile sayfa yüklendi ve HTTP 403/429 ile Cloudflare/olağandışı durum ekranları kontrol edildi.
- [x] `_first_text()` yardımcısı ile `.classifiedDetailTitle h1` (başlık) ve `.classifiedInfo h3` / `.classified-price-wrapper` (fiyat) seçicileri okundu.
- [x] `"yayında değil"`, `"ilan yayından kaldırılmıştır"`, `"satıldı"` metinleri kontrol edilerek `in_stock` durumu belirlendi.
- [x] `_extract_image()` ile `.classifiedDetailMainPhoto img`, `img.stdImg` ve `meta[property='og:image']` tarandı.
- [x] `finally` bloğunda `context.close()` ve `browser.close()` çağrılarak bellek sızıntısı önlendi.

## 4. Kalite İlkeleri Kontrolü
- **Güvenlik:** Tarayıcı izole bir `BrowserContext` içinde `headless=True` çalışır; çerez veya oturum verisi diskte kalıcı tutulmaz.
- **Performans ve Hız:** `wait_until="domcontentloaded"` ve 25 saniye timeout kullanılarak tüm reklam/üçüncü parti görsellerin bitmesi beklenmeden hızlı veri çekimi sağlanır; `finally` bloğu Chromium süreçlerini temizler.
- **Kullanıcı Deneyimi (UX) / Hata Yönetimi:** Chromium binary'si kurulu değilse (`Executable doesn't exist`) kullanıcıya doğrudan `'playwright install chromium'` komutunu hatırlatan net bir mesaj döner.
- **Front-End Tasarım Kalitesi (API/Veri Uyumu):** İlanın yayından kalkması durumu `in_stock=False` olarak haritalandığı için dashboard'daki "Stok Dışı" rozeti ve filtreleri Sahibinden ilanlarında da tutarlı çalışır.

## 5. Uç Durumlar (Edge Cases) ve Hata Senaryoları
1. **Playwright Paketinin veya Chromium'un Kurulu Olmaması:** `ImportError` ve `"Executable doesn't exist"` yakalanarak kurulum talimatı içeren `error` döndürülür.
2. **Cloudflare / Olağandışı Durum Sayfası:** Sayfa başlığı ve gövdesindeki doğrulama metinleri tespit edilip tarama güvenle sonlandırılır.
3. **Sayfa Yükleme Zaman Aşımı veya DOM Hatası:** `try/finally` yapısı sayesinde hata oluşsa dahi açık kalan `context` ve `browser` süreçleri mutlaka kapatılır.

## 6. Doğrulama ve Tamamlanma Kriterleri
- **Doğrulama Yöntemi:** `SahibindenScraper` sınıfının `manager.py` üzerinden yönlendirilmesi ve eksik Playwright/Chromium senaryosunda güvenli `error` dönüşünün doğrulanması.
- **Beklenen Çıktı:** Kurulu ortamda ilan verilerinin çekilmesi, eksik/engelli ortamda açıklayıcı hata dönmesi.
- **Kabul Şartı:** Arka planda asılı kalan Chromium süreci bırakmaması ve uygulamanın çökmemesi.
