# Akıllı Fiyat ve Stok Takip Botu

**Trendyol, Hepsiburada, Amazon Türkiye ve Sahibinden** üzerindeki ürün ve ilanların fiyat değişimlerini ile stok durumlarını otomatik olarak izleyen; hedef fiyat yakalandığında, indirim gerçekleştiğinde veya ürün yeniden stoğa girdiğinde **Telegram** üzerinden anlık bildirim gönderen FastAPI tabanlı akıllı fiyat ve stok takip sistemi.

---

## Proje Özeti

E-ticaret sitelerindeki ani fiyat dalgalanmalarını ve stok değişimlerini manuel olarak takip etmek zaman alıcıdır. **Akıllı Fiyat ve Stok Takip Botu** (Bartın MYO Final Projesi), kullanıcıların takip etmek istediği ürün veya ilan URL'lerini tek bir web panelinde toplar, arka planda belirli aralıklarla güncel verileri çeker, fiyat geçmişini SQLite veritabanında saklar ve kritik değişimlerde Telegram Bot API üzerinden kullanıcıyı anında bilgilendirir.

---

## Öne Çıkan Özellikler

- **4 Büyük Platform Desteği:**
  - **Trendyol** (`trendyol.com`, `ty.gl` kısa linkleri) — `httpx` + `BeautifulSoup4` & JSON-LD/state ayrıştırma
  - **Hepsiburada** (`hepsiburada.com`) — `httpx` + `BeautifulSoup4` ile fiyat, stok ve görsel çıkarımı
  - **Amazon Türkiye** (`amazon.com.tr`, `amzn.to` kısa linkleri) — `httpx` + `BeautifulSoup4` ile dinamik fiyat/stok tespiti
  - **Sahibinden** (`sahibinden.com`) — `Playwright` (headless Chromium) destekli tarama
- **Anlık Telegram Bildirimleri:** Hedef fiyatın altına düşüldüğünde, fiyat indirimi olduğunda veya stok yenilendiğinde HTML formatlı anlık Telegram mesajı gönderimi (`Test Mesajı` butonu dahil).
- **APScheduler Arka Plan Zamanlayıcısı:** `AsyncIOScheduler` ile `.env` üzerinden yapılandırılabilen dakika bazlı (`CHECK_INTERVAL_MINUTES`) otomatik periyodik tarama.
- **Modern Tailwind CSS Dashboard:** Koyu tema arayüz, özet istatistik kartları, platform filtreleme, modal ile ürün ekleme/hedef fiyat düzenleme, aktif/pasif durum geçişi ve tek tıkla anlık kontrol.
- **Fiyat Geçmişi Grafiği:** Ürün detay sayfasında `Chart.js` ile zaman serisi fiyat grafiği ve tüm tarama kayıtlarının tablosu.
- **Ayarlar & Durum Paneli:** `/settings` sayfası üzerinden Telegram Bot yapılandırma durumu ve zamanlayıcı aralığının anlık görüntülenmesi.

---

## Kullanılan Teknolojiler

| Katman | Teknoloji / Kütüphane |
| :--- | :--- |
| **Backend & API** | Python 3.12+, FastAPI, Uvicorn, Pydantic |
| **Veritabanı & ORM** | SQLite, SQLAlchemy (`products` ve `price_history` tabloları) |
| **Web Scraping** | `httpx`, `BeautifulSoup4`, `Playwright` (Chromium) |
| **Zamanlayıcı** | `APScheduler` (`AsyncIOScheduler`) |
| **Bildirim** | Telegram Bot API (`httpx` async istemci) |
| **Frontend & Görselleştirme** | Jinja2 Templates, Tailwind CSS, Vanilla JS, Chart.js |
| **Test & Kalite** | `pytest`, FastAPI `TestClient`, `unittest.mock` |

---

## Klasör Mimarisi

```text
Ak-l-Fiyat-Ve-Takip-Botu-/
├── app/
│   ├── api/
│   │   └── routes.py              # REST API uç noktaları (/api/products, /history, /telegram/test)
│   ├── core/
│   │   └── config.py              # .env tabanlı uygulama yapılandırma yöneticisi
│   ├── database/
│   │   ├── db.py                  # SQLAlchemy engine, SessionLocal, get_db ve init_db
│   │   └── models.py              # Product ve PriceHistory ORM modelleri
│   ├── scrapers/
│   │   ├── base.py                # BaseScraper, ScrapedProduct, clean_price ve JSON-LD yardımcıları
│   │   ├── trendyol.py            # Trendyol parser
│   │   ├── hepsiburada.py         # Hepsiburada parser
│   │   ├── amazon.py              # Amazon Türkiye parser
│   │   ├── sahibinden.py          # Sahibinden Playwright parser
│   │   └── manager.py             # URL platform tanıma ve scraper yönlendirici
│   ├── services/
│   │   ├── scheduler.py           # APScheduler arka plan tarama görevleri
│   │   └── telegram_service.py    # Telegram Bot mesaj ve fiyat/stok alarm servisi
│   ├── static/
│   │   └── app.js                 # Dashboard modal, filtreleme, CRUD ve anlık kontrol JS mantığı
│   ├── templates/
│   │   ├── base.html              # Ortak koyu tema yerleşimi ve navigasyon
│   │   ├── index.html             # Ana dashboard sayfası (/)
│   │   ├── product_detail.html    # Ürün detay ve Chart.js fiyat grafiği (/products/{id})
│   │   └── settings.html          # Ayarlar ve Telegram test sayfası (/settings)
│   └── main.py                    # FastAPI giriş noktası, lifespan ve HTML route'ları
├── roadmap/
│   └── faz-1.md ... faz-15.md     # 15 fazlık geliştirme yol haritası dokümanları
├── tests/
│   └── test_app.py                # İzole SQLite DB ve mock'lu birim/entegrasyon testleri
├── .env.example                   # Örnek ortam değişkenleri şablonu
├── .gitignore                     # Hassas ve geçici dosya dışlamaları
├── requirements.txt               # Python bağımlılıkları
└── README.md                      # Proje dokümantasyonu
```

