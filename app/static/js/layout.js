/*
 * Sayfa çerçevesi: role göre menü, oturum bilgisi, sayfa erişim kontrolü
 * ve tüm sayfalarda kullanılan küçük arayüz yardımcıları (UI).
 */

const UI = (() => {
  const ESCAPES = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };

  // innerHTML ile basılan her kullanıcı verisi buradan geçer (XSS'e karşı).
  function esc(value) {
    return String(value ?? "").replace(/[&<>"']/g, (char) => ESCAPES[char]);
  }

  let toastTimer = null;
  function toast(message, kind = "info") {
    const element = document.getElementById("toast");
    element.textContent = message;
    element.className = `toast ${kind === "error" ? "error" : ""}`;
    element.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => {
      element.hidden = true;
    }, 4500);
  }

  function keyTag(roomNumber, muted = false) {
    return `<span class="key-tag${muted ? " muted-tag" : ""}" aria-label="Oda ${esc(roomNumber)}">${esc(roomNumber)}</span>`;
  }

  function badge(status, labels) {
    return `<span class="badge ${esc(status)}">${esc(labels[status] || status)}</span>`;
  }

  // Düğmeyi istek süresince kilitler; çift tıklamayla iki kez gönderimi önler.
  async function busy(button, task) {
    const label = button.textContent;
    button.disabled = true;
    button.textContent = "Lütfen bekleyin…";
    try {
      return await task();
    } finally {
      button.disabled = false;
      button.textContent = label;
    }
  }

  function showError(element, message) {
    element.textContent = message;
    element.hidden = !message;
  }

  return { esc, toast, keyTag, badge, busy, showError };
})();

const Layout = (() => {
  // Her rol için menü.
  const MENUS = {
    anonymous: [
      { href: "/", label: "Oda ara" },
      { href: "/giris", label: "Giriş yap" },
      { href: "/kayit", label: "Kayıt ol" },
    ],
    guest: [
      { href: "/", label: "Oda ara" },
      { href: "/rezervasyonlarim", label: "Rezervasyonlarım" },
    ],
    receptionist: [
      { href: "/resepsiyon", label: "Bugün" },
      { href: "/resepsiyon/odalar", label: "Odalar" },
      { href: "/resepsiyon/rezervasyon", label: "Yeni rezervasyon" },
      { href: "/", label: "Oda ara" },
    ],
    admin: [
      { href: "/yonetim/raporlar", label: "Raporlar" },
      { href: "/yonetim", label: "Yönetim" },
      { href: "/resepsiyon", label: "Bugün" },
      { href: "/resepsiyon/odalar", label: "Odalar" },
      { href: "/resepsiyon/rezervasyon", label: "Yeni rezervasyon" },
    ],
  };

  // Giriş sonrası her rolün varsayılan sayfası.
  const HOME = {
    guest: "/rezervasyonlarim",
    receptionist: "/resepsiyon",
    admin: "/yonetim/raporlar",
  };

  function homeFor(role) {
    return HOME[role] || "/";
  }

  function displayName(user) {
    if (user.guest) return `${user.guest.first_name} ${user.guest.last_name}`;
    if (user.staff) return `${user.staff.first_name} ${user.staff.last_name}`;
    return user.email;
  }

  function renderNav(session) {
    const role = session ? session.user.role : "anonymous";
    const nav = document.getElementById("main-nav");
    nav.innerHTML = (MENUS[role] || MENUS.anonymous)
      .map((item) => {
        const current = item.href === window.location.pathname ? ' aria-current="page"' : "";
        return `<a href="${item.href}"${current}>${UI.esc(item.label)}</a>`;
      })
      .join("");
  }

  function renderAccount(session) {
    const account = document.getElementById("account");
    if (!session) {
      account.innerHTML = "";
      return;
    }
    const { user } = session;
    account.innerHTML = `
      <span>${UI.esc(displayName(user))} <span class="role">(${UI.esc(Labels.role[user.role] || user.role)})</span></span>
      <button type="button" id="logout-button">Çıkış yap</button>`;
    document.getElementById("logout-button").addEventListener("click", () => {
      Api.clearSession();
      window.location.href = "/giris";
    });
  }

  // Sayfanın istediği rol yoksa yönlendirir. true dönerse sayfa açılabilir.
  function guard(session) {
    const required = (document.body.dataset.requiredRoles || "").split(" ").filter(Boolean);
    if (required.length === 0) return true;
    if (!session) {
      window.location.replace(Api.loginUrl());
      return false;
    }
    if (!required.includes(session.user.role)) {
      window.location.replace(homeFor(session.user.role));
      return false;
    }
    return true;
  }

  const session = Api.session();
  const allowed = guard(session);
  renderNav(session);
  renderAccount(session);

  return { session, allowed, homeFor, displayName };
})();
