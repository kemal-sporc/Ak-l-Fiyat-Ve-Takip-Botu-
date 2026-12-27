# Faz 6: Hepsiburada Parser

## 1. Amaç ve Kapsam
Bu faz, Hepsiburada ürün sayfalarından ürün adı, güncel satış fiyatı, stok durumu ve kapak görselini çeken `HepsiburadaScraper` sınıfını oluşturur. Bot koruması (CAPTCHA) ve eksik veri senaryolarında sistemi durdurmadan güvenli hata raporu üretir.

## 2. Etkilenen / Oluşturulan Dosyalar ve Sorumlulukları

| Dosya | Bileşenler | Sorumluluk |
| :--- | :--- | :--- |
| `app/scrapers/hepsiburada.py` | `HepsiburadaScraper`, `_extract_name()`, `_extract_price()`, `_extract_stock()`, `_extract_image()` | Hepsiburada HTML ayrıştırması, CAPTCHA tespiti ve JSON-LD/meta fallback mantığı. |

## 3. Detaylı Uygulama Adımları (TODO)
- [x] `HepsiburadaScraper(BaseScraper)` sınıfı `platform = "hepsiburada"` ile tanımlandı.
- [x] İndirilen HTML içeriğinde `"captcha"` veya `"robot değilim"` ifadeleri taranarak erken bot doğrulaması tespiti eklendi.
- [x] `_extract_name()` içinde `h1#product-name`, `h1[data-test-id='title']`, `h1`, JSON-LD `name` ve `og:title` seçicileri sıraya kondu.
- [x] `_extract_price()` içinde `[data-test-id='price-current-price']`, `span#offering-price`, `.price-value` ve JSON-LD `offers` ayrıştırıldı.
- [x] `_extract_stock()` içinde `[data-test-id='out-of-stock']`, `.out-of-stock-text`, `#addToCart[disabled]` ve JSON-LD `OutOfStock` kontrolleri yazıldı.
- [x] `_extract_image()` içinde `og:image`, `#productDetailsCarousel img`, `picture img` ve JSON-LD `image` desteği sağlandı.

## 4. Kalite İlkeleri Kontrolü
- **Güvenlik:** CAPTCHA veya anti-bot duvarı aşılmaya çalışılmaz; tespit edildiği anda işlem durdurulup kullanıcıya/kayıtlara hata olarak bildirilir.
- **Performans ve Hız:** Asenkron `httpx` indirmesi ve erken CAPTCHA kontrolü sayesinde geçersiz sayfalarda gereksiz DOM taraması yapılmaz.
- **Kullanıcı Deneyimi (UX) / Hata Yönetimi:** Bot engeli durumunda ürünün mevcut veritabanındaki son geçerli fiyatı korunur; kullanıcı arayüzünde uyarı toast'u gösterilir.
- **Front-End Tasarım Kalitesi (API/Veri Uyumu):** Platform rozeti `hepsiburada` olarak standartlaştırıldığı için dashboard filtreleme ve amber renkli rozet stili otomatik çalışır.

## 5. Uç Durumlar (Edge Cases) ve Hata Senaryoları
1. **Hepsiburada Bot Doğrulama Ekranı:** HTML içinde `"captcha"` veya `"robot değilim"` geçerse `ScrapedProduct(error="Hepsiburada bot doğrulaması (CAPTCHA) tespit edildi.")` döndürülür.
2. **Dinamik Yüklenen Fiyat Alanı:** `data-test-id` alanı boş gelirse JSON-LD `offers.price` üzerinden ikinci katman okuma yapılır.
3. **Hem İsim Hem Fiyat Alınamaması:** Boş veya anlamsız ürün kaydı oluşturmak yerine `error` alanı doldurulur.

## 6. Doğrulama ve Tamamlanma Kriterleri
- **Doğrulama Yöntemi:** `HepsiburadaScraper` modülünün `manager.py` üzerinden erişilebilirliği ve hata senaryolarının doğrulanması.
- **Beklenen Çıktı:** Geçerli sayfada ürün verisi, engelli sayfada net Türkçe `error` mesajı.
- **Kabul Şartı:** Herhangi bir HTML yapısında `AttributeError` veya `TypeError` oluşmaması.
