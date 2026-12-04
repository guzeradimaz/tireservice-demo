/* Demo sync on one device (static hosting, no API): the owner switches the load of a point
   (bot emulator owner view or site ?admin=1) -> the site shows «Сейчас загрузка: ...» right away.
   localStorage keeps the state across reloads, BroadcastChannel (+ the storage event) pushes it live.
   With the real bot API the site reads ../api/load and this file is only a fallback. */
(function (root) {
  'use strict';
  const KEY = 'tireservice:load', CH = 'tireservice';
  let bc = null;
  try { bc = new BroadcastChannel(CH); } catch (e) { bc = null; }
  const subs = [];
  function get(defaults) {
    let v = {};
    try { v = JSON.parse(localStorage.getItem(KEY) || '{}') || {}; } catch (e) { v = {}; }
    return Object.assign({}, defaults || {}, v);
  }
  function emit(msg) { subs.forEach(fn => { try { fn(msg); } catch (e) { console.error(e); } }); }
  function set(point, level) {
    const cur = get(); cur[point] = level;
    try { localStorage.setItem(KEY, JSON.stringify(cur)); } catch (e) {}
    const msg = { type: 'load', point, level };
    if (bc) bc.postMessage(msg);
    emit(msg);
  }
  function reset() { try { localStorage.removeItem(KEY); } catch (e) {} const msg = { type: 'reset' }; if (bc) bc.postMessage(msg); emit(msg); }
  function on(fn) { subs.push(fn); }
  if (bc) bc.onmessage = e => emit(e.data);
  root.addEventListener && root.addEventListener('storage', e => { if (e.key === KEY) emit({ type: 'sync' }); });
  root.TSLive = { get, set, reset, on };
})(window);
