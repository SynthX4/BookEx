import assert from 'node:assert/strict';
import { writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const currentTheme = "document.documentElement.classList.contains('pf-v6-theme-dark')";

export async function selectTheme(evaluate, value) {
  await evaluate(`(() => {
    if (document.querySelector('#theme-panel').hidden) document.querySelector('#theme-toggle').click();
    document.querySelector('[data-theme="' + ${JSON.stringify(value)} + '"]').click();
    document.querySelector('#theme-toggle').click();
  })()`);
}

export async function checkThemeBehavior({ send, evaluate, until, navigate }) {
  const system = (value) => send('Emulation.setEmulatedMedia', {
    features: [{ name: 'prefers-color-scheme', value }],
  });
  const expectTheme = async (dark) => {
    await until(`${currentTheme} === ${dark}`);
    assert.equal(await evaluate("getComputedStyle(document.documentElement).colorScheme"), dark ? 'dark' : 'light');
    // The icon represents the saved preference, including System in either OS theme.
    // When the bundle is blocked the entire picker remains hidden.
    const icon = await evaluate(`(() => {
      if (document.querySelector('.theme-picker').hidden) return null;
      const visible = [...document.querySelectorAll('[data-theme-icon]')]
        .filter(icon => getComputedStyle(icon).display !== 'none');
      return {
        icons: visible.map(icon => icon.dataset.themeIcon),
        preference: document.documentElement.dataset.themePreference,
        label: document.querySelector('#theme-toggle').getAttribute('aria-label'),
        title: document.querySelector('#theme-toggle').title,
      };
    })()`);
    if (icon) {
      assert.deepEqual(icon.icons, [icon.preference]);
      assert.equal(icon.label, `Theme settings: ${icon.preference}`);
      assert.equal(icon.title, icon.label);
    }
  };

  await system('dark');
  await navigate('/');
  await expectTheme(true);
  assert.equal(await evaluate("document.querySelector('[data-theme][aria-pressed=\"true\"]').dataset.theme"), 'system');
  await system('light');
  await expectTheme(false);
  await system('dark');
  await expectTheme(true);

  // A saved explicit choice wins over OS changes and page navigation/reloads.
  await selectTheme(evaluate, 'light');
  await expectTheme(false);
  await navigate('/login/');
  await expectTheme(false);
  assert.equal(await evaluate("document.querySelector('[data-theme][aria-pressed=\"true\"]').dataset.theme"), 'light');
  await selectTheme(evaluate, 'dark');
  await system('light');
  await expectTheme(true);
  await evaluate('window.__themeReloadMarker = true');
  await send('Page.reload');
  await until("!window.__themeReloadMarker && document.readyState === 'complete' && !!document.querySelector('#theme-preference') && !document.querySelector('.theme-picker').hidden");
  await expectTheme(true);
  assert.equal(await evaluate("document.querySelector('[data-theme][aria-pressed=\"true\"]').dataset.theme"), 'dark');

  // Open with the keyboard, tab to Light, and activate with Space.
  const key = async (key, code, windowsVirtualKeyCode) => {
    await send('Input.dispatchKeyEvent', {
      type: 'keyDown', key, code, windowsVirtualKeyCode,
      ...(key === 'Enter' ? { text: '\r' } : key === ' ' ? { text: ' ' } : {}),
    });
    await send('Input.dispatchKeyEvent', { type: 'keyUp', key, code, windowsVirtualKeyCode });
  };
  await key('Tab', 'Tab', 9);
  await evaluate("document.querySelector('#theme-toggle').focus()");
  assert.equal(await evaluate("document.activeElement.matches(':focus-visible') && getComputedStyle(document.activeElement).outlineStyle !== 'none'"), true);
  await key('Enter', 'Enter', 13);
  assert.equal(await evaluate("document.querySelector('#theme-toggle').getAttribute('aria-expanded')"), 'true');
  await key('Tab', 'Tab', 9);
  await key('Tab', 'Tab', 9);
  assert.equal(await evaluate('document.activeElement.dataset.theme'), 'light');
  await key(' ', 'Space', 32);
  await expectTheme(false);
  await key('Escape', 'Escape', 27);
  assert.equal(await evaluate("document.querySelector('#theme-panel').hidden && document.activeElement.id === 'theme-toggle'"), true);
  await evaluate("document.querySelector('#theme-toggle').click(); document.querySelector('main').click()");
  assert.equal(await evaluate("document.querySelector('#theme-panel').hidden"), true);
  await evaluate("document.querySelector('#theme-toggle').click(); document.querySelector('.account-actions a').focus()");
  assert.equal(await evaluate("document.querySelector('#theme-panel').hidden"), true);

  await selectTheme(evaluate, 'system');
  await system('dark');
  await expectTheme(true);
  await navigate('/');
  assert.equal(await evaluate("document.querySelector('[data-theme][aria-pressed=\"true\"]').dataset.theme"), 'system');

  // Block the deferred application bundle: bootstrap must resolve before it.
  await evaluate("localStorage.setItem('bookex-theme', 'light')");
  await send('Network.setBlockedURLs', { urls: ['*dist/main.js*'] });
  await navigate('/login/');
  await expectTheme(false);
  assert.equal(await evaluate("document.querySelector('.theme-picker').hidden"), true);
  await send('Network.setBlockedURLs', { urls: [] });
  await evaluate("localStorage.setItem('bookex-theme', 'invalid-value')");
  await navigate('/');
  await expectTheme(true);
  assert.equal(await evaluate("document.querySelector('[data-theme][aria-pressed=\"true\"]').dataset.theme"), 'system');

  // A browser blocking storage must not break bootstrap or manual selection.
  const { identifier } = await send('Page.addScriptToEvaluateOnNewDocument', {
    source: `Storage.prototype.getItem = Storage.prototype.setItem = () => { throw new DOMException('Blocked', 'SecurityError'); };`,
  });
  await navigate('/');
  await expectTheme(true);
  await selectTheme(evaluate, 'light');
  await expectTheme(false);
  await send('Page.removeScriptToEvaluateOnNewDocument', { identifier });
  await navigate('/');
  await evaluate("localStorage.removeItem('bookex-theme')");
  await system('light');
  await navigate('/');
  await expectTheme(false);
}

export async function checkThemeSurfaces({ send, evaluate, until }, selectors) {
  const backgrounds = [];
  for (const preference of ['dark', 'light']) {
    await selectTheme(evaluate, preference);
    await until(`${currentTheme} === ${preference === 'dark'}`);
    // PF navigation animates text colors; measure contrast after it settles.
    await evaluate("Promise.all(document.getAnimations().map(animation => animation.finished.catch(() => {})))");
    backgrounds.push(await evaluate("getComputedStyle(document.querySelector('.content')).backgroundColor"));
    for (const selector of selectors) {
      const style = await evaluate(`(() => {
        const element = document.querySelector(${JSON.stringify(selector)});
        const style = getComputedStyle(element);
        // Resolve alpha backgrounds through ancestors to measure rendered contrast.
        const rgba = (value) => {
          const parts = value.match(/[\\d.]+/g).map(Number);
          return [...parts.slice(0, 3), parts[3] ?? 1];
        };
        const composite = (fg, bg) => fg.slice(0, 3).map((c, i) => c * fg[3] + bg[i] * (1 - fg[3]));
        const ancestors = [];
        for (let node = element; node; node = node.parentElement) ancestors.unshift(node);
        let background = [255, 255, 255];
        for (const node of ancestors) background = composite(rgba(getComputedStyle(node).backgroundColor), background);
        const foreground = composite(rgba(style.color), background);
        const luminance = (rgb) => rgb.map(c => c / 255)
          .map(c => c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4)
          .reduce((sum, c, i) => sum + c * [0.2126, 0.7152, 0.0722][i], 0);
        const values = [luminance(foreground), luminance(background)].sort((a, b) => a - b);
        return { contrast: (values[1] + 0.05) / (values[0] + 0.05), display: style.display };
      })()`);
      assert.notEqual(style.display, 'none', `${selector} visible in ${preference}`);
      assert.ok(style.contrast >= 4.5, `${selector} text contrast in ${preference}: ${style.contrast}`);
    }
    await send('Input.dispatchKeyEvent', { type: 'keyDown', key: 'Tab', code: 'Tab', windowsVirtualKeyCode: 9 });
    await send('Input.dispatchKeyEvent', { type: 'keyUp', key: 'Tab', code: 'Tab', windowsVirtualKeyCode: 9 });
    await evaluate(`document.querySelector(${JSON.stringify(selectors.at(-1))}).focus()`);
    assert.equal(await evaluate("document.activeElement.matches(':focus-visible') && parseFloat(getComputedStyle(document.activeElement).outlineWidth) >= 2"), true);
    await evaluate("document.querySelector('#theme-toggle').click()");
    for (const width of [360, 768, 1280]) {
      await send('Emulation.setDeviceMetricsOverride', { width, height: 900, deviceScaleFactor: 1, mobile: false });
      await until('document.documentElement.scrollWidth <= innerWidth');
      assert.equal(await evaluate("(() => { const r = document.querySelector('#theme-panel').getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth; })()"), true);
      assert.equal(await evaluate("(() => { const r = document.querySelector('[data-theme=dark]').getBoundingClientRect(); return document.querySelector('[data-theme=dark]').contains(document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2)); })()"), true);

    }
    const surface = selectors.includes('#table-striped') ? 'table' : 'form';
    const { data } = await send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: true });
    await writeFile(join(tmpdir(), `bookex-theme-${surface}-${preference}.png`), Buffer.from(data, 'base64'));
    await evaluate("document.querySelector('#theme-toggle').click()");
  }
  assert.notEqual(backgrounds[0], backgrounds[1], 'Page colors adapt to the theme');
  await selectTheme(evaluate, 'system');
}
