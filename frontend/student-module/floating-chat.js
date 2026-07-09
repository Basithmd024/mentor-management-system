/* floating-chat.js — include at bottom of any student page body */
/* <script src="floating-chat.js"></script> */
(function () {
  const pageOrigin = window.location.origin;
  const defaultBase = (
    pageOrigin &&
    pageOrigin !== 'null' &&
    pageOrigin !== 'file://' &&
    (window.location.hostname !== 'localhost' && window.location.hostname !== '127.0.0.1'
      ? pageOrigin
      : `${window.location.protocol}//${window.location.hostname}:8000`)
  ) || 'http://127.0.0.1:8000';
  const API_BASE = localStorage.getItem('API_BASE') || defaultBase;

  // ── Floating button ─────────────────────────────────────────────────
  const btn = document.createElement('button');
  btn.id = 'floatingChatBtn';
  btn.setAttribute('aria-label', 'Open chat with mentor');
  btn.style.cssText = `
    position:fixed;bottom:24px;right:24px;z-index:9999;
    width:54px;height:54px;border-radius:50%;border:none;cursor:pointer;
    background:linear-gradient(135deg,#1e3c72,#2a5298);color:#fff;
    box-shadow:0 4px 18px rgba(30,60,114,0.4);display:flex;align-items:center;justify-content:center;
    transition:transform .2s,box-shadow .2s;`;
  btn.innerHTML = `<svg width="22" height="22" viewBox="0 0 24 24" fill="currentColor"><path d="M20 2H4c-1.1 0-2 .9-2 2v18l4-4h14c1.1 0 2-.9 2-2V4c0-1.1-.9-2-2-2z"/></svg>`;
  btn.onmouseover = () => btn.style.transform = 'scale(1.1)';
  btn.onmouseout = () => btn.style.transform = '';

  const badge = document.createElement('span');
  badge.style.cssText = `
    position:absolute;top:-4px;right:-4px;background:#ef4444;color:#fff;
    border-radius:50%;width:18px;height:18px;font-size:.65rem;font-weight:700;
    display:none;align-items:center;justify-content:center;border:2px solid #0f172a;`;
  btn.appendChild(badge);
  document.body.appendChild(btn);

  // ── Modal ────────────────────────────────────────────────────────────
  const modal = document.createElement('div');
  modal.style.cssText = `
    display:none;position:fixed;bottom:90px;right:24px;z-index:9998;
    width:360px;height:500px;border-radius:16px;overflow:hidden;
    box-shadow:0 8px 40px #000a;border:1px solid #1e3a5f;background:#0f172a;`;
  modal.innerHTML = `<iframe src="chat.html" style="width:100%;height:100%;border:none;" title="Chat with Mentor"></iframe>`;
  document.body.appendChild(modal);

  // ── Toggle ───────────────────────────────────────────────────────────
  let open = false;
  btn.addEventListener('click', () => {
    open = !open;
    modal.style.display = open ? 'block' : 'none';
    if (open) { badge.style.display = 'none'; badge.textContent = ''; lastCount = 0; }
  });
  document.addEventListener('keydown', e => { if (e.key === 'Escape' && open) { open = false; modal.style.display = 'none'; } });

  // ── Unread badge polling ─────────────────────────────────────────────
  let lastCount = 0;
  async function pollUnread() {
    try {
      const res = await fetch(`${API_BASE}/chat/unread-count`, { credentials: 'include' });
      if (!res.ok) return;
      const { unread } = await res.json();
      if (unread > lastCount) {
        const diff = unread - lastCount;
        if (!open) {
          badge.textContent = diff > 9 ? '9+' : diff;
          badge.style.display = 'flex';
          // Push notification
          if (Notification.permission === 'granted' && document.visibilityState !== 'visible') {
            const n = new Notification('New message from Mentor', { body: `You have ${diff} new message${diff>1?'s':''}`, tag: 'mms-chat-float' });
            setTimeout(() => n.close(), 5000);
          }
        }
        lastCount = unread;
      }
    } catch(e) {}
  }

  // Request permission once
  if ('Notification' in window && Notification.permission === 'default') {
    Notification.requestPermission();
  }

  setInterval(pollUnread, 10000);
  pollUnread();
})();
