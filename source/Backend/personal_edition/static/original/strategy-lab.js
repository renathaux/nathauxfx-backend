(() => {
  // Keep replay on the same authenticated deployment.  The old commercial
  // API origin can be unavailable or point at a different database, which
  // made the preserved replay page time out in Personal Edition staging.
  const backend = window.location.origin;
  const status = document.querySelector("#lab-status");
  const summary = document.querySelector("#summary");
  const rows = document.querySelector("#trades");
  const startInput = document.querySelector("#start");
  const endInput = document.querySelector("#end");
  const MAX_REPLAY_DAYS = 120;
  let historyBounds = null;
  const metrics = [
    ["Trades", "total_simulated_trades"], ["Full wins", "full_tp2_wins"],
    ["Protected wins", "protected_wins"], ["Losses", "losses"],
    ["Win rate", "win_rate", "%"], ["Total R", "total_r", "R"],
    ["Max drawdown", "max_drawdown_r", "R"],
  ];
  const price = value => Number.isFinite(Number(value)) ? Number(value).toFixed(5) : "—";
  const rValue = value => {
    if (!Number.isFinite(Number(value))) return "—";
    const numeric = Number(value);
    return `<span class="${numeric < 0 ? "negative-r" : numeric > 0 ? "positive-r" : "neutral-r"}">${numeric.toFixed(2)}R</span>`;
  };
  const authenticatedHeaders = () => {
    const token = String(sessionStorage.getItem("flowsignal_user_session_token") || "").trim();
    return token ? { Authorization: `FlowSignalUser ${token}` } : {};
  };

  const toDateInput = value => {
    const date = new Date(value);
    return Number.isNaN(date.getTime()) ? "" : date.toISOString().slice(0, 10);
  };

  async function discoverHistoryBounds() {
    // Strategy Lab must use the same admitted, closed cTrader candles as the
    // dashboard.  The old fixed 2026-08-22 default predates the available
    // personal-runtime window and produced a truthful but empty replay.
    const responses = await Promise.all(["15m", "5m"].map(async timeframe => {
      const response = await fetch(
        `${backend}/chart/candles-history?symbol=EURUSD&timeframe=${timeframe}&days=62`,
        { credentials: "include", cache: "no-store" }
      );
      if (!response.ok) throw new Error(`history ${timeframe} HTTP ${response.status}`);
      const payload = await response.json();
      const candles = Array.isArray(payload?.candles) ? payload.candles : [];
      const times = candles.map(candle => new Date(candle.timestamp || candle.time).getTime())
        .filter(value => Number.isFinite(value));
      if (!times.length) throw new Error(`no admitted ${timeframe} EURUSD candles`);
      return { timeframe, first: Math.min(...times), last: Math.max(...times), count: times.length };
    }));
    const first = Math.max(...responses.map(item => item.first));
    const last = Math.min(...responses.map(item => item.last));
    if (!(last > first)) throw new Error("no overlapping closed 5m/15m history");
    historyBounds = { first, last, responses };
    const firstDate = toDateInput(first);
    const lastDate = toDateInput(last);
    startInput.min = firstDate;
    startInput.max = lastDate;
    endInput.min = firstDate;
    endInput.max = lastDate;
    startInput.value = firstDate;
    endInput.value = lastDate;
    status.textContent = `Available EURUSD replay window: ${firstDate}–${lastDate} (${responses[0].count} M15 / ${responses[1].count} M5 candles).`;
  }

  function validateReplayRange() {
    if (!historyBounds) throw new Error("closed-candle history is still loading");
    const start = new Date(`${startInput.value}T00:00:00Z`);
    const end = new Date(`${endInput.value}T23:59:59Z`);
    if (Number.isNaN(start.getTime()) || Number.isNaN(end.getTime()) || end <= start) {
      throw new Error("choose a valid replay date range");
    }
    if (start.getTime() < historyBounds.first || end.getTime() > historyBounds.last + 24 * 3600 * 1000) {
      throw new Error(`range must be inside admitted cTrader history (${toDateInput(historyBounds.first)}–${toDateInput(historyBounds.last)})`);
    }
    if ((end - start) / 86400000 > MAX_REPLAY_DAYS) {
      throw new Error(`replay range cannot exceed ${MAX_REPLAY_DAYS} days`);
    }
  }

  document.querySelector("#run-replay").addEventListener("click", async () => {
    status.textContent = "Running deterministic replay…";
    rows.innerHTML = '<tr><td colspan="9">Loading…</td></tr>';
    try {
      validateReplayRange();
      const response = await fetch(`${backend}/strategy-lab/replay`, {
        method: "POST", credentials: "include",
        headers: { "Content-Type": "application/json", ...authenticatedHeaders() },
        body: JSON.stringify({
          symbol: document.querySelector("#symbol").value,
          strategy: document.querySelector("#strategy").value,
          start: `${document.querySelector("#start").value}T00:00:00Z`,
          end: `${endInput.value}T23:59:59Z`,
        }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Replay failed");
      const replaySummary = data?.summary || {};
      const trades = Array.isArray(data?.trades) ? data.trades : [];
      summary.innerHTML = metrics.map(([label, key, suffix=""]) => {
        const value = replaySummary[key];
        const shown = key === "total_r" || key === "max_drawdown_r"
          ? rValue(value)
          : `${value ?? "—"}${value == null ? "" : suffix}`;
        return `<div class="metric"><span>${label}</span><strong>${shown}</strong></div>`;
      }).join("");
      rows.innerHTML = trades.length ? trades.map(trade => `<tr class="result-${String(trade.result || "unknown").toLowerCase().replaceAll("_", "-")}">
        <td>${new Date(trade.entry_timestamp).toLocaleString()}</td><td>${trade.event_type}</td>
        <td>${trade.side}</td><td>${price(trade.entry)}</td><td>${price(trade.sl)}</td>
        <td>${price(trade.tp1)}</td><td>${price(trade.tp2)}</td><td>${trade.result}</td>
        <td>${rValue(trade.r_result)}</td></tr>`).join("")
        : '<tr><td colspan="9">No simulated trades in this range.</td></tr>';
      status.textContent = `${data.candle_counts["15m"]} M15 and ${data.candle_counts["5m"]} M5 candles replayed. No broker execution.`;
    } catch (error) {
      status.textContent = error.message;
      rows.innerHTML = '<tr><td colspan="9">Replay unavailable.</td></tr>';
    }
  });

  discoverHistoryBounds().catch(error => {
    historyBounds = null;
    status.textContent = `Replay history unavailable: ${error.message}`;
  });
})();
