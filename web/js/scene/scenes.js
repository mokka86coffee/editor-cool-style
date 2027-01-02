'use strict';
// ---- scenes: themes that replace the matter with another picture; same beacon point B, Q is the ring radius in screen heights ----
const SC_HEAD = `precision highp float;
uniform vec2 R, B; uniform float T, E, Q, F, L; uniform vec3 C;
float h2(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
  return mix(mix(h2(i),h2(i+vec2(1.,0.)),f.x),mix(h2(i+vec2(0.,1.)),h2(i+vec2(1.,1.)),f.x),f.y);}
float fbm(vec2 p){float a=.5,s=0.;for(int i=0;i<5;i++){s+=a*vn(p);p=p*2.03+17.;a*=.5;}return s;}
vec2 P(){return (gl_FragCoord.xy-B*R)/R.y;}
vec3 fin(vec3 c){vec2 uv=gl_FragCoord.xy/R;
  c*=mix(.16,1.,smoothstep(.98,.6,uv.y));                 // the top is kept dark for the code
  c*=1.-.3*dot(uv-.5,uv-.5)*2.;
  return c+(h2(gl_FragCoord.xy+floor(T*12.)*7.3)-.5)*.02;}
`;
const SCENE_FS = {
  // a slow flight through stars; the beacon is a planet with a ring, lit from the upper left
  space: `void main(){
  vec2 p=P();
  vec3 c=vec3(.012,.016,.03)+vec3(.05,.03,.09)*fbm(p*1.3+4.)*.6;
  for(int i=0;i<7;i++){float fi=float(i);
    float z=fract(T*.03+fi/7.);float sc=mix(26.,1.5,z);
    vec2 q=p*sc+fi*37.;vec2 id=floor(q),f=fract(q)-.5;
    vec2 o=vec2(h2(id+3.1),h2(id+7.7))-.5;
    float s=smoothstep(.07,0.,length(f-o*.7))*step(.62,h2(id+fi))*sin(z*3.14159);
    c+=s*mix(vec3(.7,.8,1.),vec3(1.,.85,.7),h2(id+9.))*1.3;}
  float r0=Q*.86,r=length(p);
  vec3 Ld=normalize(vec3(-.65,.5,.55));
  vec2 q=mat2(.94,-.34,.34,.94)*p;
  float rr=length(vec2(q.x,q.y*3.6))/r0;
  float ring=smoothstep(1.42,1.5,rr)*smoothstep(2.37,2.26,rr);
  ring*=.45+.55*vn(vec2(rr*25.,1.));
  vec3 rc=mix(vec3(.75,.68,.55),vec3(.55,.7,.95),vn(vec2(rr*8.,3.)))*ring*.8;
  bool behind=q.y>0.;
  if(behind)c+=rc;
  if(r<r0){vec3 n=vec3(p/r0,sqrt(max(0.,1.-r*r/(r0*r0))));
    float df=max(0.,dot(n,Ld));
    float bands=fbm(vec2(n.x*1.5+T*.02+fbm(n.xy*3.)*.6,n.y*9.));
    vec3 sf=mix(vec3(.12,.2,.42),vec3(.62,.5,.42),bands);
    sf=mix(sf,vec3(.85,.8,.7),smoothstep(.62,.8,bands)*.5);
    c=sf*(df*1.15+.02)+C*pow(1.-n.z,3.)*(df+.12)*1.4;}
  c+=C*exp(-max(0.,r-r0)*26.)*(.5+E*.8)*step(r0,r)*(.35+.65*max(0.,dot(normalize(p),Ld.xy)));
  if(!behind)c=mix(c,rc*1.2,min(1.,ring*1.1));
  gl_FragColor=vec4(fin(c),1.);}`,
  // dark water under a night sky; the light of the lighthouse swings left and right, always towards you: a soft glow, never a flash
  ocean: `void main(){
  vec2 p=P();float hy=-.012;
  float a=1.5708*sin(T*.5),sw=sin(a);                      // from the left edge (-1) to the right one (1) and back, slowing down at the edges
  vec2 d=vec2(sw,-.2*cos(a));float len=length(d);vec2 dn=d/len;
  float along=dot(p,dn),perp=abs(dot(p,vec2(-dn.y,dn.x)));
  float beam=step(0.,along)*smoothstep(.02+along*.26,0.,perp)*exp(-along*1.4/(len+.15))*(.25+len)*.5;
  float r=length(p);vec3 c;
  if(p.y>hy){
    float cl=fbm(vec2(p.x*1.6+T*.012,p.y*4.));
    c=mix(vec3(.03,.05,.085),vec3(.008,.012,.025),smoothstep(hy,.7,p.y));
    c+=vec3(.08,.1,.14)*smoothstep(.45,.8,cl)*smoothstep(.6,hy,p.y);
    vec2 sq=p*46.;vec2 id=floor(sq);
    c+=smoothstep(.12,0.,length(fract(sq)-.5-(vec2(h2(id),h2(id+5.))-.5)*.7))*step(.86,h2(id+2.))*(.4+.6*sin(T*(1.+h2(id)*3.)+h2(id)*40.))*.55;
    c+=C*beam*(.6+.5*fbm(p*5.-T*.1))*(1.+E);
  }else{
    float z=1./(hy-p.y);vec2 w=vec2(p.x*z,z);
    float wv=vn(vec2(w.x*2.2+T*.25,w.y*2.6-T*.7))*.6+vn(vec2(w.x*6.-T*.4,w.y*7.+T*.9))*.4;
    float fade=exp(-z*.05);
    c=vec3(.008,.026,.042)+vec3(.035,.1,.13)*wv*fade;
    c+=C*pow(wv,4.)*exp(-abs(p.x)*(4.+z*.4))*(1.3+E*2.)*1.8;
    c+=C*pow(wv,3.)*exp(-abs(p.x-sw*(hy-p.y)*5.)*8.)*len*.6;
    c+=vec3(.14,.22,.28)*pow(wv,7.)*2.4*fade;
    c+=vec3(.05,.09,.12)*exp(-(hy-p.y)*40.);
  }
  c+=C*(.002/(r*r+.0012))*.5;
  c+=C*exp(-length(vec2(p.x-sw*.6,p.y*1.5))*3.)*.09;       // the glow that travels with the light
  gl_FragColor=vec4(fin(c),1.);}`,
  // rolling clouds and rain; F is the flash of a lightning, L picks where it strikes; at its peak the picture is no brighter than the matter of «маяк»: it lights, it does not blind
  storm: `void main(){
  vec2 p=P();
  vec2 q=p*1.5+vec2(T*.035,0.);
  float w1=fbm(q+fbm(q*1.7+T*.03)*1.3);
  float w2=fbm(q*2.3-vec2(T*.05,T*.01)+w1);
  float cl=smoothstep(.25,.85,w1*.65+w2*.45);
  vec3 c=mix(vec3(.012,.016,.024),vec3(.085,.1,.125),cl);
  c+=vec3(.03,.04,.055)*pow(w2,3.)*2.;
  float bx=(L-.5)*.9;
  float jag=(fbm(vec2(p.y*5.+L*40.,L*9.))-.5)*.34+(vn(vec2(p.y*38.,L*70.))-.5)*.035;
  float d=abs(p.x-bx-jag*smoothstep(.75,-.1,p.y));
  float gate=smoothstep(-.34,-.22,p.y);
  float bolt=(smoothstep(.0045,0.,d)*2.2+.006/(d+.004))*gate;
  float br=abs(p.x-bx-jag-(fbm(vec2(p.y*7.+L*11.,4.))-.35)*.5*smoothstep(.25,-.25,p.y));
  bolt+=smoothstep(.003,0.,br)*step(p.y,.22)*gate*.9;
  c+=vec3(.065,.076,.105)*F*(cl*(.5+1.4*exp(-abs(p.x-bx)*2.2))+.06);
  c+=vec3(.204,.216,.24)*bolt*F;
  vec2 rp=vec2(p.x+p.y*.22,p.y);float rain=0.;
  for(int i=0;i<3;i++){float fi=float(i);
    vec2 g=rp*vec2(70.+fi*45.,5.+fi*2.)+vec2(fi*13.,T*(9.+fi*5.));
    rain+=smoothstep(.09,0.,abs(fract(g.x)-.5))*step(.75,h2(floor(g)))*(.5-fi*.12);}
  c+=vec3(.5,.6,.75)*rain*(.09+F*.055);
  float r=length(p);
  c+=C*exp(-r*r*(26.-E*12.))*(.1+.45*cl)*(1.+E*1.6);
  gl_FragColor=vec4(fin(c),1.);}`,
};
// what a scene has of its own, by its name; the code asks SC().field, never the name. The answer goes by the scene on the screen: after a fallback to the matter it is empty
//   fs      its shader (or a line in SCENE_FS)          own     an object of its own in place of the beacon's ring (own.js, own.css)
//   realT   the shader gets the real time, not the one typing speeds up
//   rdCol   the radar's colour          tagX    the left edge of the name and the buttons, in RAD
//   flat    its shader does not move: drawn only after a layout or a change of theme          gov     false: a slow frame is not the shader's fault, the governor leaves its size alone
//   sharp   its shader is drawn in the pixels of the window, not of a smaller picture stretched over it: for a flat one, the governor does not touch it
//   light   the scene is light, its row of LIGHTS (light.js), its own colours: html[data-light], the layers of the main screen are inverted (own.css); the colours of the theme and rdCol are those before the inversion
//   pics    the name of its pictures (pics.js): asked for when the theme comes on, let go when it is left
//   ground  the picture its shader reads as G: ground(g) draws it on a 2D canvas in css px of the window, once after a layout (glGround)
//   pre     sets the uniforms its flat shader has besides the common ones, before each of its draws
//   bare    [left, top, right] in RAD, y down: from there to the bottom no frames and wires of the scene are drawn over the object, besides the circle of the ring, which is kept bare in every theme with an object; the changed files stand to the left of it (radar.js)
//   rest    the scene has no frames at all: kick() and drawFrame() do nothing, build() lays out only what is not the scene (buildRest, stage.js)
//   kamin   'light' | 'dark': html[data-kamin], the mark of js/kamin/ and css/kamin/          title   the name in the switch of the themes while it is on, in place of the one in THEMES
//   lamps   the dots of the changed files on the folder tree in a light scene, { M, A, D }: it is not inverted, these are the colours on the screen
//   box     the object's 2D canvas in RAD: the side of a square, or [left, top, right, bottom] from the centre, cut at the window          px      the most pixels it may have
//                   draw(g, t, dt, sv)   its frame, sv: seconds since a save or -1          saved(sv)   a save, before its time is set: sv as it was          drop()   lets its arrays go; a WebGL canvas of the object is kept and let go by own.js (ownGlFor)
const SCENES = { planet: PLANET, ring: RING, dust: DUST, origami: ORIGAMI, zakat: ZAKAT, shtukaturka: SHTUKATURKA, 'kamin-light': KAMIN_L, 'kamin-dark': KAMIN_D }, SC_NONE = {};
function SC() { return SCENES[scene] || SC_NONE; }
let prog = null, uR, uT, uB, uS, uE, uC, uM, uQ, uF, uL, uV, glScale = 1, glDirty = true, scene = '', glAttr = 0, glTex = null;   // glDirty: a flat shader has to be drawn again
const progs = {}; let glSized = false;
const bolt = { at: 4, seed: .37 }; let boltF = 0;
// scene themes: the accent of the interface, the light of the beacon, the tint of the matter, and how far to turn the hue of the ring
const THEMES = [['маяк', '#ff9a3c', [1, .48, .14], [1, 1, 1], 0], ['лёд', '#6fd6ff', [.2, .62, 1], [.82, 1, 1.18], 172], ['кислота', '#9dff5a', [.42, 1, .18], [.8, 1.12, .84], 72],
  ['янтарь', '#ffc94a', [1, .7, .16], [1.12, 1.02, .82], 16], ['пурпур', '#d58cff', [.72, .32, 1], [1.06, .92, 1.2], 248], ['уголь', '#ff5a5f', [1, .16, .12], [1.1, .92, .9], -28],
  ['космос', '#9fc4ff', [.3, .55, 1], [1, 1, 1], 190, 'space'], ['океан', '#ffd58a', [1, .84, .55], [1, 1, 1], 12, 'ocean'], ['гроза', '#bcd4ff', [1, .6, .28], [1, 1, 1], 0, 'storm'], ['планета', '#f3b46a', [1, .6, .24], [1, 1, 1], 0, 'planet'],
  ['кольцо', '#e9eefb', [.9, .93, 1], [1, 1, 1], 0, 'ring'], ['пыль', '#ff896e', [1, .54, .43], [1, 1, 1], 0, 'dust'],
  ['закат', '#fd9865', [1, .6, .4], [1, 1, 1], 0, 'zakat', ['#fd9865', '#b78253', '#728a7c', '#8193a6']],
  ['штукатурка', '#f79975', [.97, .6, .46], [1, 1, 1], 0, 'shtukaturka', ['#f79975', '#b0815d', '#73866c', '#8193a3']],
  ['оригами', '#ff927c', [1, .57, .49], [1, 1, 1], 0, 'origami', ['#ff927c', '#ad7c55', '#73866d', '#7e92a4']],
  ['светлая камин', '#ff934f', [1, .58, .31], [1, 1, 1], 0, 'kamin-light'], ['тёмная камин', '#ff9147', [1, .57, .28], [1, 1, 1], 0, 'kamin-dark']];   // the light themes: #ff896e is #be482d after the inversion, #ff927c is #b0402a; the windows have those at once (light.js)
