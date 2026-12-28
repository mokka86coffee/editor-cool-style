'use strict';
// ---- sounds: a few quiet synthesised ticks, no files ----
let ac = null, sndOn = lsGet('beacon-snd', 1) ? 1 : 0;
function tone(f, at, dur, type, vol, f2) {
  const o = ac.createOscillator(), g = ac.createGain(); o.type = type; o.frequency.setValueAtTime(f, at); if (f2) o.frequency.exponentialRampToValueAtTime(f2, at + dur);
  g.gain.setValueAtTime(0, at); g.gain.linearRampToValueAtTime(vol, at + .006); g.gain.exponentialRampToValueAtTime(.0001, at + dur); o.connect(g).connect(ac.destination); o.start(at); o.stop(at + dur + .02);
}
const SND_CODE = ['save', 'err', 'tick'];                                                        // «звук» silences these; meetings, the focus and the break always sound
// can a sound come out now: the browser holds the sound of a page back until the first click in it, and resume() waits for that click
async function sndReady() {
  try { ac = ac || new (window.AudioContext || window.webkitAudioContext)(); if (ac.state !== 'running') await Promise.race([ac.resume(), new Promise(r => setTimeout(r, 500))]); return ac.state === 'running'; } catch (e) { return false; }
}
function snd(kind) {
  if (!sndOn && SND_CODE.includes(kind)) return;
  try {
    ac = ac || new (window.AudioContext || window.webkitAudioContext)(); if (ac.state === 'suspended') ac.resume(); const t = ac.currentTime + .01;
    if (kind === 'save') { tone(190, t, .1, 'sine', .14, 85); tone(2600, t, .02, 'square', .012); }
    else if (kind === 'err') tone(150, t, .2, 'triangle', .1, 70);
    else if (kind === 'meet') for (let i = 0; i < 2; i++) { const a = t + i * 1.4; tone(220, a, 1.1, 'sine', .75); tone(330, a + .22, 1.0, 'sine', .5); }   // «маяк»: a low double pulse, twice
    else if (kind === 'meet90') tone(740, t, .9, 'sine', .045);                                       // an hour and a half: one low soft note
    else if (kind === 'meet60') { tone(988, t, .5, 'sine', .045); tone(1318, t + .22, .7, 'sine', .04); }   // an hour: two, rising
    else if (kind === 'pomo') [660, 880, 1320].forEach((f, i) => tone(f, t + i * .17, .9, 'sine', .08));
    else if (kind === 'rest') { tone(880, t, .5, 'sine', .06); tone(660, t + .2, .7, 'sine', .06); }
    else if (kind === 'tick') tone(1800, t, .03, 'sine', .03);
  } catch (e) {}
}
function sndPaint() { const b = $('sndBtn'); b.textContent = 'звук'; b.classList.toggle('off', !sndOn); }
function sndToggle() { sndOn = sndOn ? 0 : 1; lsSet('beacon-snd', sndOn); sndPaint(); snd('tick'); }
$('sndBtn').addEventListener('click', sndToggle); sndPaint();
