(() => {
  // Keep replay on the same authenticated deployment.  The old commercial
  // API origin can be unavailable or point at a different database, which
  // made the preserved replay page time out in Personal Edition staging.
  const backend = window.location.origin;
  const status = document.querySelector("#lab-status");
  const certificationStatus = document.querySelector("#certification-status");
  const certificationReport = document.querySelector("#certification-report");
  const certificationTitle = document.querySelector("#certification-title");
  const summary = document.querySelector("#summary");
  const rows = document.querySelector("#trades");
  const startInput = document.querySelector("#start");
  const endInput = document.querySelector("#end");
  const MAX_REPLAY_CALENDAR_YEARS = 5;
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
    const auth = window.FlowSignalAuth;
    const rawToken = String(
      auth?.sessionToken
      || sessionStorage.getItem("flowsignal_user_session_token")
      || ""
    ).trim();
    const token = rawToken === "__flowsignal_cookie_session__" ? "" : rawToken;
    const ownerToken = String(localStorage.getItem("flowsignal_session_token") || "").trim();
    const csrf = String(auth?.csrf || sessionStorage.getItem("flowsignal_csrf_token") || "").trim();
    const headers = token
      ? { Authorization: `FlowSignalUser ${token}` }
      : ownerToken
        ? { Authorization: `Bearer ${ownerToken}` }
        : {};
    // The Personal Edition auth layer also accepts its session cookie.  A
    // state-changing certification request still requires the CSRF token.
    if (csrf) headers["X-FlowSignal-CSRF"] = csrf;
    return headers;
  };
  const authenticatedFetch = (input, init) =>
    window.FlowSignalApi?.fetch ? window.FlowSignalApi.fetch(input, init) : window.fetch(input, init);

  function addCalendarYearsUtc(date, years) {
    const result = new Date(date.getTime());
    result.setUTCFullYear(result.getUTCFullYear() + years);
    return result;
  }

  async function pollResearchJob(jobId, label, onUpdate, path = "personal/research/jobs") {
    let transientFailures = 0;
    for (let attempt = 0; attempt < 1800; attempt += 1) {
      try {
        const response = await authenticatedFetch(
          `${backend}/${path}/${encodeURIComponent(jobId)}`,
          {
            credentials: "include", cache: "no-store", timeoutMs: 7000,
            headers: authenticatedHeaders(),
          }
        );
        const data = await response.json().catch(() => ({}));
        if (!response.ok) {
          const retryable = response.status === 408 || response.status === 429 || response.status >= 500;
          if (!retryable) throw new Error(data.detail || `${label} status failed (HTTP ${response.status})`);
          throw Object.assign(new Error(`${label} status temporarily unavailable (HTTP ${response.status})`), { retryable: true });
        }
        transientFailures = 0;
        if (typeof onUpdate === "function") onUpdate(data);
        if (data.status === "completed") return data.result || {};
        if (data.status === "failed") throw new Error(data.error || `${label} failed`);
      } catch (error) {
        const retryable = error?.retryable || error?.name === "TimeoutError" || error?.name === "AbortError" || /network|fetch|timeout/i.test(String(error?.message || ""));
        if (!retryable) throw error;
        transientFailures += 1;
        if (typeof onUpdate === "function") onUpdate({ status: "running", progress: null, stage: "status_retrying" });
        await new Promise(resolve => setTimeout(resolve, Math.min(8000, 1000 * Math.max(1, transientFailures))));
      }
      await new Promise(resolve => setTimeout(resolve, 2000));
    }
    throw new Error(`${label} did not finish within the polling window`);
  }

  const toDateInput = value => {
    const date = new Date(value);
    return Number.isNaN(date.getTime()) ? "" : date.toISOString().slice(0, 10);
  };

  async function discoverHistoryBounds() {
    const symbol = document.querySelector("#symbol").value;
    // Prefer the resumable archive when one is configured.  Otherwise use the
    // admitted closed-candle broker window and state that limitation instead of
    // presenting an apparently complete historical replay.
    const responses = await Promise.all(["15m", "5m"].map(async timeframe => {
      let coverage = null;
      try {
        const coverageResponse = await authenticatedFetch(
          `${backend}/research/historical/coverage?symbol=${symbol}&timeframe=${timeframe}`,
          { credentials: "include", cache: "no-store", headers: authenticatedHeaders() }
        );
        if (coverageResponse.ok) coverage = await coverageResponse.json();
      } catch (_) {
        // Fall through to the broker window; the status line remains truthful.
      }
      if (coverage?.archive_exists && coverage.first && coverage.last && coverage.rows) {
        return {
          timeframe,
          first: new Date(coverage.first).getTime(),
          last: new Date(coverage.last).getTime(),
          count: coverage.rows,
          source: "research_archive",
        };
      }
      const response = await authenticatedFetch(
        `${backend}/chart/candles-history?symbol=${symbol}&timeframe=${timeframe}&days=62`,
        { credentials: "include", cache: "no-store" }
      );
      if (!response.ok) throw new Error(`history ${timeframe} HTTP ${response.status}`);
      const payload = await response.json();
      const candles = Array.isArray(payload?.candles) ? payload.candles : [];
      const times = candles.map(candle => new Date(candle.timestamp || candle.time).getTime())
        .filter(value => Number.isFinite(value));
      if (!times.length) throw new Error(`no admitted ${timeframe} ${symbol} candles`);
      return {
        timeframe,
        first: Math.min(...times),
        last: Math.max(...times),
        count: times.length,
        source: payload?.source || "ctrader",
      };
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
    const archive = responses.every(item => item.source === "research_archive");
    status.textContent = `Available ${symbol} replay window: ${firstDate}–${lastDate} (${responses[0].count} M15 / ${responses[1].count} M5 candles; ${archive ? "research archive" : "bounded cTrader history"}).`;
  }

  function validateReplayRange() {
    if (!historyBounds) throw new Error("closed-candle history is still loading");
    const start = new Date(`${startInput.value}T00:00:00Z`);
    const end = new Date(`${endInput.value}T23:59:59Z`);
    if (Number.isNaN(start.getTime()) || Number.isNaN(end.getTime()) || end <= start) {
      throw new Error("choose a valid replay date range");
    }
    if (start.getTime() < historyBounds.first || end.getTime() > historyBounds.last + 24 * 3600 * 1000) {
      throw new Error(`range must be inside admitted ${document.querySelector("#symbol").value} history (${toDateInput(historyBounds.first)}–${toDateInput(historyBounds.last)})`);
    }
    if (end.getTime() > addCalendarYearsUtc(start, MAX_REPLAY_CALENDAR_YEARS).getTime()) {
      throw new Error(`replay range cannot exceed ${MAX_REPLAY_CALENDAR_YEARS} calendar years`);
    }
  }

  function renderReplayResult(data) {
    const replaySummary = data && data.summary ? data.summary : {};
    const trades = Array.isArray(data && data.trades) ? data.trades : [];
    summary.innerHTML = metrics.map(function (item) {
      const label = item[0], key = item[1], suffix = item[2] || "";
      const value = replaySummary[key];
      const shown = key === "total_r" || key === "max_drawdown_r"
        ? rValue(value)
        : String(value == null ? "—" : value) + (value == null ? "" : suffix);
      return "<div class=\"metric\"><span>" + label + "</span><strong>" + shown + "</strong></div>";
    }).join("");
    rows.innerHTML = trades.length ? trades.map(function (trade) {
      return "<tr class=\"result-" + String(trade.result || "unknown").toLowerCase().replaceAll("_", "-") + "\">"
        + "<td>" + new Date(trade.entry_timestamp).toLocaleString() + "</td><td>" + (trade.event_type || "") + "</td>"
        + "<td>" + (trade.side || "") + "</td><td>" + price(trade.entry) + "</td><td>" + price(trade.sl) + "</td>"
        + "<td>" + price(trade.tp1) + "</td><td>" + price(trade.tp2) + "</td><td>" + (trade.result || "") + "</td>"
        + "<td>" + rValue(trade.r_result) + "</td></tr>";
    }).join("") : "<tr><td colspan=\"9\">No simulated trades in this range.</td></tr>";
    const counts = data && data.candle_counts ? data.candle_counts : {};
    status.textContent = String(counts["15m"] || 0) + " M15 and " + String(counts["5m"] || 0)
      + " M5 candles replayed. No broker execution.";
  }

  async function resumeExistingJobs() {
    try {
      const response = await authenticatedFetch(
        backend + "/personal/research/jobs",
        { credentials: "include", cache: "no-store", timeoutMs: 7000, headers: authenticatedHeaders() }
      );
      if (!response.ok) return;
      const payload = await response.json().catch(function () { return {}; });
      const jobs = Array.isArray(payload.jobs) ? payload.jobs : [];
      const active = jobs
        .find(function (job) { return ["queued", "running"].includes(job.status); });
      if (!active) {
        const completed = jobs.find(function (job) { return job.status === "completed"; });
        if (!completed || !completed.result) return;
        if (completed.job_type === "certification") {
          const report = completed.result;
          const id = String(report.report_id || completed.result_id || "");
          certificationStatus.textContent = "Completed: " + (report.certification_status || "CONDITIONAL")
            + ". SHA-256 " + String(report.report_sha256 || "").slice(0, 16) + "…";
          if (id) {
            certificationReport.href = backend + "/personal/certification/report/" + encodeURIComponent(id);
            certificationReport.hidden = false;
          }
        } else if (completed.job_type === "replay") {
          renderReplayResult(completed.result);
        }
        return;
      }
      if (active.job_type === "certification") {
        const button = document.querySelector("#run-certification");
        button.disabled = true;
        certificationStatus.textContent = "Certification " + (active.progress || 0) + "% — " + (active.stage || "resuming") + "…";
        try {
          const data = await pollResearchJob(active.job_id, "Certification", function (update) {
            certificationStatus.textContent = "Certification " + (update.progress || 0) + "% — " + (update.stage || "working") + "…";
          }, "personal/certification/jobs");
          const id = String(data.report_id || "");
          if (id) {
            certificationStatus.textContent = "Completed: " + data.certification_status + ". SHA-256 " + String(data.report_sha256 || "").slice(0, 16) + "…";
            certificationReport.href = backend + "/personal/certification/report/" + encodeURIComponent(id);
            certificationReport.hidden = false;
          }
        } catch (error) {
          certificationStatus.textContent = error.message;
        } finally {
          button.disabled = false;
        }
      } else if (active.job_type === "replay") {
        const button = document.querySelector("#run-replay");
        button.disabled = true;
        status.textContent = "Replay " + (active.progress || 0) + "% — " + (active.stage || "resuming") + "…";
        try {
          const data = await pollResearchJob(active.job_id, "Replay", function (update) {
            status.textContent = "Replay " + (update.progress || 0) + "% — " + (update.stage || "working") + "…";
          });
          renderReplayResult(data);
        } catch (error) {
          status.textContent = error.message;
        } finally {
          button.disabled = false;
        }
      }
    } catch (_) {
      // A temporary listing failure must not disable the rest of Strategy Lab.
    }
  }

  async function refreshCertificationVersion() {
    try {
      const response = await authenticatedFetch(
        `${backend}/personal/certification/status`,
        { credentials: "include", cache: "no-store", timeoutMs: 7000, headers: authenticatedHeaders() }
      );
      if (!response.ok) return;
      const data = await response.json().catch(() => ({}));
      const engine = String(data.execution_engine_version || "").trim();
      const runner = String(data.certification_version || "").trim();
      if (certificationTitle && engine) {
        certificationTitle.textContent = `${engine} (${runner || "staging"})`;
      }
    } catch (_) {
      // A version-label failure must never disable replay or certification.
    }
  }

  document.querySelector("#run-replay").addEventListener("click", async () => {
    const button = document.querySelector("#run-replay");
    button.disabled = true;
    status.textContent = "Queueing deterministic replay…";
    rows.innerHTML = '<tr><td colspan="9">Loading…</td></tr>';
    try {
      validateReplayRange();
      const response = await authenticatedFetch(`${backend}/strategy-lab/replay`, {
        method: "POST", credentials: "include",
        headers: { "Content-Type": "application/json", ...authenticatedHeaders() },
        body: JSON.stringify({
          symbol: document.querySelector("#symbol").value,
          strategy: document.querySelector("#strategy").value,
          start: `${document.querySelector("#start").value}T00:00:00Z`,
          end: `${endInput.value}T23:59:59Z`,
        }),
      });
      const queued = await response.json();
      if (!response.ok) throw new Error(queued.detail || "Replay failed");
      if (!queued.job_id) throw new Error("Replay returned no job id");
      const data = await pollResearchJob(
        queued.job_id,
        "Replay",
        update => { status.textContent = `Replay ${update.progress || 0}% — ${update.stage || "working"}…`; }
      );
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
    } finally {
      button.disabled = false;
    }
  });

  document.querySelector("#run-certification").addEventListener("click", async () => {
    const button = document.querySelector("#run-certification");
    button.disabled = true;
    certificationStatus.textContent = "Queueing owner-authenticated read-only checks…";
    certificationReport.hidden = true;
    try {
      // Refresh the authoritative session first.  This repopulates the CSRF
      // token after a page transition or a cookie-only session restoration.
      await window.FlowSignalAuth?.session?.();
      const response = await authenticatedFetch(`${backend}/personal/certification/run`, {
        method: "POST", credentials: "include",
        headers: { "Content-Type": "application/json", ...authenticatedHeaders() },
        body: "{}",
      });
      const queued = await response.json();
      if (!response.ok) throw new Error(queued.detail || "Certification failed");
      if (!queued.job_id) throw new Error("Certification returned no job id");
      const data = await pollResearchJob(
        queued.job_id,
        "Certification",
        update => { certificationStatus.textContent = `Certification ${update.progress || 0}% — ${update.stage || "working"}…`; },
        "personal/certification/jobs"
      );
      const id = String(data.report_id || "");
      if (!id) throw new Error("Certification returned no report id");
      certificationStatus.textContent = `Completed: ${data.certification_status}. SHA-256 ${String(data.report_sha256 || "").slice(0, 16)}…`;
      certificationReport.href = `${backend}/personal/certification/report/${encodeURIComponent(id)}`;
      certificationReport.hidden = false;
    } catch (error) {
      certificationStatus.textContent = error.message;
    } finally {
      button.disabled = false;
    }
  });

  discoverHistoryBounds().catch(error => {
    historyBounds = null;
    status.textContent = `Replay history unavailable: ${error.message}`;
  });
  resumeExistingJobs();
  refreshCertificationVersion();
  document.querySelector("#symbol").addEventListener("change", () => {
    historyBounds = null;
    startInput.value = "";
    endInput.value = "";
    discoverHistoryBounds().catch(error => { status.textContent = `Replay history unavailable: ${error.message}`; });
  });
})();
