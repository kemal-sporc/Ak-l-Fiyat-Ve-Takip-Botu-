# Faz 7: Amazon Türkiye Parser

## 1. Amaç ve Kapsam
Bu faz, `amazon.com.tr` (ve `amzn.to` kısa bağlantıları) üzerindeki ürün sayfalarından başlık, tam/küsüratlı fiyat, stok durumu ve yüksek çözünürlüklü ürün görselini çıkaran `AmazonScraper` sınıfını uygular.

## 2. Etkilenen / Oluşturulan Dosyalar ve Sorumlulukları

| Dosya | Bileşenler | Sorumluluk |
| :--- | :--- | :--- |
| `app/scrapers/amazon.py` | `AmazonScraper`, `_extract_name()`, `_extract_price()`, `_extract_stock()`, `_extract_image()` | Amazon Türkiye DOM seçicileri, fiyat birleştirme (`.a-price-whole` + `.a-price-fraction`) ve CAPTCHA koruması. |

## 3. Detaylı Uygulama Adımları (TODO)
- [x] `AmazonScraper(BaseScraper)` sınıfı `platform = "amazon"` ile oluşturuldu.
- [x] HTML içeriğinde `"validatecaptcha"` ve `"robot check"` kontrolleri ile Amazon CAPTCHA tespiti eklendi.
- [x] `_extract_name()` içinde `#productTitle` seçicisi ile ürün başlığı temizlenerek alındı.
- [x] `_extract_price()` içinde `.a-price-whole` ve `.a-price-fraction` parçaları `{whole},{fraction}` formatında birleştirilip `clean_price()` ile dönüştürüldü; yedek olarak `.a-offscreen` seçicisi eklendi.
- [x] `_extract_stock()` içinde `#availability` metni Türkçe ve İngilizce stok dışı anahtar kelimelere (`"şu anda mevcut değil"`, `"stokta yok"`, `"tükendi"`, `"currently unavailable"`, `"out of stock"`) göre denetlendi.
- [x] `_extract_image()` içinde `#landingImage` ve `#imgBlkFront` üzerinden `data-old-hires` veya `src` URL'si alındı.

## 4. Kalite İlkeleri Kontrolü
- **Güvenlik:** CAPTCHA tespitinde bypass girişimi yapılmaz, güvenli hata dönülür.
- **Performans ve Hız:** `#corePrice_feature_div` ve `#productTitle` gibi doğrudan ID/sınıf seçicileriyle hızlı DOM taraması yapılır.
- **Kullanıcı Deneyimi (UX) / Hata Yönetimi:** Amazon fiyatlarının tam sayı ve ondalık kısmını ayrı `<span>` elemanlarında tutması nedeniyle oluşabilecek yanlış fiyat okuma riski birleştirme mantığıyla çözülmüştür.
- **Front-End Tasarım Kalitesi (API/Veri Uyumu):** `data-old-hires` önceliği sayesinde dashboard'da yüksek kaliteli ürün görseli sunulur.

## 5. Uç Durumlar (Edge Cases) ve Hata Senaryoları
1. **Amazon Robot Check / CAPTCHA Sayfası:** `validatecaptcha` tespiti yapıldığında ayrıştırmaya geçilmeden `error="Amazon CAPTCHA doğrulaması istendi."` döner.
2. **Küsüratı Olmayan veya `.a-price-fraction` İçermeyen Fiyat:** `fraction_el` yoksa varsayılan `"00"` eklenerek `clean_price` hatası önlenir.
3. **Stok Dışı / İkinci El Ürün:** `#availability` alanında `"Şu anda mevcut değil"` ifadesi varsa `in_stock=False` olarak kaydedilir.

## 6. Doğrulama ve Tamamlanma Kriterleri
- **Doğrulama Yöntemi:** `AmazonScraper` sınıfının `manager.py` ile entegrasyonu ve seçici/fiyat birleştirme mantığının kod incelemesi.
- **Beklenen Çıktı:** Geçerli Amazon sayfasından doğru `float` fiyat ve stok bilgisi, CAPTCHA durumunda güvenli `error`.
- **Kabul Şartı:** Parser'ın tüm Amazon Türkiye URL varyantlarında istisnasız güvenli dönüş yapması.
