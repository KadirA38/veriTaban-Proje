# Test senaryoları

Proje iki katmanda test edilir:

1. **API testleri (Postman):** uygulama gerçek MySQL veritabanına bağlıyken çalışır. Tetikleyiciler, stored procedure'ler, view'lar ve transaction bu testlerde gerçek davranışlarıyla sınanır.
2. **Birim testleri (unittest):** veritabanı gerektirmez, bellek içi SQLite ile çalışır. Toplam 102 test vardır.

## 1. Postman koleksiyonu

Dosyalar `postman/` klasöründedir:

- `KiyiOtel.postman_collection.json`: 6 klasör, 61 istek, 112 kontrol. Adres ve demo hesaplar koleksiyon değişkeni olarak içindedir; tek başına çalışır.
- `KiyiOtel.postman_environment.json`: isteğe bağlı; adresi değiştirmek isteyenler için aynı değerleri içerir.

### Çalıştırma

1. Veritabanını kurun (`sql/01_schema.sql`, `02_routines.sql`, `03_seed.sql`) ve uygulamayı başlatın: `python main.py`.
2. Postman'de **Import** ile `KiyiOtel.postman_collection.json` dosyasını içe aktarın. Ortam (environment) seçmek gerekmez.
3. Koleksiyonun yanındaki **...** menüsünden **Run collection** deyin ve **Run Kıyı Otel API** ile çalıştırın.

Klasörler sırayla çalışmalıdır; sonraki istekler öncekilerin oluşturduğu kayıtları kullanır. Her çalıştırma rastgele tarih ve e-postalarla kendi verisini üretir, bu yüzden veritabanını sıfırlamadan tekrar çalıştırılabilir.

Komut satırından çalıştırmak için (Node.js gerekir):

```
npx newman run postman/KiyiOtel.postman_collection.json
```

Ortam seçilmeden (Environment: none) yapılan çalıştırmanın sonucu: 112 kontrolün tamamı başarılı.

![Postman çalıştırma sonucu](img/postman_sonuc.png)

### Senaryolar

