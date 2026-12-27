# Faz 15: Fonksiyonel Testler (`pytest`), Uç Durumlar ve `README.md`

## 1. Amaç ve Kapsam
Bu faz, projenin tüm çekirdek modüllerini izole test ortamında doğrulayan `pytest` test paketini (`tests/test_app.py`) ve kurulum/çalıştırma kılavuzunu (`README.md`) oluşturarak projeyi üretime ve sunuma hazır hale getirir.

## 2. Etkilenen / Oluşturulan Dosyalar ve Sorumlulukları

| Dosya | Bileşenler | Sorumluluk |
| :--- | :--- | :--- |
| `tests/test_app.py` | `client` fixture, `test_detect_platform()`, `test_clean_price()`, `test_telegram_returns_false_when_unconfigured()`, `test_api_crud_and_edge_cases()` | Birim ve entegrasyon testleri (izole SQLite DB + mock'lu scraper). |
| `README.md` | Özellikler, kurulum (`pip`, `playwright install chromium`), `.env`, `uvicorn`, `pytest` komutları | Kullanıcı ve geliştirici dokümantasyonu. |

## 3. Detaylı Uygulama Adımları (TODO)
- [x] `tests/test_app.py` içinde `tmp_path` üzerinde izole SQLite veritabanı oluşturan ve `app.dependency_overrides[get_db]` kullanan `client` fixture'ı yazıldı.
- [x] Testlerin gerçek zamanlayıcıyı veya ana veritabanını etkilememesi için `init_db`, `start_scheduler` ve `shutdown_scheduler` patch'lendi.
- [x] `test_detect_platform()` ile 4 platform, kısa link (`ty.gl`), desteklenmeyen domain ve boş string doğrulandı.
- [x] `test_clean_price()` ile noktalı/virgüllü/boş/hatalı fiyat string'leri test edildi.
- [x] `test_telegram_returns_false_when_unconfigured()` ile `monkeypatch` kullanılarak boş `.env` durumunda `False` dönüşü doğrulandı.
- [x] `test_api_crud_and_edge_cases()` ile `400` (desteklenmeyen URL), `404` (olmayan ID), `201` (ürün + tarihçe oluşturma), `PUT` güncelleme, HTML sayfa `200` kontrolleri ve `DELETE` silme test edildi.
- [x] `README.md` kurulum, `.env` ve `pytest` adımlarıyla güncellendi ve `python -m pytest -v` çalıştırılarak `4 passed` sonucu alındı.

## 4. Kalite İlkeleri Kontrolü
- **Güvenlik:** Testler canlı `.env` veya üretim `fiyat_takip.db` dosyasını kullanmaz; `tmp_path` üzerinde izole çalışır ve bitince temizlenir.
- **Performans ve Hız:** Dış ağ istekleri `AsyncMock` ile izole edildiği için tüm test paketi ~2.4 saniyede deterministik olarak tamamlanır.
- **Kullanıcı Deneyimi (UX) / Hata Yönetimi:** Hem `400` hem `404` hata yanıtları, hem de eksik Telegram yapılandırması açıkça test edilerek kullanıcıya dönen hata sözleşmeleri güvence altına alınmıştır.
- **Front-End Tasarım Kalitesi (API/Veri Uyumu):** Test paketi yalnızca API uç noktalarını değil, `/`, `/products/{id}` ve `/settings` HTML sayfalarının da `200 OK` ile hatasız render edildiğini doğrular.

## 5. Uç Durumlar (Edge Cases) ve Hata Senaryoları
1. **Canlı İnternet Bağlantısı Olmadan Test Çalıştırma:** `app.api.routes.scrape_product` mock'landığı için testler çevrimdışı ortamda veya site engellerinden bağımsız her zaman aynı sonucu verir.
2. **Üretim Veritabanının Kirlenmesi:** `app.dependency_overrides[get_db]` ve geçici `tmp_path` veritabanı sayesinde `fiyat_takip.db` dosyasına hiç dokunulmaz.
3. **Windows Dosya Kilidi (`PermissionError`):** Fixture sonunda `app.dependency_overrides.clear()` ve `test_engine.dispose()` çağrılarak SQLite dosya kilidi temizlenir.

## 6. Doğrulama ve Tamamlanma Kriterleri
- **Doğrulama Yöntemi:** `python -m pytest -v` komutunun çalıştırılması.
- **Beklenen Çıktı:** `4 passed` (0 failed, 0 skipped).
- **Kabul Şartı:** Tüm testlerin geçmesi ve `README.md` içindeki kurulum/çalıştırma adımlarının projeyle %100 uyumlu olması.
