# Akıllı Fiyat ve Stok Takip Botu (Bartın MYO Final Projesi)

**Trendyol, Hepsiburada, Amazon Türkiye ve Sahibinden** üzerindeki ürün ve ilanların fiyat değişimlerini ve stok durumlarını otomatik olarak takip eden; hedef fiyat yakalandığında veya stok yenilendiğinde **Telegram** üzerinden anlık bildirim gönderen FastAPI tabanlı web uygulaması.

## Özellikler

- **Çoklu Platform Desteği:** Trendyol, Hepsiburada, Amazon Türkiye (`httpx` + `BeautifulSoup4`) ve Sahibinden (`Playwright` headless Chromium).
- **Arka Plan Zamanlayıcısı:** `APScheduler` (`AsyncIOScheduler`) ile belirlenen dakika periyodunda otomatik fiyat ve stok kontrolü.
- **Telegram Bildirimleri:** Hedef fiyatın altına düşüldüğünde, fiyat indiriminde veya stok yenilendiğinde anlık Telegram uyarısı.
- **Modern Web Arayüzü:** Tailwind CSS ile koyu tema dashboard, platform filtreleme, modal ile ürün ekleme/düzenleme, anlık kontrol ve Chart.js ile fiyat geçmişi grafiği.
- **SQLite Veritabanı:** SQLAlchemy ORM ile `products` ve `price_history` tabloları.

## Kurulum

1. **Bağımlılıkları yükleyin:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Playwright Chromium tarayıcısını kurun (Sahibinden taraması için):**
   ```bash
   playwright install chromium
   ```

3. **`.env` dosyasını oluşturun:**
   `.env.example` dosyasını `.env` olarak kopyalayıp kendi Telegram bilgilerinizi girin:
   ```env
   TELEGRAM_BOT_TOKEN=123456:ABC-DEF...
   TELEGRAM_CHAT_ID=987654321
   DATABASE_URL=sqlite:///./fiyat_takip.db
   CHECK_INTERVAL_MINUTES=30
   ```

## Çalıştırma

```bash
uvicorn app.main:app --reload
```

Uygulama varsayılan olarak `http://127.0.0.1:8000` adresinde çalışır.

## Testleri Çalıştırma

```bash
pytest
```
