[Uploading proje_makalesi.md…]()
# Akıllı Fiyat ve Stok Takip Butonu (Smart Price & Stock Tracker)

## 1. Özet
**Akıllı Fiyat ve Stok Takip Butonu**, çevrimiçi alışveriş yapan kullanıcıların ilgilendikleri ürünlerdeki anlık fiyat değişimlerini ve stok güncellemelerini manuel olarak takip etme zahmetini ortadan kaldıran, tarayıcı tabanlı (veya e-ticaret entegrasyonlu) akıllı bir otomasyon çözümüdür. Kullanıcıların tek bir tıkla takip listesine eklediği ürünler, arka planda çalışan veri kazıma (web scraping) ve API dinleme motorları tarafından periyodik olarak izlenir; belirlenen hedef fiyata ulaşıldığında veya tükenen ürün stoğa girdiğinde kullanıcıya anında bildirim gönderilir.

---

## 2. Problem Tanımı
E-ticaret platformlarında ürün fiyatları ve stok durumları arz-talep dengesi, kampanya dönemleri ve döviz kurları gibi değişkenlere bağlı olarak gün içerisinde dahi defalarca değişebilmektedir. Mevcut durumda kullanıcıların karşılaştığı temel problemler şunlardır:

* **Zaman ve Emek Kaybı:** Kullanıcılar, almak istedikleri ürünlerin fiyatının düşüp düşmediğini veya tükenen stokların yenilenip yenilenmediğini kontrol etmek için ilgili web sitelerini günde birkaç kez manuel olarak ziyaret etmek zorunda kalmaktadır.
* **Fırsatların Kaçırılması:** Sınırlı stokla yenilenen popüler ürünlerde veya kısa süreli flaş indirimlerde, anlık haberdar olamayan tüketiciler avantajlı fiyatları kaçırmaktadır.
* **Parçalı Takip Deneyimi:** Farklı e-ticaret sitelerindeki ürünleri tek bir merkezden takip etmek zordur; her platformun kendi bildirim sistemi farklı çalışmakta veya hiç bulunmamaktadır.
* **Güven Eksikliği (Sahte İndirimler):** Kullanıcılar ürünün geçmiş fiyat hareketlerini göremedikleri için mevcut indirimin gerçek bir fırsat olup olmadığını analiz edememektedir.

---

## 3. Çözüm Mimarisi
Proje, kullanıcı dostu bir ön yüz (Frontend) ile yüksek performanslı, asenkron çalışan bir arka uç (Backend) mimarisinin birleşiminden oluşmaktadır. Sistem dört ana katmandan meydana gelir:

### 3.1. İstemci Katmanı (Tarayıcı Eklentisi / Web Arayüzü)
* **Tek Tıkla Entegrasyon:** Kullanıcının ziyaret ettiği e-ticaret ürün sayfasına entegre olan veya tarayıcı eklentisi olarak çalışan "Akıllı Takip Butonu", mevcut sayfanın URL'sini, ürün başlığını ve anlık fiyat bilgisini otomatik olarak algılar.
* **Kişiselleştirilebilir Tetikleyiciler:** Kullanıcı butona tıkladığında açılan mini panel üzerinden *"Fiyat şu tutarın altına düşerse bildir"* veya *"Stok yenilendiğinde haber ver"* gibi kurallar tanımlayabilir.

### 3.2. Veri Toplama ve İşleme Motoru (Scraping & Parser Engine)
* **Dinamik ve Statik Veri Çekme:** E-ticaret sitelerinin HTML/DOM yapısını analiz eden (BeautifulSoup, Playwright/Puppeteer tabanlı) akıllı ayrıştırıcılar, sayfadaki güncel fiyat ve stok etiketlerini okur.
* **Zamanlanmış Görevler (Task Scheduler):** Celery veya Cron tabanlı zamanlayıcılar, takip edilen ürünlerin öncelik sırasına göre (örneğin stok beklentisi olan ürünlerin daha sık) periyodik olarak taranmasını sağlar.

