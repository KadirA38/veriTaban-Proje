/*
 * Konaklama hesabı. Açık konaklamanın güncel tutarı sunucuda
 * sp_calculate_stay_total prosedürüyle hesaplanır (her gece kendi sezon fiyatı
 * + ek hizmetler); burada oda ücreti = toplam - ek hizmetler olarak gösterilir.
 */

(() => {
  if (!Layout.allowed) return;

  const root = document.getElementById("stay-page");
  const stayId = root.dataset.stayId;
  const error = document.getElementById("page-error");
  const serviceForm = document.getElementById("add-service-form");
  let servicesLoaded = false;

  function lineRow(label, quantity, unitPrice, total, addedAt) {
    return `
      <tr>
        <td>${UI.esc(label)}</td>
        <td class="number">${quantity ?? ""}</td>
        <td class="number">${unitPrice === null ? "" : Fmt.money(unitPrice)}</td>
        <td class="number">${Fmt.money(total)}</td>
        <td>${addedAt ? Fmt.dateTime(addedAt) : ""}</td>
      </tr>`;
  }

  function render(data) {
    const stay = data.stay;
    const active = stay.status === "active";
    const services = stay.services || [];
    const servicesTotal = services.reduce((sum, item) => sum + item.line_total, 0);
    const total = stay.current_total;
    const roomCharge = Math.max(total - servicesTotal, 0);
    const nights = active
      ? data.nights
      : Math.round(
          (Fmt.parseDate(stay.actual_check_out) - Fmt.parseDate(stay.actual_check_in)) / 86400000
        );

    document.getElementById("stay-header").innerHTML = `
      ${UI.keyTag(data.room_number)}
      <div>
        <h1>${UI.esc(data.guest_name)}</h1>
        <span class="muted">${UI.esc(data.room_type)}, ${UI.esc(data.guest_count)} kişi, giriş ${Fmt.dateTime(stay.actual_check_in)}</span>
      </div>
      ${UI.badge(data.status, Labels.reservation)}`;

    document.getElementById("bill-lines").innerHTML = [
      lineRow(`Oda ücreti (${Fmt.nights(nights)})`, null, null, roomCharge, null),
      ...services.map((item) =>
        lineRow(item.service_name, item.quantity, item.unit_price, item.line_total, item.added_at)
      ),
    ].join("");
    document.getElementById("bill-total-label").textContent = active ? "Güncel toplam" : "Ödenen toplam";
    document.getElementById("bill-total").textContent = Fmt.money(total);
    document.getElementById("bill-note").textContent = active
      ? `Oda ücreti planlanan çıkış tarihine (${Fmt.date(data.check_out_date)}) göre hesaplanır.`
      : `Konaklama ${Fmt.dateTime(stay.actual_check_out)} itibarıyla kapandı.`;

    document.getElementById("details").innerHTML = `
      <dt>Rezervasyon no</dt><dd>${UI.esc(data.reservation_id)}</dd>
      <dt>Planlanan giriş</dt><dd>${Fmt.date(data.check_in_date)}</dd>
      <dt>Planlanan çıkış</dt><dd>${Fmt.date(data.check_out_date)}</dd>
      <dt>Kişi sayısı</dt><dd>${UI.esc(data.guest_count)}</dd>
      <dt>Gerçek giriş</dt><dd>${Fmt.dateTime(stay.actual_check_in)}</dd>
      <dt>Gerçek çıkış</dt><dd>${stay.actual_check_out ? Fmt.dateTime(stay.actual_check_out) : "-"}</dd>
      <dt>Özel istek</dt><dd>${UI.esc(data.special_requests || "-")}</dd>`;

    const payments = stay.payments || [];
    document.getElementById("payments-section").hidden = payments.length === 0;
    document.getElementById("payments").innerHTML = payments
      .map(
        (payment) => `
        <tr>
          <td>${Fmt.dateTime(payment.paid_at || payment.created_at)}</td>
          <td>${UI.esc(Labels.payment[payment.payment_method] || payment.payment_method)}</td>
          <td>${payment.payment_status === "paid" ? "Ödendi" : UI.esc(payment.payment_status)}</td>
          <td class="number">${Fmt.money(payment.amount)}</td>
        </tr>`
      )
      .join("");

    document.getElementById("add-service-section").hidden = !active;
    const checkoutSection = document.getElementById("checkout-section");
    checkoutSection.hidden = !active;
    if (active) {
      Checkout.render(document.getElementById("checkout"), {
        reservationId: data.reservation_id,
        stayId,
        onDone: load,
      });
      loadServices();
    }
  }

  async function loadServices() {
    if (servicesLoaded) return;
    try {
      const data = await Api.get("/extra-services");
      serviceForm.service_id.innerHTML = data.extra_services
        .map(
          (service) =>
            `<option value="${service.service_id}">${UI.esc(service.service_name)} (${Fmt.money(service.unit_price)})</option>`
        )
        .join("");
      servicesLoaded = true;
    } catch (exception) {
      UI.showError(serviceForm.querySelector(".form-error"), exception.message);
    }
  }

  async function load() {
    try {
      render(await Api.get(`/stays/${stayId}`));
    } catch (exception) {
      UI.showError(error, exception.message);
    }
  }

  serviceForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const formError = serviceForm.querySelector(".form-error");
    const quantity = Number(serviceForm.quantity.value);
    if (!Number.isInteger(quantity) || quantity < 1 || quantity > 100) {
      UI.showError(formError, "Adet 1 ile 100 arasında olmalı.");
      return;
    }
    UI.showError(formError, "");
    const button = serviceForm.querySelector("button[type=submit]");
    try {
      const item = await UI.busy(button, () =>
        Api.post(`/stays/${stayId}/services`, {
          service_id: Number(serviceForm.service_id.value),
          quantity,
        })
      );
      UI.toast(`${item.service_name} hesaba eklendi: ${Fmt.money(item.line_total)}`);
      serviceForm.quantity.value = 1;
      load();
    } catch (exception) {
      UI.showError(formError, exception.message);
    }
  });

  load();
})();
