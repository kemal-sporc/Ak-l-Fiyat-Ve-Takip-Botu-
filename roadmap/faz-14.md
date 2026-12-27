# Faz 14: Fiyat Geçmişi Grafiği (Chart.js) ve Ayarlar Sayfası

## 1. Amaç ve Kapsam
Bu faz, ürün bazlı zaman serisi fiyat hareketlerini Chart.js çizgi grafiğiyle görselleştiren detay sayfasını (`product_detail.html`) ve zamanlayıcı/Telegram yapılandırma durumunu gösteren ayarlar sayfasını (`settings.html`) sunar.

## 2. Etkilenen / Oluşturulan Dosyalar ve Sorumlulukları

| Dosya | Bileşenler | Sorumluluk |
| :--- | :--- | :--- |
| `app/templates/product_detail.html` | Chart.js CDN, `#priceChart` canvas, ters kronolojik kayıt tablosu, "Şimdi Kontrol Et" butonu | Ürün fiyat trendi grafiği ve geçmiş kayıt tablosu. |
| `app/templates/settings.html` | Zamanlayıcı/DB bilgi kartı, Telegram `.env` durum kartı, `sendTelegramTest(this)` butonu | Sistem ayarları özeti ve canlı Telegram bağlantı testi. |

## 3. Detaylı Uygulama Adımları (TODO)
- [x] `product_detail.html` içinde `https://cdn.jsdelivr.net/npm/chart.js` CDN betiği eklendi.
- [x] `history` kayıtlarından `labels` (`%d.%m %H:%M`) ve `prices` (`null` destekli) dizileri üretilip koyu temaya uyumlu indigo çizgi grafiği (`#priceChart`) çizildi.
- [x] `spanGaps: true` ve `tension: 0.25` ayarlarıyla eksik fiyat noktalarında grafiğin kopmadan devam etmesi sağlandı.
- [x] Alt bölümde `history | reverse` ile en güncel kayıt en üstte olacak şekilde tarih, fiyat ve stok rozeti tablosu oluşturuldu.
- [x] `settings.html` içinde `CHECK_INTERVAL_MINUTES` ve `DATABASE_URL` bilgileri gösterildi.
- [x] `TELEGRAM_BOT_TOKEN` ve `TELEGRAM_CHAT_ID` varlığı `"Tanımlı"` / `"Eksik"` olarak açık değerleri ifşa etmeden listelendi.
- [x] `sendTelegramTest(this)` butonu `POST /api/telegram/test` ucuna bağlandı.

## 4. Kalite İlkeleri Kontrolü
- **Güvenlik:** Ayarlar sayfası hiçbir zaman `TELEGRAM_BOT_TOKEN` veya `TELEGRAM_CHAT_ID` değerlerinin içeriğini HTML'e basmaz; yalnızca tanımlı olup olmadığını (`bool`) gösterir.
- **Performans ve Hız:** Chart.js yalnızca `product_detail.html` sayfasının `head_extra` bloğunda yüklenir; ana dashboard veya ayarlar sayfasına ek yük getirmez.
- **Kullanıcı Deneyimi (UX) / Hata Yönetimi:** Geçmiş kaydı yoksa boş bir canvas yerine `"Henüz fiyat geçmişi kaydı bulunmuyor."` mesajı gösterilir; Telegram testi başarısız olursa toast ile `.env` kontrol uyarısı verilir.
- **Front-End Tasarım Kalitesi:** Chart.js eksen ve grid renkleri (`#94a3b8`, `rgba(148, 163, 184, 0.1)`) uygulamanın `slate-900` kart arka planıyla tam görsel uyum içindedir.

## 5. Uç Durumlar (Edge Cases) ve Hata Senaryoları
1. **Fiyatı `None` Olan Geçmiş Kaydı:** Grafik dizisine JS `null` olarak yazılır ve `spanGaps: true` sayesinde grafik çökmeden çizilir; tabloda `"-"` gösterilir.
2. **Geçmiş Kaydı Olmayan Yeni Ürün:** `{% if history %}` koşulu sayesinde `document.getElementById("priceChart")` için gereksiz JS çalıştırılmaz.
3. **Var Olmayan Ürün Detay Sayfası (`/products/9999`):** Backend `404 Not Found` döndürür.

## 6. Doğrulama ve Tamamlanma Kriterleri
- **Doğrulama Yöntemi:** `tests/test_app.py` içindeki `client.get(f"/products/{product_id}")` ve `client.get("/settings")` `200 OK` kontrolleri.
- **Beklenen Çıktı:** Detay ve ayarlar sayfalarının hatasız render edilmesi ve `/api/telegram/test` butonunun çalışması.
- **Kabul Şartı:** Gizli `.env` değerlerinin arayüze sızmaması ve Chart.js grafiğinin geçerli JS üretmesi.
