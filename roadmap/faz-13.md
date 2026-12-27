# Faz 13: Web Arayüzü - Ürün Ekleme, Düzenleme ve Filtreleme

## 1. Amaç ve Kapsam
Bu faz, dashboard üzerindeki statik kartlara tam istemci tarafı etkileşim kazandırır: yeni ürün ekleme modalı, hedef fiyat düzenleme modalı, "Şimdi Kontrol Et", "Sil", platform filtreleme butonları ve toast bildirim sistemi.

## 2. Etkilenen / Oluşturulan Dosyalar ve Sorumlulukları

| Dosya | Bileşenler | Sorumluluk |
| :--- | :--- | :--- |
| `app/templates/index.html` | `#platform-filters`, `#add-product-modal`, `#edit-target-modal`, kart aksiyon butonları | Modal HTML yapıları, form alanları ve JS olay bağlayıcıları. |
| `app/static/app.js` | `showToast()`, `toggleModal()`, `openEditTargetModal()`, `checkProductNow()`, `deleteProduct()`, `sendTelegramTest()` | `fetch` API istekleri, loading durumları, platform filtreleme ve toast bildirimleri. |

## 3. Detaylı Uygulama Adımları (TODO)
- [x] `#add-product-modal` içinde URL (`type="url" required`) ve opsiyonel hedef fiyat (`type="number" step="0.01" min="0.01"`) formu oluşturuldu.
- [x] `app.js` içinde form gönderiminde buton `disabled` yapılıp `"Taranıyor..."` loading metni gösterildi; `POST /api/products` çağrıldı.
- [x] `scrape_warning` varsa sarı (`warning`), başarılıysa yeşil (`success`), hatada kırmızı (`error`) toast bildirimi `showToast()` ile gösterildi.
- [x] `#edit-target-modal` ve `openEditTargetModal()` ile mevcut hedef fiyatı önceden dolduran ve `PUT /api/products/{id}` çağıran düzenleme akışı eklendi.
- [x] `checkProductNow()` ile `POST /api/products/{id}/check` isteği atılarak buton üzerinde `"Kontrol ediliyor..."` durumu gösterildi.
- [x] `deleteProduct()` ile kullanıcı onayı (`confirm`) sonrası `DELETE /api/products/{id}` çağrılıp kart DOM'dan kaldırıldı.
- [x] `.filter-btn` tıklamalarında `.product-card[data-platform]` elemanları istemci tarafında anında filtrelendi (`Tümü`, `Trendyol`, `Hepsiburada`, `Amazon`, `Sahibinden`).

## 4. Kalite İlkeleri Kontrolü
- **Güvenlik:** Inline `onclick` içine geçirilen ürün adları Jinja2 `| e` filtresiyle kaçışlanarak JS sözdizimi kırılması veya XSS önlenir.
- **Performans ve Hız:** Platform filtreleme sunucuya ek istek atmadan doğrudan DOM üzerindeki `data-platform` niteliğiyle anlık çalışır.
- **Kullanıcı Deneyimi (UX) / Hata Yönetimi:** Çift tıklamayı önlemek için tüm async işlemlerde butonlar işlem süresince `disabled` yapılır; ağ hatasında `catch` bloğu kullanıcıya anlaşılır toast gösterir.
- **Front-End Tasarım Kalitesi:** Modallar `bg-black/70 backdrop-blur-sm` arka planıyla odaklanır; toast bildirimleri `transition-all duration-300` animasyonuyla yumuşak belirip kaybolur.

## 5. Uç Durumlar (Edge Cases) ve Hata Senaryoları
1. **Hedef Fiyatı Tamamen Kaldırmak İsteyen Kullanıcı:** Düzenleme modalında input boş bırakılıp kaydedildiğinde `target_price: null` gönderilir ve mevcut hedef fiyat temizlenir.
2. **Ağ Bağlantısı Kopması veya Sunucu Hatası:** `try/catch/finally` bloğu butonların sonsuza kadar `"Taranıyor..."` / `disabled` kalmasını önler ve hata toast'u gösterir.
3. **Desteklenmeyen URL Girilmesi:** API'den gelen `400` yanıtındaki `data.detail` mesajı doğrudan kırmızı toast olarak kullanıcıya yansıtılır.

## 6. Doğrulama ve Tamamlanma Kriterleri
- **Doğrulama Yöntemi:** `app/static/app.js` sözdizimi ve API endpoint sözleşme uyumu kontrolü.
- **Beklenen Çıktı:** Ürün ekleme, kontrol, hedef fiyat düzenleme, silme ve filtreleme akışlarının tamamının ilgili `/api/...` uç noktalarıyla eşleşmesi.
- **Kabul Şartı:** Hiçbir butonun ölü/bağlantısız olmaması ve her aksiyonda görsel geri bildirim verilmesi.
