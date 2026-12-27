# Faz 11: FastAPI Backend ve CRUD API Uç Noktaları

## 1. Amaç ve Kapsam
Bu faz, ön yüzün ve dış istemcilerin ürün ekleme, listeleme, hedef fiyat güncelleme, silme, anlık kontrol, fiyat geçmişi okuma ve Telegram testi işlemlerini gerçekleştireceği REST API'yi ve HTML sayfa route'larını sunar.

## 2. Etkilenen / Oluşturulan Dosyalar ve Sorumlulukları

| Dosya | Bileşenler | Sorumluluk |
| :--- | :--- | :--- |
| `app/api/routes.py` | `ProductCreate`, `ProductUpdate`, `ProductResponse`, `PriceHistoryResponse`, `_fallback_name_from_url()`, 7 API endpoint'i | Pydantic şema doğrulaması ve `/api/...` REST uç noktaları. |
| `app/main.py` | `lifespan()`, `app`, `dashboard_page()`, `product_detail_page()`, `settings_page()` | FastAPI uygulaması, statik/şablon bağlama ve `/`, `/products/{id}`, `/settings` HTML route'ları. |

## 3. Detaylı Uygulama Adımları (TODO)
- [x] `ProductCreate` (`url`, opsiyonel `target_price > 0`), `ProductUpdate` (`target_price`, `is_active`) ve ORM uyumlu `ProductResponse`, `PriceHistoryResponse` Pydantic modelleri tanımlandı.
- [x] `GET /api/products`: Opsiyonel `platform` sorgu parametresiyle ürünleri listeler.
- [x] `POST /api/products`: `detect_platform()` ile URL'yi doğrular (geçersizse `400`), mükerrer URL'de `409` döner, `scrape_product()` ile ilk taramayı yapar, ürünü ve fiyatı varsa ilk `PriceHistory` kaydını oluşturur (`201`).
- [x] `PUT /api/products/{id}`: `model_fields_set` kontrolü ile yalnızca gönderilen `target_price` (kaldırmak için `null` dahil) ve `is_active` alanlarını günceller; yoksa `404` döner.
- [x] `DELETE /api/products/{id}`: Ürünü ve ilişkili geçmişini siler; yoksa `404` döner.
- [x] `POST /api/products/{id}/check`: `check_single_product(product_id, db=db)` çağrısıyla anlık kontrol yapar; yoksa `404` döner.
- [x] `GET /api/products/{id}/history` ve `POST /api/telegram/test` uç noktaları eklendi.
- [x] `app/main.py` içinde `lifespan` ile `init_db()` + `start_scheduler()` / `shutdown_scheduler()`, `/static` mount ve Jinja2 şablon route'ları bağlandı.

## 4. Kalite İlkeleri Kontrolü
- **Güvenlik:** Pydantic `Field(..., min_length=5, max_length=2048)` ve `gt=0` kısıtları ile geçersiz uzunlukta URL veya negatif hedef fiyat API girişinde reddedilir (`422`).
- **Performans ve Hız:** İlk tarama (`POST /api/products`) ve anlık kontrol (`POST /api/products/{id}/check`) `async def` olarak tanımlandığı için ağ I/O sırasında FastAPI event loop'u bloke olmaz.
- **Kullanıcı Deneyimi (UX) / Hata Yönetimi:** İlk ekleme sırasında site bot engeli verirse bile ürün URL slug'ından üretilen `_fallback_name_from_url()` ile kaydedilir ve `scrape_warning` alanında uyarı dönülür; böylece kullanıcı geçici engellerde takılı kalmaz.
- **Front-End Tasarım Kalitesi (API/Veri Uyumu):** `PUT` uç noktasında `payload.model_fields_set` kullanılması, ön yüzdeki "Boş bırakırsanız hedef fiyat kaldırılır" özelliğinin `target_price: null` göndererek sorunsuz çalışmasını sağlar.

## 5. Uç Durumlar (Edge Cases) ve Hata Senaryoları
1. **Desteklenmeyen Platform URL'si:** `detect_platform()` `None` döndüğünde `400 Bad Request` ve desteklenen 4 platformu listeleyen mesaj dönülür.
2. **Aynı URL'nin İkinci Kez Eklenmesi:** Veritabanı unique hatasına düşmeden önce sorgu yapılıp `409 Conflict` döndürülür.
3. **Var Olmayan Ürün ID'si (`9999`):** `PUT`, `DELETE`, `POST /check`, `GET /history` ve HTML `/products/{id}` route'larının tamamı tutarlı şekilde `404 Not Found` döner.

## 6. Doğrulama ve Tamamlanma Kriterleri
- **Doğrulama Yöntemi:** `tests/test_app.py` içindeki `test_api_crud_and_edge_cases` testi.
- **Beklenen Çıktı:** `400`, `404`, `201`, `200` durum kodlarının ve HTML sayfalarının (`200`) eksiksiz doğrulanması.
- **Kabul Şartı:** Tüm CRUD, geçmiş ve sayfa route'larının testlerden geçmesi.