// the 7th item: the colours of the levels of «подсветка» (rail.js), outermost first; a theme without its own takes the palette of the mock-up
for (const t of THEMES) if (!t[6]) t[6] = ['#4fd1c5', '#6aa8ff', '#b48cff', '#ffa04a'];
// the 8th item: the tone of the scene behind the code, left: at the top, the middle and the bottom of the window (measured on the screen); the spot under the tree of functions has it
const TONES = { космос: [[2, 1, 3], [6, 6, 12], [6, 7, 13]], океан: [[1, 1, 1], [9, 13, 20], [8, 14, 20]], гроза: [[2, 2, 3], [7, 9, 12], [10, 12, 17]], планета: [[14, 20, 22], [20, 27, 29], [21, 28, 30]], кольцо: [[14, 15, 17], [15, 16, 18], [15, 16, 18]], пыль: [[27, 30, 30], [30, 34, 34], [31, 35, 35]], оригами: [[29, 23, 13], [29, 23, 13], [29, 23, 13]], закат: [[45, 41, 35], [45, 41, 35], [45, 41, 35]], штукатурка: [[39, 37, 31], [39, 37, 31], [39, 37, 31]], 'светлая камин': [[20, 20, 23], [21, 22, 25], [24, 25, 29]], 'тёмная камин': [[35, 38, 41], [32, 34, 37], [29, 31, 34]] };
for (const t of THEMES) t[7] = TONES[t[0]] || [[6, 10, 14], [7, 10, 15], [6, 9, 14]];
// the 9th item: the ground of the whole-window code (html.edfull, code.css): at the left, top, middle and bottom, as in the 8th (the first is its colour); the 10th: its two glows, at the middle and in the corner.
// The hue is that of the 8th, or of the accent, paler, where the scene is the common matter; each is as light as the blue it is made from, so the code reads the same on all
const toneAs = (s, to) => { const y = c => .2126 * c[0] ** 2.2 + .7152 * c[1] ** 2.2 + .0722 * c[2] ** 2.2, k = (y(to) / y(s)) ** (1 / 2.2) * .97; return s.map(v => Math.floor(v * k)); };
for (const t of THEMES) {
  const s = TONES[t[0]] ? t[7][1] : [1, 3, 5].map(i => parseInt(t[1].slice(i, i + 2), 16) + 40), g = toneAs(s, [5, 8, 13]);
  t[8] = [g, toneAs(s, [8, 15, 24]), g]; t[9] = [toneAs(s, [11, 20, 32]), toneAs(s, [11, 31, 34])];
  if ((SCENES[t[5]] || SC_NONE).light) t[8] = [t[7][0], t[7][0], t[7][0]];   // light: the same paper there as behind the scene, no black (own.css)
}
function slot(raw, len) { const n = Math.trunc(+raw); return Number.isInteger(n) && n >= 0 && n < len ? n : 0; }   // a stored index outside the list (-1, 1.5, junk) is the first item, so it cannot index off the array
function clampIx(raw, len) { const n = Math.trunc(+raw); return Number.isFinite(n) ? Math.min(len - 1, Math.max(0, n)) : 0; }
function wrap(i, len) { i = Math.trunc(+i); return Number.isFinite(i) ? ((i % len) + len) % len : 0; }             // the next and previous step, including the step past either end
// the chosen theme is kept by its name (setTheme), so a new theme in the middle of the list moves nobody's choice. A number is what was kept before: by the order of that time, «оригами» 12 and «закат» 13
function themeAt(raw) { const n = { 12: 'оригами', 13: 'закат' }[raw], i = THEMES.findIndex(t => t[0] === n || JSON.stringify(t[0]) === raw); return i < 0 ? slot(raw, 12) : i; }
let themeI = 0; try { themeI = themeAt(localStorage.getItem('beacon-theme')); } catch (e) {}
function glProgram(name) {                                                                 // compiled on first use; a scene that fails to compile falls back to the matter. The failure is kept (null) and reported once
  if (name in progs) return progs[name];
  try { return progs[name] = glBuild(name); } catch (e) { console.warn('scene ' + name + ': ' + e.message); return progs[name] = null; }
}
function glBuild(name) {
  const sh = (t, s) => { const o = gl.createShader(t); gl.shaderSource(o, s); gl.compileShader(o); if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(o)); return o; };
  const p = gl.createProgram(); gl.attachShader(p, sh(gl.VERTEX_SHADER, VS)); gl.attachShader(p, sh(gl.FRAGMENT_SHADER, name === 'matter' ? '#extension GL_OES_standard_derivatives : enable\n' + FS : SC_HEAD + (SCENE_FS[name] || SCENES[name].fs)));
  gl.bindAttribLocation(p, glAttr, 'p'); gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
  return p;
}
function glScene(name) {
  if (name === scene) return;
  const p = glProgram(name); if (!p) return name === 'matter' ? undefined : glScene('matter');
  if (glTex) { if (gl.isTexture(glTex.t)) gl.deleteTexture(glTex.t); glTex = null; }
  prog = p; scene = name; gl.useProgram(p); document.documentElement.dataset.scene = name; if (SC().own) document.documentElement.dataset.own = ''; else delete document.documentElement.dataset.own;
  if (SC().kamin) document.documentElement.dataset.kamin = SC().kamin; else delete document.documentElement.dataset.kamin;
  document.documentElement.toggleAttribute('data-light', !!SC().light); document.documentElement.toggleAttribute('data-light-mac', !!SC().light && /Mac|iP/.test(navigator.platform)); lightWindows(SC().light, SC().kamin ? LT_WIN + ', #ed' : LT_WIN);   // «камин»: the field of the code has twins like a window, not the filter
  const u = k => gl.getUniformLocation(p, k); uR = u('R'); uT = u('T'); uB = u('B'); uS = u('S'); uE = u('E'); uC = u('C'); uM = u('M'); uQ = u('Q'); uF = u('F'); uL = u('L'); uV = u('V');
  if (glSized) glUniforms();
}
function glUniforms() { glDirty = true; gl.uniform2f(uR, glC.width, glC.height); gl.uniform1f(uS, glC.width / W); gl.uniform2f(uB, bx / W, 1 - by / H); gl.uniform1f(uQ, RAD / H); }
function glGround(S) {                                                                     // the ground of the scene in the card, before its shader is drawn: made again only for another layout, other pictures or a new context
  const key = [glC.width, glC.height, bx, by, RAD].join(' '); if (glTex && glTex.key === key && glTex.im === picsGot && gl.isTexture(glTex.t)) return;
  const k = Math.min(1, gl.getParameter(gl.MAX_TEXTURE_SIZE) / Math.max(glC.width, glC.height)), c = document.createElement('canvas'), g = c.getContext('2d', { alpha: false }); c.width = Math.round(glC.width * k); c.height = Math.round(glC.height * k);
  g.setTransform(c.width / W, 0, 0, c.height / H, 0, 0); g.imageSmoothingQuality = 'high'; S.ground(g);
  const t = glTex && gl.isTexture(glTex.t) ? glTex.t : gl.createTexture(); glTex = { t, key, im: picsGot }; gl.bindTexture(gl.TEXTURE_2D, t); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, c); c.width = 0;
  for (const p of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, p, gl.LINEAR); for (const p of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, p, gl.CLAMP_TO_EDGE);
}
function glTheme() { if (gl && prog) { const t = THEMES[themeI] || THEMES[0]; glScene(t[5] || 'matter'); gl.uniform3f(uC, t[2][0], t[2][1], t[2][2]); gl.uniform3f(uM, t[3][0], t[3][1], t[3][2]); } }
try { glScale = Math.min(1, Math.max(.5, +sessionStorage.getItem('beacon-q') || 1)); } catch (e) {}
function sizeGL() {                                                                         // the matter is soft, it does not need every pixel
  const k = SC().sharp ? DPR : Math.min(1, 1100 / W) * glScale; glC.width = Math.round(W * k); glC.height = Math.round(H * k);
  if (gl) { gl.viewport(0, 0, glC.width, glC.height); glSized = true; glUniforms(); }
}
function glSetup() {                                                                       // everything the GPU holds: built at start and again when a lost context comes back
  gl.getExtension('OES_standard_derivatives');
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
  gl.enableVertexAttribArray(glAttr); gl.vertexAttribPointer(glAttr, 2, gl.FLOAT, false, 0, 0);
  glScene('matter'); glTheme();
  if (glSized) { gl.viewport(0, 0, glC.width, glC.height); glUniforms(); }
}
if (gl) {
  glSetup();
  // sleep or a monitor change can take the context away; without preventDefault the browser never gives it back and the scene stays black
  glC.addEventListener('webglcontextlost', e => e.preventDefault());
  glC.addEventListener('webglcontextrestored', () => {
    const own = SC(); for (const k in progs) delete progs[k]; prog = null; scene = ''; glSetup(); if (SC() !== own) build();
    if (still) drawFrame(performance.now()); else kick();
  });
}
