self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', (e) => e.waitUntil(self.clients.claim()));
self.addEventListener('push', (event) => {
  let p = { title: 'N2 文法', body: '今天的文法来了', url: '/n2-grammar/', tag: 'n2-push' };
  if (event.data) { try { p = Object.assign(p, event.data.json()); } catch { const t = event.data.text(); if (t) p.body = t; } }
  event.waitUntil(self.registration.showNotification(p.title, { body: p.body, icon: '/n2-grammar/icons/icon-192.png', badge: '/n2-grammar/icons/icon-192.png', tag: p.tag || 'n2-push', data: { url: p.url || '/n2-grammar/' } }));
});
self.addEventListener('notificationclick', (event) => {
  event.notification.close();
  const target = (event.notification.data && event.notification.data.url) || '/';
  event.waitUntil(self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then((list) => {
    for (const c of list) { if ('focus' in c) { c.focus(); if ('navigate' in c) c.navigate(target).catch(()=>{}); return; } }
    return self.clients.openWindow ? self.clients.openWindow(target) : undefined;
  }));
});
