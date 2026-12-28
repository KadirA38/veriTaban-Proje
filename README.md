# Kıyı Otel — Otel Rezervasyon ve Konaklama Yönetim Sistemi

Veritabanı Yönetim Sistemleri dersi projesi. Bir otelin rezervasyon, giriş/çıkış (check-in/check-out), ek hizmet, ödeme, temizlik ve raporlama işlerini yöneten web uygulaması. İş kurallarının önemli kısmı MySQL tarafında tetikleyici, saklı yordam, görünüm ve transaction olarak uygulanır. Flask uygulaması bunların üstünde katmanlı mimariyle bir REST API ve web arayüzü sunar.

## Özellikler

**Misafir**
- Tarih ve kişi sayısına göre boş oda arama, gece gece fiyat dökümü (sezon fiyatları dahil)
- Kayıt olma, giriş yapma, rezervasyon oluşturma ve iptal etme
- "Rezervasyonlarım" sayfası; rezervasyon onaylandığında e-posta bildirimi

**Resepsiyon**
- Günün girişleri, çıkışları ve otelde kalan misafirler
- Rezervasyon onaylama, check-in, konaklamaya ek hizmet ekleme, check-out ve ödeme
- Oda durumu ve temizlik kayıtları, misafir arama, resepsiyondan rezervasyon girme

**Yönetici**
- Oda tipi, oda, sezon fiyatı, ek hizmet ve personel yönetimi (CRUD)
- Personele resepsiyon/yönetici hesabı açma
- Aylık ve yıllık raporlar (doluluk, gelir, grafikler), işlem logları

**Veritabanı tarafında**
- Aynı odaya çakışan rezervasyon ve oda kapasitesini aşan kişi sayısı tetikleyicilerle reddedilir
- Check-in konaklama kaydını, check-out temizlik kaydını tetikleyiciyle oluşturur
- `sp_check_out` hesaplama, ödeme ve durum güncellemesini tek transaction içinde yapar; bir adım hata verirse hepsi geri alınır (ROLLBACK)
- Rezervasyon ve ödeme değişiklikleri `operation_logs` tablosuna yazılır
- İndeksli/indekssiz sorgu süresi karşılaştırması (`sql/04_index_benchmark.sql`)

Ayrıntılı veritabanı belgesi: [DATABASE.md](DATABASE.md)

## Kullanılan teknolojiler

- **Veritabanı:** MySQL 8 (InnoDB)
- **Backend:** Python 3, Flask 3, Flask-SQLAlchemy, PyMySQL
- **Kimlik doğrulama:** JWT (Flask-JWT-Extended), rol tabanlı yetkilendirme, scrypt şifre hash'i
- **E-posta:** Flask-Mail (SMTP)
- **Arayüz:** Jinja şablonları, HTML/CSS, JavaScript
- **Test:** unittest, Postman / newman

## Kurulum

Gerekenler: Python 3.10+, MySQL 8.0 veya üstü, isteğe bağlı olarak MySQL Workbench.

### 1. Projeyi indirin ve paketleri kurun

