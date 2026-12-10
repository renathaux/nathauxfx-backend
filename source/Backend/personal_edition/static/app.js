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
    $('auto-state').textContent = status.auto_enabled ? 'ON' : 'OFF';
    const accounts = await json('/personal/accounts');
    const selector = $('account-selector');
    const active = accounts.active_account_id || (status.account || {}).account_id || '';
    selector.innerHTML = '';
    for (const account of (accounts.accounts || [])) {
      const option = document.createElement('option');
      option.value = account.account_id || account.id || '';
      option.textContent = `${option.value} · ${(account.env || account.mode || 'demo').toUpperCase()}`;
      option.selected = String(option.value) === String(active);
      selector.appendChild(option);
    }
    $('status').textContent = JSON.stringify(status, null, 2);
    const panel = await json('/panel-data');
    for (const symbol of ['EURUSD','XAUUSD']) {
      const plan = panel[symbol] || {}; $(`${symbol.toLowerCase()}-price`).textContent = plan.price || '—';
      draw($(`${symbol.toLowerCase()}-chart`), (((panel.candles || {})[symbol] || {})['5m'] || []).slice(-120));
    }
  };
  $('login-form').addEventListener('submit', async (event) => { event.preventDefault(); $('login-error').textContent=''; try { const result = await json('/auth/login', {method:'POST', body:JSON.stringify({email:$('email').value,password:$('password').value})}); sessionStorage.setItem(csrfKey, result.csrf_token || ''); show(true); await refresh(); } catch (error) { $('login-error').textContent = error.message; show(false); } });
  $('logout').addEventListener('click', async () => { await json('/auth/logout', {method:'POST'}).catch(()=>{}); sessionStorage.removeItem(csrfKey); show(false); });
  $('account-selector').addEventListener('change', async () => { try { await json('/personal/select-account', {method:'POST', body:JSON.stringify({account_id:$('account-selector').value})}); await refresh(); } catch (error) { alert(error.message); await refresh(); } });
  $('auto-toggle').addEventListener('click', async () => { const current=$('auto-state').textContent === 'ON'; const enable=!current; if (enable && !confirm('Authorize automatic execution for the selected cTrader account?')) return; try { await json('/personal/live-auto', {method:'POST', body:JSON.stringify({enabled:enable, owner_authorized:enable, live_account_confirmed:enable, source:'personal_dashboard'})}); await refresh(); } catch (error) { alert(error.message); } });
  $('send-order').addEventListener('click', async () => { try { const result=await json('/personal/manual-order',{method:'POST',body:$('order-json').value}); $('order-result').textContent=JSON.stringify(result,null,2); } catch(error) { $('order-result').textContent=error.message; } });
  json('/auth/session').then(result => { show(Boolean(result.authenticated)); if (result.authenticated) { sessionStorage.setItem(csrfKey, result.csrf_token || ''); refresh().catch(error => $('status').textContent=error.message); } });
})();
