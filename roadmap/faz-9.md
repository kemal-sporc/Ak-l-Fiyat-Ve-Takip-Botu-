# Faz 9: Scraper Yönetici (Platform Tanıma)

## 1. Amaç ve Kapsam
Bu faz, kullanıcıdan veya veritabanından gelen URL'yi analiz ederek hangi platforma ait olduğunu tespit eden (`detect_platform`) ve doğru scraper sınıfına yönlendiren (`scrape_product`) merkezi orkestrasyon katmanını kurar. Faz 10 (zamanlayıcı) ve Faz 11 (API) tek giriş noktası olarak bu modülü kullanır.

## 2. Etkilenen / Oluşturulan Dosyalar ve Sorumlulukları

| Dosya | Bileşenler | Sorumluluk |
| :--- | :--- | :--- |
| `app/scrapers/manager.py` | `_SCRAPERS`, `detect_platform()`, `scrape_product()` | Domain/subdomain bazlı platform eşleştirme ve uygun `BaseScraper` alt sınıfına asenkron yönlendirme. |

## 3. Detaylı Uygulama Adımları (TODO)
- [x] `_SCRAPERS` sözlüğü ile `"trendyol"`, `"hepsiburada"`, `"amazon"` ve `"sahibinden"` örnekleri tekil (singleton) olarak eşlendi.
- [x] `detect_platform(url: str) -> Optional[str]` fonksiyonu `urllib.parse.urlparse` kullanarak yazıldı.
- [x] Protokol (`http://` / `https://`) içermeyen URL'ler için otomatik `https://` öneki ve port numarası temizleme (`host.split(":")[0]`) eklendi.
- [x] Kısa link alan adları (`ty.gl` -> `trendyol`, `amzn.to` -> `amazon`) ve alt alan adları (`endswith(".trendyol.com")` vb.) desteklendi.
- [x] `async def scrape_product(url: str) -> ScrapedProduct` fonksiyonu `detect_platform()` sonucuna göre ilgili scraper'ın `.scrape(url)` metodunu çağırdı.
- [x] Desteklenmeyen veya geçersiz URL'lerde hata fırlatmak yerine `ScrapedProduct(platform=..., error="Desteklenmeyen platform URL'si...")` döndürüldü.

## 4. Kalite İlkeleri Kontrolü
- **Güvenlik:** Sahte domain hilelerine (`trendyol.com.evil.com`) karşı `in` yerine tam eşitlik (`host == "trendyol.com"`) veya nokta önekli `endswith(".trendyol.com")` kontrolü uygulanır.
- **Performans ve Hız:** `_SCRAPERS` örnekleri modül yüklenirken bir kez oluşturulur; her tarama isteğinde nesne yeniden yaratılmaz.
- **Kullanıcı Deneyimi (UX) / Hata Yönetimi:** Desteklenmeyen bir site girildiğinde hangi 4 platformun desteklendiğini açıkça belirten Türkçe hata mesajı döner.
- **Front-End Tasarım Kalitesi (API/Veri Uyumu):** `detect_platform()` çıktısı (`trendyol`, `hepsiburada`, `amazon`, `sahibinden`) veritabanı `Product.platform` sütunu ve ön yüz filtre butonlarının `data-platform` değerleriyle birebir eşleşir.

## 5. Uç Durumlar (Edge Cases) ve Hata Senaryoları
1. **Sahte/Yanıltıcı Alan Adı (`https://fake-trendyol.com/urun`):** `endswith(".trendyol.com")` kontrolü sayesinde yanlış pozitif eşleşme engellenir ve `None` döner.
2. **Boş String veya Sadece Boşluk Girdisi:** `detect_platform("")` erken çıkışla `None` döndürür.
3. **Büyük/Küçük Harf ve Port İçeren URL (`HTTPS://WWW.AMAZON.COM.TR:443/dp/...`):** `host.lower().split(":")[0]` normalizasyonu ile doğru platform tanınır.

## 6. Doğrulama ve Tamamlanma Kriterleri
- **Doğrulama Yöntemi:** `tests/test_app.py` içindeki `test_detect_platform` birim testi.
- **Beklenen Çıktı:** 4 ana platform ve kısa linklerin (`ty.gl`) doğru dönmesi; `example.com` ve `""` için `None` dönmesi.
- **Kabul Şartı:** `test_detect_platform` testinin geçmesi ve `POST /api/products` içinde desteklenmeyen URL'nin `400` döndürmesi.
