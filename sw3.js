self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', (e) => e.waitUntil(self.clients.claim()));
self.addEventListener('push', (event) => {
  let p = { title: 'N2 文法', body: '今天的文法来了', url: '/n2-grammar/', tag: 'n2-push' };
  if (event.data) { try { p = Object.assign(p, event.data.json()); } catch { const t = event.data.text(); if (t) p.body = t; } }
  const target = p.url || '/n2-grammar/';
  event.waitUntil((async () => {
    // iOS 通知中心冷啟動時點擊事件不進 SW、只會開 start_url（首頁）→ 送達時先把目標存進 Cache，頁面啟動自己取
    try { const c = await caches.open('n2-jump'); await c.put('/n2-grammar/__jump', new Response(target + '|' + Date.now())); } catch (e) {}
    await self.registration.showNotification(p.title, { body: p.body, icon: '/n2-grammar/icons/icon-192.png', badge: '/n2-grammar/icons/icon-192.png', tag: p.tag || 'n2-push', data: { url: target } });
  })());
});
self.addEventListener('notificationclick', (event) => {
  event.notification.close();
  let url = '';
  try {
    const d = event.notification.data;
    if (d && d.url) url = d.url;
    else if (typeof d === 'string' && d) url = d;
  } catch (e) {}
  if (!url) { // iOS WebKit bug: 點擊時 notification.data 可能丟失 → 從標題「#79」解析
    const m = /#(\d+)/.exec(event.notification.title || '');
    url = m ? ('/n2-grammar/?g=' + m[1]) : '/n2-grammar/';
  }
  event.waitUntil((async () => {
    const list = await self.clients.matchAll({ type: 'window', includeUncontrolled: true });
    for (const c of list) {
      if ('focus' in c) {
        try { await c.focus(); await c.navigate(url); return; } catch (e) { /* 換下一法 */ }
      }
    }
    if (self.clients.openWindow) { await self.clients.openWindow(url); return; }
    location.href = url; // 最後保險（部分 WebView）
  })());
});
