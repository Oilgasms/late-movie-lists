'use strict';
// New movies and songs without a new app: once a day, fetches newer lists from a public GitHub page and keeps them for the next start.
// They're only ever read as lists of titles and YouTube ids, never run. The lists that came with the app stay as the fallback.
(() => {
  const HOME = 'https://raw.githubusercontent.com/Oilgasms/late-movie-lists/main/', HOUR = 36e5;
  const text = (s, max = 400) => typeof s === 'string' && s.length <= max, id = s => typeof s === 'string' && /^[\w-]{11}$/.test(s), secs = n => Number.isFinite(n) && n > 60 && n < 30000;
  const film = f => f && text(f.t) && f.t && Number.isFinite(f.y) && text(f.d) && text(f.k) && text(f.lang) && text(f.from) && (f.a === undefined || text(f.a, 600)) && Array.isArray(f.v) && f.v.length > 0 && f.v.every(p => Array.isArray(p) && secs(p[0]) && p.length > 1 && p.slice(1).every(id));
  const show = s => s && text(s.t) && s.t && text(s.k) && text(s.by) && (s.a === undefined || text(s.a, 600)) && Array.isArray(s.e) && s.e.length > 0 && s.e.every(e => Array.isArray(e) && secs(e[0]) && text(e[1]) && text(e[2]) && e.length > 3 && e.slice(3).every(id));
  const song = t => Array.isArray(t) && /^(hit|critic|country|find|kexp)$/.test(t[0]) && text(t[1], 200) && t[1] && text(t[2], 200) && t[2] && secs(t[3]) && t[3] < 1000 && id(t[4]) && Number.isInteger(t[5]) && t[5] > 1950 && t[5] < 2100;
  const all = (l, ok, least) => Array.isArray(l) && l.length >= least && l.every(ok);
  const shelf = j => all(j.shows, show, 8) && new Set(j.shows.map(s => s.k)).size > 3 && j.shows.every(s => s.w === undefined || s.w > 0 && s.w < 10); // enough kinds to never repeat one
  const KINDS = {
    music: { ok: j => all(j.songs, song, 1500) && ['hit', 'critic', 'country', 'find'].every(k => j.songs.filter(t => t[0] === k).length > 50), use: j => { window.TUNES = j.songs; } },
    movies: { ok: j => all(j.films, film, 200) && j.films.some(f => f.d === 'Alfred Hitchcock') && all(j.series, show, 5) && ['toon', 'rerun', 'oats', 'odd', 'robots'].every(g => j.series.some(s => s.g === g)), use: j => { window.FILMS = j.films; window.SERIES = j.series; } },
    crafts: { ok: j => shelf(j), use: j => { window.CRAFTS = j.shows; } },
    archive: { ok: j => shelf(j), use: j => { window.REELS = j.shows; } },
    xtreme: { ok: j => shelf(j), use: j => { window.XTREME = j.shows; } },
    fire: { ok: j => all(j.shows, show, 3) && new Set(j.shows.filter(s => !s.x).map(s => s.k)).size > 2, use: j => { window.FIRES = j.shows; } }
  };
  const got = {}, read = k => { try { return JSON.parse(localStorage[k]); } catch (e) { return null; } };
  const good = (k, j) => { try { return !!j && Number.isInteger(j.v) && KINDS[k].ok(j); } catch (e) { return false; } };
  const L = window.LISTS = { news: [], waiting: false, got };
  Object.keys(KINDS).forEach(k => {
    const mine = window.LIST_V || 0, j = read('list-' + k);
    got[k] = mine;
    if (!j) return;
    if (!(j.v > mine) || !good(k, j)) { delete localStorage['list-' + k]; return; } // the app itself came with something newer
    KINDS[k].use(j); got[k] = j.v;
    if (j.isNew) { if (j.say) L.news.push(String(j.say).slice(0, 80)); delete j.isNew; try { localStorage['list-' + k] = JSON.stringify(j); } catch (e) { /* full */ } }
  });
  let busy = false, next = 0;
  const get = async f => {
    const c = new AbortController(), t = setTimeout(() => c.abort(), 60000);
    try { const r = await fetch(HOME + f, { signal: c.signal, cache: 'no-store' }); if (!r.ok) throw new Error(r.status); return await r.json(); } finally { clearTimeout(t); }
  };
  L.check = async () => {
    const t = Date.now(), last = +localStorage['list-checked'] || 0;
    if (busy || t < next || t - last >= 0 && t - last < 20 * HOUR) return;
    busy = true; next = t + HOUR; // if it fails, not again for an hour
    try {
      const v = await get('version.json');
      let bad = false;
      for (const k of Object.keys(KINDS)) {
        if (!Number.isInteger(v[k]) || v[k] <= got[k]) continue;
        const j = await get(k + '.json');
        if (!good(k, j) || j.v !== v[k]) { bad = true; continue; }
        j.isNew = true; localStorage['list-' + k] = JSON.stringify(j); got[k] = j.v; L.waiting = true;
      }
      if (!bad) localStorage['list-checked'] = t;
    } catch (e) { /* no internet, or no room. Try again later */ } finally { busy = false; }
  };
})();
