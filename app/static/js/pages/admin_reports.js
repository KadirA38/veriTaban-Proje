/*
 * Raporlar.
 *   Aylık rapor  : /api/admin/reports/monthly (sp_monthly_report)
 *   Yıllık       : /api/admin/reports/yearly  (her ay için sp_monthly_report)
 *   İşlem geçmişi: /api/admin/logs (tetikleyicilerin yazdığı operation_logs)
 */

(() => {
  if (!Layout.allowed) return;

  const MONTHS = ["Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara"];
  const REVENUE_COLOR = "#007f9c";
  const OCCUPANCY_COLOR = "#b58a3c";
  const ACTIONS = { created: "Oluşturuldu", updated: "Güncellendi", deleted: "Silindi" };
  const ENTITIES = { reservations: "Rezervasyon", payments: "Ödeme" };

  const error = document.getElementById("page-error");
  const monthInput = document.getElementById("month");
  const yearSelect = document.getElementById("year");
  const entitySelect = document.getElementById("entity");

  const percent = (value) => `%${Number(value).toLocaleString("tr-TR", { maximumFractionDigits: 1 })}`;
  const compactMoney = (value) =>
    value >= 1000 ? `${(value / 1000).toLocaleString("tr-TR", { maximumFractionDigits: 1 })} bin` : String(value);

  // --- Aylık -------------------------------------------------------------------------

  async function loadMonthly() {
    const [year, month] = monthInput.value.split("-").map(Number);
    if (!year || !month) return;
    try {
      const report = await Api.get(`/admin/reports/monthly?year=${year}&month=${month}`);
      document.getElementById("monthly").innerHTML = `
        <div class="stat">
          <div class="value">${percent(report.occupancy_rate_percent)}</div>
          <div class="label">Doluluk oranı</div>
        </div>
        <div class="stat">
          <div class="value">${Number(report.occupied_room_nights).toLocaleString("tr-TR")}</div>
          <div class="label">Dolu oda-gece (toplam ${Number(report.available_room_nights).toLocaleString("tr-TR")})</div>
        </div>
        <div class="stat">
          <div class="value">${Fmt.money(report.revenue)}</div>
          <div class="label">Gelir</div>
        </div>`;
    } catch (exception) {
      UI.showError(error, exception.message);
    }
  }

  // --- Yıllık -------------------------------------------------------------------------

  async function loadYearly() {
    try {
      const data = await Api.get(`/admin/reports/yearly?year=${yearSelect.value}`);
      const revenue = data.months.map((month) => month.revenue);
      const occupancy = data.months.map((month) => month.occupancy_rate_percent);

      BarChart.render(document.getElementById("revenue-chart"), {
        title: `${data.year} aylık gelir`,
        labels: MONTHS,
        values: revenue,
        color: REVENUE_COLOR,
        format: Fmt.money,
        axisFormat: compactMoney,
      });
      BarChart.render(document.getElementById("occupancy-chart"), {
        title: `${data.year} aylık doluluk oranı`,
        labels: MONTHS,
        values: occupancy,
        color: OCCUPANCY_COLOR,
        format: percent,
        axisFormat: percent,
      });

      document.getElementById("yearly-table").innerHTML = data.months
        .map(
          (month, index) => `
          <tr>
            <td>${MONTHS[index]}</td>
            <td class="number">${Number(month.occupied_room_nights).toLocaleString("tr-TR")}</td>
            <td class="number">${percent(month.occupancy_rate_percent)}</td>
            <td class="number">${Fmt.money(month.revenue)}</td>
          </tr>`
        )
        .join("") +
        `<tr><td><strong>Toplam</strong></td><td></td><td></td><td class="number"><strong>${Fmt.money(data.total_revenue)}</strong></td></tr>`;
    } catch (exception) {
      UI.showError(error, exception.message);
    }
  }

  // --- İşlem geçmişi ------------------------------------------------------------------

  const PAYMENT_STATUS = { pending: "Bekliyor", paid: "Ödendi", refunded: "İade edildi", failed: "Başarısız" };

  function describe(log) {
    const details = log.details || {};
    const labels = log.entity_name === "payments" ? PAYMENT_STATUS : Labels.reservation;
    const status = (value) => labels[value] || value;
    const parts = [];
    if (details.old_status && details.new_status) {
      parts.push(`${status(details.old_status)} → ${status(details.new_status)}`);
    } else if (details.status) {
      parts.push(status(details.status));
    }
    if (details.check_in_date && details.check_out_date) {
      parts.push(`${Fmt.shortDate(details.check_in_date)} – ${Fmt.shortDate(details.check_out_date)}`);
    }
    if (details.amount !== undefined) parts.push(Fmt.money(details.amount));
    return parts.join(", ") || "-";
  }

  async function loadLogs() {
    const entity = entitySelect.value;
    try {
      const data = await Api.get(`/admin/logs?limit=25${entity ? `&entity=${entity}` : ""}`);
      document.getElementById("logs").innerHTML = data.logs.length
        ? data.logs
            .map(
              (log) => `
          <tr>
            <td>${Fmt.dateTime(log.created_at)}</td>
            <td>${UI.esc(ENTITIES[log.entity_name] || log.entity_name)}</td>
            <td class="number">${UI.esc(log.entity_id)}</td>
            <td>${UI.esc(ACTIONS[log.action_name] || log.action_name)}</td>
            <td>${UI.esc(describe(log))}</td>
          </tr>`
            )
            .join("")
        : `<tr><td colspan="5" class="muted">Kayıt yok.</td></tr>`;
    } catch (exception) {
      UI.showError(error, exception.message);
    }
  }

  // --- Başlangıç ------------------------------------------------------------------

  const now = new Date();
  monthInput.value = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}`;
  for (let year = now.getFullYear() + 1; year >= now.getFullYear() - 3; year -= 1) {
    yearSelect.insertAdjacentHTML("beforeend", `<option value="${year}">${year}</option>`);
  }
  yearSelect.value = String(now.getFullYear());

  monthInput.addEventListener("change", loadMonthly);
  yearSelect.addEventListener("change", loadYearly);
  entitySelect.addEventListener("change", loadLogs);
  document.querySelectorAll("form").forEach((form) =>
    form.addEventListener("submit", (event) => event.preventDefault())
  );

  loadMonthly();
  loadYearly();
  loadLogs();
})();
