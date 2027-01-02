'use strict';
// ---- «камин»: two themes, light and dark, of still paper (js/kamin/paper.js). The descriptions of their scenes (the fields: scenes.js). Loaded before scenes.js and after light.js ----
// The scene is at rest: no frames, no shader, no object, no ring. The shader is an empty one: a scene has to have one (glProgram), its canvas is not shown (kamin.css).
const KAMIN_FS = 'void main(){ gl_FragColor=vec4(0.); }';
const kaminScene = more => ({ fs: KAMIN_FS, own: 1, flat: 1, gov: false, rest: 1, tagX: 1.55, drop() { typeof kmDrop === 'function' && kmDrop(); typeof kmFlyDrop === 'function' && kmFlyDrop(); typeof kmGaDrop === 'function' && kmGaDrop(); }, ...more });
// rdCol of the light one is the colour before the inversion, as its accent in THEMES: #ff934f is #b84400 on the screen; its lamps are not inverted
const KAMIN_L = kaminScene({ kamin: 'light', title: 'светлая', light: LIGHTS['kamin-light'], rdCol: '#ff934f', lamps: { M: '#ff6a00', A: '#0fa35a', D: '#c4123c' } });
const KAMIN_D = kaminScene({ kamin: 'dark', title: 'тёмная', rdCol: '#ff9147' });
