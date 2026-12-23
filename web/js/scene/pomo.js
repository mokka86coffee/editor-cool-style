'use strict';
// ---- focus timer on the beacon: 25 minutes of work, 5 of rest; the arc inside the ring keeps the time ----
const POMO = [25, 5];                                                                      // minutes: focus, break
let pomo = lsGet('beacon-pomo', null);
function pomoPaint() {
  const b = $('pomoBtn'), sv = $('pomo'), arc = sv.querySelector('.ar');
  if (!pomo) { b.textContent = 'фокус'; b.className = 'cap'; sv.setAttribute('class', ''); return; }
  const len = POMO[pomo.rest ? 1 : 0] * 60e3, left = Math.max(0, pomo.t0 + len - Date.now()), k = 1 - left / len, m = Math.floor(left / 60e3), sec = Math.floor(left / 1000) % 60;
  b.textContent = (pomo.rest ? 'перерыв ' : 'фокус ') + m + ':' + String(sec).padStart(2, '0'); b.className = 'cap ' + (pomo.rest ? 'rest' : 'run'); sv.setAttribute('class', pomo.rest ? 'rest' : 'run');
  arc.style.strokeDasharray = '1'; arc.style.strokeDashoffset = pomo.rest ? k : 1 - k;       // fills while you work, drains while you rest
}
function pomoTick() {
  if (!pomo) return;
  const len = POMO[pomo.rest ? 1 : 0] * 60e3;
  if (Date.now() >= pomo.t0 + len) {
    const late = Date.now() - pomo.t0 - len > 90e3;                                         // the page was closed across the end: no fanfare for the past
    if (!pomo.rest) { pomo = { t0: late ? Date.now() - POMO[1] * 60e3 : Date.now(), rest: 1 }; if (!late) { snd('pomo'); ringEl.classList.remove('call'); void ringEl.offsetWidth; ringEl.classList.add('call'); setTimeout(() => ringEl.classList.remove('call'), 2900); energy = 1; kick(); wakeShow('wake up'); flash('фокус окончен · перерыв'); } }
    else { pomo = null; if (!late) { snd('rest'); flash('перерыв окончен'); } }
    try { localStorage.setItem('beacon-pomo', JSON.stringify(pomo)); } catch (e) {}         // not lsSet: the file of the machine changes by a click only, another address may have a newer focus there
    pomoArm(); if (pomo && Date.now() >= pomo.t0 + POMO[1] * 60e3) return pomoTick();
  }
  pomoPaint();
}
// a focus of the file (its string) that has run out: nothing to take from it (store.js prefLoad)
function pomoOver(s) { try { const p = JSON.parse(s); return !!p && Date.now() >= p.t0 + POMO[p.rest ? 1 : 0] * 60e3; } catch (e) { return false; } }
function pomoToggle() { pomo = pomo ? null : { t0: Date.now(), rest: 0 }; lsSet('beacon-pomo', pomo); pomoArm(); snd('tick'); pomoPaint(); if (pomo) flash('фокус · ' + POMO[0] + ' минут'); }
$('pomoBtn').addEventListener('click', pomoToggle);
if (pomo && !(isFinite(pomo.t0) && pomo.t0 <= Date.now())) pomo = null;
// the label ticks only while the timer runs and the tab is seen; the end comes by its own alarm, in a hidden tab too
const pomoRun = every(1000, pomoTick, () => !!pomo), pomoEnd = alarm(pomoTick);
function pomoArm() { pomoEnd(pomo ? pomo.t0 + POMO[pomo.rest ? 1 : 0] * 60e3 : 0); pomoRun(); }
pomoArm(); pomoPaint(); setTimeout(pomoTick, 0);                                               // the button gets its label at once, not only after the first start
