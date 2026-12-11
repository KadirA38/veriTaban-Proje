/*
 * Resepsiyondan misafir adına rezervasyon.
 *   Misafir arama : /api/guests?search=
 *   Boş odalar    : /api/rooms/availability (sp_find_available_rooms)
 *   Kayıt         : POST /api/reservations (guest_id veya yeni misafir bilgisiyle)
 *   Onay          : POST /api/reservations/<id>/confirm (kutu işaretliyse)
 */

(() => {
  if (!Layout.allowed) return;

  const state = { guest: null, room: null };
  const guestSearch = document.getElementById("guest-search");
  const guestResults = document.getElementById("guest-results");
  const newGuest = document.getElementById("new-guest");
  const roomForm = document.getElementById("room-search");
  const roomResults = document.getElementById("room-results");
  const reservationForm = document.getElementById("reservation-form");
  const summary = document.getElementById("reservation-summary");

  // --- Misafir ---------------------------------------------------------------------

  let searchTimer = null;
  async function searchGuests() {
    const term = guestSearch.value.trim();
    if (term.length < 2) {
      guestResults.innerHTML = "";
      return;
    }
    try {
      const data = await Api.get(`/guests?search=${encodeURIComponent(term)}`);
      guestResults.innerHTML = data.guests.length
        ? data.guests
            .slice(0, 8)
            .map(
              (guest) => `
          <li><label>
            <input type="radio" name="guest" value="${guest.guest_id}">
            <span class="grow"><strong>${UI.esc(guest.first_name)} ${UI.esc(guest.last_name)}</strong><br>
            <span class="muted">${UI.esc(guest.email)}${guest.identity_number ? `, ${UI.esc(guest.identity_number)}` : ""}</span></span>
          </label></li>`
            )
            .join("")
        : `<li class="muted">Eşleşen misafir yok. Yeni misafir kaydı açabilirsiniz.</li>`;
      guestResults._guests = data.guests;
    } catch (exception) {
      guestResults.innerHTML = `<li class="form-error">${UI.esc(exception.message)}</li>`;
    }
  }

  guestSearch.addEventListener("input", () => {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(searchGuests, 250);
  });

  guestResults.addEventListener("change", (event) => {
    const guestId = Number(event.target.value);
    const guest = (guestResults._guests || []).find((item) => item.guest_id === guestId);
    state.guest = guest ? { guest_id: guest.guest_id, label: `${guest.first_name} ${guest.last_name}` } : null;
    newGuest.hidden = true;
    updateSummary();
  });

  document.getElementById("new-guest-toggle").addEventListener("click", () => {
    newGuest.hidden = !newGuest.hidden;
    if (!newGuest.hidden) {
      guestResults.querySelectorAll("input").forEach((input) => (input.checked = false));
      state.guest = { isNew: true, label: "Yeni misafir" };
      document.getElementById("first_name").focus();
    } else {
      state.guest = null;
    }
    updateSummary();
  });

  function newGuestDetails() {
    const details = {
      first_name: document.getElementById("first_name").value.trim(),
      last_name: document.getElementById("last_name").value.trim(),
      email: document.getElementById("guest_email").value.trim(),
    };
    const phone = document.getElementById("guest_phone").value.trim();
    if (phone) details.phone = phone;
    return details;
  }

  // --- Oda --------------------------------------------------------------------

  async function loadRoomTypes() {
    try {
      const data = await Api.get("/room-types");
      roomForm.room_type_id.insertAdjacentHTML(
        "beforeend",
        data.room_types
          .map((type) => `<option value="${type.room_type_id}">${UI.esc(type.type_name)} (${type.capacity} kişilik)</option>`)
          .join("")
      );
    } catch (exception) {
      // Oda tipi listesi olmadan da arama yapılabilir.
    }
  }

  roomForm.check_in_date.addEventListener("change", () => {
    const checkIn = roomForm.check_in_date.value;
    if (checkIn) {
      roomForm.check_out_date.min = Fmt.addDays(checkIn, 1);
      if (roomForm.check_out_date.value <= checkIn) {
        roomForm.check_out_date.value = Fmt.addDays(checkIn, 1);
      }
    }
  });

  roomForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const error = document.getElementById("room-error");
    const checkIn = roomForm.check_in_date.value;
    const checkOut = roomForm.check_out_date.value;
    const guestCount = Number(roomForm.guest_count.value);
    if (!checkIn || !checkOut || checkOut <= checkIn) {
      UI.showError(error, "Geçerli bir giriş ve çıkış tarihi seçin.");
      return;
    }
    if (!Number.isInteger(guestCount) || guestCount < 1 || guestCount > 20) {
      UI.showError(error, "Kişi sayısı 1 ile 20 arasında olmalı.");
      return;
    }
    UI.showError(error, "");
    const params = new URLSearchParams({
      check_in_date: checkIn,
      check_out_date: checkOut,
      guest_count: guestCount,
    });
    if (roomForm.room_type_id.value) params.set("room_type_id", roomForm.room_type_id.value);

    const button = roomForm.querySelector("button[type=submit]");
    try {
      const data = await UI.busy(button, () => Api.get(`/rooms/availability?${params}`));
      state.room = null;
      roomResults._rooms = data.rooms;
      roomResults._dates = { checkIn, checkOut, guestCount };
      roomResults.innerHTML = data.rooms.length
        ? data.rooms
            .map(
              (room) => `
          <li><label>
            <input type="radio" name="room" value="${room.room_id}">
            ${UI.keyTag(room.room_number)}
            <span class="grow"><strong>${UI.esc(room.type_name)}</strong><span class="muted">, ${UI.esc(room.capacity)} kişilik, ${UI.esc(room.floor_number)}. kat</span></span>
            <span>${room.total_price === null ? "-" : Fmt.money(room.total_price)}</span>
          </label></li>`
            )
            .join("")
        : `<li class="muted">Bu tarihlerde bu kişi sayısına uygun boş oda yok.</li>`;
      updateSummary();
    } catch (exception) {
      UI.showError(error, exception.message);
    }
  });

  roomResults.addEventListener("change", (event) => {
    const roomId = Number(event.target.value);
    const room = (roomResults._rooms || []).find((item) => item.room_id === roomId);
    state.room = room ? { ...room, ...roomResults._dates } : null;
    updateSummary();
  });

  // --- Kayıt ------------------------------------------------------------------

  function updateSummary() {
    if (!state.guest || !state.room) {
      summary.textContent = "Misafir ve oda seçince özet burada görünür.";
      return;
    }
    const price = state.room.total_price === null ? "" : `, tahmini ${Fmt.money(state.room.total_price)}`;
    summary.textContent =
      `${state.guest.label}: oda ${state.room.room_number} (${state.room.type_name}), ` +
      `${Fmt.date(state.room.checkIn)} – ${Fmt.date(state.room.checkOut)}, ${Fmt.nights(state.room.nights)}, ` +
      `${state.room.guestCount} kişi${price}.`;
  }

  reservationForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const error = document.getElementById("reservation-error");
    if (!state.guest) {
      UI.showError(error, "Önce bir misafir seçin veya yeni misafir bilgilerini girin.");
      return;
    }
    if (!state.room) {
      UI.showError(error, "Önce tarihleri seçip bir oda işaretleyin.");
      return;
    }

    const body = {
      room_id: state.room.room_id,
      check_in_date: state.room.checkIn,
      check_out_date: state.room.checkOut,
      guest_count: state.room.guestCount,
    };
    if (state.guest.isNew) {
      const details = newGuestDetails();
      if (!details.first_name || !details.last_name || !details.email) {
        UI.showError(error, "Yeni misafir için ad, soyad ve e-posta gerekli.");
        return;
      }
      body.guest = details;
    } else {
      body.guest_id = state.guest.guest_id;
    }
    const special = document.getElementById("special_requests").value.trim();
    if (special) body.special_requests = special;

    UI.showError(error, "");
    const button = reservationForm.querySelector("button[type=submit]");
    try {
      const reservation = await UI.busy(button, async () => {
        const created = await Api.post("/reservations", body);
        if (document.getElementById("confirm-now").checked) {
          return Api.post(`/reservations/${created.reservation_id}/confirm`);
        }
        return created;
      });
      reservationForm.hidden = true;
      const done = document.getElementById("reservation-done");
      done.hidden = false;
      done.innerHTML = `
        <p class="booking-done">Rezervasyon kaydedildi (no ${UI.esc(reservation.reservation_id)},
        ${UI.esc(Labels.reservation[reservation.status] || reservation.status)}).</p>
        ${reservation.notification ? `<p class="muted">${UI.esc(notificationMessage(reservation.notification))}</p>` : ""}
        <div class="actions">
          <a class="button" href="/resepsiyon">Bugün ekranına dön</a>
          <a class="button secondary" href="/resepsiyon/rezervasyon">Yeni rezervasyon</a>
        </div>`;
      UI.toast("Rezervasyon kaydedildi.");
    } catch (exception) {
      UI.showError(error, exception.message);
    }
  });

  // --- Başlangıç ------------------------------------------------------------------

  roomForm.check_in_date.min = Fmt.today();
  roomForm.check_in_date.value = Fmt.today();
  roomForm.check_out_date.min = Fmt.addDays(Fmt.today(), 1);
  roomForm.check_out_date.value = Fmt.addDays(Fmt.today(), 1);
  loadRoomTypes();
})();
