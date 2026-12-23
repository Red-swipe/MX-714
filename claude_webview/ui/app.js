// Mentis MX-714 | sends keypresses to Python and draws the returned state on the LCD.

(function () {
  const state = { shift: false, alpha: false };

  const lcd = document.getElementById('lcdDisplay');
  lcd.style.cssText += ';display:flex;flex-direction:column;justify-content:space-between;' +
    'box-sizing:border-box;padding:4px 8px;overflow:hidden;white-space:nowrap;color:#111';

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
    if (!s.poweredOn) return;
    const flags = (s.shift ? 'S ' : '') + (s.alpha ? 'A ' : '') + (s.modeName || '');
    let top = pretty(s.expression);
    let bottom = s.result === null ? '' : String(s.result);
    if (s.error) bottom = s.error;
    if (s.state === 'MENU') { top = 'MENU'; bottom = s.selectedMode; }
    if (s.state !== 'RESULT' && s.state !== 'MENU' && !s.error) {
      const c = s.cursorPosition;
      top = pretty(s.expression.slice(0, c)) + '|' + pretty(s.expression.slice(c));
    }
    lcd.append(
      line(flags, 'font-size:10px'),
      line(top, 'font-size:18px;direction:ltr;overflow:hidden'),
      line(bottom, 'font-size:22px;text-align:right;min-height:26px')
    );
  }

  function sendToPython(payload) {
    // pywebview injects window.pywebview.api once the bridge is ready.
    if (window.pywebview && window.pywebview.api && window.pywebview.api.press) {
      window.pywebview.api.press(payload).then(render).catch(function (err) {
        lcd.textContent = 'Bridge error: ' + err;
      });
    }
  }

  function handlePress(btn) {
    const key = btn.dataset.key;
    if (!key) return;

    // Which legend is this press meant to trigger?
    const payload = {
      key: key,
      action: (state.shift && btn.dataset.shift) || (state.alpha && btn.dataset.alpha) || key,
      shift: state.shift ? (btn.dataset.shift || null) : null,
      alpha: state.alpha ? (btn.dataset.alpha || null) : null,
      shiftActive: state.shift,
      alphaActive: state.alpha,
    };

    if (key === 'shift') {
      state.shift = !state.shift;
      document.body.classList.toggle('shift-on', state.shift);
    } else if (key === 'alpha') {
      state.alpha = !state.alpha;
      document.body.classList.toggle('alpha-on', state.alpha);
    } else {
      // Any other key consumes the modifiers, like the real calculator.
      state.shift = false;
      state.alpha = false;
      document.body.classList.remove('shift-on', 'alpha-on');
    }

    sendToPython(payload);
  }

  document.addEventListener('click', function (e) {
    const btn = e.target.closest('button[data-key]');
    if (btn) handlePress(btn);
  });

  // Block the browser context menu and text selection so it feels like an app.
  document.addEventListener('contextmenu', function (e) { e.preventDefault(); });
})();
