/*
 * Resepsiyon günlük ekranı.
 *   Girişler/çıkışlar : vw_today_arrivals_departures görünümü (/api/front-desk/today)
 *   Onay bekleyenler  : /api/reservations?status=pending
 *   Otelde kalanlar   : /api/reservations?status=checked_in
 */

(() => {
  if (!Layout.allowed) return;

  const COLUMNS = 5;
  const error = document.getElementById("page-error");
  const tables = {
    arrivals: document.getElementById("arrivals"),
    departures: document.getElementById("departures"),
    pending: document.getElementById("pending"),
    inhouse: document.getElementById("inhouse"),
  };

  function guestName(row) {
    return row.guest_name || `${row.first_name} ${row.last_name}`;
  }

  function stayRange(row) {
    const nights = Math.round(
      (Fmt.parseDate(row.check_out_date) - Fmt.parseDate(row.check_in_date)) / 86400000
    );
    const guests = row.guest_count ? `, ${row.guest_count} kişi` : "";
    return `${Fmt.shortDate(row.check_in_date)} – ${Fmt.shortDate(row.check_out_date)}, ${Fmt.nights(nights)}${guests}`;
  }

  function emptyRow(message) {
    return `<tr><td colspan="${COLUMNS}" class="muted">${UI.esc(message)}</td></tr>`;
  }

  function fill(name, rows, render, emptyMessage) {
    tables[name].innerHTML = rows.length ? rows.map(render).join("") : emptyRow(emptyMessage);
    document.getElementById(`${name}-count`).textContent = `${rows.length} kayıt`;
  }

  // --- Satırlar ------------------------------------------------------------------

  function arrivalRow(row) {
    const action =
      row.reservation_status === "confirmed"
        ? `<button class="button small" type="button" data-check-in="${row.reservation_id}">Check-in yap</button>`
        : `<span class="muted">Giriş yapıldı</span>`;
    return `
      <tr data-reservation="${row.reservation_id}">
        <td>${UI.keyTag(row.room_number)}</td>
        <td>${UI.esc(guestName(row))}<br><span class="muted">${UI.esc(row.email)}</span></td>
        <td>${UI.esc(stayRange(row))}</td>
        <td>${UI.badge(row.reservation_status, Labels.reservation)}</td>
        <td class="actions-cell">${action}</td>
      </tr>`;
  }

  function departureRow(row) {
    const action =
      row.reservation_status === "checked_in"
        ? `<button class="button small" type="button" data-check-out="${row.reservation_id}">Check-out</button>`
        : `<span class="muted">Giriş yapılmadı</span>`;
    return `
      <tr data-reservation="${row.reservation_id}">
        <td>${UI.keyTag(row.room_number)}</td>
        <td>${UI.esc(guestName(row))}<br><span class="muted">${UI.esc(row.email)}</span></td>
        <td>${UI.esc(stayRange(row))}</td>
        <td>${UI.badge(row.reservation_status, Labels.reservation)}</td>
        <td class="actions-cell">${action}</td>
      </tr>`;
  }

  function pendingRow(row) {
    return `
      <tr data-reservation="${row.reservation_id}">
        <td>${UI.keyTag(row.room_number)}</td>
        <td>${UI.esc(guestName(row))}<br><span class="muted">${UI.esc(row.room_type)}</span></td>
        <td>${UI.esc(stayRange(row))}</td>
        <td>${UI.esc(row.special_requests || "-")}</td>
        <td class="actions-cell">
          <div class="actions">
            <button class="button small" type="button" data-confirm="${row.reservation_id}">Onayla</button>
            <button class="button danger small" type="button" data-reject="${row.reservation_id}">İptal et</button>
          </div>
        </td>
      </tr>`;
  }

  function inhouseRow(row) {
    const stayId = row.stay ? row.stay.stay_id : null;
    const bill = stayId
      ? `<a class="button secondary small" href="/resepsiyon/konaklama/${stayId}">Hesabı aç</a>`
      : "";
    return `
      <tr data-reservation="${row.reservation_id}">
        <td>${UI.keyTag(row.room_number)}</td>
        <td>${UI.esc(guestName(row))}<br><span class="muted">${UI.esc(row.room_type)}, ${UI.esc(row.guest_count)} kişi</span></td>
        <td>${row.stay ? Fmt.dateTime(row.stay.actual_check_in) : Fmt.date(row.check_in_date)}</td>
        <td>${Fmt.date(row.check_out_date)}</td>
        <td class="actions-cell">
          <div class="actions">
            ${bill}
            <button class="button small" type="button" data-check-out="${row.reservation_id}" data-stay="${stayId ?? ""}">Check-out</button>
          </div>
        </td>
      </tr>`;
  }

  // --- Yükleme -------------------------------------------------------------------

  async function load() {
    UI.showError(error, "");
    try {
      const [today, pending, inhouse] = await Promise.all([
        Api.get("/front-desk/today"),
        Api.get("/reservations?status=pending"),
        Api.get("/reservations?status=checked_in"),
      ]);
      document.getElementById("today-title").textContent = `Bugün, ${Fmt.date(today.date)}`;
      fill("arrivals", today.arrivals, arrivalRow, "Bugün giriş yapacak misafir yok.");
      fill("departures", today.departures, departureRow, "Bugün çıkış yapacak misafir yok.");
      fill(
        "pending",
        [...pending.reservations].sort((a, b) => a.check_in_date.localeCompare(b.check_in_date)),
        pendingRow,
        "Onay bekleyen rezervasyon yok."
      );
      fill("inhouse", inhouse.reservations, inhouseRow, "Şu an otelde kalan misafir yok.");
    } catch (exception) {
      UI.showError(error, exception.message);
    }
  }

  // --- İşlemler ------------------------------------------------------------------

  async function runAction(button, path, successMessage) {
    try {
      const result = await UI.busy(button, () => Api.post(path));
      const note = result && result.notification ? ` ${notificationMessage(result.notification)}` : "";
      UI.toast(`${successMessage}${note}`);
      load();
    } catch (exception) {
      UI.toast(exception.message, "error");
    }
  }

  // Check-out formu tıklanan satırın hemen altında açılır.
  async function openCheckout(button) {
    document.querySelectorAll(".row-panel").forEach((panel) => panel.remove());
    const reservationId = button.dataset.checkOut;
    let stayId = button.dataset.stay;
    if (!stayId) {
      // Görünüm satırında konaklama numarası yok; rezervasyon detayından alınır.
      try {
        const reservation = await Api.get(`/reservations/${reservationId}`);
        stayId = reservation.stay && reservation.stay.stay_id;
      } catch (exception) {
        UI.toast(exception.message, "error");
        return;
      }
    }
    if (!stayId) {
      UI.toast("Bu rezervasyon için açık konaklama bulunamadı.", "error");
      return;
    }
    const row = button.closest("tr");
    const panel = document.createElement("tr");
    panel.className = "row-panel";
    panel.innerHTML = `<td colspan="${COLUMNS}"></td>`;
    row.after(panel);
    Checkout.render(panel.firstElementChild, { reservationId, stayId, onDone: load });
  }

  document.querySelector(".page").addEventListener("click", (event) => {
    const button = event.target.closest("button");
    if (!button) return;
    if (button.dataset.checkIn) {
      runAction(button, `/reservations/${button.dataset.checkIn}/check-in`,
        "Check-in yapıldı. Oda artık dolu görünüyor.");
    } else if (button.dataset.confirm) {
      runAction(button, `/reservations/${button.dataset.confirm}/confirm`, "Rezervasyon onaylandı.");
    } else if (button.dataset.reject) {
      if (button.dataset.armed) {
        runAction(button, `/reservations/${button.dataset.reject}/cancel`, "Rezervasyon iptal edildi.");
      } else {
        // İlk tıklama onay ister.
        button.dataset.armed = "1";
        button.textContent = "Emin misiniz?";
      }
    } else if (button.dataset.checkOut) {
      openCheckout(button);
    }
  });

  load();
})();
