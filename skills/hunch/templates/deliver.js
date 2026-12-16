/* Hunch · deliver.js: inlined into every page by make_page.py (marker: /*__DELIVER__*\/).
 * Gets a result to Claude however the page was opened, and never only to the console:
 *   1. Sticky review server (POST /__review/sidecar)   2. Sticky's VS Code tab → Claude chat input (review:send)
 *   3. copy to clipboard (execCommand, then async API)   4. in-page dialog: text to copy + full JSON download
 * Also: a Connected / Not connected badge, and localStorage autosave of marks and comments. */
window.VT = (() => {
  const CHAT_LIMIT = 3900;                        // the VS Code extension cuts messages at 4000 chars
  let vscodeOrigin = null, badgeEl = null;
  addEventListener('message', (e) => {            // same handshake as Sticky's overlay.js
    if (e.source === window.parent && /^vscode-webview:\/\//.test(e.origin) && e.data && e.data.type === 'review:host') { vscodeOrigin = e.origin; badge(); }
  });
  const tag = () => document.querySelector('script[data-review-token]');   // injected at the end of <body> by the Sticky server
  const connected = () => !!tag() || !!vscodeOrigin;
  const filePath = () => { const t = tag(); return (t && t.dataset.reviewFile) || decodeURIComponent(location.pathname); };
  const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

  /* ---------- styles for badge + dialog (use the page's CSS variables) ---------- */
  const css = document.createElement('style');
  css.textContent = `
    .vt-badge{display:inline-flex;align-items:center;gap:6px;font-size:12px;font-weight:600;white-space:nowrap;padding:0 10px;min-height:28px;border-radius:9999px;cursor:help}
    .vt-badge::before{content:"";width:8px;height:8px;border-radius:50%;background:currentColor}
    .vt-badge.on{color:var(--green,#30D158);background:rgba(48,209,88,.12)}
    .vt-badge.off{color:var(--orange,#FF9F0A);background:rgba(255,159,10,.12)}
    .vt-dlg{position:fixed;inset:0;z-index:1000;display:grid;place-items:center;background:rgba(0,0,0,.55);padding:20px}
    .vt-dlg[hidden]{display:none}
    .vt-card{width:min(720px,100%);border-radius:20px;border:1px solid var(--border,rgba(255,255,255,.14));background:var(--glass,rgba(28,28,30,.85));color:var(--text,#f5f5f7);
      -webkit-backdrop-filter:blur(40px) saturate(180%);backdrop-filter:blur(40px) saturate(180%);padding:20px;box-shadow:0 24px 80px rgba(0,0,0,.5)}
    .vt-card h2{font-size:18px;font-weight:600;letter-spacing:-.01em;margin-bottom:6px;display:flex;justify-content:space-between;align-items:center}
    .vt-card p{font-size:13px;color:var(--muted,rgba(245,245,247,.6));line-height:1.5;margin-bottom:12px}
    .vt-card textarea{width:100%;height:240px;resize:vertical;border-radius:12px;border:1px solid var(--border,rgba(255,255,255,.14));background:var(--glass-2,rgba(255,255,255,.06));
      color:var(--text,#f5f5f7);font:12.5px/1.5 ui-monospace,SFMono-Regular,Menlo,monospace;padding:10px 12px}
    .vt-row{display:flex;gap:10px;justify-content:flex-end;margin-top:12px;flex-wrap:wrap}
    .vt-row button,.vt-x{min-height:44px;padding:0 18px;border-radius:12px;border:1px solid var(--border,rgba(255,255,255,.14));background:var(--glass-2,rgba(255,255,255,.06));
      color:var(--text,#f5f5f7);font:inherit;font-size:14px;font-weight:600;cursor:pointer}
    .vt-row .vt-primary{background:var(--blue,#0A84FF);border-color:var(--blue,#0A84FF);color:#fff}
    .vt-x{min-width:44px;padding:0;font-size:18px;line-height:1}
    .vt-clear{background:none;border:0;color:var(--faint,rgba(245,245,247,.4));font:inherit;font-size:12px;text-decoration:underline;cursor:pointer;min-height:44px;padding:0 4px}`;
  document.head.appendChild(css);

  /* ---------- badge ---------- */
  function mountBadge(el) {
    badgeEl = el; badge(); setTimeout(badge, 800); setTimeout(badge, 2500);
    // the server's token tag comes after this script, at the end of <body>: check again once it's parsed
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', badge);
  }
  function badge() {
    if (!badgeEl) return;
    const c = connected();
    badgeEl.className = 'vt-badge ' + (c ? 'on' : 'off');
    badgeEl.textContent = c ? 'Connected' : 'Not connected';
    badgeEl.title = c ? (tag() ? 'Saving goes straight to Claude (review server).' : 'Saving sends the result to the Claude chat in VS Code.')
      : 'Opened as a plain file, so saving copies the result for you to paste into the Claude chat. To connect: ask Claude to open this page, or right-click it in VS Code → Review with Claude. Your marks are kept either way.';
  }

  /* ---------- copy ---------- */
  function legacyCopy(text) {
    try { const t = document.createElement('textarea'); t.value = text; t.setAttribute('readonly', ''); t.style.cssText = 'position:fixed;left:-9999px;top:0;opacity:0';
      document.body.appendChild(t); t.select(); t.setSelectionRange(0, text.length); const ok = document.execCommand('copy'); t.remove(); return ok; } catch (e) { return false; }
  }
  async function copyText(text) {
    if (legacyCopy(text)) return true;            // synchronous: still inside the click, works on file:// and in webviews
    try { await navigator.clipboard.writeText(text); return true; } catch (e) { return false; }
  }

  /* ---------- dialog (last resort, and on demand) ---------- */
  let dlg;
  function openDialog(text, data, filename) {
    if (!dlg) {
      dlg = document.createElement('div'); dlg.className = 'vt-dlg'; dlg.hidden = true; dlg.setAttribute('role', 'dialog'); dlg.setAttribute('aria-modal', 'true');
      dlg.innerHTML = `<div class="vt-card"><h2><span>Copy this to Claude</span><button class="vt-x" aria-label="Close">×</button></h2>
        <p>This page couldn't hand the result over by itself. Press <b>Copy</b> (or ⌘C, as the text is selected) and paste it into the Claude chat, or download the file and tell Claude where it is.</p>
        <textarea readonly aria-label="Result"></textarea>
        <div class="vt-row"><button class="vt-dl">Download .json</button><button class="vt-primary vt-cp">Copy</button></div></div>`;
      document.body.appendChild(dlg);
      dlg.querySelector('.vt-x').onclick = () => (dlg.hidden = true);
      dlg.addEventListener('click', (e) => { if (e.target === dlg) dlg.hidden = true; });
      addEventListener('keydown', (e) => { if (e.key === 'Escape' && dlg && !dlg.hidden) dlg.hidden = true; });
    }
    const ta = dlg.querySelector('textarea'); ta.value = text;
    dlg.querySelector('.vt-cp').onclick = async (e) => { const ok = await copyText(text); e.target.textContent = ok ? 'Copied: paste it in Claude' : 'Select all and press ⌘C'; if (!ok) { ta.focus(); ta.select(); } };
    dlg.querySelector('.vt-dl').onclick = () => {
      const blob = new Blob([JSON.stringify(data, null, 1)], { type: 'application/json' }), a = document.createElement('a');
      a.href = URL.createObjectURL(blob); a.download = filename; document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 500);
    };
    dlg.hidden = false; ta.focus(); ta.select();
  }

  /* ---------- deliver: try each route in turn ---------- */
  async function deliver({ kind, data, chatText, filename }) {
    if (!connected()) {                           // copy straight away, while the click still counts as a user gesture
      if (await copyText(chatText)) return 'copy';
      openDialog(chatText, data, filename); return 'dialog';
    }
    const t = tag();
    if (t) {
      try {
        const r = await fetch('/__review/sidecar', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Review-Token': t.dataset.reviewToken },
          body: JSON.stringify({ path: t.dataset.reviewPath, kind, data }) });
        if (r.ok) return 'server';
      } catch (e) { /* next route */ }
    }
    if (vscodeOrigin && chatText.length <= CHAT_LIMIT) { window.parent.postMessage({ type: 'review:send', text: chatText }, vscodeOrigin); return 'vscode'; }
    if (await copyText(chatText)) return 'copy';
    openDialog(chatText, data, filename); return 'dialog';
  }
  const MESSAGES = {
    server: 'Saved. Tell Claude: <code>done</code>.',
    vscode: 'Sent to the Claude chat. Press Enter there.',
    copy: 'Copied. Paste it into the Claude chat (⌘V).',
    dialog: null,
  };

  /* ---------- autosave ---------- */
  function store(id) {
    const key = 'vt:' + id; let timer;
    return {
      load() { try { return JSON.parse(localStorage.getItem(key) || 'null'); } catch (e) { return null; } },
      save(obj) { clearTimeout(timer); timer = setTimeout(() => { try { localStorage.setItem(key, JSON.stringify(obj)); } catch (e) { /* storage off */ } }, 250); },
      saveNow(obj) { try { localStorage.setItem(key, JSON.stringify(obj)); } catch (e) { /* storage off */ } },
      clear() { clearTimeout(timer); try { localStorage.removeItem(key); } catch (e) { /* storage off */ } },
    };
  }

  return { deliver, MESSAGES, mountBadge, copyText, openDialog, store, filePath, connected, esc, _test: { setHost: (o) => { vscodeOrigin = o; badge(); } } };
})();
