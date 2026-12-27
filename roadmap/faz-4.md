# Faz 4: Temel Scraper Altyapısı (`BaseScraper` & `clean_price`)

## 1. Amaç ve Kapsam
Bu faz, dört farklı e-ticaret ve ilan platformu için ortak veri sözleşmesini (`ScrapedProduct`), soyut arayüzü (`BaseScraper`), HTTP indirme mekanizmasını ve Türkçe/uluslararası fiyat metinlerini sayısal değere dönüştüren `clean_price()` fonksiyonunu tanımlar. Faz 5, 6, 7 ve 8'deki tüm parser sınıfları bu temel sınıfı miras alır.

## 2. Etkilenen / Oluşturulan Dosyalar ve Sorumlulukları

| Dosya | Bileşenler | Sorumluluk |
| :--- | :--- | :--- |
| `app/scrapers/base.py` | `ScrapedProduct`, `BaseScraper`, `USER_AGENTS`, `get_default_headers()`, `clean_price()`, `extract_json_ld_product()` | Normalize edilmiş çıktı modeli, soyut `scrape()` sözleşmesi, ortak `fetch_html()` metodu, fiyat ayrıştırma ve JSON-LD çıkarıcı. |

## 3. Detaylı Uygulama Adımları (TODO)
- [x] `@dataclass class ScrapedProduct` (`name`, `price`, `in_stock`, `image_url`, `platform`, `error`) alanlarıyla tanımlandı.
- [x] `BaseScraper(ABC)` soyut sınıfı ve `@abstractmethod async def scrape(self, url: str) -> ScrapedProduct` imzası oluşturuldu.
- [x] Güncel Chrome/Firefox masaüstü tarayıcılarını taklit eden `USER_AGENTS` listesi ve `get_default_headers()` (`Accept-Language: tr-TR`) eklendi.
- [x] Ortak `fetch_html(self, url: str, timeout: float = 15.0)` metodu `httpx.AsyncClient(follow_redirects=True)` ile yazılarak HTTP 403/429, >=400 ve timeout hataları standardize edildi.
- [x] `clean_price(raw_text: Optional[str]) -> Optional[float]` fonksiyonu `"1.299,90 TL"`, `"499 TL"`, `"25.000 TL"`, `"12,50"` ve `"1,299.90"` formatlarını destekleyecek şekilde geliştirildi.
- [x] `extract_json_ld_product(soup)` yardımcı fonksiyonu ile sayfa içindeki `schema.org` `Product` (liste veya `@graph` içi dahil) verilerinin tek yerden okunması sağlandı.

## 4. Kalite İlkeleri Kontrolü
- **Güvenlik:** Yalnızca hedef HTML metni işlenir; `json.loads` hatalı JSON-LD bloklarında `try/except` ile izole edilir, `eval` veya güvensiz ayrıştırma kullanılmaz.
- **Performans ve Hız:** `fetch_html` ve `extract_json_ld_product` ortaklaştırılarak alt sınıflarda kod tekrarı önlenmiştir. `httpx` asenkron istemcisi G/Ç bekleme süresinde diğer görevleri bloklamaz.
- **Kullanıcı Deneyimi (UX) / Hata Yönetimi:** Her ağ/HTTP hatası `ScrapedProduct.error` alanına anlaşılır Türkçe mesaj olarak yazılır; uygulama hiçbir zaman ham stack trace ile çökmez.
- **Front-End Tasarım Kalitesi (API/Veri Uyumu):** `ScrapedProduct` yapısı tüm platformlardan aynı tipte (`float` fiyat, `bool` stok, `str` görsel URL) veri ürettiği için ön yüz kartları platformdan bağımsız tek bir şablonla render edilebilir.

## 5. Uç Durumlar (Edge Cases) ve Hata Senaryoları
1. **Binlik ve Ondalık Ayraç Karışıklığı (`"25.000 TL"` vs `"1.299,90 TL"` vs `"1,299.90"`):** `clean_price()` hem virgül hem nokta varsa son görüneni ondalık kabul eder; tek ayraçta ise son bölümün 3 haneli olup olmamasına bakarak binlik/ondalık ayrımını doğru yapar.
2. **Boş, `None` veya Metinsel Fiyat (`"Fiyat belirtilmemiş"`):** Regex sayısal blok bulamadığında veya değer negatif olduğunda güvenle `None` döndürülür.
3. **Bozuk JSON-LD Script Etiketi:** `extract_json_ld_product()` geçersiz JSON bloklarını `continue` ile atlar ve HTML seçici fallback'lerinin çalışmasına izin verir.

## 6. Doğrulama ve Tamamlanma Kriterleri
- **Doğrulama Yöntemi:** `tests/test_app.py` içindeki `test_clean_price` birim testi.
- **Beklenen Çıktı:** `1299.90`, `499.0`, `25000.0`, `12.50` değerlerinin doğru dönmesi; `""`, `None` ve metin girdilerinde `None` dönmesi.
- **Kabul Şartı:** `test_clean_price` testinin %100 başarılı olması ve alt scraper sınıflarının `BaseScraper`'dan türetilmesi.
