(() => {
  const csrfKey = 'nathauxfx_personal_csrf';
  const $ = (id) => document.getElementById(id);
  const json = async (url, options = {}) => {
    const headers = {'Content-Type': 'application/json', ...(options.headers || {})};
    const csrf = sessionStorage.getItem(csrfKey);
    if (csrf) headers['X-CSRF-Token'] = csrf;
    const response = await fetch(url, {...options, headers, credentials:'same-origin', cache:'no-store'});
    const body = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(body.detail || `HTTP ${response.status}`);
    return body;
  };
  const show = (authenticated) => {
    $('login-card').classList.toggle('hidden', authenticated);
    $('dashboard').classList.toggle('hidden', !authenticated);
    $('logout').classList.toggle('hidden', !authenticated);
  };
  const draw = (canvas, candles) => {
    if (!canvas || !Array.isArray(candles) || candles.length < 2) return;
    const ctx = canvas.getContext('2d'), width = canvas.clientWidth || 500, height = 150;
    const ratio = window.devicePixelRatio || 1; canvas.width = width * ratio; canvas.height = height * ratio; ctx.scale(ratio, ratio); ctx.clearRect(0,0,width,height);
    const values = candles.map(c => Number(c.close)).filter(Number.isFinite); if (values.length < 2) return;
    const min = Math.min(...values), max = Math.max(...values), span = max - min || 1;
    ctx.strokeStyle = '#2e90fa'; ctx.lineWidth = 2; ctx.beginPath();
    values.forEach((value, i) => { const x = i * width / (values.length - 1); const y = height - 10 - ((value - min) / span) * (height - 20); i ? ctx.lineTo(x,y) : ctx.moveTo(x,y); }); ctx.stroke();
  };
  const refresh = async () => {
    const status = await json('/personal/status');
    const recovery = await json('/personal/recovery-status');
    $('strategy-version').textContent = `${status.strategy.version} · ${status.strategy.profile || ''}`;
    $('strategy-hash').textContent = status.strategy.source_hash;
    $('recovery-state').textContent = recovery.status || 'READ-ONLY';
    $('recovery-reason').textContent = recovery.reason || (recovery.receipt_hash ? `receipt ${recovery.receipt_hash.slice(0, 12)}…` : 'execution disabled');
    $('paper-state').textContent = status.paper_auto_enabled ? 'ON' : 'OFF';
    $('live-state').textContent = status.live_auto_enabled ? 'ON' : 'OFF';
    $('status').textContent = JSON.stringify(status, null, 2);
    const panel = await json('/panel-data');
    for (const symbol of ['EURUSD','XAUUSD']) {
      const plan = panel[symbol] || {}; $(`${symbol.toLowerCase()}-price`).textContent = plan.price || '—';
      draw($(`${symbol.toLowerCase()}-chart`), (((panel.candles || {})[symbol] || {})['5m'] || []).slice(-120));
    }
  };
  $('login-form').addEventListener('submit', async (event) => { event.preventDefault(); $('login-error').textContent=''; try { const result = await json('/auth/login', {method:'POST', body:JSON.stringify({email:$('email').value,password:$('password').value})}); sessionStorage.setItem(csrfKey, result.csrf_token || ''); show(true); await refresh(); } catch (error) { $('login-error').textContent = error.message; show(false); } });
  $('logout').addEventListener('click', async () => { await json('/auth/logout', {method:'POST'}).catch(()=>{}); sessionStorage.removeItem(csrfKey); show(false); });
  document.querySelectorAll('[data-auto]').forEach(button => button.addEventListener('click', async () => { const mode=button.dataset.auto; const current=$(mode === 'paper' ? 'paper-state' : 'live-state').textContent === 'ON'; try { await json(`/personal/${mode}-auto`, {method:'POST', body:JSON.stringify({enabled:!current, source:'personal_dashboard'})}); await refresh(); } catch (error) { alert(error.message); } }));
  $('send-order').addEventListener('click', async () => { try { const result=await json('/personal/manual-order',{method:'POST',body:$('order-json').value}); $('order-result').textContent=JSON.stringify(result,null,2); } catch(error) { $('order-result').textContent=error.message; } });
  json('/auth/session').then(result => { show(Boolean(result.authenticated)); if (result.authenticated) { sessionStorage.setItem(csrfKey, result.csrf_token || ''); refresh().catch(error => $('status').textContent=error.message); } });
})();
