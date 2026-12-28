# 🛒 Akıllı Fiyat & Stok Takip Botu (Cross-Platform Portal)

**Trendyol, Hepsiburada, Amazon Türkiye ve Sahibinden** üzerindeki ürünleri tek bir kurumsal panelden takip eden, fiyatları periyodik olarak tarayan, çapraz platform karşılaştırması yapan ve hedef fiyat altına düşüldüğünde **Telegram** üzerinden anlık bildirim gönderen modern bir web uygulamasıdır.

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![TailwindCSS](https://img.shields.io/badge/Tailwind_CSS-38B2AC?style=for-the-badge&logo=tailwind-css&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![Telegram](https://img.shields.io/badge/Telegram_Bot_API-2CA5E0?style=for-the-badge&logo=telegram&logoColor=white)

---

## ✨ Öne Çıkan Özellikler

* **📊 Modern SaaS Portal Arayüzü:** Sabit sol sidebar, ince üst bar (topbar), KPI istatistik kartları, canlı arama/sıralama ve **Koyu / Açık Tema (Dark/Light Mode)** desteği.
* **🔍 Çapraz Platform Fiyat Karşılaştırma:** Bir ürünü tek bir siteden (ör. Trendyol) eklediğinizde diğer platformlarda (Amazon TR, Hepsiburada, Sahibinden) otomatik arama yapar ve ana üründen daha ucuz olan en iyi teklifi **`En Uygun`** rozetiyle vurgular.
* **🔔 Akıllı Telegram Bildirimleri:** Ürün fiyatı belirlediğiniz **Hedef Fiyatın** altına düştüğünde veya başka bir sitede daha ucuz bir alternatif yakalandığında Telegram botu üzerinden anında bildirim gönderir.
* **📈 Fiyat Geçmişi & Zaman Çizelgesi:** Her ürünün fiyat değişimlerini grafik olarak görselleştirir; en düşük, en yüksek ve ortalama fiyatları hesaplayarak değişim tarih/saat aralıklarını listeler.
* **⏱️ Otomatik Zamanlayıcı (APScheduler):** Uygulama çalışırken arka planda belirlenen aralıklarla tüm ürünlerin fiyat ve stok durumunu otomatik olarak kontrol eder.
* **🛡️ Denetim & Bildirim Günlüğü:** Yapılan son kontroller, fiyat değişimleri ve Telegram bildirim durumları panelde şeffaf bir şekilde kayıt altına alınır.

---

## 🛠️ Teknoloji Yığını

| Katman | Kullanılan Teknolojiler |
| :--- | :--- |
| **Backend** | Python, FastAPI, Uvicorn, APScheduler |
| **Veritabanı** | SQLite (`fiyat_takip.db`) |
| **Frontend** | HTML5, Tailwind CSS, Vanilla JavaScript |
| **Scraping / HTTP** | Gelişmiş Tarayıcı Header'ları, `curl_cffi` / Playwright (opsiyonel fallback) |
| **Bildirim** | Telegram Bot API |
| **Test** | Pytest |

---

## 🚀 Kurulum ve Çalıştırma

### 1. Depoyu Klonlayın
```bash
git clone https://github.com/kemal-sporc/Ak-l-Fiyat-Ve-Takip-Botu-.git
cd Ak-l-Fiyat-Ve-Takip-Botu-
```

### 2. Sanal Ortam Oluşturun ve Paketleri Yükleyin
```bash
python -m venv venv

# Windows için:
venv\Scripts\activate

# macOS / Linux için:
source venv/bin/activate

pip install -r requirements.txt
```

### 3. Ortam Değişkenlerini (`.env`) Ayarlayın
Proje ana dizininde bir `.env` dosyası oluşturun ve Telegram bilgilerinizi girin:
```env
TELEGRAM_BOT_TOKEN=telegram_bot_tokeniniz
TELEGRAM_CHAT_ID=kendi_chat_id_numaraniz
CHECK_INTERVAL_MINUTES=30
```
> **İpucu:** Telegram bot token'ı `@BotFather` üzerinden, Chat ID'nizi ise `@userinfobot` üzerinden kolayca alabilirsiniz.

### 4. Uygulamayı Başlatın
```bash
uvicorn app.main:app --reload
```
Uygulama başladıktan sonra tarayıcınızdan şu adrese gidin:
👉 **`http://127.0.0.1:8000`**

---

## 📖 Kullanım Kılavuzu

1. **Ürün Ekleme:** Sağ üstteki **`+ Yeni Ürün Ekle`** butonuna tıklayın. Trendyol, Hepsiburada, Amazon TR veya Sahibinden'den tekil bir **ürün sayfası linkini** ve almak istediğiniz **Hedef Fiyatı (TL)** girin.
2. **Anlık Kontrol:** Kart üzerindeki **`Şimdi Kontrol Et`** butonuna basarak güncel fiyatı ve stok durumunu anında çekebilirsiniz.
3. **Diğer Sitelerde Ara:** Karttaki çift yönlü ok (**`⇄`**) butonuna basarak ürünün diğer e-ticaret sitelerindeki fiyatlarını tarayabilir, daha ucuz alternatifleri görebilirsiniz.
4. **Hedef Fiyat Düzenleme:** Kalem ikonuna tıklayarak hedef fiyatınızı istediğiniz zaman güncelleyebilirsiniz.
5. **Grafik & Analiz:** Grafik ikonuna tıklayarak ürünün fiyat geçmişi grafiğini, en düşük/en yüksek değerlerini ve fiyat değişim zaman çizelgesini inceleyebilirsiniz.
6. **Bildirim Testi:** Çan ikonu ile Telegram bağlantınızı doğrudan ürün kartı üzerinden test edebilirsiniz.

---

## 🧪 Testleri Çalıştırma

Projedeki birim ve entegrasyon testlerini çalıştırmak için:
```bash
python -m pytest -q
```

---

## ⚠️ Yasal Uyarı ve Notlar

* Bazı e-ticaret platformları (özellikle Hepsiburada ve Sahibinden) agresif bot korumaları (HTTP 403 / Cloudflare) uygulayabilir. Bu durumlarda uygulama çökmez; ilgili platform kartta *"Sonuç yok / Erişim engeli"* olarak işaretlenir.
* Bu proje **eğitim ve kişisel kullanım** amacıyla geliştirilmiştir.

---

## 📄 Lisans

Bu proje **MIT Lisansı** altında lisanslanmıştır.