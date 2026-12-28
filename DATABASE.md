# Otel Yönetim Sistemi — Veritabanı

Veritabanı katmanı MySQL 8.0 ve InnoDB için hazırlanmıştır. Tarih aralıkları
`[giriş, çıkış)` olarak yorumlanır: bir misafirin çıkış günü aynı odada yeni bir
rezervasyonun giriş günü olabilir. Tablolar 3NF'e uygun olacak şekilde
normalleştirilmiştir (ayrıntı: [Normalizasyon (3NF)](#normalizasyon-3nf)).

## Dosyalar

- `sql/01_schema.sql`: 13 ilişkisel tablo, anahtarlar, kısıtlar ve indeksler.
- `sql/02_routines.sql`: rezervasyon/sezon fiyatı kontrolleri, işlem logları,
  check-in/check-out tetikleyicileri; üç saklı yordam ve iki görünüm.
- `sql/03_seed.sql`: 5 oda tipi, 20 oda, sezon fiyatları (normal, yaz, yılbaşı),
  50 misafir, 6 ek hizmet, 5 personel, 4 demo kullanıcı, son 10 aya yayılmış 200
  geçmiş rezervasyon (konaklama, ek hizmet, ödeme ve temizlik kayıtlarıyla) ve
  bugüne göre üretilen 10 demo rezervasyonu (bugünün giriş/çıkışları, otelde kalan
  misafirler, onay bekleyen, iptal edilmiş ve ileri tarihli kayıtlar).
- `sql/04_index_benchmark.sql`: rezervasyon tarih araması için indeksli ve
  indekssiz `EXPLAIN ANALYZE` karşılaştırması.

## Kurulum

MySQL 8.0 sunucusunda, dosyaları sırasıyla bir MySQL istemcisiyle çalıştırın.
`01_schema.sql` veritabanını önce silip (`DROP DATABASE IF EXISTS`) yeniden
oluşturur; bu yüzden üç dosya her zaman bu sırayla birlikte çalıştırılmalıdır:

```powershell
mysql -u root -p < sql\01_schema.sql
mysql -u root -p hotel_management < sql\02_routines.sql
mysql -u root -p hotel_management < sql\03_seed.sql
```

Bu komutları PowerShell'de çalıştırmak için her satırın başına `cmd /c` ekleyin
(ör. `cmd /c "mysql -u root -p < sql\01_schema.sql"`). Dosyaları MySQL Workbench'te
aynı sırayla açıp çalıştırmak da mümkündür. Veritabanı kullanıcısının veritabanı,
tablo, tetikleyici, yordam ve görünüm oluşturma yetkileri olmalıdır.

`.env.example` dosyasını `.env` olarak kopyalayıp `SECRET_KEY` ile `DB_USER`,
`DB_PASSWORD`, `DB_HOST`, `DB_PORT` (isteğe bağlı) ve `DB_NAME=hotel_management`
değerlerini doldurun. `.env` Git'e eklenmez. Alternatif olarak tüm bağlantıyı
`DATABASE_URL` ile sağlayabilirsiniz. SQLAlchemy bağlantı adresi oluşturulurken
parola URL biçiminde güvenli şekilde kaçışlanır.

Ardından Flask uygulamasını başlatın:

```powershell
.\venv\Scripts\python.exe main.py
```

`GET /api/health`, veritabanı bağlantısını `SELECT 1` ile denetler. Uygulama
şemayı otomatik oluşturmaz: MySQL'e özgü tetikleyiciler ve yordamlar SQL dosyalarıyla
kurulmalıdır.

SQLite bellek veritabanıyla Flask sağlık uç noktası testi:

```powershell
.\venv\Scripts\python.exe -m unittest discover -s tests
```

## Veritabanı kuralları ve API'den kullanım

- Çakışan oda rezervasyonu, hem `INSERT` hem `UPDATE` öncesinde veritabanında
  reddedilir. Oda satırı kilitlenir ve mevcut rezervasyonlar
  denetlenir; eşzamanlı denemelerde çakışan kayıt kabul edilmez. (Tetikleyici,
  kendisini çalıştıran `reservations` tablosunu `FOR UPDATE` ile okuyamadığı için
  — MySQL hata 1442 — eşzamanlılık oda satırı kilidiyle sağlanır.) İptal edilmiş
  rezervasyonlar çakışma hesabına dahil edilmez.
- Rezervasyonun kişi sayısı (`guest_count`, 1-20) oda tipinin kapasitesini
  aşamaz; bu da aynı tetikleyicilerde, oda satırı kilitlenirken denetlenir.
- Konaklamanın gerçek giriş ve çıkış anı (`actual_check_in`, `actual_check_out`)
  tarih ve saat olarak tutulur. Faturalama gece üzerinden yapılır: yalnızca
  tarihler kullanılır ve aynı gün çıkışta da en az bir gece ücretlendirilir.
- Sezon fiyatı tarihleri `[valid_from, valid_to)` aralığıdır; bir oda tipi için
  sezon aralıklarının çakışması tetikleyicide engellenir. Her gece için fiyat
  bulunamazsa toplam prosedürü açık hata verir.
- Rezervasyonun `confirmed` durumundan `checked_in` durumuna geçmesi konaklama
  kaydı oluşturur ve odayı `occupied` yapar. `sp_check_out` tek transaction
  içinde konaklamayı hesaplar, ödeme kaydı oluşturur ve rezervasyonu kapatır;
  bir adım hata verirse tüm değişiklikler geri alınır. Check-out tetikleyicisi odayı
  `cleaning` yapar ve temizlik kaydı açar.
- Temizlik kaydı `completed` yapıldığında tetikleyici tamamlanma zamanını kaydeder
  ve oda `cleaning` durumundaysa yeniden `available` durumuna alır.
- Rezervasyon ve ödeme ekleme/değişiklik/silme işlemleri `operation_logs`
  tablosuna yazılır.
- Boş oda aramak için `CALL sp_find_available_rooms('2026-11-01', '2026-11-03', NULL);`
- Konaklama toplamı almak için `CALL sp_calculate_stay_total(1, @total); SELECT @total;`
- Aylık rapor almak için `CALL sp_monthly_report(2026, 10);`
- Check-out ve aynı transaction içinde ödeme kaydetmek için
  `CALL sp_check_out(1, 'card', @total); SELECT @total;`
- Günün giriş/çıkışları `SELECT * FROM vw_today_arrivals_departures;` ile,
  oda durumu ve son tamamlanan temizlik `SELECT * FROM vw_room_status_and_last_cleaning;`
  ile okunur.

`sp_check_out` ödemeyi kayıtlı/başarılı kabul eder; gerçek kart tahsilatı için
ödeme sağlayıcısının yanıtı alınmadan bu prosedür çağrılmamalıdır. Check-in işlemi
uygulamanın yetkilendirilmiş resepsiyon akışından rezervasyon durumunun
`checked_in` yapılmasıyla gerçekleştirilir.

## Demo kullanıcıları

| E-posta | Şifre | Rol |
|---|---|---|
| admin@otel.com | Admin123! | admin (yönetici) |
| resepsiyon@otel.com | Resepsiyon123! | receptionist (resepsiyon) |
| misafir01@example.com | Misafir123! | guest (misafir) |
| misafir02@example.com | Misafir123! | guest (misafir) |

Şifreler `users.password_hash` alanında werkzeug (scrypt) hash'i olarak tutulur.

## Tablo ilişkileri

`room_types` 1-N `rooms`; `room_types` 1-N `seasonal_prices`; `guests` 1-N
`reservations`; `rooms` 1-N `reservations`; `reservations` 1-0/1 `stays`;
`stays` 1-N `stay_services` ve `payments`; `extra_services` 1-N `stay_services`;
`staff` işlemleri konaklama ve temizlik kayıtlarına bağlanır. `users`, misafir
hesabını isteğe bağlı olarak bir `guest` kaydına ve personel hesabını `staff`
kaydına bağlar. `operation_logs` denetim geçmişini tutar.

Tüm sütunları ve anahtarlarıyla ER diyagramı:

![ER diyagramı](docs/img/er_diyagrami.png)

Aşağıdaki Mermaid diyagramı aynı ilişkileri GitHub üzerinde gösterir:

```mermaid
erDiagram
    ROOM_TYPES ||--o{ ROOMS : classifies
    ROOM_TYPES ||--o{ SEASONAL_PRICES : prices
    GUESTS ||--o{ RESERVATIONS : books
    ROOMS ||--o{ RESERVATIONS : assigned_to
    USERS o|--o| GUESTS : account_for
    USERS o|--o| STAFF : staff_account
    USERS o|--o{ RESERVATIONS : creates
    RESERVATIONS ||--o| STAYS : results_in
    STAYS ||--o{ STAY_SERVICES : includes
    EXTRA_SERVICES ||--o{ STAY_SERVICES : selected_as
    STAYS ||--o{ PAYMENTS : paid_by
    STAFF o|--o{ STAYS : checks_in_or_out
    STAFF o|--o{ STAY_SERVICES : adds
    ROOMS ||--o{ CLEANING_RECORDS : cleaned
    RESERVATIONS o|--o{ CLEANING_RECORDS : checkout_cleaning
    STAFF o|--o{ CLEANING_RECORDS : performs
    USERS o|--o{ OPERATION_LOGS : acts
```

## Normalizasyon (3NF)

**1NF (atomik değerler, tekrar eden grup yok).** Her sütun tek bir değer tutar.
Bir konaklamada alınan ek hizmetler virgülle ayrılmış bir sütunda değil, her biri
ayrı satır olarak `stay_services` tablosunda; ödemeler de `payments` tablosunda
ayrı satırlardır. Her tablonun birincil anahtarı vardır.

**2NF (kısmi bağımlılık yok).** Bütün tabloların birincil anahtarı tek sütunlu
(`..._id`) olduğu için bir sütunun anahtarın yalnızca bir parçasına bağlı olması
mümkün değildir. Doğal aday anahtarlar da tek sütunludur ve `UNIQUE` ile korunur:
`room_types.type_name`, `rooms.room_number`, `guests.email`,
`guests.identity_number`, `users.email`, `extra_services.service_name`.
`stay_services` tablosunda `(stay_id, service_id)` bir anahtar değildir, çünkü aynı
hizmet aynı konaklamaya farklı zamanlarda birden fazla kez eklenebilir; her satır
kendi `stay_service_id` anahtarıyla bir satış kalemidir.

**3NF (geçişli bağımlılık yok).** Anahtar olmayan hiçbir sütun, anahtar olmayan
başka bir sütun üzerinden anahtara bağlı değildir. Bunu sağlayan ayrımlar:

| Ayrılmasaydı oluşacak bağımlılık | Çözüm |
|---|---|
| `rooms`: oda tipi → kapasite, taban fiyat | Kapasite ve fiyat `room_types` tablosunda; oda yalnızca `room_type_id` tutar. |
| `rooms`: oda tipi + tarih → gecelik fiyat | Sezon fiyatları ayrı `seasonal_prices` tablosunda. |
| `reservations`: misafir → ad, soyad, telefon, e-posta | Misafir bilgisi `guests` tablosunda; rezervasyon yalnızca `guest_id` tutar. |
| `stay_services`: hizmet → hizmet adı, açıklama | Hizmet bilgisi `extra_services` tablosunda; kalem yalnızca `service_id` tutar. |
| `stays`: rezervasyon → oda, misafir, planlanan tarihler | Bunlar `reservations` tablosunda; konaklama `reservation_id` ile bağlanır. |
| `users`: personel → ad, soyad, görev | Personel bilgisi `staff` tablosunda; giriş bilgisi `users` tablosunda. |

**Bilinçli tercihler.** Aşağıdaki sütunlar ilk bakışta tekrar gibi görünebilir;
3NF'i bozmazlar ya da kontrollü olarak tutulurlar:

- `stay_services.unit_price`: hizmetin satış anındaki fiyatıdır. `extra_services`
  tablosundaki fiyat sonradan değişse de geçmiş faturalar değişmemelidir. Bu fiyat
  `service_id`'ye değil satış kalemine (`stay_service_id`) bağlıdır, bu yüzden
  geçişli bağımlılık değildir.
- `stays.total_amount` ve `payments.amount`: konaklama toplamı türetilebilir bir
  değerdir, ancak fatura kesildiği andaki tutar olarak saklanır. Değer elle
  yazılmaz; `sp_calculate_stay_total` ile hesaplanır ve `sp_check_out` içinde,
  aynı transaction'da kaydedilir.
- `guests.email` ve `users.email`: misafir kaydı hesap olmadan da var olabilir
  (resepsiyonda açılan misafir), personel hesabının ise misafir kaydı yoktur. İki
  sütun kendi tablosunda aday anahtardır. Misafir kayıt olurken aynı e-postalı
  misafir kaydı varsa yenisi açılmaz, hesap o kayda bağlanır.
- `rooms.floor_number`: örnek veride oda numarasının ilk hanesine eşittir ama bu
  genel bir kural değildir. `room_number` zaten aday anahtar olduğu için
  `room_number → floor_number` bağımlılığı 3NF'e aykırı değildir.
- `operation_logs.details` (JSON): kaydın değişiklik anındaki görüntüsüdür; sorgu
  ve ilişki kurmak için değil, denetim geçmişi için tutulur.

## İndeks karşılaştırması

`sql/04_index_benchmark.sql`, proje verisine dokunmadan üç test tablosunu büyük
veriyle doldurur: 300.000 rezervasyon, 200.000 misafir ve 50.000 oda. Ardından
uygulamadaki dört sorguyu önce indekssiz, sonra şemadaki indekslerin aynısıyla
20'şer kez çalıştırıp ortalama süreleri karşılaştırır. Betiği 01-03 betiklerinden
sonra Workbench'te tek seferde çalıştırın. Sonuç tablosu ve `EXPLAIN` çıktıları
en sondadır.

| Sorgu | İndeks |
|---|---|
| Odanın tarih çakışması | `idx_reservations_room_dates (room_id, check_in_date, check_out_date)` |
| Günün girişleri | `idx_reservations_status_dates (status, check_in_date, check_out_date)` |
| E-postayla misafir bulma | `uq_guests_email (email)` |
| Oda numarasıyla oda bulma | `uq_rooms_room_number (room_number)` |

Ölçüm sonucu (MySQL 8.4, MySQL Workbench, 20 tekrarın ortalaması):

| Sorgu | İndekssiz (ms) | İndeksli (ms) | Kaç kat hızlı |
|---|---|---|---|
| Odanın tarih çakışması | 163,930 | 0,093 | ~1.760 |
| Günün girişleri | 136,028 | 0,016 | ~8.500 |
| E-postayla misafir bulma | 118,826 | 0,015 | ~7.900 |
| Oda numarasıyla oda bulma | 16,734 | 0,009 | ~1.860 |

![İndeks ölçüm sonucu](docs/img/indeks_sonuc.png)

`EXPLAIN` çıktısında indekssiz sorgular `type = ALL` ile tüm tabloyu tarar (yaklaşık
300.000 satır). İndeksli çakışma sorgusu `range` ile yaklaşık 450 satır, e-posta
araması ise `const` ile tek satır okur. Süreler donanıma göre değişir; oranlar
benzer kalır.

![Çakışma sorgusunun EXPLAIN çıktısı](docs/img/indeks_explain.png)
