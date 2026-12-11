/*
 * Boş oda arama ve misafir rezervasyonu.
 *
 * Arama kriterleri adres çubuğunda tutulur (?giris=&cikis=&kisi=&tip=). Böylece giriş
 * yapmamış kullanıcı "Rezerve et" deyip giriş yaptıktan sonra aynı aramaya,
 * seçtiği odanın formu açık şekilde geri döner (&oda=).
 */

(() => {
  const form = document.getElementById("search-form");
  const results = document.getElementById("results");
  const empty = document.getElementById("results-empty");
  const count = document.getElementById("result-count");
  const error = document.getElementById("search-error");

  const session = Layout.session;
  const role = session ? session.user.role : null;
  const roomTypes = {};

  // --- Arama kriterleri ------------------------------------------------------------

  function readQuery() {
    const params = new URLSearchParams(window.location.search);
    const today = Fmt.today();
    let checkIn = params.get("giris") || today;
    if (checkIn < today) checkIn = today;
    let checkOut = params.get("cikis") || Fmt.addDays(checkIn, 1);
    if (checkOut <= checkIn) checkOut = Fmt.addDays(checkIn, 1);
    const guests = Number(params.get("kisi"));
    return {
      checkIn,
      checkOut,
      guestCount: Number.isInteger(guests) && guests >= 1 && guests <= 5 ? String(guests) : "2",
      roomTypeId: params.get("tip") || "",
      roomId: params.get("oda"),
    };
  }

  function writeQuery(criteria, roomId) {
    const params = new URLSearchParams({
      giris: criteria.checkIn,
      cikis: criteria.checkOut,
      kisi: criteria.guestCount,
    });
    if (criteria.roomTypeId) params.set("tip", criteria.roomTypeId);
    if (roomId) params.set("oda", roomId);
    window.history.replaceState(null, "", `/?${params}`);
  }

  function currentCriteria() {
    return {
      checkIn: form.check_in_date.value,
      checkOut: form.check_out_date.value,
      guestCount: form.guest_count.value,
      roomTypeId: form.room_type_id.value,
    };
  }

  // --- Oda tipleri -------------------------------------------------------------------

  async function loadRoomTypes(selected) {
    try {
      const data = await Api.get("/room-types");
      data.room_types.forEach((type) => {
        roomTypes[type.room_type_id] = type;
        const option = document.createElement("option");
        option.value = type.room_type_id;
        option.textContent = `${type.type_name} (${type.capacity} kişilik)`;
        form.room_type_id.append(option);
      });
      form.room_type_id.value = selected;
    } catch (exception) {
      // Oda tipi listesi gelmese de arama çalışır.
    }
  }

  // --- Sonuçlar ------------------------------------------------------------------

  function bookingAction(room) {
    if (role === "guest" || !session) {
      return `<button class="button" type="button" data-book="${room.room_id}">Rezerve et</button>`;
    }
    return `<a class="button secondary" href="/resepsiyon/rezervasyon">Misafir adına rezervasyon</a>`;
  }

  function roomRow(room) {
    const type = roomTypes[room.room_type_id];
    const description = type && type.description ? `<li>${UI.esc(type.description)}</li>` : "";
    const price =
      room.total_price === null
        ? `<span>Fiyat resepsiyondan öğrenilir</span>`
        : `<strong>${Fmt.money(room.total_price)}</strong><span>${Fmt.nights(room.nights)}, toplam</span>`;

    return `
      <li class="list-item" data-room="${room.room_id}">
        ${UI.keyTag(room.room_number)}
        <div>
          <h3>${UI.esc(room.type_name)}</h3>
          <ul class="facts">
            <li>${UI.esc(room.capacity)} kişilik</li>
            <li>${UI.esc(room.floor_number)}. kat</li>
            ${description}
          </ul>
        </div>
        <div class="actions">
          <div class="price">${price}</div>
          ${bookingAction(room)}
        </div>
      </li>`;
  }

  async function search() {
    const criteria = currentCriteria();
    UI.showError(error, "");
    if (!criteria.checkIn || !criteria.checkOut) {
      UI.showError(error, "Giriş ve çıkış tarihlerini seçin.");
      return;
    }
    if (criteria.checkOut <= criteria.checkIn) {
      UI.showError(error, "Çıkış tarihi giriş tarihinden sonra olmalı.");
      return;
    }

    writeQuery(criteria);
    const params = new URLSearchParams({
      check_in_date: criteria.checkIn,
      check_out_date: criteria.checkOut,
      guest_count: criteria.guestCount,
    });
    if (criteria.roomTypeId) params.set("room_type_id", criteria.roomTypeId);

    results.setAttribute("aria-busy", "true");
    try {
      const data = await Api.get(`/rooms/availability?${params}`);
      results.innerHTML = data.rooms.map(roomRow).join("");
      results.hidden = data.rooms.length === 0;
      empty.hidden = data.rooms.length !== 0;
      count.textContent = `${Fmt.shortDate(criteria.checkIn)} – ${Fmt.date(criteria.checkOut)}, ${criteria.guestCount} kişi, ${data.rooms.length} oda`;
    } catch (exception) {
      results.innerHTML = "";
      count.textContent = "";
      UI.showError(error, exception.message);
    } finally {
      results.setAttribute("aria-busy", "false");
    }
  }

  // --- Rezervasyon -------------------------------------------------------------------

  function closeOpenForms() {
    results.querySelectorAll(".expand").forEach((element) => element.remove());
  }

  function openBookingForm(roomId) {
    const row = results.querySelector(`[data-room="${CSS.escape(String(roomId))}"]`);
    if (!row) return;
    closeOpenForms();
    const criteria = currentCriteria();
    const expand = document.createElement("div");
    expand.className = "expand";
    expand.innerHTML = `
      <form class="booking-form" novalidate>
        <p><strong>${Fmt.date(criteria.checkIn)} – ${Fmt.date(criteria.checkOut)}, ${UI.esc(criteria.guestCount)} kişi</strong> için
        rezervasyon talebi oluşturulacak. Resepsiyon onayladığında durum "Onaylandı" olur.</p>
        <div class="form-error" role="alert" hidden></div>
        <div class="field">
          <label for="special-${roomId}">Özel istek (isteğe bağlı)</label>
          <textarea id="special-${roomId}" name="special_requests" maxlength="1000"
            placeholder="Örneğin: geç giriş yapacağım, bebek yatağı istiyorum"></textarea>
        </div>
        <div class="actions">
          <button class="button" type="submit">Rezervasyonu oluştur</button>
          <button class="button secondary" type="button" data-cancel>Vazgeç</button>
        </div>
      </form>`;
    row.append(expand);
    expand.querySelector("textarea").focus();

    expand.querySelector("[data-cancel]").addEventListener("click", () => {
      expand.remove();
      writeQuery(currentCriteria());
    });

    const bookingForm = expand.querySelector("form");
    bookingForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      const formError = bookingForm.querySelector(".form-error");
      const button = bookingForm.querySelector("button[type=submit]");
      const body = {
        room_id: Number(roomId),
        check_in_date: criteria.checkIn,
        check_out_date: criteria.checkOut,
        guest_count: Number(criteria.guestCount),
      };
      const special = bookingForm.special_requests.value.trim();
      if (special) body.special_requests = special;

      try {
        await UI.busy(button, () => Api.post("/reservations", body));
        expand.innerHTML = `
          <p class="booking-done">Rezervasyon talebiniz alındı.</p>
          <a class="button secondary" href="/rezervasyonlarim">Rezervasyonlarımı gör</a>`;
        row.querySelector("[data-book]")?.remove();
        writeQuery(currentCriteria());
        UI.toast("Rezervasyon talebiniz alındı.");
      } catch (exception) {
        UI.showError(formError, exception.message);
      }
    });
  }

  results.addEventListener("click", (event) => {
    const button = event.target.closest("[data-book]");
    if (!button) return;
    const roomId = button.dataset.book;
    if (!session) {
      // Giriş yapınca aynı arama ve oda ile geri dönülür.
      writeQuery(currentCriteria(), roomId);
      window.location.href = Api.loginUrl();
      return;
    }
    writeQuery(currentCriteria(), roomId);
    openBookingForm(roomId);
  });

  // --- Başlangıç ------------------------------------------------------------------

  form.addEventListener("submit", (event) => {
    event.preventDefault();
    search();
  });

  form.check_in_date.addEventListener("change", () => {
    const checkIn = form.check_in_date.value;
    if (checkIn) {
      form.check_out_date.min = Fmt.addDays(checkIn, 1);
      if (form.check_out_date.value <= checkIn) {
        form.check_out_date.value = Fmt.addDays(checkIn, 1);
      }
    }
  });

  (async () => {
    const query = readQuery();
    form.check_in_date.min = Fmt.today();
    form.check_in_date.value = query.checkIn;
    form.check_out_date.min = Fmt.addDays(query.checkIn, 1);
    form.check_out_date.value = query.checkOut;
    form.guest_count.value = query.guestCount;
    await loadRoomTypes(query.roomTypeId);
    await search();
    if (query.roomId && role === "guest") openBookingForm(query.roomId);
  })();
})();
