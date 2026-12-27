# Faz 2: SQLite Veritabanı ve Modeller

## 1. Amaç ve Kapsam
Bu faz, takip edilecek e-ticaret ürünlerinin ve zaman serisi fiyat/stok geçmişinin kalıcı olarak saklanacağı SQLite veritabanı katmanını kurar. Faz 1'deki `settings.DATABASE_URL` ayarını kullanır; Faz 10 (zamanlayıcı), Faz 11 (API) ve Faz 14 (grafik) doğrudan bu fazdaki `Product` ve `PriceHistory` ORM modellerine dayanır.

## 2. Etkilenen / Oluşturulan Dosyalar ve Sorumlulukları

| Dosya | Bileşenler | Sorumluluk |
| :--- | :--- | :--- |
| `app/database/db.py` | `engine`, `SessionLocal`, `Base`, `_set_sqlite_pragma()`, `get_db()`, `init_db()` | SQLAlchemy motoru, SQLite yabancı anahtar aktivasyonu, istek bazlı oturum üreticisi ve tablo oluşturma. |
| `app/database/models.py` | `Product`, `PriceHistory`, `_utcnow()` | `products` ve `price_history` tablolarının şeması, indeksler ve kademeli silme (cascade) ilişkisi. |

## 3. Detaylı Uygulama Adımları (TODO)
- [x] `app/database/db.py` içinde SQLite için `connect_args={"check_same_thread": False}` ile `create_engine` yapılandırıldı.
- [x] SQLite bağlantılarında `ON DELETE CASCADE` davranışının aktif olması için `@event.listens_for(engine, "connect")` ile `PRAGMA foreign_keys=ON` çalıştırıldı.
- [x] `SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)` ve `Base = declarative_base()` tanımlandı.
- [x] FastAPI dependency injection için `try/finally` bloklu `get_db()` generator fonksiyonu yazıldı.
- [x] `init_db()` fonksiyonu içinde modeller içe aktarılıp `Base.metadata.create_all(bind=engine)` çağrıldı.
- [x] `Product` modeli (`id`, `name`, `url` unique+index, `platform` index, `current_price`, `target_price`, `in_stock`, `image_url`, `is_active`, `last_checked`, `created_at`) tanımlandı.
- [x] `PriceHistory` modeli (`id`, `product_id` ForeignKey `products.id` `ondelete="CASCADE"`, `price`, `in_stock`, `recorded_at`) tanımlandı.
- [x] `Product.price_history` ilişkisine `cascade="all, delete-orphan"` ve `passive_deletes=True` eklenerek ORM ve DB düzeyinde tutarlı silme sağlandı.

## 4. Kalite İlkeleri Kontrolü
- **Güvenlik:** Tüm sorgular SQLAlchemy ORM üzerinden parametreli olarak yürütülür; ham SQL birleştirmesi yapılmadığı için SQL injection riski yoktur.
- **Performans ve Hız:** `Product.url`, `Product.platform` ve `PriceHistory.product_id` sütunlarında veritabanı indeksleri tanımlanarak filtreleme ve geçmiş sorguları hızlandırılmıştır.
- **Kullanıcı Deneyimi (UX) / Hata Yönetimi:** `get_db()` içindeki `finally: db.close()` bloğu, endpoint'lerde beklenmeyen hata oluşsa dahi bağlantı sızıntısını (connection leak) önler.
- **Front-End Tasarım Kalitesi (API/Veri Uyumu):** `Product.current_price` ve `target_price` alanlarının `nullable=True` olması, ilk taramada fiyat çekilemese bile ürünün arayüzde "Henüz alınamadı" / "Belirlenmedi" etiketiyle temiz gösterilmesini sağlar.

## 5. Uç Durumlar (Edge Cases) ve Hata Senaryoları
1. **Aynı Ürün URL'sinin Tekrar Eklenmesi:** `Product.url` sütunundaki `unique=True` kısıtı veritabanı seviyesinde mükerrer kaydı engeller; API katmanı bunu önceden kontrol edip `409 Conflict` döner.
2. **Ürün Silindiğinde Yetim Geçmiş Kayıtları Kalması:** SQLite varsayılan olarak `PRAGMA foreign_keys` kapalı gelir; `_set_sqlite_pragma` dinleyicisi ve `cascade="all, delete-orphan"` ile ürün silindiğinde `price_history` kayıtlarının eksiksiz temizlenmesi garanti altına alınmıştır.
3. **Eşzamanlı FastAPI İstekleri:** `check_same_thread=False` ayarı sayesinde FastAPI'nin thread pool worker'ları SQLite oturumlarını hata almadan kullanabilir.

## 6. Doğrulama ve Tamamlanma Kriterleri
- **Doğrulama Yöntemi:** `tests/test_app.py` içindeki `client` fixture'ı ile geçici SQLite dosyasında `Base.metadata.create_all` çalıştırılması ve CRUD + `PriceHistory` silme testleri.
- **Beklenen Çıktı:** Ürün eklendiğinde `PriceHistory` kaydının oluşması, silindiğinde ilişkili tüm kayıtların temizlenmesi.
- **Kabul Şartı:** `init_db()` sonrası tüm tabloların ve yabancı anahtar kısıtlarının hatasız çalışması.
