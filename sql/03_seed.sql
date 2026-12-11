USE hotel_management;

-- Türkçe karakterlerin hangi istemciyle yüklenirse yüklensin doğru kaydedilmesi için.
SET NAMES utf8mb4;

-- =====================================================================
-- Örnek veri
--   * 5 oda tipi, 20 oda, sezona göre değişen gecelik fiyatlar
--   * 50 misafir, 6 ek hizmet, 5 personel, 4 kullanıcı (her rolden)
--   * 200 geçmiş rezervasyon (182 tamamlandı + 18 iptal), konaklama,
--     ek hizmet kullanımı, ödeme ve temizlik kayıtları
--   * 10 güncel/ileri tarihli demo rezervasyonu (bugünün giriş/çıkışları,
--     odada kalan misafirler, onay bekleyen, iptal edilmiş vb.)
-- Tarihler CURRENT_DATE'e göre üretilir; betik hangi gün çalıştırılırsa
-- çalıştırılsın "bugün" listeleri dolu gelir.
--
-- Demo kullanıcıları (şifreler werkzeug ile hash'lenmiştir):
--   admin@otel.com         / Admin123!       (yönetici)
--   resepsiyon@otel.com    / Resepsiyon123!  (resepsiyon)
--   misafir01@example.com  / Misafir123!     (misafir)
--   misafir02@example.com  / Misafir123!     (misafir)
-- =====================================================================

-- ---------------------------------------------------------------------
-- Oda tipleri ve odalar
-- ---------------------------------------------------------------------
INSERT INTO room_types (type_name, description, capacity, base_price) VALUES
    ('Standart',    'Çift kişilik standart oda.',          2, 1000.00),
    ('Deluxe',      'Deniz manzaralı geniş oda.',          2, 1500.00),
    ('Suit',        'Oturma alanlı suit oda.',             4, 2500.00),
    ('Tek Kişilik', 'Tek kişilik ekonomik oda.',           1,  800.00),
    ('Aile',        'İki yatak odalı aile odası.',         5, 2000.00);

-- 101-110 (1. kat) ve 201-210 (2. kat); oda tipleri sırayla dağıtılır.
INSERT INTO rooms (room_number, room_type_id, floor_number)
WITH RECURSIVE room_numbers (n) AS (
    SELECT 1
    UNION ALL
    SELECT n + 1 FROM room_numbers WHERE n < 20
)
SELECT
    CONCAT(FLOOR((n - 1) / 10) + 1, LPAD(MOD(n - 1, 10) + 1, 2, '0')),
    MOD(n - 1, 5) + 1,
    FLOOR((n - 1) / 10) + 1
FROM room_numbers;

-- ---------------------------------------------------------------------
-- Sezon fiyatları: temel fiyattan türetilir. Aralıklar [başlangıç, bitiş).
-- Yaz sezonu %50, yılbaşı %30 zamlıdır.
-- ---------------------------------------------------------------------
INSERT INTO seasonal_prices (room_type_id, season_name, valid_from, valid_to, nightly_rate)
SELECT room_type_id, 'Normal Sezon 2020-2026', '2020-01-01', '2026-06-01', base_price
FROM room_types;

INSERT INTO seasonal_prices (room_type_id, season_name, valid_from, valid_to, nightly_rate)
SELECT room_type_id, 'Yaz 2026', '2026-06-01', '2026-09-01', ROUND(base_price * 1.5, 2)
FROM room_types;

INSERT INTO seasonal_prices (room_type_id, season_name, valid_from, valid_to, nightly_rate)
SELECT room_type_id, 'Normal Sezon Sonbahar 2026', '2026-09-01', '2026-12-25', base_price
FROM room_types;

INSERT INTO seasonal_prices (room_type_id, season_name, valid_from, valid_to, nightly_rate)
SELECT room_type_id, 'Yılbaşı 2027', '2026-12-25', '2027-01-05', ROUND(base_price * 1.3, 2)
FROM room_types;

INSERT INTO seasonal_prices (room_type_id, season_name, valid_from, valid_to, nightly_rate)
SELECT room_type_id, 'Normal Sezon Kış-Bahar 2027', '2027-01-05', '2027-06-01', base_price
FROM room_types;

INSERT INTO seasonal_prices (room_type_id, season_name, valid_from, valid_to, nightly_rate)
SELECT room_type_id, 'Yaz 2027', '2027-06-01', '2027-09-01', ROUND(base_price * 1.5, 2)
FROM room_types;

INSERT INTO seasonal_prices (room_type_id, season_name, valid_from, valid_to, nightly_rate)
SELECT room_type_id, 'Normal Sezon 2027-2035', '2027-09-01', '2035-01-01', base_price
FROM room_types;

-- ---------------------------------------------------------------------
-- Misafirler: her 10. misafir yabancı (pasaport no), diğerleri TC kimlik no.
-- ---------------------------------------------------------------------
INSERT INTO guests (first_name, last_name, identity_number, email, phone, date_of_birth)
WITH RECURSIVE guest_numbers (n) AS (
    SELECT 1
    UNION ALL
    SELECT n + 1 FROM guest_numbers WHERE n < 50
)
SELECT
    ELT(MOD(n - 1, 20) + 1,
        'Ahmet', 'Mehmet', 'Ayşe', 'Fatma', 'Mustafa', 'Zeynep', 'Emre',
        'Elif', 'Burak', 'Merve', 'Can', 'Selin', 'Murat', 'Esra', 'Kerem',
        'Deniz', 'Oğuz', 'Gizem', 'Serkan', 'İrem'),
    ELT(MOD(n * 7 - 1, 25) + 1,
        'Yılmaz', 'Kaya', 'Demir', 'Şahin', 'Çelik', 'Yıldız', 'Yıldırım',
        'Öztürk', 'Aydın', 'Özdemir', 'Arslan', 'Doğan', 'Kılıç', 'Aslan',
        'Çetin', 'Kara', 'Koç', 'Kurt', 'Özkan', 'Şimşek', 'Polat', 'Erdem',
        'Korkmaz', 'Aksoy', 'Bulut'),
    IF(MOD(n, 10) = 0,
       CONCAT('U', LPAD(n * 7919, 8, '0')),
       CONCAT('1', LPAD(MOD(n * 1234567, 10000000000), 10, '0'))),
    CONCAT('misafir', LPAD(n, 2, '0'), '@example.com'),
    CONCAT('+9055500', LPAD(n, 4, '0')),
    DATE_SUB('2004-06-15', INTERVAL n * 211 DAY)
FROM guest_numbers;

-- ---------------------------------------------------------------------
-- Ek hizmetler
-- ---------------------------------------------------------------------
INSERT INTO extra_services (service_name, description, unit_price) VALUES
    ('Kahvaltı',             'Kişi başı açık büfe kahvaltı.',     250.00),
    ('Spa',                  'Tek seanslık spa ve masaj.',        900.00),
    ('Otopark',              'Günlük kapalı otopark.',            150.00),
    ('Oda Servisi',          'Odaya yemek servisi.',              400.00),
    ('Çamaşırhane',          'Çamaşır yıkama ve ütü.',            180.00),
    ('Havaalanı Transferi',  'Tek yön havaalanı transferi.',      700.00);

-- ---------------------------------------------------------------------
-- Kullanıcılar ve personel
-- ---------------------------------------------------------------------
INSERT INTO users (user_id, guest_id, email, password_hash, role) VALUES
    (1, NULL, 'admin@otel.com',
     'scrypt:32768:8:1$s2CJ8CVIM6L9YyzW$3e12824ef63ca9413ccb325dd5fefb9db69f872399e83c0f2cf5bbcd1c7861dbd7937901fc3f02c696ac164a099473073013b5ffc427c9d2afeb1b9377c58021',
     'admin'),
    (2, NULL, 'resepsiyon@otel.com',
     'scrypt:32768:8:1$T3U28IxSbs4OzXL1$e140e8c45f771695d333efb89312f803273b2367b47dc9375aa00c9058af42f013a6b985f0b285f26cc0c00a092a587956d05340069edf9f31783b2f8147b197',
     'receptionist'),
    (3, 1, 'misafir01@example.com',
     'scrypt:32768:8:1$M2KubLML5R0FNFIM$64246392d0a9925b454490b8e528821b3d0b73a8249e74e0ee3744e46facbedfbdbc42704133dfd833ad8c16d7c620fa1e17014236e1d0a6981da1b66e24d53a',
     'guest'),
    (4, 2, 'misafir02@example.com',
     'scrypt:32768:8:1$M2KubLML5R0FNFIM$64246392d0a9925b454490b8e528821b3d0b73a8249e74e0ee3744e46facbedfbdbc42704133dfd833ad8c16d7c620fa1e17014236e1d0a6981da1b66e24d53a',
     'guest');

INSERT INTO staff (staff_id, user_id, first_name, last_name, job_title, hired_at) VALUES
    (1, 2,    'Ali',   'Yılmaz',  'receptionist', '2023-03-01'),
    (2, NULL, 'Hülya', 'Kaya',    'receptionist', '2024-05-15'),
    (3, NULL, 'Hasan', 'Çelik',   'housekeeping', '2022-09-01'),
    (4, NULL, 'Sevgi', 'Arslan',  'housekeeping', '2024-01-10'),
    (5, 1,    'Kemal', 'Öztürk',  'manager',      '2020-01-02');

-- ---------------------------------------------------------------------
-- 200 geçmiş rezervasyon: 10 dönem x 20 oda. Dönemler 30 gün arayla
-- son 10 aya yayılır (her ay için aylık rapor verisi olsun diye). Her 11. kayıt iptal.
-- Aynı dönemde her oda bir kez kullanıldığı için çakışma yoktur.
-- ---------------------------------------------------------------------
-- Kişi sayısı 1-3 arasında dağıtılır ve oda kapasitesini aşmaz. Kapasite için
-- rooms/room_types tablolarına bakmak gerekir; ancak rezervasyon tetikleyicisi oda
-- satırını kilitlediğinden (FOR UPDATE) aynı INSERT içinde rooms okunamaz (hata 1442).
-- Bu yüzden satırlar önce geçici bir tabloda hazırlanır.
CREATE TEMPORARY TABLE seed_reservations AS
WITH RECURSIVE reservation_numbers (n) AS (
    SELECT 1
    UNION ALL
    SELECT n + 1 FROM reservation_numbers WHERE n < 200
)
SELECT
    n,
    MOD(n - 1, 50) + 1 AS guest_id,
    r.room_id,
    DATE_SUB(CURRENT_DATE, INTERVAL (300 - FLOOR((n - 1) / 20) * 30) DAY) AS check_in_date,
    DATE_ADD(
        DATE_SUB(CURRENT_DATE, INTERVAL (300 - FLOOR((n - 1) / 20) * 30) DAY),
        INTERVAL (1 + MOD(n, 4)) DAY
    ) AS check_out_date,
    LEAST(1 + MOD(n, 3), rt.capacity) AS guest_count,
    IF(MOD(n, 11) = 0, 'cancelled', 'completed') AS status
FROM reservation_numbers
JOIN rooms AS r ON r.room_id = MOD(n - 1, 20) + 1
JOIN room_types AS rt ON rt.room_type_id = r.room_type_id;

INSERT INTO reservations (guest_id, room_id, check_in_date, check_out_date, guest_count, status)
SELECT guest_id, room_id, check_in_date, check_out_date, guest_count, status
FROM seed_reservations
ORDER BY n;

DROP TEMPORARY TABLE seed_reservations;

-- Tamamlanan rezervasyonların konaklamaları (tutar aşağıda hesaplanır).
-- Giriş öğleden sonra, çıkış öğleden önce yapılmış gibi saatlerle kaydedilir.
INSERT INTO stays (
    reservation_id, checked_in_by_staff_id, checked_out_by_staff_id,
    actual_check_in, actual_check_out, status, total_amount
)
SELECT
    reservation_id,
    1 + MOD(reservation_id, 2),
    2 - MOD(reservation_id, 2),
    TIMESTAMP(check_in_date, MAKETIME(13 + MOD(reservation_id, 5), MOD(reservation_id * 7, 60), 0)),
    TIMESTAMP(check_out_date, MAKETIME(9 + MOD(reservation_id, 3), MOD(reservation_id * 11, 60), 0)),
    'completed',
    0.00
FROM reservations
WHERE status = 'completed';

-- Konaklamalarda alınan ek hizmetler.
INSERT INTO stay_services (stay_id, service_id, quantity, unit_price, added_by_staff_id, added_at)
SELECT st.stay_id, es.service_id,
       DATEDIFF(st.actual_check_out, st.actual_check_in),
       es.unit_price, 1, TIMESTAMP(DATE(st.actual_check_in), '09:00:00')
FROM stays AS st
JOIN extra_services AS es ON es.service_name = 'Kahvaltı'
WHERE MOD(st.stay_id, 3) = 0;

INSERT INTO stay_services (stay_id, service_id, quantity, unit_price, added_by_staff_id, added_at)
SELECT st.stay_id, es.service_id, 1, es.unit_price, 2,
       TIMESTAMP(DATE(st.actual_check_in), '16:00:00')
FROM stays AS st
JOIN extra_services AS es ON es.service_name = 'Spa'
WHERE MOD(st.stay_id, 5) = 0;

INSERT INTO stay_services (stay_id, service_id, quantity, unit_price, added_by_staff_id, added_at)
SELECT st.stay_id, es.service_id,
       DATEDIFF(st.actual_check_out, st.actual_check_in),
       es.unit_price, 1, TIMESTAMP(DATE(st.actual_check_in), '14:00:00')
FROM stays AS st
JOIN extra_services AS es ON es.service_name = 'Otopark'
WHERE MOD(st.stay_id, 4) = 0;

INSERT INTO stay_services (stay_id, service_id, quantity, unit_price, added_by_staff_id, added_at)
SELECT st.stay_id, es.service_id, 1, es.unit_price, 2,
       TIMESTAMP(DATE(st.actual_check_in), '21:00:00')
FROM stays AS st
JOIN extra_services AS es ON es.service_name = 'Oda Servisi'
WHERE MOD(st.stay_id, 7) = 0;

-- Konaklama toplamı = her gecenin kendi sezon fiyatı + ek hizmetler.
-- (sp_calculate_stay_total ile aynı mantık; geceler 0..13 sayı tablosuyla açılır.)
UPDATE stays AS st
JOIN (
    SELECT st2.stay_id, SUM(sp.nightly_rate) AS room_total
    FROM stays AS st2
    JOIN reservations AS res ON res.reservation_id = st2.reservation_id
    JOIN rooms AS r ON r.room_id = res.room_id
    JOIN (
        SELECT 0 AS k UNION ALL SELECT 1 UNION ALL SELECT 2 UNION ALL SELECT 3
        UNION ALL SELECT 4 UNION ALL SELECT 5 UNION ALL SELECT 6 UNION ALL SELECT 7
        UNION ALL SELECT 8 UNION ALL SELECT 9 UNION ALL SELECT 10
        UNION ALL SELECT 11 UNION ALL SELECT 12 UNION ALL SELECT 13
    ) AS nights ON nights.k < DATEDIFF(st2.actual_check_out, st2.actual_check_in)
    JOIN seasonal_prices AS sp
        ON sp.room_type_id = r.room_type_id
       AND DATE_ADD(DATE(st2.actual_check_in), INTERVAL nights.k DAY) >= sp.valid_from
       AND DATE_ADD(DATE(st2.actual_check_in), INTERVAL nights.k DAY) < sp.valid_to
    WHERE st2.status = 'completed'
    GROUP BY st2.stay_id
) AS room_totals ON room_totals.stay_id = st.stay_id
LEFT JOIN (
    SELECT stay_id, SUM(quantity * unit_price) AS service_total
    FROM stay_services
    GROUP BY stay_id
) AS service_totals ON service_totals.stay_id = st.stay_id
SET st.total_amount = room_totals.room_total + COALESCE(service_totals.service_total, 0);

INSERT INTO payments (stay_id, amount, payment_method, payment_status, paid_at)
SELECT
    stay_id,
    total_amount,
    IF(MOD(stay_id, 2) = 0, 'card', 'cash'),
    'paid',
    actual_check_out
FROM stays
WHERE status = 'completed';

-- Her çıkıştan sonra yapılmış temizlik.
INSERT INTO cleaning_records (
    room_id, reservation_id, staff_id, status, started_at, completed_at
)
SELECT
    res.room_id,
    res.reservation_id,
    3 + MOD(res.reservation_id, 2),
    'completed',
    TIMESTAMP(res.check_out_date, '12:00:00'),
    TIMESTAMP(res.check_out_date, '12:45:00')
FROM reservations AS res
WHERE res.status = 'completed';

-- ---------------------------------------------------------------------
-- Güncel demo rezervasyonları (bugüne göre)
--   oda 101: bugün çıkış yapacak misafir (check-out demosu)
--   oda 102, 201: şu an otelde kalan misafirler
--   oda 103, 104: bugün giriş yapacak, onaylı (check-in demosu)
--   oda 105: onay bekleyen (pending)
--   oda 106: yılbaşı sezonuna taşan rezervasyon (sezon fiyatı demosu)
--   oda 107: iptal edilmiş
--   oda 101: +7..+9 gün onaylı (çakışma denemesi için hedef)
--   oda 202: ileri tarihli onaylı
-- ---------------------------------------------------------------------
INSERT INTO reservations (
    guest_id, room_id, created_by_user_id, check_in_date, check_out_date, guest_count, status
) VALUES
    (3, 1,  NULL, DATE_SUB(CURRENT_DATE, INTERVAL 2 DAY), CURRENT_DATE, 2, 'checked_in'),
    (4, 2,  NULL, DATE_SUB(CURRENT_DATE, INTERVAL 1 DAY), DATE_ADD(CURRENT_DATE, INTERVAL 2 DAY), 2, 'checked_in'),
    (5, 11, NULL, DATE_SUB(CURRENT_DATE, INTERVAL 3 DAY), DATE_ADD(CURRENT_DATE, INTERVAL 1 DAY), 1, 'checked_in'),
    (6, 3,  NULL, CURRENT_DATE, DATE_ADD(CURRENT_DATE, INTERVAL 3 DAY), 3, 'confirmed'),
    (7, 4,  NULL, CURRENT_DATE, DATE_ADD(CURRENT_DATE, INTERVAL 1 DAY), 1, 'confirmed'),
    (1, 5,  3,    DATE_ADD(CURRENT_DATE, INTERVAL 5 DAY),  DATE_ADD(CURRENT_DATE, INTERVAL 8 DAY),  4, 'pending'),
    (1, 6,  3,    DATE_ADD(CURRENT_DATE, INTERVAL 16 DAY), DATE_ADD(CURRENT_DATE, INTERVAL 20 DAY), 2, 'confirmed'),
    (2, 7,  4,    DATE_ADD(CURRENT_DATE, INTERVAL 3 DAY),  DATE_ADD(CURRENT_DATE, INTERVAL 6 DAY),  2, 'cancelled'),
    (2, 1,  4,    DATE_ADD(CURRENT_DATE, INTERVAL 7 DAY),  DATE_ADD(CURRENT_DATE, INTERVAL 9 DAY),  2, 'confirmed'),
    (8, 12, NULL, DATE_ADD(CURRENT_DATE, INTERVAL 2 DAY),  DATE_ADD(CURRENT_DATE, INTERVAL 4 DAY),  2, 'confirmed');

-- Otelde kalan misafirlerin açık konaklamaları.
INSERT INTO stays (reservation_id, checked_in_by_staff_id, actual_check_in, status)
SELECT reservation_id, 1, TIMESTAMP(check_in_date, '15:10:00'), 'active'
FROM reservations
WHERE status = 'checked_in';

INSERT INTO stay_services (stay_id, service_id, quantity, unit_price, added_by_staff_id, added_at)
SELECT st.stay_id, es.service_id, x.quantity, es.unit_price, 1,
       TIMESTAMP(DATE(st.actual_check_in), '10:00:00')
FROM stays AS st
JOIN reservations AS res ON res.reservation_id = st.reservation_id
JOIN rooms AS r ON r.room_id = res.room_id
JOIN (
    SELECT '101' AS room_number, 'Kahvaltı' AS service_name, 2 AS quantity
    UNION ALL SELECT '101', 'Oda Servisi', 1
    UNION ALL SELECT '102', 'Otopark', 1
) AS x ON x.room_number = r.room_number
JOIN extra_services AS es ON es.service_name = x.service_name
WHERE st.status = 'active';

-- ---------------------------------------------------------------------
-- Güncel oda durumları
-- ---------------------------------------------------------------------
UPDATE rooms
SET room_status = 'occupied'
WHERE room_id IN (
    SELECT room_id FROM (
        SELECT room_id FROM reservations WHERE status = 'checked_in'
    ) AS active_rooms
);

-- 203: temizlik bekliyor, 210: bakımda.
UPDATE rooms SET room_status = 'cleaning'    WHERE room_number = '203';
UPDATE rooms SET room_status = 'maintenance' WHERE room_number = '210';

INSERT INTO cleaning_records (room_id, staff_id, status, notes)
SELECT room_id, 4, 'pending', 'Erken giriş talebi öncesi temizlik.'
FROM rooms
WHERE room_number = '203';
