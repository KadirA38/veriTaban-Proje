/*
 * Tek serili, bağımlılıksız SVG çubuk grafik.
 *
 * Gelir ve doluluk farklı ölçeklerde olduğu için tek grafikte iki eksen yerine
 * iki ayrı grafik çizilir. Çubukların üst köşeleri 4px yuvarlak, alt kenarı
 * taban çizgisine oturur; çubuklar arasında boşluk vardır. Fareyle veya
 * klavyeyle (Tab) bir çubuğun üstüne gelince değeri gösterilir.
 */

const BarChart = (() => {
  const WIDTH = 560;
  const HEIGHT = 240;
  const MARGIN = { top: 12, right: 8, bottom: 28, left: 64 };
  const SVG_NS = "http://www.w3.org/2000/svg";

  // Eksen üst sınırını okunaklı bir sayıya yuvarlar (1, 2, 2.5, 5, 10 x 10^n).
  function niceMax(value) {
    if (value <= 0) return 1;
    const power = 10 ** Math.floor(Math.log10(value));
    for (const step of [1, 2, 2.5, 5, 10]) {
      if (step * power >= value) return step * power;
    }
    return 10 * power;
  }

  // Yalnızca üst köşeleri yuvarlatılmış çubuk.
  function barPath(x, y, width, height, radius) {
    const r = Math.min(radius, width / 2, height);
    return [
      `M${x},${y + height}`,
      `V${y + r}`,
      `Q${x},${y} ${x + r},${y}`,
      `H${x + width - r}`,
      `Q${x + width},${y} ${x + width},${y + r}`,
      `V${y + height}`,
      "Z",
    ].join(" ");
  }

  function render(container, { labels, values, color, format, axisFormat, title }) {
    const plotWidth = WIDTH - MARGIN.left - MARGIN.right;
    const plotHeight = HEIGHT - MARGIN.top - MARGIN.bottom;
    const max = niceMax(Math.max(...values, 0));
    const slot = plotWidth / values.length;
    const barWidth = Math.max(slot - 6, 2);
    const y = (value) => MARGIN.top + plotHeight - (value / max) * plotHeight;

    const gridLines = [0, 0.25, 0.5, 0.75, 1]
      .map((ratio) => {
        const value = max * ratio;
        const lineY = y(value);
        return `
          <line x1="${MARGIN.left}" x2="${WIDTH - MARGIN.right}" y1="${lineY}" y2="${lineY}"></line>
          <text x="${MARGIN.left - 8}" y="${lineY + 4}" text-anchor="end">${UI.esc(axisFormat(value))}</text>`;
      })
      .join("");

    const bars = values
      .map((value, index) => {
        const x = MARGIN.left + index * slot + (slot - barWidth) / 2;
        const top = y(value);
        const height = MARGIN.top + plotHeight - top;
        const label = `${labels[index]}: ${format(value)}`;
        const shape =
          height > 0
            ? `<path d="${barPath(x, top, barWidth, height, 4)}" fill="${color}"></path>`
            : "";
        // Görünmez geniş alan: küçük çubuklarda da fareyle yakalamak kolay olsun.
        return `
          <g class="bar" tabindex="0" role="img" aria-label="${UI.esc(label)}" data-label="${UI.esc(label)}"
             data-x="${x + barWidth / 2}" data-y="${top}">
            <rect x="${MARGIN.left + index * slot}" y="${MARGIN.top}" width="${slot}" height="${plotHeight}" fill="transparent"></rect>
            ${shape}
          </g>
          <text x="${x + barWidth / 2}" y="${HEIGHT - 8}" text-anchor="middle">${UI.esc(labels[index])}</text>`;
      })
      .join("");

    container.innerHTML = `
      <svg viewBox="0 0 ${WIDTH} ${HEIGHT}" xmlns="${SVG_NS}" role="group" aria-label="${UI.esc(title)}">
        <g class="grid">${gridLines}</g>
        ${bars}
      </svg>
      <div class="chart-tooltip" hidden></div>`;

    const svg = container.querySelector("svg");
    const tooltip = container.querySelector(".chart-tooltip");

    function show(bar) {
      const box = svg.getBoundingClientRect();
      const scale = box.width / WIDTH;
      tooltip.textContent = bar.dataset.label;
      tooltip.style.left = `${Number(bar.dataset.x) * scale}px`;
      tooltip.style.top = `${Number(bar.dataset.y) * scale}px`;
      tooltip.hidden = false;
    }

    svg.querySelectorAll(".bar").forEach((bar) => {
      bar.addEventListener("mouseenter", () => show(bar));
      bar.addEventListener("focus", () => show(bar));
      bar.addEventListener("mouseleave", () => (tooltip.hidden = true));
      bar.addEventListener("blur", () => (tooltip.hidden = true));
    });
  }

  return { render };
})();
