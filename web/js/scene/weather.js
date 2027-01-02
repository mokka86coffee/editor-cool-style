'use strict';
// ---- the weather where you are: the browser says where, Open-Meteo says what (no key; the place is rounded to about a kilometre). wxNow.h: nine hours from now on, for the gauge of «камин» (kamin/gauge.js); null: they have not come ----
const WX_EVERY = 15 * 60e3; let wx = lsGet('beacon-wx', null), wxNow = null, wxBad = false;   // wxBad: the last attempt failed and there is no weather fresh enough to show
if (!wx || !isFinite(wx.lat) || !isFinite(wx.lon)) wx = null;
const WXT = c => c === 0 ? ['ясно', 'sun'] : c === 1 ? ['малооблачно', 'part'] : c === 2 ? ['переменная облачность', 'part'] : c === 3 ? ['пасмурно', 'cloud'] : c <= 48 ? ['туман', 'fog'] : c <= 57 ? ['морось', 'rain'] : c <= 67 ? ['дождь', 'rain'] : c <= 77 ? ['снег', 'snow'] : c <= 82 ? ['ливень', 'rain'] : c <= 86 ? ['снегопад', 'snow'] : ['гроза', 'storm'];
const WXC = 'M7 15h10a4 4 0 0 0 .5-7.97A6 6 0 0 0 6 8.5 3.3 3.3 0 0 0 7 15z', WXI = {
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 3v2M12 19v2M3 12h2M19 12h2M5.6 5.6 7 7M17 17l1.4 1.4M5.6 18.4 7 17M17 7l1.4-1.4"/>', moon: '<path d="M19 14.5A7.5 7.5 0 0 1 9.5 5a7.5 7.5 0 1 0 9.5 9.5z"/>',
  part: '<circle cx="8" cy="8" r="3"/><path d="M8 2.5v1M2.5 8h1M4.1 4.1l.7.7M10 19h8a3.5 3.5 0 0 0 .4-6.98A5 5 0 0 0 9 13.5 2.8 2.8 0 0 0 10 19z"/>', cloud: '<path d="M7 18h10a4 4 0 0 0 .5-7.97A6 6 0 0 0 6 11.5 3.3 3.3 0 0 0 7 18z"/>',
  rain: `<path d="${WXC}M9 18l-1 3M13 18l-1 3M17 18l-1 3"/>`, snow: `<path d="${WXC}M9 18.5h.01M13 18.5h.01M17 18.5h.01M11 21.5h.01M15 21.5h.01" stroke-width="1.8"/>`,
  fog: '<path d="M4 9h16M6 13h14M4 17h12"/>', storm: `<path d="${WXC}M13 16.5l-3 3.5h4l-2 3"/>` };
const wxT = t => { const r = Math.round(t); return (r > 0 ? '+' : r < 0 ? '−' : '') + Math.abs(r) + '°'; };
function wxPaint() {
  emit('wx');
  const b = $('wxBtn'), n = wxNow; if (wp.dataset.m === 'wx' && !wp.hidden) wPaint(true);
  if (!n) { b.innerHTML = `<span>${!wx ? 'погода · указать город' : wxBad ? 'погода не работает' : 'погода…'}</span>`; b.title = 'Погода'; return; }
  const k = WXT(n.code);
  b.innerHTML = `<svg viewBox="0 0 24 24" aria-hidden="true">${WXI[k[1] === 'sun' && !n.day ? 'moon' : k[1]]}</svg><b>${wxT(n.t)}</b><span>${esc(wx.name ? wx.name + ' · ' : '')}${k[0]}</span>`;
  b.title = `ощущается ${wxT(n.feel)} · ветер ${Math.round(n.wind)} м/с · Open-Meteo · ${new Date(n.at).toLocaleTimeString('ru', { hour: '2-digit', minute: '2-digit' })}`;
}
async function wxLoad() {
  if (!wx) return wxPaint();
  try {
    const r = await fetch(`https://api.open-meteo.com/v1/forecast?latitude=${wx.lat}&longitude=${wx.lon}&current=temperature_2m,apparent_temperature,weather_code,wind_speed_10m,is_day&hourly=temperature_2m&forecast_hours=9&wind_speed_unit=ms&timezone=auto`, netOpt()); if (!r.ok) throw 0;
    const j = await r.json(), c = j.current, h = ((j.hourly || {}).temperature_2m || []).slice(0, 9); if (!c || !isFinite(c.temperature_2m)) throw 0;
    wxNow = { t: c.temperature_2m, feel: c.apparent_temperature, code: c.weather_code, wind: c.wind_speed_10m, day: c.is_day, at: Date.now(), h: h.length === 9 && h.every(Number.isFinite) ? h : null }; wxBad = false;
  } catch (e) { if (!wxNow || netStale(wxNow.at, WX_EVERY)) { wxNow = null; wxBad = true; } }
  wxPaint();
}
function wxLocate(asked) {
  const no = () => { if (asked) { wMsg = 'браузер не дал геопозицию: впишите город'; if (!wp.hidden) wPaint(true); } wxPaint(); };
  if (!navigator.geolocation) return no();
  navigator.geolocation.getCurrentPosition(async p => {
    const lat = +p.coords.latitude.toFixed(2), lon = +p.coords.longitude.toFixed(2); let name = wx && wx.auto && wx.lat === lat && wx.lon === lon ? wx.name : '';
    if (!name) try { const r = await fetch(`https://api.bigdatacloud.net/data/reverse-geocode-client?latitude=${lat}&longitude=${lon}&localityLanguage=ru`, netOpt()), j = await r.json(); name = j.city || j.locality || j.principalSubdivision || ''; } catch (e) {}
    wx = { lat, lon, name, auto: 1 }; lsSet('beacon-wx', wx); wMsg = ''; await wxLoad(); if (asked && !wp.hidden) wPaint();
  }, no, { maximumAge: 30 * 60e3, timeout: 15000 });
}
setInterval(() => { if (!document.hidden) wxLoad(); }, WX_EVERY);
document.addEventListener('visibilitychange', () => { if (!document.hidden && wx && (!wxNow || Date.now() - wxNow.at > WX_EVERY)) wxLoad(); });
addEventListener('online', () => { if (!document.hidden) { updateCoins(); wxLoad(); } });   // the network is back (a hidden tab asks when it is seen)
wxPaint(); setTimeout(() => { if (wx) wxLoad(); if (!wx || wx.auto) wxLocate(false); }, 0);
addEventListener('mousedown', e => { if (!wPos.hidden) { if (!wPos.contains(e.target)) posClose(); return; } if (!wp.hidden && !e.target.closest('#wPop, #strip, #kmGa')) wClose(); });
paintCoins(); setTimeout(() => { updateCoins(); meetTick(); }, 0);
