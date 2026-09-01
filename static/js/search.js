(function () {
  const input = document.getElementById("asset-search");
  const resultsBox = document.getElementById("asset-search-results");
  const tabs = document.querySelectorAll(".add-asset__tab");

  if (!input || !resultsBox) return;

  let activeMarket = "in_stock";
  let debounceTimer = null;
  let lastRequestId = 0;

  const PLACEHOLDERS = {
    in_stock: "Search Reliance, TCS, Infosys…",
    us_stock: "Search Apple, Tesla, Microsoft…",
    crypto: "Search Bitcoin, Ethereum, Solana…",
  };

  tabs.forEach((tab) => {
    tab.addEventListener("click", () => {
      tabs.forEach((t) => t.classList.remove("is-active"));
      tab.classList.add("is-active");
      activeMarket = tab.dataset.market;
      input.placeholder = PLACEHOLDERS[activeMarket] || "Search…";
      input.value = "";
      hideResults();
      input.focus();
    });
  });

  input.addEventListener("input", () => {
    const query = input.value.trim();
    clearTimeout(debounceTimer);

    if (query.length < 1) {
      hideResults();
      return;
    }

    debounceTimer = setTimeout(() => runSearch(query), 250);
  });

  document.addEventListener("click", (event) => {
    if (!resultsBox.contains(event.target) && event.target !== input) {
      hideResults();
    }
  });

  async function runSearch(query) {
    const requestId = ++lastRequestId;
    try {
      const response = await fetch(`/search?q=${encodeURIComponent(query)}&market=${activeMarket}`);
      const data = await response.json();
      if (requestId !== lastRequestId) return; // stale response, a newer query is in flight
      renderResults(data.results || []);
    } catch (err) {
      console.error("Search failed", err);
      renderResults([]);
    }
  }

  function renderResults(results) {
    resultsBox.innerHTML = "";

    if (results.length === 0) {
      const empty = document.createElement("div");
      empty.className = "search-empty";
      empty.textContent = "No matches found.";
      resultsBox.appendChild(empty);
      showResults();
      return;
    }

    results.forEach((result) => {
      const row = document.createElement("div");
      row.className = "search-result";

      const displaySymbol = (activeMarket === "crypto" ? result.symbol : result.display_symbol || result.symbol) || "";

      const label = document.createElement("span");
      label.innerHTML = `<span class="search-result__symbol">${escapeHtml(displaySymbol.toUpperCase())}</span><span class="search-result__name">${escapeHtml(result.name || "")}</span>`;

      const addBtn = document.createElement("button");
      addBtn.type = "button";
      addBtn.className = "search-result__add";
      addBtn.textContent = "Add";
      addBtn.addEventListener("click", () => addToWatchlist(result));

      row.appendChild(label);
      row.appendChild(addBtn);
      resultsBox.appendChild(row);
    });

    showResults();
  }

  function addToWatchlist(result) {
    const form = document.createElement("form");
    form.method = "post";
    form.action = "/watchlist/add";

    const symbol = activeMarket === "crypto" ? result.id : result.symbol;
    const displaySymbol = activeMarket === "crypto" ? result.symbol : (result.display_symbol || result.symbol);

    const fields = {
      market: activeMarket,
      symbol: symbol,
      display_symbol: displaySymbol,
      name: result.name || symbol,
    };

    Object.entries(fields).forEach(([key, value]) => {
      const field = document.createElement("input");
      field.type = "hidden";
      field.name = key;
      field.value = value;
      form.appendChild(field);
    });

    document.body.appendChild(form);
    form.submit();
  }

  function showResults() { resultsBox.classList.add("is-visible"); }
  function hideResults() { resultsBox.classList.remove("is-visible"); resultsBox.innerHTML = ""; }

  function escapeHtml(str) {
    const div = document.createElement("div");
    div.textContent = str;
    return div.innerHTML;
  }

  // Set the initial placeholder to match the default active tab
  input.placeholder = PLACEHOLDERS[activeMarket];
})();