### 3.3. Veri Tabanı ve Analiz Katmanı
* **Zaman Serisi Fiyat Kaydı:** Çekilen her yeni fiyat verisi zaman damgasıyla (timestamp) birlikte ilişkisel bir veri tabanında (PostgreSQL) saklanır. Bu sayede kullanıcıya ürünün **Fiyat Geçmişi Grafiği** sunulur.
* **Önbellekleme (Caching):** Sık sorgulanan popüler ürünlerin verileri Redis üzerinde tutularak sunucu yükü minimize edilir.

### 3.4. Bildirim Servisi (Notification Engine)
* Veri işleme motoru, kullanıcının belirlediği koşulun gerçekleştiğini tespit ettiği anda Bildirim Servisini tetikler.
* Kullanıcı tercihine göre **Tarayıcı Anlık Bildirimi (Web Push)**, **E-posta** veya **Telegram/WhatsApp Botu** aracılığıyla doğrudan ürün bağlantısını içeren uyarı mesajı iletilir.

```
[Kullanıcı / Ürün Sayfası] 
       │ (1. Butona Tıklar & Kural Belirler)
       ▼
[API Gateway & Backend] ──► [Veri Tabanı (PostgreSQL / Redis)]
       │                            ▲
       ▼ (2. Periyodik Kontrol)     │ (3. Fiyat/Stok Güncelleme)
[Veri Kazıma Motoru] ───────────────┘
       │ (4. Koşul Sağlandı!)
       ▼
[Bildirim Servisi] ──► (Web Push / E-posta / Mobil Mesaj)
```

---

## 4. Hedef Kitle
Bu proje, dijital alışveriş ekosisteminin farklı noktalarında yer alan geniş bir kitleye hitap etmektedir:

1. **Bilinçli Çevrimiçi Tüketiciler:** İhtiyaç duyduğu ürünleri en uygun fiyattan almak isteyen, kampanya ve indirim dönemlerini takip eden bireysel kullanıcılar.
2. **Sınırlı Stoklu Ürün Avcıları:** Elektronik cihazlar, konsollar, sınırlı üretim giyim ürünleri (sneaker vb.) veya bilet gibi stokları saniyeler içinde tükenen ürünleri yakalamak isteyen kullanıcılar.
3. **Bütçe Odaklı Aileler ve Öğrenciler:** Temel ihtiyaçlarını ve teknolojik gereksinimlerini kısıtlı bütçelerle en verimli şekilde karşılamayı hedefleyen kesim.
4. **E-Ticaret Satıcıları (Rakip Analizi):** Kendi sattıkları ürünlerin rakip mağazalardaki fiyat değişimlerini ve stok durumlarını otomatik olarak izlemek isteyen küçük ve orta ölçekli işletmeler.

---

## 5. Kazanımlar ve Beklenen Etkiler
Projenin hayata geçirilmesiyle birlikte hem son kullanıcılar hem de teknik altyapı açısından aşağıdaki somut kazanımlar elde edilecektir:

* **Maksimum Zaman Tasarrufu:** Kullanıcıların her gün onlarca sekmeyi manuel olarak yenileme ihtiyacı tamamen ortadan kalkar; takip süreci %100 otomatize edilir.
* **Finansal Avantaj:** Doğru zamanda yapılan bildirimler sayesinde kullanıcılar ürünleri en dip fiyatlarından yakalayarak bütçelerinde ortalama %15 - %30 oranında tasarruf sağlar.
* **Şeffaf Alışveriş Deneyimi:** Geçmiş fiyat verilerinin kayıt altına alınması, sahte indirimlerin tespit edilmesini kolaylaştırır ve tüketiciye veri odaklı satın alma kararı verme gücü kazandırır.
* **Ölçeklenebilir Teknik Altyapı:** Modüler olarak tasarlanan veri ayrıştırma mimarisi sayesinde sisteme yeni e-ticaret sitelerinin entegre edilmesi oldukça hızlı ve düşük maliyetlidir.
* **Yüksek Kullanıcı Etkileşimi:** Tek bir buton üzerinden sunulan zahmetsiz deneyim, teknik bilgisi olmayan kullanıcıların bile gelişmiş veri takip otomasyonlarından faydalanabilmesini sağlar.
