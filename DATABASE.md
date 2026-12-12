# Otel Yönetim Sistemi — Veritabanı

Veritabanı katmanı MySQL 8.0 ve InnoDB için hazırlanmıştır. Tarih aralıkları
`[giriş, çıkış)` olarak yorumlanır: bir misafirin çıkış günü aynı odada yeni bir
rezervasyonun giriş günü olabilir. Tablolar 3NF'e uygun olacak şekilde
normalleştirilmiştir; konaklama hizmetinin birim fiyatı, hizmet fiyatı daha sonra
değişse bile fatura geçmişini korumak için `stay_services.unit_price` alanında
işlem anında saklanır.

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
    ROOMS ||--o{ CLEANING_RECORDS : cleaned
    RESERVATIONS o|--o{ CLEANING_RECORDS : checkout_cleaning
    STAFF o|--o{ CLEANING_RECORDS : performs
    USERS o|--o{ OPERATION_LOGS : acts
```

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

Örnek ölçüm (MySQL 8.0, 20 tekrarın ortalaması):

| Sorgu | İndekssiz (ms) | İndeksli (ms) | Kat |
|---|---|---|---|
| Odanın tarih çakışması | 41,08 | 0,096 | ~430 |
| Günün girişleri | 33,50 | 0,016 | ~2.100 |
| E-postayla misafir bulma | 28,34 | 0,010 | ~2.800 |
| Oda numarasıyla oda bulma | 5,57 | 0,009 | ~620 |

`EXPLAIN` çıktısında indekssiz sorgular `type = ALL` ile tüm tabloyu tarar (yaklaşık
300.000 satır). İndeksli çakışma sorgusu `range` ile yaklaşık 450 satır, e-posta
araması ise `const` ile tek satır okur. Süreler donanıma göre değişir; oranlar
benzer kalır.