```powershell
git clone https://github.com/KadirA38/veriTaban-Proje.git
cd veriTaban-Proje
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 2. Veritabanını kurun

`sql` klasöründeki dosyaları MySQL Workbench'te (**File → Open...**, ardından **Run**) ya da `mysql` istemcisiyle **bu sırayla** çalıştırın:

1. `sql/01_schema.sql`: veritabanını (`hotel_management`) silip yeniden oluşturur, 13 tablo
2. `sql/02_routines.sql`: tetikleyiciler, saklı yordamlar, görünümler
3. `sql/03_seed.sql`: örnek veri (20 oda, 50 misafir, 200 geçmiş rezervasyon, demo hesaplar)

`01_schema.sql` veritabanını baştan kurduğu için üç dosya her zaman birlikte ve bu sırayla çalıştırılmalıdır. `sql/04_index_benchmark.sql` uygulama için gerekli değildir, yalnızca indeks ölçümü içindir.

### 3. Uygulama için MySQL kullanıcısı oluşturun

Uygulamanın `root` yerine kendi kullanıcısıyla bağlanması önerilir. Workbench'te `root` ile çalıştırın (şifreyi kendiniz belirleyin):

```sql
CREATE USER IF NOT EXISTS 'hotel_app'@'localhost' IDENTIFIED BY 'BurayaSifre';
GRANT ALL PRIVILEGES ON hotel_management.* TO 'hotel_app'@'localhost';
```

### 4. `.env` dosyasını hazırlayın

`.env.example` dosyasını `.env` adıyla kopyalayın ve doldurun:

- `SECRET_KEY`: en az 32 karakterlik rastgele bir değer. Üretmek için: `python -c "import secrets; print(secrets.token_hex(32))"`
- `DB_USER=hotel_app`, `DB_PASSWORD`: 3. adımda belirlediğiniz şifre
- `MAIL_*`: isteğe bağlı. Boş bırakılırsa e-posta gönderilmez, içeriği terminale yazılır. Gmail ile göndermek için `.env.example` içindeki açıklamaya bakın.

`.env` dosyası `.gitignore` içindedir ve repoya eklenmez.

### 5. Uygulamayı başlatın

```powershell
.\venv\Scripts\python.exe main.py
```

Tarayıcıda http://127.0.0.1:5000 adresini açın. Veritabanı bağlantısını kontrol etmek için: http://127.0.0.1:5000/api/health

## Demo hesaplar

| Rol | E-posta | Şifre |
|---|---|---|
| Yönetici | admin@otel.com | Admin123! |
| Resepsiyon | resepsiyon@otel.com | Resepsiyon123! |
| Misafir | misafir01@example.com | Misafir123! |
| Misafir | misafir02@example.com | Misafir123! |

## Sayfalar

| Adres | Sayfa | Erişim |
|---|---|---|
| `/` | Oda arama ve rezervasyon | Herkes |
| `/giris`, `/kayit` | Giriş ve kayıt | Herkes |
| `/rezervasyonlarim` | Misafirin rezervasyonları | Misafir |
| `/resepsiyon` | Günün girişleri ve çıkışları | Resepsiyon, yönetici |
| `/resepsiyon/rezervasyon` | Resepsiyondan rezervasyon girme | Resepsiyon, yönetici |
| `/resepsiyon/odalar` | Oda durumu ve temizlik | Resepsiyon, yönetici |
| `/resepsiyon/konaklama/<id>` | Konaklama detayı, ek hizmet, check-out | Resepsiyon, yönetici |
| `/yonetim` | Oda, fiyat, hizmet ve personel yönetimi | Yönetici |
| `/yonetim/raporlar` | Aylık/yıllık raporlar ve grafikler | Yönetici |

## API özeti

Korumalı uç noktalar `Authorization: Bearer <token>` başlığı ister. Token `POST /api/auth/login` ile alınır.

| Yöntem | Uç nokta | Açıklama |
|---|---|---|
| GET | `/api/health` | Uygulama ve veritabanı durumu |
| POST | `/api/auth/register`, `/api/auth/login` | Kayıt ve giriş |
| GET | `/api/auth/me` | Giriş yapan kullanıcı |
| GET | `/api/rooms/availability` | Boş oda arama (`check_in_date`, `check_out_date`, `guest_count`) |
| GET | `/api/room-types` | Oda tipleri |
| POST, GET | `/api/reservations` | Rezervasyon oluşturma, listeleme (personel) |
| GET | `/api/reservations/my`, `/api/reservations/<id>` | Kendi rezervasyonları, detay |
| POST | `/api/reservations/<id>/confirm`, `/cancel` | Onaylama, iptal |
| POST | `/api/reservations/<id>/check-in`, `/check-out` | Giriş ve çıkış (çıkışta ödeme) |
| GET, POST | `/api/stays/<id>`, `/api/stays/<id>/services` | Konaklama detayı, ek hizmet ekleme |
| GET | `/api/front-desk/today`, `/api/front-desk/rooms` | Günlük liste, oda durumu |
| GET, POST | `/api/front-desk/cleaning`, `.../<id>/complete` | Temizlik kayıtları |
| GET | `/api/guests` | Misafir arama |
| GET, POST, PUT, DELETE | `/api/admin/room-types`, `rooms`, `seasonal-prices`, `extra-services`, `staff` | Yönetim CRUD işlemleri |
| POST | `/api/admin/staff/<id>/account` | Personele hesap açma |
| GET | `/api/admin/reports/monthly`, `/yearly` | Raporlar |
| GET | `/api/admin/logs` | İşlem logları |

Veritabanı kuralına takılan istekler (çakışan rezervasyon, kapasite aşımı vb.) `409 Conflict` döner.

## Testler

**Birim testleri** (SQLite bellek veritabanıyla, MySQL gerekmez):

```powershell
.\venv\Scripts\python.exe -m unittest discover -s tests
```

**Postman:** `postman/KiyiOtel.postman_collection.json` dosyasını Postman'e içe aktarıp **Run collection** ile çalıştırın (61 istek, 112 kontrol). Uygulamanın çalışıyor ve veritabanının kurulu olması gerekir. Senaryoların listesi: [docs/TEST_SENARYOLARI.md](docs/TEST_SENARYOLARI.md)

## Proje yapısı

```
app/
  entities/       SQLAlchemy modelleri (tablolar)
  repositories/   Veritabanı erişimi; saklı yordam ve görünüm çağrıları
  services/       İş kuralları, transaction sınırı
  controllers/    API ve sayfa uç noktaları (Flask blueprint)
  templates/      HTML şablonları ve e-posta şablonları
  static/         CSS ve JavaScript
  utils/          Hata yönetimi, doğrulama, yetki kontrolü
sql/              Şema, rutinler, örnek veri, indeks ölçümü
postman/          Postman koleksiyonu
tests/            Birim testleri
docs/             Test senaryoları
config.py         Ayarlar (.env'den okunur)
main.py           Uygulamayı başlatır
```
