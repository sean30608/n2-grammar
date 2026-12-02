self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', (e) => e.waitUntil(self.clients.claim()));
function diag(d){ try { fetch('https://stock-dashboard.sean30608.workers.dev/api/n2-diag',{method:'POST',body:JSON.stringify(d)}) } catch(e){} }
self.addEventListener('push', (event) => {
  let p = { title: 'N2 文法', body: '今天的文法来了', url: '/n2-grammar/', tag: 'n2-push' };
  if (event.data) { try { p = Object.assign(p, event.data.json()); } catch { const t = event.data.text(); if (t) p.body = t; } }
  const target = p.url || '/n2-grammar/';
  diag({ ev: 'push', sw: 'sw4', url: target });
  event.waitUntil((async () => {
    // iOS 通知中心冷啟動時點擊事件不進 SW、只會開 start_url（首頁）→ 送達時先把目標存進 Cache，頁面啟動自己取
    try { const c = await caches.open('n2-jump'); await c.put('/n2-grammar/__jump', new Response(target + '|' + Date.now())); diag({ ev: 'jumpSaved' }); } catch (e) { diag({ ev: 'jumpErr', m: String(e) }); }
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
  diag({ ev: 'click', sw: 'sw4', url: url });
  event.waitUntil((async () => {
    const list = await self.clients.matchAll({ type: 'window', includeUncontrolled: true });
    diag({ ev: 'clients', n: list.length, u: (list[0] && list[0].url || '').slice(0, 60) });
    for (const c of list) {
      if ('focus' in c) {
        try { await c.focus(); await c.navigate(url); diag({ ev: 'navigated' }); return; } catch (e) { diag({ ev: 'navErr', m: String(e) }); }
      }
    }
    if (self.clients.openWindow) { try { const w = await self.clients.openWindow(url); diag({ ev: 'openedWin', ok: !!w }); if (w) return; } catch (e) { diag({ ev: 'openErr', m: String(e) }); } }
    try { location.href = url; } catch (e) {} // 最後保險（部分 WebView）
  })());
});
