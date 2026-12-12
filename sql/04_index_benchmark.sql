-- =====================================================================
-- İndeks performans karşılaştırması
--
-- Proje verisi (200 rezervasyon) fark ölçmek için çok küçüktür. Bu yüzden
-- gerçek tablolara dokunmadan, aynı sütun yapısında üç test tablosu
-- büyük veriyle doldurulur ve şemadaki indekslerin aynısıyla ölçüm yapılır:
--
--   benchmark_reservations : 300.000 rezervasyon  -> rezervasyon tarihleri
--   benchmark_guests       : 200.000 misafir      -> misafir e-postası
--   benchmark_rooms        :  50.000 oda          -> oda numarası
--
-- Her sorgu önce İNDEKSSİZ, sonra İNDEKSLİ olarak 20'şer kez çalıştırılır;
-- ortalama süre milisaniye olarak benchmark_results tablosuna yazılır.
-- Sonuç tablosu ve EXPLAIN çıktıları betiğin en sonundadır.
--
-- Çalıştırma: 01-03 betiklerinden sonra, MySQL Workbench'te tamamı tek seferde
-- (birkaç saniye ile bir dakika arası sürebilir).
-- =====================================================================

USE hotel_management;

SET SESSION cte_max_recursion_depth = 1000000;

DROP TABLE IF EXISTS benchmark_reservations;
DROP TABLE IF EXISTS benchmark_guests;
DROP TABLE IF EXISTS benchmark_rooms;
DROP TABLE IF EXISTS benchmark_results;
DROP PROCEDURE IF EXISTS sp_benchmark_query;

-- ---------------------------------------------------------------------
-- 1) Test tabloları: yalnızca birincil anahtar var, ikincil indeks yok
-- ---------------------------------------------------------------------
CREATE TABLE benchmark_reservations (
    reservation_id INT UNSIGNED NOT NULL AUTO_INCREMENT,
    room_id INT UNSIGNED NOT NULL,
    guest_id INT UNSIGNED NOT NULL,
    check_in_date DATE NOT NULL,
    check_out_date DATE NOT NULL,
    status VARCHAR(16) NOT NULL,
    PRIMARY KEY (reservation_id)
) ENGINE=InnoDB;

CREATE TABLE benchmark_guests (
    guest_id INT UNSIGNED NOT NULL AUTO_INCREMENT,
    first_name VARCHAR(100) NOT NULL,
    email VARCHAR(254) NOT NULL,
    PRIMARY KEY (guest_id)
) ENGINE=InnoDB;

CREATE TABLE benchmark_rooms (
    room_id INT UNSIGNED NOT NULL AUTO_INCREMENT,
    room_number VARCHAR(12) NOT NULL,
    floor_number SMALLINT NOT NULL,
    PRIMARY KEY (room_id)
) ENGINE=InnoDB;

CREATE TABLE benchmark_results (
    query_name VARCHAR(80) NOT NULL,
    index_state VARCHAR(12) NOT NULL,
    repeats INT NOT NULL,
    avg_ms DECIMAL(12, 3) NOT NULL,
    PRIMARY KEY (query_name, index_state)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 2) Veri üretimi
-- ---------------------------------------------------------------------
-- 500 oda x yaklaşık 600 rezervasyon; tarihler 2020-2029 arasına yayılır.
INSERT INTO benchmark_reservations (room_id, guest_id, check_in_date, check_out_date, status)
WITH RECURSIVE numbers (n) AS (
    SELECT 1 UNION ALL SELECT n + 1 FROM numbers WHERE n < 300000
)
SELECT
    1 + MOD(n * 7919, 500),
    1 + MOD(n * 104729, 200000),
    DATE_ADD('2020-01-01', INTERVAL MOD(n * 31, 3650) DAY),
    DATE_ADD(DATE_ADD('2020-01-01', INTERVAL MOD(n * 31, 3650) DAY), INTERVAL 1 + MOD(n, 6) DAY),
    ELT(1 + MOD(n, 5), 'pending', 'confirmed', 'checked_in', 'completed', 'cancelled')
FROM numbers;

INSERT INTO benchmark_guests (first_name, email)
WITH RECURSIVE numbers (n) AS (
    SELECT 1 UNION ALL SELECT n + 1 FROM numbers WHERE n < 200000
)
SELECT CONCAT('Misafir', n), CONCAT('misafir', LPAD(n, 6, '0'), '@example.com')
FROM numbers;

INSERT INTO benchmark_rooms (room_number, floor_number)
WITH RECURSIVE numbers (n) AS (
    SELECT 1 UNION ALL SELECT n + 1 FROM numbers WHERE n < 50000
)
SELECT CONCAT('R', LPAD(n, 6, '0')), 1 + FLOOR(n / 100)
FROM numbers;

-- ---------------------------------------------------------------------
-- 3) Ölçüm prosedürü: sorguyu N kez çalıştırır, ortalama süreyi yazar
-- ---------------------------------------------------------------------
DELIMITER //

