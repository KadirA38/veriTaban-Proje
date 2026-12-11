/*
 * Yönetim ekranı: beş tablonun listesi, ekleme, düzenleme ve silme işlemleri.
 *
 * Her tablo aşağıdaki RESOURCES içinde tanımlıdır: sütunlar (liste) ve alanlar
 * (form). Sayfa seçilen tabloya göre tabloyu ve formu kendisi kurar. API
 * karşılığı: /api/admin/<kaynak> (GET, POST) ve /api/admin/<kaynak>/<id> (PUT, DELETE).
 */

(() => {
  if (!Layout.allowed) return;

  const JOB_TITLES = { receptionist: "Resepsiyon", housekeeping: "Kat görevlisi", manager: "Yönetici" };
  const ROOM_STATUS_CHOICES = Labels.room;

  const lookups = { roomTypes: {} };
  const roomTypeName = (id) => (lookups.roomTypes[id] ? lookups.roomTypes[id].type_name : `#${id}`);
  const yesNo = (value) => (value ? "Evet" : "Hayır");

  const RESOURCES = {
    "room-types": {
      title: "Oda tipleri",
      singular: "oda tipi",
      listKey: "room_types",
      idKey: "room_type_id",
      columns: [
        { label: "Ad", render: (row) => `<strong>${UI.esc(row.type_name)}</strong>` },
        { label: "Kapasite", render: (row) => `${UI.esc(row.capacity)} kişi`, number: true },
        { label: "Temel fiyat", render: (row) => Fmt.money(row.base_price), number: true },
        { label: "Açıklama", render: (row) => UI.esc(row.description || "-") },
      ],
      fields: [
        { name: "type_name", label: "Ad", type: "text", required: true, max: 80 },
        { name: "capacity", label: "Kapasite (kişi)", type: "number", required: true, min: 1, maxValue: 20 },
        { name: "base_price", label: "Temel gecelik fiyat (TL)", type: "money", required: true },
        { name: "description", label: "Açıklama", type: "textarea", max: 500 },
      ],
    },
    rooms: {
      title: "Odalar",
      singular: "oda",
      listKey: "rooms",
      idKey: "room_id",
      columns: [
        { label: "Oda", render: (row) => UI.keyTag(row.room_number) },
        { label: "Tip", render: (row) => UI.esc(row.type_name || roomTypeName(row.room_type_id)) },
        { label: "Kat", render: (row) => UI.esc(row.floor_number), number: true },
        { label: "Durum", render: (row) => UI.badge(row.room_status, Labels.room) },
      ],
      fields: [
        { name: "room_number", label: "Oda numarası", type: "text", required: true, max: 12 },
        { name: "room_type_id", label: "Oda tipi", type: "select", required: true, source: "roomTypes" },
        { name: "floor_number", label: "Kat", type: "number", required: true, min: -5, maxValue: 200 },
        { name: "room_status", label: "Durum", type: "select", choices: ROOM_STATUS_CHOICES },
      ],
    },
    "seasonal-prices": {
      title: "Sezon fiyatları",
      singular: "sezon fiyatı",
      listKey: "seasonal_prices",
      idKey: "seasonal_price_id",
      hint: "Aynı oda tipi için tarih aralıkları çakışamaz; veritabanı tetikleyicisi bunu engeller. Bitiş tarihi dahil değildir.",
      columns: [
        { label: "Sezon", render: (row) => `<strong>${UI.esc(row.season_name)}</strong>` },
        { label: "Oda tipi", render: (row) => UI.esc(roomTypeName(row.room_type_id)) },
        { label: "Başlangıç", render: (row) => Fmt.date(row.valid_from) },
        { label: "Bitiş", render: (row) => Fmt.date(row.valid_to) },
        { label: "Gecelik", render: (row) => Fmt.money(row.nightly_rate), number: true },
      ],
      fields: [
        { name: "season_name", label: "Sezon adı", type: "text", required: true, max: 80 },
        { name: "room_type_id", label: "Oda tipi", type: "select", required: true, source: "roomTypes" },
        { name: "valid_from", label: "Başlangıç", type: "date", required: true },
        { name: "valid_to", label: "Bitiş (bu gün dahil değil)", type: "date", required: true },
        { name: "nightly_rate", label: "Gecelik fiyat (TL)", type: "money", required: true },
      ],
    },
    "extra-services": {
      title: "Ek hizmetler",
      singular: "ek hizmet",
      listKey: "extra_services",
      idKey: "service_id",
      columns: [
        { label: "Hizmet", render: (row) => `<strong>${UI.esc(row.service_name)}</strong>` },
        { label: "Birim fiyat", render: (row) => Fmt.money(row.unit_price), number: true },
        { label: "Satışta", render: (row) => yesNo(row.is_active) },
        { label: "Açıklama", render: (row) => UI.esc(row.description || "-") },
      ],
      fields: [
        { name: "service_name", label: "Hizmet adı", type: "text", required: true, max: 100 },
        { name: "unit_price", label: "Birim fiyat (TL)", type: "money", required: true },
        { name: "description", label: "Açıklama", type: "textarea", max: 500 },
        { name: "is_active", label: "Satışta", type: "checkbox", default: true },
      ],
    },
    staff: {
      title: "Personel",
      singular: "personel",
      listKey: "staff",
      idKey: "staff_id",
      columns: [
        { label: "Ad soyad", render: (row) => `<strong>${UI.esc(row.first_name)} ${UI.esc(row.last_name)}</strong>` },
        { label: "Görev", render: (row) => UI.esc(JOB_TITLES[row.job_title] || row.job_title) },
        { label: "İşe giriş", render: (row) => Fmt.date(row.hired_at) },
        { label: "Aktif", render: (row) => yesNo(row.is_active) },
        {
          label: "Giriş hesabı",
          render: (row) =>
            row.user_id
              ? "Var"
              : row.job_title === "housekeeping"
                ? `<span class="muted">Gerekmez</span>`
                : `<button class="button secondary small" type="button" data-account="${row.staff_id}">Hesap aç</button>`,
        },
      ],
      fields: [
        { name: "first_name", label: "Ad", type: "text", required: true, max: 100 },
        { name: "last_name", label: "Soyad", type: "text", required: true, max: 100 },
        { name: "job_title", label: "Görev", type: "select", required: true, choices: JOB_TITLES },
        { name: "hired_at", label: "İşe giriş tarihi", type: "date", required: true },
        { name: "is_active", label: "Aktif", type: "checkbox", default: true },
      ],
    },
  };

  const params = new URLSearchParams(window.location.search);
  const resourceName = RESOURCES[params.get("kaynak")] ? params.get("kaynak") : "rooms";
  const resource = RESOURCES[resourceName];

  const editor = document.getElementById("editor");
  const editorForm = document.getElementById("editor-form");
  const editorError = editorForm.querySelector(".form-error");
  const body = document.getElementById("table-body");
  const pageError = document.getElementById("page-error");
  let rows = [];
  let editingId = null;

  // --- Sekmeler ve başlık ----------------------------------------------------------

  document.getElementById("tabs").innerHTML = Object.entries(RESOURCES)
    .map(([name, config]) => {
      const current = name === resourceName ? ' aria-current="page"' : "";
      return `<a href="/yonetim?kaynak=${name}"${current}>${UI.esc(config.title)}</a>`;
    })
    .join("");
  document.getElementById("resource-title").textContent = resource.title;
  document.getElementById("new-button").textContent = `Yeni ${resource.singular}`;
  document.getElementById("table-head").innerHTML = `<tr>${resource.columns
    .map((column) => `<th${column.number ? ' class="number"' : ""}>${UI.esc(column.label)}</th>`)
    .join("")}<th class="number">İşlem</th></tr>`;

  // --- Form ------------------------------------------------------------------------

  function options(field) {
    const entries = field.source
      ? Object.values(lookups[field.source]).map((item) => [item.room_type_id, item.type_name])
      : Object.entries(field.choices);
    const placeholder = field.required ? `<option value="">Seçin</option>` : "";
    return placeholder + entries.map(([value, label]) => `<option value="${UI.esc(value)}">${UI.esc(label)}</option>`).join("");
  }

  function fieldHtml(field) {
    const id = `field-${field.name}`;
    const required = field.required ? " required" : "";
    let input;
    if (field.type === "textarea") {
      input = `<textarea id="${id}" name="${field.name}" maxlength="${field.max}"></textarea>`;
    } else if (field.type === "select") {
      input = `<select id="${id}" name="${field.name}"${required}>${options(field)}</select>`;
    } else if (field.type === "checkbox") {
      return `<div class="field"><label class="checkbox"><input type="checkbox" id="${id}" name="${field.name}"> ${UI.esc(field.label)}</label></div>`;
    } else if (field.type === "number") {
      input = `<input id="${id}" name="${field.name}" type="number" step="1" min="${field.min}" max="${field.maxValue}"${required}>`;
    } else if (field.type === "money") {
      input = `<input id="${id}" name="${field.name}" type="number" step="0.01" min="0" inputmode="decimal"${required}>`;
    } else if (field.type === "date") {
      input = `<input id="${id}" name="${field.name}" type="date"${required}>`;
    } else {
      input = `<input id="${id}" name="${field.name}" maxlength="${field.max}"${required}>`;
    }
    return `<div class="field"><label for="${id}">${UI.esc(field.label)}</label>${input}</div>`;
  }

  function openEditor(row) {
    editingId = row ? row[resource.idKey] : null;
    document.getElementById("editor-title").textContent = row
      ? `${resource.title}: düzenle`
      : `Yeni ${resource.singular}`;
    document.getElementById("editor-fields").innerHTML =
      resource.fields.map(fieldHtml).join("") +
      (resource.hint ? `<p class="hint muted">${UI.esc(resource.hint)}</p>` : "");

    resource.fields.forEach((field) => {
      const input = editorForm.elements[field.name];
      const value = row ? row[field.name] : field.default;
      if (field.type === "checkbox") input.checked = value === undefined ? true : Boolean(value);
      else if (value !== undefined && value !== null) input.value = value;
    });

    UI.showError(editorError, "");
    editor.hidden = false;
    editorForm.elements[resource.fields[0].name].focus();
    editor.scrollIntoView({ block: "nearest" });
  }

  function closeEditor() {
    editor.hidden = true;
    editingId = null;
  }

  // Formdaki değerleri API'nin beklediği türlere çevirir.
  function collect() {
    const data = {};
    for (const field of resource.fields) {
      const input = editorForm.elements[field.name];
      if (field.type === "checkbox") {
        data[field.name] = input.checked;
        continue;
      }
      const raw = input.value.trim();
      if (raw === "") {
        if (field.required) throw new Error(`"${field.label}" alanı zorunlu.`);
        if (editingId !== null) data[field.name] = null; // düzenlemede alanı temizler
        continue;
      }
      if (field.type === "number") {
        const value = Number(raw);
        if (!Number.isInteger(value) || value < field.min || value > field.maxValue) {
          throw new Error(`"${field.label}" ${field.min} ile ${field.maxValue} arasında bir tam sayı olmalı.`);
        }
        data[field.name] = value;
      } else if (field.type === "money") {
        const value = Number(raw.replace(",", "."));
        if (!Number.isFinite(value) || value < 0) throw new Error(`"${field.label}" sıfır veya pozitif olmalı.`);
        data[field.name] = value;
      } else if (field.source) {
        data[field.name] = Number(raw);
      } else {
        data[field.name] = raw;
      }
    }
    return data;
  }

  editorForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    let data;
    try {
      data = collect();
    } catch (exception) {
      UI.showError(editorError, exception.message);
      return;
    }
    const button = document.getElementById("save-button");
    try {
      await UI.busy(button, () =>
        editingId === null
          ? Api.post(`/admin/${resourceName}`, data)
          : Api.put(`/admin/${resourceName}/${editingId}`, data)
      );
      UI.toast(editingId === null ? "Kayıt eklendi." : "Değişiklikler kaydedildi.");
      closeEditor();
      load();
    } catch (exception) {
      UI.showError(editorError, exception.message);
    }
  });

  document.getElementById("new-button").addEventListener("click", () => openEditor(null));
  document.getElementById("cancel-button").addEventListener("click", closeEditor);

  // --- Liste -----------------------------------------------------------------------

  function render() {
    const colspan = resource.columns.length + 1;
    body.innerHTML = rows.length
      ? rows
          .map(
            (row) => `
        <tr data-id="${row[resource.idKey]}">
          ${resource.columns
            .map((column) => `<td${column.number ? ' class="number"' : ""}>${column.render(row)}</td>`)
            .join("")}
          <td class="actions-cell">
            <div class="actions">
              <button class="button secondary small" type="button" data-edit="${row[resource.idKey]}">Düzenle</button>
              <button class="button danger small" type="button" data-delete="${row[resource.idKey]}">Sil</button>
            </div>
          </td>
        </tr>`
          )
          .join("")
      : `<tr><td colspan="${colspan}" class="muted">Henüz kayıt yok. "Yeni ${UI.esc(resource.singular)}" ile ekleyin.</td></tr>`;
  }

  async function loadLookups() {
    if (!["rooms", "seasonal-prices"].includes(resourceName)) return;
    const data = await Api.get("/admin/room-types");
    data.room_types.forEach((type) => {
      lookups.roomTypes[type.room_type_id] = type;
    });
  }

  async function load() {
    UI.showError(pageError, "");
    try {
      await loadLookups();
      const data = await Api.get(`/admin/${resourceName}`);
      rows = data[resource.listKey];
      render();
    } catch (exception) {
      UI.showError(pageError, exception.message);
    }
  }

  // --- Satır işlemleri -------------------------------------------------------------

  function openAccountForm(button) {
    document.querySelectorAll(".row-panel").forEach((panel) => panel.remove());
    const staffId = button.dataset.account;
    const panel = document.createElement("tr");
    panel.className = "row-panel";
    panel.innerHTML = `
      <td colspan="${resource.columns.length + 1}">
        <form class="inline-form" novalidate>
          <div class="field"><label for="acc-email">E-posta</label><input id="acc-email" name="email" type="email" required></div>
          <div class="field"><label for="acc-password">Şifre</label><input id="acc-password" name="password" type="password" minlength="8" required></div>
          <div class="actions">
            <button class="button" type="submit">Hesabı aç</button>
            <button class="button secondary" type="button" data-close>Vazgeç</button>
          </div>
          <p class="form-error" role="alert" hidden></p>
        </form>
      </td>`;
    button.closest("tr").after(panel);
    const form = panel.querySelector("form");
    form.email.focus();
    form.querySelector("[data-close]").addEventListener("click", () => panel.remove());
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      const error = form.querySelector(".form-error");
      if (!form.email.value.trim() || form.password.value.length < 8) {
        UI.showError(error, "E-posta gerekli, şifre en az 8 karakter olmalı.");
        return;
      }
      try {
        const result = await UI.busy(form.querySelector("button[type=submit]"), () =>
          Api.post(`/admin/staff/${staffId}/account`, {
            email: form.email.value.trim(),
            password: form.password.value,
          })
        );
        UI.toast(`Hesap açıldı (${Labels.role[result.user.role]}).`);
        load();
      } catch (exception) {
        UI.showError(error, exception.message);
      }
    });
  }

  body.addEventListener("click", async (event) => {
    const button = event.target.closest("button");
    if (!button) return;

    if (button.dataset.edit) {
      const row = rows.find((item) => String(item[resource.idKey]) === button.dataset.edit);
      openEditor(row);
    } else if (button.dataset.account) {
      openAccountForm(button);
    } else if (button.dataset.delete) {
      if (!button.dataset.armed) {
        button.dataset.armed = "1";
        button.textContent = "Silinsin mi?";
        return;
      }
      try {
        await UI.busy(button, () => Api.del(`/admin/${resourceName}/${button.dataset.delete}`));
        UI.toast("Kayıt silindi.");
        load();
      } catch (exception) {
        delete button.dataset.armed;
        button.textContent = "Sil";
        UI.toast(exception.message, "error");
      }
    }
  });

  load();
})();
