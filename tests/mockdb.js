(() => {
  const store = new Map(Object.entries(window.__SEED__ || {}));
  const listeners = new Map();
  const clone = x => JSON.parse(JSON.stringify(x));
  const snap = path => { const d = store.get(path); return { id: path.split('/').pop(), exists: d !== undefined, data: () => d === undefined ? undefined : clone(d), metadata: { fromCache: false, hasPendingWrites: false } }; };
  const notify = path => { for (const fn of listeners.get(path) || []) setTimeout(() => fn(snap(path)), 5); };
  const docRef = path => ({ id: path.split('/').pop(), path,
    get: async () => snap(path),
    set: async data => { await new Promise(r => setTimeout(r, 30)); store.set(path, clone(data)); window.__WRITES__ = (window.__WRITES__ || 0) + 1; notify(path); },
    update: async data => { if (!store.has(path)) throw { code: 'invalid_argument' }; store.set(path, { ...store.get(path), ...clone(data) }); notify(path); },
    delete: async () => { store.delete(path); notify(path); },
    onSnapshot: (next, err) => { if (!listeners.has(path)) listeners.set(path, new Set()); listeners.get(path).add(next); setTimeout(() => next(snap(path)), 20); return () => listeners.get(path).delete(next); },
  });
  const colRef = path => ({ path, doc: id => docRef(path + '/' + id),
    get: async () => { const docs = [...store.keys()].filter(k => k.startsWith(path + '/') && !k.slice(path.length + 1).includes('/')).sort().map(snap); return { docs, size: docs.length, empty: !docs.length }; } });
  window.__STORE__ = store;
  if (!window.__LOCAL_ONLY__) window.claude = { use: async name => name === 'db' ? { doc: docRef, collection: colRef } : name === 'user' ? { id: async () => 'u1' } : null };
})();
