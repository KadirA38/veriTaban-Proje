/*
 * API istemcisi ve biçimlendirme yardımcıları.
 *
 * Giriş yapınca alınan JWT tarayıcıda (localStorage) saklanır ve her isteğe
 * "Authorization: Bearer <token>" başlığı olarak eklenir. Yetki kontrolünün
 * asıl yeri sunucudaki API'dir; arayüz yalnızca doğru ekranı göstermeye çalışır.
 */

const Api = (() => {
  const TOKEN_KEY = "kiyiotel.token";
  const USER_KEY = "kiyiotel.user";

  // API İngilizce hata mesajı döner; sık görülenler Türkçeye çevrilir.
  const MESSAGES = {
    "Invalid e-mail or password.": "E-posta veya şifre hatalı.",
    "This account is disabled.": "Bu hesap devre dışı bırakılmış.",
    "An account with this e-mail already exists.": "Bu e-posta ile kayıtlı bir hesap zaten var.",
    "Room is not available for the selected dates.": "Bu oda seçtiğiniz tarihlerde dolu.",
    "The room is already reserved for part of this date range.":
      "Bu oda seçtiğiniz tarih aralığının bir kısmında dolu.",
    "check_out_date must be after check_in_date.": "Çıkış tarihi giriş tarihinden sonra olmalı.",
    "password must be at least 8 characters.": "Şifre en az 8 karakter olmalı.",
    "A record with the same unique value already exists.":
      "Bu bilgilerle kayıtlı başka bir kayıt var (ör. aynı kimlik numarası).",
    "Authentication required. Send 'Authorization: Bearer <token>'.":
      "Bu işlem için giriş yapmalısınız.",
    "Token has expired. Please log in again.": "Oturumunuzun süresi doldu. Lütfen tekrar giriş yapın.",
    "You do not have permission to perform this action.": "Bu işlem için yetkiniz yok.",
    "Guests can only book for themselves; omit guest_id and guest.":
      "Misafir hesabıyla yalnızca kendi adınıza rezervasyon yapabilirsiniz.",
    "The database could not complete the request.":
      "Veritabanı isteği tamamlayamadı. Biraz sonra tekrar deneyin.",

    // Resepsiyon işlemleri (bir kısmı veritabanı tetikleyici/prosedürlerinden gelir)
    "Only pending reservations can be confirmed.": "Yalnızca onay bekleyen rezervasyonlar onaylanabilir.",
    "Only confirmed reservations can be checked in.": "Yalnızca onaylanmış rezervasyonlara giriş yapılabilir.",
    "Check-in is only possible between the reservation's check-in and check-out dates.":
      "Giriş yalnızca rezervasyonun giriş ve çıkış tarihleri arasında yapılabilir.",
    "Only checked-in reservations can be checked out.": "Yalnızca konaklayan misafirin çıkışı yapılabilir.",
    "Only an active checked-in reservation can be checked out.":
      "Yalnızca konaklayan misafirin çıkışı yapılabilir.",
    "No active stay exists for this reservation.": "Bu rezervasyon için açık bir konaklama yok.",
    "A seasonal room rate is missing for one or more stay nights.":
      "Konaklamanın bazı geceleri için sezon fiyatı tanımlı değil. İşlem geri alındı; önce sezon fiyatını ekleyin.",
    "Services can only be added to an active stay.": "Ek hizmet yalnızca devam eden konaklamaya eklenebilir.",
    "Extra service not found.": "Ek hizmet bulunamadı.",
    "Cancelled and completed reservations cannot be reopened.":
      "İptal edilmiş veya tamamlanmış rezervasyon yeniden açılamaz.",
    "This cleaning record is already completed.": "Bu temizlik zaten tamamlanmış.",
    "Reservation not found.": "Rezervasyon bulunamadı.",
    "Stay not found.": "Konaklama bulunamadı.",
    "Guest not found.": "Misafir bulunamadı.",
    "Room not found.": "Oda bulunamadı.",
    "Guest count exceeds the room capacity.": "Kişi sayısı bu odanın kapasitesini aşıyor.",

    // Yönetim ekranları
    "Season price date ranges cannot overlap for a room type.":
      "Bu oda tipi için seçilen tarihlerde başka bir sezon fiyatı var.",
    "Season price end date must be after its start date.":
      "Sezon bitiş tarihi başlangıç tarihinden sonra olmalı.",
    "A value violates a database check constraint.":
      "Girilen değerlerden biri kurallara uymuyor (ör. bitiş tarihi başlangıçtan önce).",
    "The record is in use by other records and cannot be deleted.":
      "Bu kayıt başka kayıtlarda kullanıldığı için silinemez.",
    "A referenced record does not exist.": "Seçilen bağlantılı kayıt bulunamadı.",
    "Housekeeping staff do not need a login account.": "Kat görevlilerine giriş hesabı açılmaz.",
    "This staff member already has an account.": "Bu personelin zaten bir hesabı var.",
    "Send at least one field to update.": "Güncellemek için en az bir alanı değiştirin.",
  };

  class ApiError extends Error {
    constructor(message, status) {
      super(message);
      this.status = status;
    }
  }

  // localStorage bazı tarayıcı modlarında hata fırlatabilir; uygulama yine çalışmalı.
  const memory = {};
  function read(key) {
    try {
      return window.localStorage.getItem(key);
    } catch (error) {
      return memory[key] ?? null;
    }
  }
  function write(key, value) {
    try {
      if (value === null) window.localStorage.removeItem(key);
      else window.localStorage.setItem(key, value);
    } catch (error) {
      if (value === null) delete memory[key];
      else memory[key] = value;
    }
  }

  function session() {
    const token = read(TOKEN_KEY);
    let user = null;
    try {
      user = JSON.parse(read(USER_KEY) || "null");
    } catch (error) {
      user = null;
    }
    return token && user ? { token, user } : null;
  }

  function saveSession(authResponse) {
    write(TOKEN_KEY, authResponse.access_token);
    write(USER_KEY, JSON.stringify(authResponse.user));
  }

  function clearSession() {
    write(TOKEN_KEY, null);
    write(USER_KEY, null);
  }

  function translate(message) {
    if (!message) return "Beklenmeyen bir hata oluştu.";
    return MESSAGES[message] || message;
  }

  function loginUrl() {
    const next = window.location.pathname + window.location.search;
    return `/giris?next=${encodeURIComponent(next)}`;
  }

  async function request(method, path, body) {
    const current = session();
    const headers = { Accept: "application/json" };
    if (body !== undefined) headers["Content-Type"] = "application/json";
    if (current) headers.Authorization = `Bearer ${current.token}`;

    let response;
    try {
      response = await fetch(`/api${path}`, {
        method,
        headers,
        body: body === undefined ? undefined : JSON.stringify(body),
      });
    } catch (error) {
      throw new ApiError("Sunucuya ulaşılamadı. Uygulamanın çalıştığından emin olun.", 0);
    }

    // Süresi dolmuş/geçersiz oturum: temizle ve giriş sayfasına gönder.
    if (response.status === 401 && current) {
      clearSession();
      window.location.href = loginUrl();
      throw new ApiError(translate("Token has expired. Please log in again."), 401);
    }

    const data = response.status === 204 ? null : await response.json().catch(() => null);
    if (!response.ok) {
      throw new ApiError(translate(data && data.error), response.status);
    }
    return data;
  }

  return {
    ApiError,
    session,
    saveSession,
    clearSession,
    loginUrl,
    get: (path) => request("GET", path),
    post: (path, body = {}) => request("POST", path, body),
    put: (path, body) => request("PUT", path, body),
    del: (path) => request("DELETE", path),
  };
})();