| Kod | Senaryo | Rol | İstek | Beklenen sonuç |
|---|---|---|---|---|
| T01 | Sağlık kontrolü | Herkes | `GET /health` | 200, database = connected |
| T02 | Yanlış şifreyle giriş | Herkes | `POST /auth/login` | 401, token verilmez |
| T03 | Token olmadan korumalı uç nokta | Herkes | `GET /auth/me` | 401, giriş istenir |
| T04 | Boş oda arama (SP) | Herkes | `GET /rooms/availability?check_in_date=futureIn&check_out_date=futureOut` | 200, boş odalar gece sayısı ve toplam tutarla listelenir |
| T05 | Kişi sayısına göre arama | Herkes | `GET /rooms/availability?check_in_date=futureIn&check_out_date=futureOut&guest_count=5` | 200, kapasitesi yetmeyen odalar listelenmez |
| T06 | Hatalı tarih aralığı | Herkes | `GET /rooms/availability?check_in_date=futureOut&check_out_date=futureIn` | 400, çıkış girişten önce olamaz |
| T07 | Misafir kaydı | Herkes | `POST /auth/register` | 201, misafir hesabı ve token; şifre hash'i dönmez |
| T08 | Aynı e-postayla ikinci kayıt | Herkes | `POST /auth/register` | 409, e-posta benzersizdir |
| T09 | Rezervasyon oluştur (iptal edilecek) | Misafir | `POST /reservations` | 201, rezervasyon 'pending' olarak oluşur |
| T10 | Rezervasyonu iptal et | Misafir | `POST /reservations/cancelReservationId/cancel` | 200, rezervasyon iptal edilir |
| T11 | İptal edilen odaya yeniden rezervasyon | Misafir | `POST /reservations` | 201, iptal edilen rezervasyon odayı bloklamaz |
| T12 | Başkası adına rezervasyon denemesi | Misafir | `POST /reservations` | 400, misafir yalnızca kendi adına rezervasyon yapar |
| T13 | Misafirin tüm rezervasyonları görme denemesi | Misafir | `GET /reservations` | 403, bu liste personele özel |
| T14 | Bugünün giriş ve çıkışları (VIEW) | Resepsiyon | `GET /front-desk/today` | 200, VIEW'dan bugünün girişleri ve çıkışları gelir |
| T15 | Oda durumları (VIEW) | Resepsiyon | `GET /front-desk/rooms` | 200, VIEW'dan oda durumu ve son temizlik gelir |
| T16 | Misafirin rezervasyonunu onayla (e-posta) | Resepsiyon | `POST /reservations/guestReservationId/confirm` | 200, rezervasyon onaylanır, misafire e-posta gider |
| T17 | Aynı rezervasyonu tekrar onaylama | Resepsiyon | `POST /reservations/guestReservationId/confirm` | 409, yalnızca bekleyen rezervasyon onaylanır |
| T18 | Kapıdan gelen misafir için rezervasyon | Resepsiyon | `POST /reservations` | 201, resepsiyon yeni misafir adına rezervasyon açar |
| T19 | Check-in (TRIGGER) | Resepsiyon | `POST /reservations/walkInReservationId/check-in` | 200, tetikleyici konaklama açar ve odayı 'dolu' yapar |
| T20 | Konaklamaya ek hizmet ekle | Resepsiyon | `POST /stays/walkInStayId/services` | 201, hizmet işlem anındaki fiyatla hesaba eklenir |
| T21 | Güncel hesap (SP) | Resepsiyon | `GET /stays/walkInStayId` | 200, toplam tutar stored procedure ile hesaplanır |
| T22 | Geçersiz ödeme yöntemiyle check-out | Resepsiyon | `POST /reservations/walkInReservationId/check-out` | 400, ödeme yöntemi nakit/kart/havale olmalı |
| T23 | Check-out (SP + TRANSACTION) | Resepsiyon | `POST /reservations/walkInReservationId/check-out` | 200, konaklama kapanır, ödeme kaydedilir, rezervasyon tamamlanır |
| T24 | Çıkıştan sonra temizlik kaydı (TRIGGER) | Resepsiyon | `GET /front-desk/cleaning?status=pending` | 200, check-out tetikleyicisi odayı 'temizlikte' yapar ve temizlik kaydı açar |
| T25 | Temizliği tamamla (TRIGGER) | Resepsiyon | `POST /front-desk/cleaning/cleaningId/complete` | 200, tetikleyici tamamlanma zamanını yazar, oda yeniden 'boş' olur |
| T26 | Resepsiyonun yönetici ekranına erişimi | Resepsiyon | `GET /admin/rooms` | 403, yönetim uç noktaları yalnızca yöneticiye açık |
| T27 | Ek hizmet ekle | Yönetici | `POST /admin/extra-services` | 201, kayıt eklenir |
| T28 | Ek hizmeti güncelle | Yönetici | `PUT /admin/extra-services/newServiceId` | 200, yalnızca gönderilen alan güncellenir |
| T29 | Ek hizmeti sil | Yönetici | `DELETE /admin/extra-services/newServiceId` | 204, kayıt silinir |
| T30 | Var olan oda numarasıyla oda ekleme | Yönetici | `POST /admin/rooms` | 409, oda numarası benzersiz (UNIQUE) |
| T31 | Rezervasyonu olan odayı silme | Yönetici | `DELETE /admin/rooms/1` | 409, yabancı anahtar silmeyi engeller |
| T32 | Çakışan sezon fiyatı (TRIGGER) | Yönetici | `POST /admin/seasonal-prices` | 409, aynı oda tipinde sezon aralıkları çakışamaz |
| T33 | Aylık rapor (SP) | Yönetici | `GET /admin/reports/monthly` | 200, doluluk oranı ve gelir prosedürden gelir |
| T34 | Ödeme logları (TRIGGER) | Yönetici | `GET /admin/logs?entity=payments&limit=5` | 200, ödeme tetikleyiciyle işlem loguna yazılmıştır |
| T35 | Çakışma: aynı odaya kesişen tarihlerle rezervasyon | Resepsiyon | `POST /reservations` | 409, aynı oda kesişen tarihlerde iki kez rezerve edilemez |
| T36 | Kapasite aşımı | Resepsiyon | `POST /reservations` | 400, kişi sayısı oda kapasitesini aşamaz |
| T37 | ROLLBACK 7: check-out başarısız | Resepsiyon | `POST /reservations/rbReservationId/check-out` | 409, check-out ortasında hata: işlem geri alınır |
| T38 | ROLLBACK 8: hiçbir değişiklik kalıcı olmadı | Resepsiyon | `GET /reservations/rbReservationId` | ROLLBACK doğrulandı: rezervasyon, konaklama ve ödeme değişmedi |
| T39 | ROLLBACK 10: check-out artık başarılı | Resepsiyon | `POST /reservations/rbReservationId/check-out` | 200, fiyat geri eklendikten sonra aynı işlem başarıyla tamamlanır |

