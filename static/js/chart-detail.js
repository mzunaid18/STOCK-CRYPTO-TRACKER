(function () {
  const state = window.__ASSET__;
  if (!state) return;

  const canvas = document.getElementById("price-chart");
  if (!canvas) return;

  const ctx = canvas.getContext("2d");
  let chart = null;

  function colorFor(history) {
    if (!history || history.length < 2) return getComputedStyle(document.documentElement).getPropertyValue("--up").trim();
    const first = history[0].close;
    const last = history[history.length - 1].close;
    const upColor = getComputedStyle(document.documentElement).getPropertyValue("--up").trim();
    const downColor = getComputedStyle(document.documentElement).getPropertyValue("--down").trim();
    return last >= first ? upColor : downColor;
  }

  function render(history) {
    const lineColor = colorFor(history);
    const labels = history.map((p) => p.date);
    const values = history.map((p) => p.close);

    if (chart) {
      chart.data.labels = labels;
      chart.data.datasets[0].data = values;
      chart.data.datasets[0].borderColor = lineColor;
      chart.data.datasets[0].backgroundColor = lineColor + "22";
      chart.update();
      return;
    }

    chart = new Chart(ctx, {
      type: "line",
      data: {
        labels,
        datasets: [
          {
            data: values,
            borderColor: lineColor,
            backgroundColor: lineColor + "22",
            borderWidth: 2,
            pointRadius: 0,
            pointHoverRadius: 4,
            fill: true,
            tension: 0.25,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: "index", intersect: false },
        plugins: { legend: { display: false } },
        scales: {
          x: {
            ticks: { color: "#545C70", maxTicksLimit: 6, font: { family: "IBM Plex Mono", size: 11 } },
            grid: { display: false },
          },
          y: {
            ticks: { color: "#545C70", font: { family: "IBM Plex Mono", size: 11 } },
            grid: { color: "#232838" },
          },
        },
      },
    });
  }

  async function loadRange(range) {
    try {
      const response = await fetch(`/asset/${state.assetType}/${encodeURIComponent(state.symbol)}/history?range=${range}`);
      const data = await response.json();
      render(data.history || []);
    } catch (err) {
      console.error("Failed to load history", err);
    }
  }

  document.querySelectorAll(".range-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".range-btn").forEach((b) => b.classList.remove("is-active"));
      btn.classList.add("is-active");
      loadRange(btn.dataset.range);
    });
  });

  render(state.history || []);
})();
