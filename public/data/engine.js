/* Tire Service engine: JS port of bot/tireservice_bot/pricing.py.
   Shared by the site and the bot emulator; bot/tests/test_js_engine.py checks it against Python.
   All prices / tariffs / hours come from config.json and are placeholders (демо). */
(function (root) {
  'use strict';
  const round = x => Math.floor(x + 0.5 + 1e-9);
  const pad = n => String(n).padStart(2, '0');
  const hm = d => pad(d.getHours()) + ':' + pad(d.getMinutes());
  const iso = d => d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate());
  const WD = ['Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс'];
  const wd = d => (d.getDay() + 6) % 7; // 0 = Monday, as Python weekday()
  const byId = list => { const o = {}; list.forEach(x => { o[x.id] = x; }); return o; };

  function tyreQuote(cfg, vehicle, radius, job) {
    const veh = byId(cfg.tyre.vehicles)[vehicle], j = byId(cfg.tyre.jobs)[job];
    const idx = cfg.tyre.radii.indexOf(Number(radius));
    if (!veh || !j || idx < 0) throw new Error('bad tyre params');
    return {
      vehicle, radius: Number(radius), job,
      title: `${j.name} · ${veh.name} · R${radius}`, hint: j.hint,
      total: round(j.by_radius[idx] * Number(veh.k)), from: true, note: cfg.price_note,
    };
  }

  function storageTariff(cfg, radius, setId) {
    const extra = Number(byId(cfg.storage.sets)[setId].extra);
    const t = cfg.storage.tariffs.find(t => Number(radius) <= Number(t.max_radius));
    if (!t) throw new Error('bad radius');
    return Number(t.price) + extra;
  }

  function reminderWindow(cfg, d) {
    const md = s => s.split('-').map(Number);
    const cur = [d.getMonth() + 1, d.getDate()];
    const le = (a, b) => a[0] < b[0] || (a[0] === b[0] && a[1] <= b[1]);
    for (const [k, w] of Object.entries(cfg.storage.reminders)) if (le(md(w.from), cur) && le(cur, md(w.to))) return k;
    return null;
  }

  const priceLabel = q => (q.from ? 'от ' : '') + q.total + ' BYN';
  const point = (cfg, id) => cfg.points.find(p => p.id === id);
  const level = (cfg, id) => cfg.load.levels.find(l => l.id === id) || cfg.load.levels[0];
  function todayHours(p, d) { return p.hours[String(wd(d || new Date()))] || null; }

  root.TS = { tyreQuote, storageTariff, reminderWindow, priceLabel, point, level, todayHours, hm, iso, WD, wd };
  if (typeof module !== 'undefined') module.exports = root.TS;
})(typeof window !== 'undefined' ? window : globalThis);