Bunlar dışındaki istekler, senaryoların ihtiyaç duyduğu verileri hazırlar (giriş, boş oda bulma, onay vb.).

### Veritabanı kurallarının gösterimi

**Çakışan rezervasyon (T35).** Aynı oda, kesişen tarihler için ikinci kez rezerve edilmek istenir. API önce `sp_find_available_rooms` ile kontrol eder. Bu kontrol aşılsa bile `trg_reservations_before_insert` tetikleyicisi kaydı reddeder; tetikleyici oda satırını kilitlediği için eşzamanlı iki istekten yalnızca biri başarılı olur.

**Kapasite (T36).** Tek kişilik odaya 3 kişilik rezervasyon reddedilir. Aynı kural tetikleyicide de vardır.

**Transaction ve ROLLBACK (T37–T39).** Bugün boş olan mevcut bir oda seçilir ve bu odanın oda tipinin bugünü kapsayan sezon fiyatı geçici olarak silinir. Odaya bugün için rezervasyon yapılır, onaylanır ve check-in yapılır. `sp_check_out` sırasıyla şunları yapar:

1. Konaklamanın çıkış zamanını yazar.
2. Toplam tutarı hesaplar. Bu adımda fiyat bulunamaz ve hata oluşur.
3. Hata yakalayıcı `ROLLBACK` yapar.

Sonraki istek (T38), çıkış zamanının yazılmadığını, konaklamanın hâlâ açık olduğunu, rezervasyonun `checked_in` kaldığını ve ödeme kaydı oluşmadığını doğrular. Sezon fiyatı aynı değerlerle geri eklendikten sonra aynı işlem başarıyla tamamlanır (T39). Senaryo yeni oda veya oda tipi oluşturmaz.

Postman testleri veritabanına test kayıtları (test misafirleri, rezervasyonlar, ödemeler) ekler. Demo veya ekran görüntüsü öncesinde veritabanını `01`-`03` betikleriyle yeniden kurmak temiz bir başlangıç sağlar.

**Tetikleyiciler (T19, T24, T25, T32, T34):**
- Check-in konaklama kaydını açar ve odayı dolu yapar.
- Check-out odayı temizliğe alır ve temizlik kaydı açar.
- Temizliğin tamamlanması odayı yeniden boş yapar.
- Sezon fiyatı aralıklarının çakışması engellenir.
- Ödeme işlem loguna yazılır.

## 2. Birim testleri

```
python -m unittest discover -s tests
```

| Dosya | Kapsam | Test sayısı |
|---|---|---|
| `tests/test_admin.py` | CRUD, personel hesabı, raporlar, loglar | 18 |
| `tests/test_auth.py` | Kayıt, giriş, token, rol kontrolü | 13 |
| `tests/test_front_desk.py` | Günlük liste, check-in, ek hizmet, hesap, check-out, temizlik | 19 |
| `tests/test_health.py` | Sağlık kontrolü, JSON 404 | 2 |
| `tests/test_notifications.py` | Onay e-postası (gönderim, SMTP hatası, ayarsız mod) | 4 |
| `tests/test_pages.py` | Arayüz sayfaları ve statik dosyalar | 9 |
| `tests/test_reservation_management.py` | Rezervasyonlarım, personel listesi, iptal, onay, katalog | 17 |
| `tests/test_reservations.py` | Boş oda arama, fiyat hesabı, kişi sayısı, rezervasyon oluşturma | 20 |
| **Toplam** | | **102** |

Birim testlerinde MySQL'e özgü stored procedure ve view çağrıları `unittest.mock` ile taklit edilir. Bunların gerçek davranışı Postman koleksiyonuyla doğrulanır.