---

## Kurulum ve Çalıştırma Adımları

1. **Depoyu klonlayın ve proje dizinine geçin:**
   ```bash
   git clone https://github.com/kemal-sporc/Ak-l-Fiyat-Ve-Takip-Botu-.git
   cd Ak-l-Fiyat-Ve-Takip-Botu-
   ```

2. **Sanal ortam oluşturun ve bağımlılıkları yükleyin:**
   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .venv\Scripts\Activate.ps1
   # Linux / macOS:
   # source .venv/bin/activate

   pip install -r requirements.txt
   ```

3. **Playwright Chromium tarayıcısını kurun (Sahibinden taraması için gereklidir):**
   ```bash
   playwright install chromium
   ```

4. **`.env` dosyasını oluşturun:**
   `.env.example` dosyasını `.env` olarak kopyalayıp kendi Telegram Bot ve zamanlayıcı bilgilerinizi girin:
   ```env
   TELEGRAM_BOT_TOKEN=123456:ABC-DEF...
   TELEGRAM_CHAT_ID=987654321
   DATABASE_URL=sqlite:///./fiyat_takip.db
   CHECK_INTERVAL_MINUTES=30
   ```

5. **Uygulamayı başlatın:**
   ```bash
   uvicorn app.main:app --reload
   ```
   Uygulama varsayılan olarak `http://127.0.0.1:8000` adresinde çalışır.
   - **Ana Dashboard:** `http://127.0.0.1:8000/`
   - **Ayarlar & Telegram Testi:** `http://127.0.0.1:8000/settings`
   - **Swagger API Dokümantasyonu:** `http://127.0.0.1:8000/docs`

---

## Testleri Çalıştırma

Test paketi geçici bir SQLite veritabanı (`tmp_path`) ve mock'lanmış scraper katmanı kullanarak canlı veritabanına veya internete ihtiyaç duymadan çalışır:

```bash
pytest
```
Detaylı çıktı için:
```bash
python -m pytest -v
```

---

## 15 Fazlık Yol Haritası

| Faz | Konu | Durum | Doküman |
| :--- | :--- | :---: | :--- |
| **Faz 1** | Proje Yapısı, `requirements.txt` ve Ayarlar | Tamamlandı | [faz-1.md](roadmap/faz-1.md) |
| **Faz 2** | SQLite Veritabanı ve Modeller | Tamamlandı | [faz-2.md](roadmap/faz-2.md) |
| **Faz 3** | Telegram Bot Bildirim Servisi | Tamamlandı | [faz-3.md](roadmap/faz-3.md) |
| **Faz 4** | Temel Scraper Altyapısı (`BaseScraper` & `clean_price`) | Tamamlandı | [faz-4.md](roadmap/faz-4.md) |
| **Faz 5** | Trendyol Parser | Tamamlandı | [faz-5.md](roadmap/faz-5.md) |
| **Faz 6** | Hepsiburada Parser | Tamamlandı | [faz-6.md](roadmap/faz-6.md) |
| **Faz 7** | Amazon Türkiye Parser | Tamamlandı | [faz-7.md](roadmap/faz-7.md) |
| **Faz 8** | Sahibinden Parser (Playwright Destekli) | Tamamlandı | [faz-8.md](roadmap/faz-8.md) |
| **Faz 9** | Scraper Yönetici (Platform Tanıma) | Tamamlandı | [faz-9.md](roadmap/faz-9.md) |
| **Faz 10** | APScheduler Arka Plan Zamanlayıcısı | Tamamlandı | [faz-10.md](roadmap/faz-10.md) |
| **Faz 11** | FastAPI Backend ve CRUD API Uç Noktaları | Tamamlandı | [faz-11.md](roadmap/faz-11.md) |
| **Faz 12** | Web Arayüzü - Ana Dashboard (HTML/Tailwind) | Tamamlandı | [faz-12.md](roadmap/faz-12.md) |
| **Faz 13** | Web Arayüzü - Ürün Ekleme, Düzenleme ve Filtreleme | Tamamlandı | [faz-13.md](roadmap/faz-13.md) |
| **Faz 14** | Fiyat Geçmişi Grafiği (Chart.js) ve Ayarlar Sayfası | Tamamlandı | [faz-14.md](roadmap/faz-14.md) |
| **Faz 15** | Fonksiyonel Testler (`pytest`), Uç Durumlar ve `README.md` | Tamamlandı | [faz-15.md](roadmap/faz-15.md) |