CREATE PROCEDURE sp_benchmark_query(
    IN p_query_name VARCHAR(80),
    IN p_index_state VARCHAR(12),
    IN p_sql TEXT,
    IN p_repeats INT
)
BEGIN
    DECLARE v_i INT DEFAULT 0;
    DECLARE v_started DATETIME(6);

    -- Sorgu sonucu bir oturum değişkenine yazılır; ekrana satır basılmaz.
    SET @benchmark_sql = p_sql;
    PREPARE benchmark_statement FROM @benchmark_sql;

    -- Bir kez ısındırma çalıştırması (veri sayfaları belleğe alınsın)
    EXECUTE benchmark_statement;

    SET v_started = SYSDATE(6);
    WHILE v_i < p_repeats DO
        EXECUTE benchmark_statement;
        SET v_i = v_i + 1;
    END WHILE;

    INSERT INTO benchmark_results (query_name, index_state, repeats, avg_ms)
    VALUES (
        p_query_name,
        p_index_state,
        p_repeats,
        TIMESTAMPDIFF(MICROSECOND, v_started, SYSDATE(6)) / p_repeats / 1000
    );

    DEALLOCATE PREPARE benchmark_statement;
END//

DELIMITER ;

-- Ölçülen dört sorgu (uygulamadaki gerçek sorguların karşılıkları):
SET @q_overlap = "SELECT COUNT(*) INTO @benchmark_out FROM benchmark_reservations
    WHERE room_id = 137 AND status <> 'cancelled'
      AND check_in_date < '2027-06-10' AND check_out_date > '2027-06-03'";
SET @q_arrivals = "SELECT COUNT(*) INTO @benchmark_out FROM benchmark_reservations
    WHERE status = 'confirmed' AND check_in_date = '2027-06-05'";
SET @q_email = "SELECT guest_id INTO @benchmark_out FROM benchmark_guests
    WHERE email = 'misafir123456@example.com'";
SET @q_room = "SELECT room_id INTO @benchmark_out FROM benchmark_rooms
    WHERE room_number = 'R042170'";

-- ---------------------------------------------------------------------
-- 4) İNDEKSSİZ ölçüm (tam tablo taraması)
-- ---------------------------------------------------------------------
ANALYZE TABLE benchmark_reservations, benchmark_guests, benchmark_rooms;

CALL sp_benchmark_query('1. Odanın tarih çakışması', 'İndekssiz', @q_overlap, 20);
CALL sp_benchmark_query('2. Günün girişleri (durum + tarih)', 'İndekssiz', @q_arrivals, 20);
CALL sp_benchmark_query('3. E-postayla misafir bulma', 'İndekssiz', @q_email, 20);
CALL sp_benchmark_query('4. Oda numarasıyla oda bulma', 'İndekssiz', @q_room, 20);

-- ---------------------------------------------------------------------
-- 5) Şemadaki indekslerin aynısı eklenir (bkz. sql/01_schema.sql)
-- ---------------------------------------------------------------------
ALTER TABLE benchmark_reservations
    ADD INDEX idx_reservations_room_dates (room_id, check_in_date, check_out_date),
    ADD INDEX idx_reservations_status_dates (status, check_in_date, check_out_date);
ALTER TABLE benchmark_guests ADD UNIQUE INDEX uq_guests_email (email);
ALTER TABLE benchmark_rooms ADD UNIQUE INDEX uq_rooms_room_number (room_number);

ANALYZE TABLE benchmark_reservations, benchmark_guests, benchmark_rooms;

-- ---------------------------------------------------------------------
-- 6) İNDEKSLİ ölçüm
-- ---------------------------------------------------------------------
CALL sp_benchmark_query('1. Odanın tarih çakışması', 'İndeksli', @q_overlap, 20);
CALL sp_benchmark_query('2. Günün girişleri (durum + tarih)', 'İndeksli', @q_arrivals, 20);
CALL sp_benchmark_query('3. E-postayla misafir bulma', 'İndeksli', @q_email, 20);
CALL sp_benchmark_query('4. Oda numarasıyla oda bulma', 'İndeksli', @q_room, 20);

-- ---------------------------------------------------------------------
-- 7) SONUÇLAR
-- ---------------------------------------------------------------------
-- Karşılaştırma tablosu (rapora girecek tablo)
SELECT
    without_index.query_name AS sorgu,
    without_index.avg_ms AS indekssiz_ms,
    with_index.avg_ms AS indeksli_ms,
    ROUND(without_index.avg_ms / NULLIF(with_index.avg_ms, 0), 0) AS kac_kat_hizli
FROM benchmark_results AS without_index
JOIN benchmark_results AS with_index
    ON with_index.query_name = without_index.query_name
   AND with_index.index_state = 'İndeksli'
WHERE without_index.index_state = 'İndekssiz'
ORDER BY without_index.query_name;

-- Sorgu planları: "type = ALL" tam tablo taraması, "rows" incelenen satır sayısıdır.
EXPLAIN SELECT COUNT(*) FROM benchmark_reservations IGNORE INDEX (idx_reservations_room_dates, idx_reservations_status_dates)
WHERE room_id = 137 AND status <> 'cancelled' AND check_in_date < '2027-06-10' AND check_out_date > '2027-06-03';

EXPLAIN SELECT COUNT(*) FROM benchmark_reservations
WHERE room_id = 137 AND status <> 'cancelled' AND check_in_date < '2027-06-10' AND check_out_date > '2027-06-03';

EXPLAIN SELECT guest_id FROM benchmark_guests IGNORE INDEX (uq_guests_email)
WHERE email = 'misafir123456@example.com';

EXPLAIN SELECT guest_id FROM benchmark_guests
WHERE email = 'misafir123456@example.com';

-- İsteğe bağlı temizlik (raporu aldıktan sonra):
-- DROP TABLE benchmark_reservations, benchmark_guests, benchmark_rooms, benchmark_results;
-- DROP PROCEDURE sp_benchmark_query;
