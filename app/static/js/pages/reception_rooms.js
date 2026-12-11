/*
 * Anahtar panosu: vw_room_status_and_last_cleaning görünümü (/api/front-desk/rooms).
 * Bekleyen temizlikler: /api/front-desk/cleaning?status=pending
 */

(() => {
  if (!Layout.allowed) return;

  const board = document.getElementById("key-board");
  const cleaning = document.getElementById("cleaning");
  const error = document.getElementById("page-error");

  function renderBoard(rooms) {
    const floors = new Map();
    rooms.forEach((room) => {
      if (!floors.has(room.floor_number)) floors.set(room.floor_number, []);
      floors.get(room.floor_number).push(room);
    });

    board.innerHTML = [...floors.entries()]
      .sort(([a], [b]) => a - b)
      .map(
        ([floor, floorRooms]) => `
        <div class="key-board-floor">
          <h3>${UI.esc(floor)}. kat</h3>
          <ul class="key-hooks">
            ${floorRooms
              .map(
                (room) => `
              <li class="key-hook ${UI.esc(room.room_status)}">
                ${UI.keyTag(room.room_number)}
                ${UI.badge(room.room_status, Labels.room)}
                <span class="meta">${UI.esc(room.room_type)}, ${UI.esc(room.capacity)} kişilik<br>
                Son temizlik: ${room.last_cleaned_at ? Fmt.dateTime(room.last_cleaned_at) : "-"}</span>
              </li>`
              )
              .join("")}
          </ul>
        </div>`
      )
      .join("");

    const counts = rooms.reduce((acc, room) => {
      acc[room.room_status] = (acc[room.room_status] || 0) + 1;
      return acc;
    }, {});
    document.getElementById("room-summary").textContent = Object.entries(Labels.room)
      .map(([status, label]) => `${label}: ${counts[status] || 0}`)
      .join(", ");
  }

  function renderCleaning(records) {
    document.getElementById("cleaning-count").textContent = `${records.length} kayıt`;
    cleaning.innerHTML = records.length
      ? records
          .map(
            (record) => `
          <tr>
            <td>${UI.keyTag(record.room_number)}</td>
            <td>${Fmt.dateTime(record.created_at)}</td>
            <td>${UI.esc(record.notes || "-")}</td>
            <td class="actions-cell">
              <button class="button small" type="button" data-complete="${record.cleaning_record_id}">Temizlik tamamlandı</button>
            </td>
          </tr>`
          )
          .join("")
      : `<tr><td colspan="4" class="muted">Bekleyen temizlik yok.</td></tr>`;
  }

  async function load() {
    UI.showError(error, "");
    try {
      const [rooms, records] = await Promise.all([
        Api.get("/front-desk/rooms"),
        Api.get("/front-desk/cleaning?status=pending"),
      ]);
      renderBoard(rooms.rooms);
      renderCleaning(records.cleaning_records);
    } catch (exception) {
      UI.showError(error, exception.message);
    }
  }

  cleaning.addEventListener("click", async (event) => {
    const button = event.target.closest("[data-complete]");
    if (!button) return;
    try {
      await UI.busy(button, () =>
        Api.post(`/front-desk/cleaning/${button.dataset.complete}/complete`)
      );
      UI.toast("Temizlik tamamlandı, oda yeniden satışa açıldı.");
      load();
    } catch (exception) {
      UI.toast(exception.message, "error");
    }
  });

  load();
})();
