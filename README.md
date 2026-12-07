[proje_makalesi (1).md](https://github.com/user-attachments/files/35978408/proje_makalesi.1.md)
# Akıllı Fiyat ve Stok Takip Butonu (Smart Price & Stock Tracker)

## 1. Özet

**Akıllı Fiyat ve Stok Takip Butonu**, Türkiye'nin ve dünyanın en popüler e-ticaret ve ilan platformları olan **Trendyol, Amazon, Hepsiburada ve Sahibinden** üzerindeki ürün ve ilanların anlık fiyat değişimlerini ve stok güncellemelerini manuel olarak takip etme zahmetini ortadan kaldıran akıllı bir otomasyon çözümüdür. Kullanıcıların tek bir tıkla takip listesine eklediği ürünler ve ilanlar, arka planda çalışan özelleştirilmiş veri kazıma (web scraping) motorları tarafından periyodik olarak izlenir; belirlenen hedef fiyata ulaşıldığında, tükenen ürün stoğa girdiğinde veya Sahibinden üzerinde kriterlere uygun yeni bir ilan/fiyat düşüşü yakalandığında kullanıcıya anında bildirim gönderilir.

## 2. Problem Tanımı

**Trendyol, Amazon, Hepsiburada ve Sahibinden** gibi yüksek trafikli platformlarda ürün fiyatları, stok durumları ve ilan detayları arz-talep dengesi, kampanya dönemleri ve satıcı rekabetine bağlı olarak gün içerisinde dahi defalarca değişebilmektedir. Mevcut durumda kullanıcıların karşılaştığı temel problemler şunlardır:

* **Zaman ve Emek Kaybı:** Kullanıcılar, almak istedikleri ürünlerin fiyatının düşüp düşmediğini veya tükenen stokların yenilenip yenilenmediğini kontrol etmek için bu dört farklı platformu günde birkaç kez manuel olarak ziyaret etmek zorunda kalmaktadır.
* **Fırsatların Kaçırılması:** Trendyol ve Hepsiburada'daki flaş indirimlerde, Amazon'daki anlık stok yenilemelerinde veya Sahibinden'deki piyasa altı "acil" ilanlarda anlık haberdar olamayan tüketiciler avantajlı fırsatları kaçırmaktadır.
* **Parçalı Takip Deneyimi:** Farklı platformlardaki ürünleri tek bir merkezden takip etmek zordur; Trendyol, Amazon, Hepsiburada ve Sahibinden'in her birinin kendi bildirim sistemi farklı çalışmakta, gecikmeli bildirim göndermekte veya kullanıcının istediği özel fiyat eşiği kurallarına izin vermemektedir.
* **Güven Eksikliği (Sahte İndirimler):** Kullanıcılar ürünün veya ilanın geçmiş fiyat hareketlerini göremedikleri için mevcut indirimin gerçek bir fırsat olup olmadığını analiz edememektedir.

## 3. Çözüm Mimarisi

Proje, kullanıcı dostu bir ön yüz (Frontend) ile **Trendyol, Amazon, Hepsiburada ve Sahibinden** yapılarına özel olarak uyarlanmış yüksek performanslı, asenkron çalışan bir arka uç (Backend) mimarisinin birleşiminden oluşmaktadır. Sistem dört ana katmandan meydana gelir:

### 3.1. İstemci Katmanı (Tarayıcı Eklentisi / Web Arayüzü)

* **Platforma Özel Tek Tıkla Entegrasyon:** Kullanıcının ziyaret ettiği Trendyol, Amazon, Hepsiburada ürün sayfasına veya Sahibinden ilan detay sayfasına otomatik entegre olan "Akıllı Takip Butonu", mevcut sayfanın URL'sini, ürün/ilan başlığını, satıcı bilgisini ve anlık fiyatını otomatik olarak algılar.
* **Kişiselleştirilebilir Tetikleyiciler:** Kullanıcı butona tıkladığında açılan mini panel üzerinden *"Fiyat şu tutarın altına düşerse bildir"*, *"Stok yenilendiğinde haber ver"* veya Sahibinden özelinde *"İlan fiyatında indirim olduğunda uyar"* gibi kurallar tanımlayabilir.

### 3.2. Platform Bazlı Veri Toplama ve İşleme Motoru (Multi-Platform Scraper)

* **Özelleştirilmiş Ayrıştırıcılar (Adapters):** Her platformun (Trendyol, Amazon, Hepsiburada, Sahibinden) kendine özgü HTML/DOM yapısını ve dinamik içerik yükleme mekanizmalarını tanıyan özel ayrıştırıcı modüller (Playwright / BeautifulSoup tabanlı) kullanılır.
* **Bot Koruması ve Hız Yönetimi:** Platformların erişim kısıtlamalarına (rate-limiting / anti-bot) takılmamak için akıllı bekleme süreleri (jitter), User-Agent rotasyonu ve proxy yönetimi entegre edilmiştir.
* **Zamanlanmış Görevler (Task Scheduler):** Zamanlayıcı servisler, takip edilen ürünlerin öncelik sırasına göre periyodik olarak taranmasını sağlar.

### 3.3. Veri Tabanı ve Analiz Katmanı

* **Zaman Serisi Fiyat Kaydı:** Çekilen her yeni fiyat verisi zaman damgasıyla (timestamp) birlikte ilişkisel bir veri tabanında (PostgreSQL) saklanır. Bu sayede kullanıcıya ürünün **Fiyat Geçmişi Grafiği** sunulur.
* **Önbellekleme (Caching):** Sık sorgulanan popüler Trendyol, Amazon, Hepsiburada ürünlerinin verileri Redis üzerinde tutularak sunucu yükü minimize edilir.

### 3.4. Bildirim Servisi (Notification Engine)

* Veri işleme motoru, kullanıcının belirlediği koşulun gerçekleştiğini tespit ettiği anda Bildirim Servisini tetikler.
* Kullanıcı tercihine göre **Tarayıcı Anlık Bildirimi (Web Push)**, **E-posta** veya **Telegram/WhatsApp Botu** aracılığıyla doğrudan ilgili platformdaki ürün/ilan bağlantısını içeren uyarı mesajı iletilir.

```
[Kullanıcı (Trendyol / Amazon / Hepsiburada / Sahibinden)] 
       │ (1. Butona Tıklar & Kural Belirler)
       ▼
[API Gateway & Backend] ──► [Veri Tabanı (PostgreSQL / Redis)]
       │                            ▲
       ▼ (2. Platform Bazlı Tarama) │ (3. Fiyat/Stok Güncelleme)
[Çoklu Veri Kazıma Motoru] ─────────┘
       │ (4. Koşul Sağlandı!)
       ▼
[Bildirim Servisi] ──► (Web Push / E-posta / Telegram)
```

## 4. Hedef Kitle

Bu proje, dijital alışveriş ve ilan ekosisteminin farklı noktalarında yer alan geniş bir kitleye hitap etmektedir:

1. **Bilinçli Çevrimiçi Tüketiciler:** Trendyol, Hepsiburada ve Amazon üzerinden ihtiyaç duyduğu ürünleri en uygun fiyattan almak isteyen, kampanya ve indirim dönemlerini takip eden bireysel kullanıcılar.
2. **İkinci El ve Vasıta/Emlak Alıcıları (Sahibinden Kullanıcıları):** Sahibinden üzerinde takip ettikleri ikinci el elektronik, araç veya emlak ilanlarındaki anlık fiyat düşüşlerini ilk öğrenen olmak isteyen alıcılar.
3. **Sınırlı Stoklu Ürün Avcıları:** Elektronik cihazlar, oyun konsolları veya sınırlı üretim ürünlerin Amazon ve diğer pazaryerlerinde stoğa girdiği anı yakalamak isteyen kullanıcılar.
4. **E-Ticaret Satıcıları ve Galericiler (Rakip Analizi):** Kendi sattıkları ürünlerin Trendyol, Hepsiburada, Amazon veya Sahibinden üzerindeki rakip fiyatlarını ve stok durumlarını otomatik olarak izlemek isteyen işletmeler.

## 5. Kazanımlar ve Beklenen Etkiler

Projenin hayata geçirilmesiyle birlikte hem son kullanıcılar hem de teknik altyapı açısından aşağıdaki somut kazanımlar elde edilecektir:

* **Tek Merkezden Çoklu Platform Yönetimi:** Kullanıcılar 4 farklı uygulamanın/sitenin karmaşık bildirim ayarlarıyla uğraşmak yerine tüm takipleri tek bir buton ve panel üzerinden yönetir.
* **Maksimum Zaman Tasarrufu:** Kullanıcıların her gün onlarca sekmeyi manuel olarak yenileme ihtiyacı tamamen ortadan kalkar; takip süreci %100 otomatize edilir.
* **Finansal Avantaj:** Doğru zamanda yapılan anlık bildirimler sayesinde kullanıcılar ürünleri en dip fiyatlarından yakalayarak bütçelerinde ortalama %15 - %30 oranında tasarruf sağlar.
* **Şeffaf Alışveriş Deneyimi:** Geçmiş fiyat verilerinin kayıt altına alınması, kampanya dönemlerindeki yapay fiyat artışlarının (sahte indirimlerin) tespit edilmesini kolaylaştırır ve tüketiciye veri odaklı satın alma kararı verme gücü kazandırır.
* **Ölçeklenebilir Modüler Mimari:** Adapter (uyarlayıcı) tasarım deseni sayesinde mevcut 4 platforma ek olarak gelecekte farklı e-ticaret sitelerinin de sisteme entegre edilmesi oldukça hızlı ve düşük maliyetlidir.
