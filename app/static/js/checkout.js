/*
 * Check-out formu: güncel hesabı gösterir, ödeme yöntemini sorar ve
 * POST /api/reservations/<id>/check-out ile çıkışı yapar.
 *
 * Sunucuda sp_check_out prosedürü konaklamayı kapatır, tutarı hesaplar,
 * ödemeyi kaydeder ve rezervasyonu tamamlar; hepsi tek transaction'dadır.
 * Bir adım hata verirse hiçbiri kalıcı olmaz ve hata mesajı burada gösterilir.
 */

const Checkout = (() => {
  async function render(container, { reservationId, stayId, onDone }) {
    container.innerHTML = `<p class="muted">Hesap yükleniyor…</p>`;
    let stay;
    try {
      stay = await Api.get(`/stays/${stayId}`);
    } catch (exception) {
      container.innerHTML = `<p class="form-error">${UI.esc(exception.message)}</p>`;
      return;
    }

    const total = stay.stay.current_total;
    const methods = Object.entries(Labels.payment)
      .map(([value, label]) => `<option value="${value}">${UI.esc(label)}</option>`)
      .join("");

    container.innerHTML = `
      <form class="inline-form checkout-form" novalidate>
        <div>
          <div class="muted">Ödenecek tutar</div>
          <div class="amount">${Fmt.money(total)}</div>
        </div>
        <div class="field">
          <label for="method-${reservationId}">Ödeme yöntemi</label>
          <select id="method-${reservationId}" name="payment_method">${methods}</select>
        </div>
        <div class="actions">
          <button class="button" type="submit">Ödemeyi al ve çıkış yap</button>
          <button class="button secondary" type="button" data-close>Vazgeç</button>
        </div>
        <p class="form-error" role="alert" hidden></p>
      </form>`;

    const form = container.querySelector("form");
    form.querySelector("[data-close]").addEventListener("click", () => {
      container.innerHTML = "";
      container.closest(".row-panel")?.remove();
    });

    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      const error = form.querySelector(".form-error");
      const button = form.querySelector("button[type=submit]");
      try {
        const result = await UI.busy(button, () =>
          Api.post(`/reservations/${reservationId}/check-out`, {
            payment_method: form.payment_method.value,
          })
        );
        UI.toast(`Çıkış yapıldı. ${Fmt.money(result.total_amount)} tahsil edildi.`);
        if (onDone) onDone(result);
      } catch (exception) {
        UI.showError(error, exception.message);
      }
    });
  }

  return { render };
})();
