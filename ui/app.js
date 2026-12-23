// Mentis MX-714 | sends keypresses to Python and draws the returned state on the LCD.

(function () {
  const lcd = document.getElementById('lcdDisplay');
  if (!lcd) return;

  lcd.style.cssText += ';display:flex;flex-direction:column;justify-content:space-between;' +
    'box-sizing:border-box;padding:4px 8px;overflow:hidden;white-space:nowrap;color:#111';

  let bridgeReady = false;
  let bridgeInitError = null;
  let initTimer = null;
  let currentState = null;
  let nextRequestId = 0;
  let lastRenderedRequestId = 0;
  let queue = Promise.resolve();

  function line(text, css) {
    const el = document.createElement('div');
    el.textContent = text;
    el.style.cssText = css;
    return el;
  }

  function pretty(text) {
    return String(text).replace(/\*\*/g, '×10^').replace(/\*/g, '×').replace(/\//g, '÷');
  }

  function render(s) {
    lcd.replaceChildren();
    if (!s || typeof s !== 'object') return;
    if (!s.poweredOn && !s.error) return;
    const expression = typeof s.expression === 'string' ? s.expression : '';
    const cursor = Math.max(0, Math.min(expression.length, Number(s.cursorPosition) || 0));
    const flags = (s.shift ? 'S ' : '') + (s.alpha ? 'A ' : '') + (s.modeName || '');
    let top = pretty(expression);
    let bottom = (s.result === null || s.result === undefined) ? '' : String(s.result);
    if (s.error) bottom = String(s.error);
    if (s.state === 'MENU') {
      top = 'MENU';
      bottom = s.selectedMode === null || s.selectedMode === undefined ? '' : String(s.selectedMode);
    }
    if (s.state !== 'RESULT' && s.state !== 'MENU' && !s.error) {
      top = pretty(expression.slice(0, cursor)) + '|' + pretty(expression.slice(cursor));
    }
    lcd.append(
      line(flags, 'font-size:10px'),
      line(top, 'font-size:18px;direction:ltr;overflow:hidden'),
      line(bottom, 'font-size:22px;text-align:right;min-height:26px')
    );
  }

  function showBridgeMessage(top, bottom) {
    lcd.replaceChildren(
      line('BRIDGE ERROR', 'font-size:10px'),
      line(top, 'font-size:18px;direction:ltr;overflow:hidden'),
      line(bottom, 'font-size:22px;text-align:right;min-height:26px')
    );
  }

  function formatError(err) {
    if (err && typeof err === 'object') {
      if (typeof err.message === 'string' && err.message) return err.message;
      try {
        return JSON.stringify(err);
      } catch (ignored) {
        return String(err);
      }
    }
    return String(err);
  }

  function showBridgeError(message) {
    showBridgeMessage('Bridge error', message);
    console.error('MX-714 bridge error:', message);
  }

  function getApi() {
    return (window.pywebview && window.pywebview.api) ? window.pywebview.api : null;
  }

  function hasBridge() {
    const api = getApi();
    return !!(api &&
      typeof api.get_state === 'function' &&
      typeof api.press === 'function');
  }

  function applyState(state) {
    currentState = state;
    document.body.classList.toggle('shift-on', !!state.shift);
    document.body.classList.toggle('alpha-on', !!state.alpha);
    render(state);
  }

  function scheduleRequest(label, perform) {
    const requestId = ++nextRequestId;
    queue = queue.then(function () {
      return Promise.resolve()
        .then(perform)
        .then(function (state) {
          if (!state || typeof state !== 'object') {
            throw new Error('Malformed state returned for ' + label);
          }
          if (requestId < lastRenderedRequestId) return state;
          lastRenderedRequestId = requestId;
          applyState(state);
          return state;
        })
        .catch(function (err) {
          if (requestId < lastRenderedRequestId) return null;
          lastRenderedRequestId = requestId;
          showBridgeError('Bridge error: ' + formatError(err));
          return null;
        });
    });
    return queue;
  }

  function failBridge(message) {
    bridgeReady = false;
    bridgeInitError = message;
    if (initTimer !== null) {
      clearTimeout(initTimer);
      initTimer = null;
    }
    showBridgeError('Bridge unavailable: ' + message);
  }

  function initializeBridge() {
    if (bridgeReady) return;
    if (!hasBridge()) {
      failBridge('PyWebView API is not available (window.pywebview.api.get_state/press missing)');
      return;
    }
    bridgeReady = true;
    bridgeInitError = null;
    if (initTimer !== null) {
      clearTimeout(initTimer);
      initTimer = null;
    }
    scheduleRequest('get_state', function () {
      const api = getApi();
      if (!api || typeof api.get_state !== 'function') {
        throw new Error('PyWebView API is not available');
      }
      return api.get_state();
    });
  }

  function buildPayload(btn) {
    const key = btn.dataset.key;
    const s = currentState || {};
    const shiftActive = !!s.shift;
    const alphaActive = !!s.alpha;
    const shiftLabel = btn.dataset.shift || null;
    const alphaLabel = btn.dataset.alpha || null;
    const action = (shiftActive && shiftLabel) || (alphaActive && alphaLabel) || key;
    const payload = {
      key: key,
      action: action,
      shift: shiftActive ? shiftLabel : null,
      alpha: alphaActive ? alphaLabel : null,
      shiftActive: shiftActive,
      alphaActive: alphaActive,
    };
    if (/^[0-9]$/.test(key) &&
        s.state === 'MENU' &&
        typeof s.menuPage === 'number' &&
        typeof s.menuIndex === 'number') {
      payload.menuPage = s.menuPage;
      payload.menuIndex = s.menuIndex;
    }
    return payload;
  }

  function handlePress(btn) {
    const key = btn.dataset.key;
    if (!key) return;
    if (!bridgeReady) {
      if (bridgeInitError) {
        showBridgeError('Bridge unavailable: ' + bridgeInitError);
      } else {
        showBridgeMessage('Bridge starting', 'Waiting for PyWebView readiness...');
      }
      console.warn('MX-714 key press ignored: bridge not ready (' + key + ')');
      return;
    }
    scheduleRequest('press ' + key, function () {
      const api = getApi();
      if (!api || typeof api.press !== 'function') {
        throw new Error('PyWebView API is not available');
      }
      return api.press(buildPayload(btn));
    });
  }

  window.addEventListener('pywebviewready', initializeBridge, { once: true });
  if (hasBridge()) {
    initializeBridge();
  } else {
    initTimer = setTimeout(function () {
      initTimer = null;
      if (!bridgeReady && !bridgeInitError) {
        failBridge('Timed out waiting for PyWebView readiness');
      }
    }, 10000);
  }

  document.addEventListener('click', function (e) {
    const btn = e.target.closest('button[data-key]');
    if (btn) handlePress(btn);
  });

  // Block the browser context menu and text selection so it feels like an app.
  document.addEventListener('contextmenu', function (e) { e.preventDefault(); });
})();
