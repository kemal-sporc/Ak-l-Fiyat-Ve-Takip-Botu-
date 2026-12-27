# Faz 3: Telegram Bot Bildirim Servisi

## 1. Amaç ve Kapsam
Bu faz, takip edilen ürünlerde fiyat düşüşü, hedef fiyatın yakalanması veya tükenen ürünün yeniden stoğa girmesi durumunda kullanıcıya Telegram Bot API üzerinden anlık bildirim gönderen asenkron servisi sağlar. Faz 10 (zamanlayıcı) ve Faz 11 (`/api/telegram/test` uç noktası) doğrudan bu modülü çağırır.

## 2. Etkilenen / Oluşturulan Dosyalar ve Sorumlulukları

| Dosya | Bileşenler | Sorumluluk |
| :--- | :--- | :--- |
| `app/services/telegram_service.py` | `send_telegram_message()`, `send_price_alert()`, `_format_price()` | Telegram `sendMessage` API çağrısı, HTML biçimlendirme, fiyat formatlama ve güvenli hata yakalama. |

## 3. Detaylı Uygulama Adımları (TODO)
- [x] `TELEGRAM_API_BASE = "https://api.telegram.org"` sabiti ve modül seviyesinde `logger` tanımlandı.
- [x] `_format_price(value: Optional[float]) -> str` yardımcı fonksiyonu ile Türkçe para formatı (`1.299,90 TL`) ve `None` için `"Bilinmiyor"` dönüşü eklendi.
- [x] `async def send_telegram_message(text: str) -> bool` fonksiyonu `settings.TELEGRAM_BOT_TOKEN` ve `settings.TELEGRAM_CHAT_ID` boşsa uyarı logu yazıp `False` dönecek şekilde yazıldı.
- [x] `httpx.AsyncClient(timeout=10.0)` kullanılarak `/bot{token}/sendMessage` endpoint'ine `parse_mode="HTML"` payload'ı ile asenkron `POST` isteği atıldı.
- [x] `httpx.TimeoutException`, HTTP `!= 200` durumları, API `ok: false` yanıtı ve genel istisnalar `try/except` ile yakalanıp loglandı.
- [x] `async def send_price_alert(product_name, platform, old_price, new_price, url, reason) -> bool` fonksiyonu yazıldı.
- [x] Ürün adı, platform, sebep ve URL değerleri `html.escape()` ile temizlenerek Telegram HTML parse hataları önlendi.

## 4. Kalite İlkeleri Kontrolü
- **Güvenlik:** Bot token yalnızca bellekteki `settings` üzerinden okunur, hata loglarına token sızdırılmaz. Kullanıcı/ürün verileri `html.escape()` ile XSS/HTML bozulmasına karşı korunur.
- **Performans ve Hız:** Tamamen asenkron `httpx.AsyncClient` ve 10 saniyelik sıkı zaman aşımı (`timeout=10.0`) sayesinde Telegram sunucularındaki yavaşlık FastAPI veya APScheduler event loop'unu kilitlemez.
- **Kullanıcı Deneyimi (UX) / Hata Yönetimi:** Yapılandırma eksik olduğunda uygulama çökmez; kullanıcı `/settings` sayfasındaki test butonuna bastığında net bir Türkçe yönlendirme mesajı alır.
- **Front-End Tasarım Kalitesi (API/Veri Uyumu):** `send_telegram_message` dönüş değeri (`bool`), `/api/telegram/test` uç noktasında `{ "ok": bool, "message": str }` JSON şemasına dönüştürülerek ön yüz toast bildirimleriyle birebir uyumlu hale getirilmiştir.

## 5. Uç Durumlar (Edge Cases) ve Hata Senaryoları
1. **`.env` İçinde Token veya Chat ID Boş Bırakılması:** İstek atılmadan erken dönüş (`return False`) yapılır ve `logger.warning` kaydedilir.
2. **Ürün Başlığında `<`, `>`, `&` Karakterleri Bulunması:** Telegram `parse_mode="HTML"` bu karakterleri etiket sanıp `400 Bad Request` verebilir; `html.escape()` ile bu risk tamamen ortadan kaldırılmıştır.
3. **Ağ Kesintisi veya 10 Saniye Üzeri Gecikme:** `httpx.TimeoutException` ve `Exception` blokları hatayı yakalar, `False` döner ve zamanlayıcı döngüsünün sonraki ürünlere devam etmesini sağlar.

## 6. Doğrulama ve Tamamlanma Kriterleri
- **Doğrulama Yöntemi:** `tests/test_app.py` içindeki `test_telegram_returns_false_when_unconfigured` testi.
- **Beklenen Çıktı:** `TELEGRAM_BOT_TOKEN` ve `TELEGRAM_CHAT_ID` boşken hem `send_telegram_message` hem `send_price_alert` çağrılarının istisna fırlatmadan `False` dönmesi.
- **Kabul Şartı:** `pytest` testinin geçmesi ve `/api/telegram/test` endpoint'inin yapılandırma durumuna göre tutarlı JSON döndürmesi.
