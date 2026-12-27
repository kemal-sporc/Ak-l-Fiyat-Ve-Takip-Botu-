# Faz 10: APScheduler Arka Plan Zamanlayıcısı

## 1. Amaç ve Kapsam
Bu faz, takip listesinde aktif (`is_active=True`) olan tüm ürünleri periyodik olarak tarayan, `products` ve `price_history` tablolarını güncelleyen ve fiyat/stok koşullarını değerlendirip Telegram bildirimini tetikleyen arka plan zamanlayıcısını kurar. Faz 1 (ayarlar), Faz 2 (DB), Faz 3 (Telegram) ve Faz 9 (scraper manager) bu fazda birleşir.

## 2. Etkilenen / Oluşturulan Dosyalar ve Sorumlulukları

| Dosya | Bileşenler | Sorumluluk |
| :--- | :--- | :--- |
| `app/services/scheduler.py` | `scheduler`, `JOB_ID`, `check_single_product()`, `check_all_products()`, `start_scheduler()`, `shutdown_scheduler()` | Periyodik zamanlama, tekil ürün kontrolü, fiyat geçmişi kaydı ve alarm kuralları. |

## 3. Detaylı Uygulama Adımları (TODO)
- [x] `AsyncIOScheduler()` örneği ve `JOB_ID = "check_all_products_job"` sabiti tanımlandı.
- [x] `check_single_product(product_id: int, db: Optional[Session] = None)` hem zamanlayıcı (kendi oturumuyla) hem de API `/check` ucu (istek oturumuyla) tarafından kullanılacak şekilde tasarlandı.
- [x] Tarama öncesi `old_price` ve `old_in_stock` değerleri saklandı; `scrape_product(product.url)` çağrıldı ve `product.last_checked` UTC zamanıyla güncellendi.
- [x] `scraped.error` varsa mevcut fiyat/stok verisi ezilmeden yalnızca `last_checked` kaydedildi ve hata bilgisi döndürüldü.
- [x] Başarılı taramada `Product` güncellenip `PriceHistory` tablosuna yeni zaman damgalı kayıt eklendi.
- [x] 3 alarm koşulu değerlendirildi: `new_price <= target_price` ("Hedef Fiyat Yakalandı"), `new_price < old_price` ("Fiyat Düştü") ve `not old_in_stock and product.in_stock` ("Ürün Stoğa Girdi").
- [x] Koşullardan biri sağlandığında `send_price_alert()` asenkron olarak tetiklendi.
- [x] `check_all_products()` içinde aktif ürün ID'leri çekilip sıralı olarak `check_single_product()` çağrıldı.
- [x] `start_scheduler()` (`coalesce=True`, `max_instances=1`, `minutes=settings.CHECK_INTERVAL_MINUTES`) ve `shutdown_scheduler()` yazıldı.

## 4. Kalite İlkeleri Kontrolü
- **Güvenlik:** Veritabanı oturumu `try/except/finally` içinde yönetilir; hata anında `session.rollback()` yapılarak yarı kalmış transaction bırakılmaz.
- **Performans ve Hız:** `coalesce=True` ve `max_instances=1` parametreleri sayesinde bir önceki tarama henüz bitmemişken yeni bir işin üst üste binmesi (job pile-up) engellenir.
- **Kullanıcı Deneyimi (UX) / Hata Yönetimi:** Bir üründe tarama hatası oluşsa bile `check_all_products()` döngüsü durmaz, diğer ürünleri kontrol etmeye devam eder.
- **Front-End Tasarım Kalitesi (API/Veri Uyumu):** `check_single_product()` dönüşündeki `{ ok, product_id, price, in_stock, alert_sent, reasons }` yapısı, dashboard'daki "Şimdi Kontrol Et" butonunun kullanıcıya anlık geri bildirim vermesini sağlar.

## 5. Uç Durumlar (Edge Cases) ve Hata Senaryoları
1. **Tarama Sırasında Geçici Bot Engeli:** `scraped.error` dolu geldiğinde `current_price` değeri `None` ile değiştirilmez; önceki geçerli fiyat korunur.
2. **Aynı Anda Birden Fazla Koşulun Tetiklenmesi (örn. hem fiyat düştü hem hedef altına indi):** Nedenler `" & ".join(alert_reasons)` ile tek bir Telegram mesajında birleştirilerek bildirim spam'i önlenir.
3. **Uygulama Kapanırken Aktif Zamanlayıcı:** `shutdown_scheduler()` `wait=False` ile event loop'u kilitlemeden temiz kapanış sağlar.

## 6. Doğrulama ve Tamamlanma Kriterleri
- **Doğrulama Yöntemi:** `POST /api/products/{id}/check` çağrısı ve `app/main.py` `lifespan` entegrasyonunun incelenmesi.
- **Beklenen Çıktı:** Kontrol sonrası `products.last_checked` alanının güncellenmesi, `price_history` satırı eklenmesi ve koşul varsa `alert_sent` dönmesi.
- **Kabul Şartı:** Zamanlayıcının `lifespan` ile hatasız başlayıp kapanması.
