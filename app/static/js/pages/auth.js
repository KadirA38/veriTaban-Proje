/* Giriş ve kayıt sayfaları. */

(() => {
  // Yalnızca site içi adreslere geri dönülür (başka siteye yönlendirme açığını önler).
  function nextUrl(role) {
    const next = new URLSearchParams(window.location.search).get("next");
    if (next && next.startsWith("/") && !next.startsWith("//")) return next;
    return Layout.homeFor(role);
  }

  // Zaten giriş yapılmışsa formu göstermeye gerek yok.
  if (Layout.session) {
    window.location.replace(nextUrl(Layout.session.user.role));
    return;
  }

  function formData(form) {
    const data = {};
    new FormData(form).forEach((value, key) => {
      const trimmed = String(value).trim();
      if (trimmed !== "") data[key] = key === "password" ? String(value) : trimmed;
    });
    return data;
  }

  function signedIn(authResponse) {
    Api.saveSession(authResponse);
    window.location.href = nextUrl(authResponse.user.role);
  }

  // --- Giriş ---------------------------------------------------------------------
  const loginForm = document.getElementById("login-form");
  if (loginForm) {
    const error = document.getElementById("login-error");

    loginForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      const data = formData(loginForm);
      if (!data.email || !data.password) {
        UI.showError(error, "E-posta ve şifre gerekli.");
        return;
      }
      UI.showError(error, "");
      const button = loginForm.querySelector("button[type=submit]");
      try {
        const response = await UI.busy(button, () => Api.post("/auth/login", data));
        signedIn(response);
      } catch (exception) {
        UI.showError(error, exception.message);
      }
    });

    document.querySelectorAll(".demo-fill").forEach((button) => {
      button.addEventListener("click", () => {
        loginForm.email.value = button.dataset.email;
        loginForm.password.value = button.dataset.password;
        loginForm.querySelector("button[type=submit]").focus();
      });
    });
  }

  // --- Kayıt ---------------------------------------------------------------------
  const registerForm = document.getElementById("register-form");
  if (registerForm) {
    const error = document.getElementById("register-error");

    registerForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      const data = formData(registerForm);
      const missing = ["first_name", "last_name", "email", "password"].filter((key) => !data[key]);
      if (missing.length) {
        UI.showError(error, "Ad, soyad, e-posta ve şifre alanları zorunlu.");
        return;
      }
      if (data.password.length < 8) {
        UI.showError(error, "Şifre en az 8 karakter olmalı.");
        return;
      }
      UI.showError(error, "");
      const button = registerForm.querySelector("button[type=submit]");
      try {
        const response = await UI.busy(button, () => Api.post("/auth/register", data));
        signedIn(response);
      } catch (exception) {
        UI.showError(error, exception.message);
      }
    });
  }
})();