const Fmt = (() => {
  const money = new Intl.NumberFormat("tr-TR", {
    style: "currency",
    currency: "TRY",
    minimumFractionDigits: 0,
    maximumFractionDigits: 2,
  });

  // "2026-12-07" yerel tarih olarak okunur (UTC kaymasını önlemek için).
  function parseDate(value) {
    const [year, month, day] = value.slice(0, 10).split("-").map(Number);
    return new Date(year, month - 1, day);
  }

  function toIso(date) {
    const pad = (n) => String(n).padStart(2, "0");
    return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
  }

  return {
    money: (value) => (value === null || value === undefined ? "-" : money.format(value)),
    date: (value) =>
      value
        ? parseDate(value).toLocaleDateString("tr-TR", {
            day: "numeric",
            month: "long",
            year: "numeric",
          })
        : "-",
    shortDate: (value) =>
      value
        ? parseDate(value).toLocaleDateString("tr-TR", { day: "numeric", month: "short" })
        : "-",
    dateTime: (value) =>
      value
        ? new Date(value).toLocaleString("tr-TR", {
            day: "numeric",
            month: "short",
            year: "numeric",
            hour: "2-digit",
            minute: "2-digit",
          })
        : "-",
    nights: (count) => `${count} gece`,
    parseDate,
    toIso,
    today: () => toIso(new Date()),
    addDays: (iso, days) => {
      const date = parseDate(iso);
      date.setDate(date.getDate() + days);
      return toIso(date);
    },
  };
})();

// Rezervasyon onayından dönen e-posta bildirimi sonucunu kullanıcı mesajına çevirir.
function notificationMessage(notification) {
  if (!notification) return "";
  if (notification.sent) return `Misafire onay e-postası gönderildi (${notification.to}).`;
  if (notification.mode === "log") {
    return "E-posta ayarı yapılmadığı için onay e-postası gönderilmedi, içeriği sunucu loguna yazıldı.";
  }
  return "Onay e-postası gönderilemedi; rezervasyon yine de onaylandı.";
}

const Labels = {
  reservation: {
    pending: "Onay bekliyor",
    confirmed: "Onaylandı",
    checked_in: "Konaklıyor",
    completed: "Tamamlandı",
    cancelled: "İptal edildi",
  },
  room: {
    available: "Boş",
    occupied: "Dolu",
    cleaning: "Temizlikte",
    maintenance: "Bakımda",
  },
  payment: {
    cash: "Nakit",
    card: "Kredi kartı",
    transfer: "Havale",
  },
  role: {
    guest: "Misafir",
    receptionist: "Resepsiyon",
    admin: "Yönetici",
  },
};
