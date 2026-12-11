/* Misafirin rezervasyonları, geçmiş konaklamaları ve iptal işlemi. */

(() => {
  if (!Layout.allowed) return;

  const lists = {
    upcoming: document.getElementById("upcoming"),
    history: document.getElementById("history"),
    cancelled: document.getElementById("cancelled"),
  };
  const error = document.getElementById("page-error");
  const CANCELLABLE = ["pending", "confirmed"];

  function dateRange(reservation) {
    return `${Fmt.shortDate(reservation.check_in_date)} – ${Fmt.date(reservation.check_out_date)}`;
  }

  function upcomingRow(reservation) {
    const special = reservation.special_requests
      ? `<li>Özel istek: ${UI.esc(reservation.special_requests)}</li>`
      : "";
    const action = CANCELLABLE.includes(reservation.status)
      ? `<button class="button danger small" type="button" data-cancel="${reservation.reservation_id}">İptal et</button>`
      : reservation.status === "checked_in"
        ? `<span class="muted">Şu an konaklıyorsunuz</span>`
        : "";

    return `
      <li class="list-item" data-reservation="${reservation.reservation_id}">
        ${UI.keyTag(reservation.room_number)}
        <div>
          <h3>${UI.esc(dateRange(reservation))}</h3>
          <ul class="facts">
            <li>${UI.esc(reservation.room_type)}</li>
            <li>${Fmt.nights(reservation.nights)}</li>
            <li>${UI.esc(reservation.guest_count)} kişi</li>
            <li>${UI.badge(reservation.status, Labels.reservation)}</li>
            ${special}
          </ul>
        </div>
        <div class="actions">${action}</div>
      </li>`;
  }

  function historyRow(reservation) {
    const stay = reservation.stay || {};
    const services = (stay.services || [])
      .map((item) => `${UI.esc(item.service_name)} × ${UI.esc(item.quantity)}`)
      .join(", ");
    const payments = (stay.payments || [])
      .filter((payment) => payment.payment_status === "paid")
      .map((payment) => `${Labels.payment[payment.payment_method] || payment.payment_method} ile ödendi`)
      .join(", ");

    return `
      <li class="list-item">
        ${UI.keyTag(reservation.room_number, true)}
        <div>
          <h3>${UI.esc(dateRange(reservation))}</h3>
          <ul class="facts">
            <li>${UI.esc(reservation.room_type)}</li>
            <li>${Fmt.nights(reservation.nights)}</li>
          </ul>
          <ul class="stay-lines">
            <li>Giriş ${Fmt.dateTime(stay.actual_check_in)}, çıkış ${Fmt.dateTime(stay.actual_check_out)}</li>
            ${services ? `<li>Ek hizmetler: ${services}</li>` : ""}
            ${payments ? `<li>${UI.esc(payments)}</li>` : ""}
          </ul>
        </div>
        <div class="price">
          <strong>${Fmt.money(stay.total_amount)}</strong>
          <span>toplam</span>
        </div>
      </li>`;
  }

  function cancelledRow(reservation) {
    return `
      <li class="list-item">
        ${UI.keyTag(reservation.room_number, true)}
        <div>
          <h3>${UI.esc(dateRange(reservation))}</h3>
          <ul class="facts">
            <li>${UI.esc(reservation.room_type)}</li>
            <li>${UI.badge("cancelled", Labels.reservation)}</li>
          </ul>
        </div>
        <div></div>
      </li>`;
  }

  function render(reservations) {
    const upcoming = reservations
      .filter((r) => ["pending", "confirmed", "checked_in"].includes(r.status))
      .sort((a, b) => a.check_in_date.localeCompare(b.check_in_date));
    const history = reservations.filter((r) => r.status === "completed");
    const cancelled = reservations.filter((r) => r.status === "cancelled");

    lists.upcoming.innerHTML = upcoming.map(upcomingRow).join("");
    lists.upcoming.hidden = upcoming.length === 0;
    document.getElementById("upcoming-empty").hidden = upcoming.length !== 0;

    lists.history.innerHTML = history.map(historyRow).join("");
    lists.history.hidden = history.length === 0;
    document.getElementById("history-empty").hidden = history.length !== 0;

    lists.cancelled.innerHTML = cancelled.map(cancelledRow).join("");
    document.getElementById("cancelled-section").hidden = cancelled.length === 0;
    document.getElementById("cancelled-summary").textContent = `İptal edilenler (${cancelled.length})`;
  }

  async function load() {
    try {
      const data = await Api.get("/reservations/my");
      render(data.reservations);
    } catch (exception) {
      UI.showError(error, exception.message);
    }
  }

  // İptal: önce satır içinde onay istenir, ikinci tıklamada iptal edilir.
  lists.upcoming.addEventListener("click", async (event) => {
    const start = event.target.closest("[data-cancel]");
    if (start) {
      const actions = start.parentElement;
      actions.innerHTML = `
        <span class="confirm-inline">
          İptal edilsin mi?
          <button class="button danger small" type="button" data-confirm-cancel="${start.dataset.cancel}">Evet, iptal et</button>
          <button class="button secondary small" type="button" data-keep>Vazgeç</button>
        </span>`;
      actions.querySelector("[data-keep]").focus();
      return;
    }

    if (event.target.closest("[data-keep]")) {
      load();
      return;
    }

    const confirm = event.target.closest("[data-confirm-cancel]");
    if (confirm) {
      try {
        await UI.busy(confirm, () =>
          Api.post(`/reservations/${confirm.dataset.confirmCancel}/cancel`)
        );
        UI.toast("Rezervasyon iptal edildi.");
        load();
      } catch (exception) {
        UI.toast(exception.message, "error");
      }
    }
  });

  load();
})();
