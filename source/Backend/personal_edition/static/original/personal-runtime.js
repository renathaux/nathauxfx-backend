/* NathauxFX Personal Edition compatibility layer.
 *
 * The original dashboard remains the visual and interaction surface.  This
 * small layer removes only commercial-only controls that would otherwise call
 * the retired public/multi-user or Paper Trading APIs.  Charts, manual live
 * trading, account selection, history, performance, backtesting and replay
 * remain owned by the original components.
 */
(function () {
  'use strict';
  const hide = (id) => {
    const node = document.getElementById(id);
    if (!node) return;
    node.classList.add('hidden');
    node.setAttribute('aria-hidden', 'true');
    node.style.setProperty('display', 'none', 'important');
  };

  function disablePaperControls() {
    [
      'menuPaperBtn', 'paperModal', 'paperAutoSection', 'paperAutoToggleBtn',
      'paperPageBtn', 'paperHistoryList', 'flowsignalTradingModeSelector',
    ].forEach(hide);
    document.querySelectorAll('select option[value="PAPER"]').forEach((option) => option.remove());
    document.querySelectorAll('[data-trading-mode="PAPER"]').forEach(hide);
  }

  function removeCommercialAccessUi() {
    ['menuAccessRequestsBtn', 'accessRequestsModal', 'strategyLabBtn'].forEach(hide);
    // The active strategy settings panel is intentionally retained: it is the
    // single owner-editable strategy, not the removed Strategy Studio.
  }

  function apply() {
    disablePaperControls();
    removeCommercialAccessUi();
    document.documentElement.dataset.nathauxfxPersonal = 'true';
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', apply, { once: true });
  else apply();
  window.addEventListener('load', apply, { once: true });
})();
