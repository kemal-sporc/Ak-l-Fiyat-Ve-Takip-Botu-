# Faz 5: Trendyol Parser

## 1. Amaç ve Kapsam
Bu faz, Trendyol ürün sayfalarından (`trendyol.com` ve `ty.gl` yönlendirmeleri) ürün başlığı, indirimli/güncel fiyat, stok durumu ve ürün görseli bilgilerini çeken `TrendyolScraper` sınıfını uygular. Faz 4'teki `BaseScraper` altyapısını genişletir ve Faz 9'daki yönetici tarafından kullanılır.

## 2. Etkilenen / Oluşturulan Dosyalar ve Sorumlulukları

| Dosya | Bileşenler | Sorumluluk |
| :--- | :--- | :--- |
| `app/scrapers/trendyol.py` | `TrendyolScraper`, `_extract_name()`, `_extract_price()`, `_extract_stock()`, `_extract_image()` | Trendyol DOM seçicileri, OpenGraph meta etiketleri ve JSON-LD üzerinden ürün verisi çıkarımı. |

## 3. Detaylı Uygulama Adımları (TODO)
- [x] `TrendyolScraper(BaseScraper)` sınıfı `platform = "trendyol"` niteliğiyle oluşturuldu.
- [x] `scrape()` metodu `self.fetch_html(url)` ile HTML'i indirip ağ/HTTP hatası varsa doğrudan `ScrapedProduct(error=...)` döndürecek şekilde yazıldı.
- [x] `_extract_name()` içinde `h1.pr-new-br`, `h1[data-testid='product-title']`, `h1`, JSON-LD `name` ve `meta[property="og:title"]` fallback zinciri kuruldu.
- [x] `_extract_price()` içinde `span.prc-dsc`, `span.prc-slg`, `span.prc-org`, `[data-testid='price-current-price']` ve JSON-LD `offers.price` sırasıyla kontrol edildi.
- [x] `_extract_stock()` içinde `.out-of-stock`, `.sold-out`, devre dışı sepet butonu, sayfa metnindeki `"tükendi"`/`"stokta yok"` ifadeleri ve JSON-LD `OutOfStock` kontrolü eklendi.
- [x] `_extract_image()` içinde `og:image`, `.product-slide img`, `.base-product-image img` ve JSON-LD `image` alanları tarandı.
- [x] Hem isim hem fiyat alınamazsa açıklayıcı `error` mesajıyla güvenli dönüş sağlandı.

## 4. Kalite İlkeleri Kontrolü
- **Güvenlik:** Yönlendirmeli kısa bağlantılar (`ty.gl`) `httpx` içinde güvenli `follow_redirects=True` ile çözülür; harici JS çalıştırılmaz.
- **Performans ve Hız:** Tarayıcı motoru başlatmadan hafif `httpx` + `BeautifulSoup4` (`html.parser`) kullanıldığı için milisaniyeler içinde ayrıştırma yapılır.
- **Kullanıcı Deneyimi (UX) / Hata Yönetimi:** Kampanya dönemlerinde Trendyol DOM sınıfları değişse bile JSON-LD ve `og:title`/`og:image` yedekleri sayesinde veri kaybı minimize edilir.
- **Front-End Tasarım Kalitesi (API/Veri Uyumu):** Ürün görseli `image_url` olarak çıkarıldığı için dashboard kartlarında ürün önizleme fotoğrafı doğrudan gösterilir.

## 5. Uç Durumlar (Edge Cases) ve Hata Senaryoları
1. **HTTP 403 / 429 Bot Koruması:** `fetch_html()` durumu yakalar; `TrendyolScraper` boş kayıt yazmak yerine `ScrapedProduct(error="Bot koruması...")` döner.
2. **İndirimli ve Çizili Fiyatın Birlikte Bulunması:** `_extract_price()` önceliği indirimli fiyat seçicilerine (`span.prc-dsc`, `span.prc-slg`) vererek eski yüksek fiyatı değil güncel satış fiyatını alır.
3. **Tükenen Varyant/Ürün:** Sepete ekle butonu pasifse veya `"tükendi"` içeriyorsa `in_stock=False` olarak işaretlenir.

## 6. Doğrulama ve Tamamlanma Kriterleri
- **Doğrulama Yöntemi:** `TrendyolScraper` sınıfının `app/scrapers/manager.py` içinde kayıtlı olması ve `pytest` ile mock'lu/entegre akışların doğrulanması.
- **Beklenen Çıktı:** Başarılı HTML'de tam `ScrapedProduct`, engellenen yanıtta anlamlı `error` alanı.
- **Kabul Şartı:** Parser'ın hiçbir koşulda yakalanmamış istisna fırlatmaması.
