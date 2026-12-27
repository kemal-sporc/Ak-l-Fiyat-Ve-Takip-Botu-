# Faz 12: Web Arayüzü - Ana Dashboard (HTML/Tailwind)

## 1. Amaç ve Kapsam
Bu faz, uygulamanın temel görsel iskeletini (`base.html`) ve takip edilen ürünlerin özet istatistiklerle birlikte sergilendiği ana dashboard sayfasını (`index.html`) oluşturur. Faz 11'deki `dashboard_page()` route'undan gelen `products` ve `stats` verilerini görselleştirir.

## 2. Etkilenen / Oluşturulan Dosyalar ve Sorumlulukları

| Dosya | Bileşenler | Sorumluluk |
| :--- | :--- | :--- |
| `app/templates/base.html` | Tailwind CSS CDN, koyu tema (`bg-slate-950`), sticky navbar, footer, `#toast-container`, `app.js` bağlantısı | Tüm sayfalar için ortak yerleşim ve bildirim altyapısı. |
| `app/templates/index.html` | 4 özet istatistik kartı, platform rozetleri (`badge_colors`), ürün kartları ızgarası (`#product-grid`), boş durum (empty state) | Dashboard görselleştirmesi ve ürün kartı düzeni. |

## 3. Detaylı Uygulama Adımları (TODO)
- [x] `base.html` içinde `<html lang="tr" class="dark">` ve Tailwind CSS CDN yapılandırıldı.
- [x] Sticky üst navigasyon çubuğuna (`header`) marka logosu, "Dashboard" (`/`) ve "Ayarlar" (`/settings`) bağlantıları aktif sayfa vurgusuyla (`active_page`) eklendi.
- [x] Sayfa altında sağ alt köşeye sabitlenen `#toast-container` alanı eklendi.
- [x] `index.html` içinde 4 özet kart oluşturuldu: Toplam Ürün (`stats.total`), Aktif Takip (`stats.active`), Hedef Altındakiler (`stats.below_target`) ve Stoktakiler (`stats.in_stock`).
- [x] Platformlara özel renkli rozetler (`trendyol` turuncu, `hepsiburada` kehribar, `amazon` gök mavisi, `sahibinden` sarı) tanımlandı.
- [x] Her ürün kartında görsel (yoksa "Görsel Yok" yer tutucusu), başlık bağlantısı (`/products/{id}`), orijinal site linki, güncel/hedef fiyat (TL formatlı), stok rozeti ve son kontrol zamanı gösterildi.
- [x] Henüz ürün eklenmemişse kesikli kenarlıklı boş durum kartı eklendi.

## 4. Kalite İlkeleri Kontrolü
- **Güvenlik:** Jinja2 otomatik HTML kaçış (auto-escaping) özelliği sayesinde ürün adlarındaki özel karakterler XSS riski oluşturmaz; harici ürün linklerinde `rel="noopener noreferrer"` kullanılır.
- **Performans ve Hız:** Derleme adımı gerektirmeyen Tailwind CSS CDN ve hafif Jinja2 sunucu taraflı render sayesinde sayfa ilk açılışta ek JS beklemeden görüntülenir.
- **Kullanıcı Deneyimi (UX) / Hata Yönetimi:** Fiyat henüz çekilemediyse `"Henüz alınamadı"`, hedef fiyat yoksa `"Belirlenmedi"`, görsel yoksa `"Görsel Yok"` kutusu gösterilerek kırık/boş UI oluşması engellenir.
- **Front-End Tasarım Kalitesi:** Koyu arduvaz (`slate-950` / `slate-900`) paleti, yüksek kontrastlı tipografi ve `grid-cols-1 md:grid-cols-2 xl:grid-cols-3` duyarlı ızgara düzeni ile modern bir dashboard görünümü sağlanmıştır.

## 5. Uç Durumlar (Edge Cases) ve Hata Senaryoları
1. **Veritabanında Hiç Ürün Olmaması:** `{% if products %} ... {% else %}` bloğu devreye girer ve kullanıcıyı "Yeni Ürün Ekle" butonuna yönlendirir.
2. **Çok Uzun Ürün Başlıkları:** `line-clamp-2` ve `min-w-0` sınıfları ile kart yüksekliğinin ve flex düzeninin bozulması önlenir.
3. **`current_price` veya `last_checked` Değerinin `None` Olması:** Jinja2 `is not none` kontrolleri ile şablon render hatası (`UndefinedError` / `AttributeError`) engellenir.

## 6. Doğrulama ve Tamamlanma Kriterleri
- **Doğrulama Yöntemi:** `tests/test_app.py` içinde `client.get("/").status_code == 200` kontrolü ve tarayıcıda görsel inceleme.
- **Beklenen Çıktı:** Dashboard sayfasının HTTP `200` dönmesi ve tüm istatistik/ürün kartlarının hatasız render edilmesi.
- **Kabul Şartı:** Boş ve dolu veritabanı durumlarında şablon hatası oluşmaması.
