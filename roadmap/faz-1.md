# Faz 1: Proje Yapısı, `requirements.txt` ve Ayarlar

## 1. Amaç ve Kapsam
Bu faz, **Akıllı Fiyat ve Stok Takip Botu** uygulamasının modüler Python paket mimarisini, bağımlılık yönetimini ve ortam değişkeni (`.env`) tabanlı merkezi konfigürasyon katmanını kurar. Projedeki tüm sonraki fazlar (veritabanı, Telegram servisi, scraper motorları, zamanlayıcı ve FastAPI sunucusu) bu fazda tanımlanan `app/` paket hiyerarşisi ve `app.core.config.settings` nesnesi üzerinden birbirine bağlanır.

## 2. Etkilenen / Oluşturulan Dosyalar ve Sorumlulukları

| Dosya / Dizin | Sorumluluk / İçerik |
| :--- | :--- |
| `app/__init__.py` | Ana uygulama paketini Python modülü olarak tanımlar. |
| `app/core/__init__.py` | Çekirdek konfigürasyon alt paketini tanımlar. |
| `app/core/config.py` | `Settings` sınıfı, `BASE_DIR` çözümlemesi, `reload()` ve `is_telegram_configured` özelliği. |
| `app/database/__init__.py` | Veritabanı ve ORM alt paketi. |
| `app/scrapers/__init__.py` | Platform ayrıştırıcıları alt paketi. |
| `app/services/__init__.py` | Bildirim ve arka plan zamanlayıcı servisleri alt paketi. |
| `app/api/__init__.py` | FastAPI REST API yönlendirici alt paketi. |
| `app/templates/`, `app/static/` | Jinja2 HTML şablonları ve istemci tarafı statik varlıklar (`app.js`). |
| `tests/__init__.py`, `roadmap/` | `pytest` test paketi ve faz bazlı dokümantasyon dizini. |
| `requirements.txt` | 11 temel Python bağımlılığı (`fastapi`, `uvicorn[standard]`, `playwright`, `beautifulsoup4`, `httpx`, `apscheduler`, `sqlalchemy`, `python-dotenv`, `jinja2`, `pydantic`, `pytest`). |
| `.env.example` | Örnek ortam değişkenleri şablonu (`TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, `DATABASE_URL`, `CHECK_INTERVAL_MINUTES`). |
| `.gitignore` | `.env`, `__pycache__/`, `*.py[cod]`, `*.db`, `venv/`, `.venv/`, `.pytest_cache/` dışlamaları. |

## 3. Detaylı Uygulama Adımları (TODO)
- [x] `app/` altında `core`, `database`, `scrapers`, `services`, `api`, `templates`, `static` klasörleri ve gerekli `__init__.py` dosyaları oluşturuldu.
- [x] `tests/` ve `roadmap/` dizinleri proje kökünde konumlandırıldı.
- [x] `requirements.txt` içine FastAPI, Uvicorn, Playwright, BeautifulSoup4, httpx, APScheduler, SQLAlchemy, python-dotenv, Jinja2, Pydantic ve pytest paketleri eklendi.
- [x] `.env.example` dosyası `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, `DATABASE_URL=sqlite:///./fiyat_takip.db` ve `CHECK_INTERVAL_MINUTES=30` anahtarlarıyla hazırlandı.
- [x] `.gitignore` ile hassas `.env` dosyası, yerel SQLite `.db` dosyaları ve sanal ortam dizinleri sürüm kontrolü dışında bırakıldı.
- [x] `app/core/config.py` içinde `Path(__file__).resolve().parent.parent.parent` ile proje kök dizini (`BASE_DIR`) dinamik olarak çözümlendi.
- [x] `Settings.__init__()` ve `Settings.reload()` metotları ile `.env` ve OS ortam değişkenlerinin okunması sağlandı.
- [x] `Settings.is_telegram_configured` property'si ile hem token hem chat ID varlığını tek noktadan kontrol eden yardımcı eklendi.

## 4. Kalite İlkeleri Kontrolü
- **Güvenlik:** Hassas kimlik bilgileri (`TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`) kaynak koda gömülmez; `.env` dosyası `.gitignore` ile korunur. `load_dotenv(..., override=False)` sayesinde mevcut sistem ortam değişkenleri ezilmez.
- **Performans ve Hız:** Konfigürasyon uygulama başlangıcında bir kez `settings = Settings()` tekil örneği (singleton) olarak yüklenir; her istekte dosya I/O yapılmaz, yalnızca `/settings` sayfasında `settings.reload()` ile güncel durum okunur.
- **Kullanıcı Deneyimi (UX) / Hata Yönetimi:** `CHECK_INTERVAL_MINUTES` için geçersiz veya sayısal olmayan değer girildiğinde `ValueError` yakalanarak güvenli varsayılan (`30`) atanır ve `max(1, interval)` ile sıfır/negatif periyot engellenir.
- **Front-End Tasarım Kalitesi (API/Veri Uyumu):** Ayarlar sayfası (`/settings`) ve zamanlayıcı servisi aynı `settings` nesnesini tüketir; böylece UI'da gösterilen periyot ile arka plan görevinin çalışma aralığı her zaman tutarlıdır.

## 5. Uç Durumlar (Edge Cases) ve Hata Senaryoları
1. **`.env` Dosyasının Hiç Oluşturulmaması:** `load_dotenv()` dosya yoksa hata fırlatmaz; `os.getenv` varsayılan değerlere (`DATABASE_URL="sqlite:///./fiyat_takip.db"`, `CHECK_INTERVAL_MINUTES=30`, boş Telegram değerleri) düşer.
2. **Hatalı `CHECK_INTERVAL_MINUTES` Değeri (örn. `"abc"` veya `"-5"`):** `int()` dönüşümünde `ValueError` yakalanıp `30` atanır; `max(1, interval)` ile APScheduler'ın geçersiz aralıkla çökmesi önlenir.
3. **Boşluklu Ortam Değişkenleri:** Tüm string değerlerde `.strip()` uygulanarak kopyala-yapıştır kaynaklı baş/son boşluk hataları engellenir.

## 6. Doğrulama ve Tamamlanma Kriterleri
- **Doğrulama Yöntemi:** `python -c "from app.core.config import settings; print(settings.DATABASE_URL, settings.CHECK_INTERVAL_MINUTES)"` komutu ve `pytest` içindeki `settings` monkeypatch testleri.
- **Beklenen Çıktı:** Hata olmadan varsayılan SQLite URL'si ve `30` dakikalık periyodun okunması.
- **Kabul Şartı:** `.env` dosyası olmadan dahi uygulamanın tüm modüllerinin içe aktarılabilir ve başlatılabilir olması.
