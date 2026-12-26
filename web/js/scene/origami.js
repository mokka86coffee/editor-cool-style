'use strict';
// ---- «оригами»: the second light theme. A ball folded from 320 sheets of paper; those on its dark side let go one after another, whirl in a belt round it with 520 scraps and come back;
// a save puts every sheet in its place and for a few seconds the ball is whole ----
// Loaded before scenes.js, after light.js (its colours) and planet.js (the noise). The page over it is inverted, like that of «пыль» (dust.js).
// The haze under the code, the menu and the bottom line, in the colour of the paper (c0): u is the place in the window, y down. Counted in both shaders, so there is no layer for it over the window. «закат» has the same one (zakat.js)
const hazeOf = c0 => `vec3 haze(vec3 c, vec2 u){ float a=u.x<.28? mix(.84,.72,u.x/.28):.72*(1.-min(1.,(u.x-.28)/.19)), b=u.y<.34? mix(.82,.74,u.y/.34):.74*(1.-min(1.,(u.y-.34)/.22)), d=.8*(1.-min(1.,(1.-u.y)/.10));
  return mix(${c0},c,(1.-a)*(1.-b)*(1.-d)); }`, OG_HAZE = hazeOf('vec3(.9294,.9059,.8667)');
// the paper does not move: drawn once after a layout (flat), in the pixels of the window (sharp), else the fibres and the edges of the folds are blurred. The sizes are those of a radius of .185 of the height
const ORIGAMI_FS = OWN_NOISE + OG_HAZE + `
float fb2(vec2 p){ return ns(p)*.62+ns(p*2.1+7.)*.38; }
float edge(float f){ return smoothstep(-.004,.004,f); }
void main(){ vec2 q=(gl_FragCoord.xy-B*R)/R.y*(.185/Q), p=q+vec2(.128,-.2); vec3 c=vec3(.9294,.9059,.8667)*(1.+.05*(fb3(p*2.3+3.)-.5));
  float a=ns(p*vec2(38.,300.)+fb2(p*9.)*6.), b=ns(p.yx*vec2(30.,260.)+fb2(p*7.+4.)*7.); c*=1.-.045*.45*(smoothstep(.80,.97,a)+smoothstep(.83,.98,b)); c+=(h1(gl_FragCoord.xy)-.5)*.028;   // long fibres and tooth
  c=mix(c*1.045,c*vec3(.90,.893,.886),smoothstep(.05,1.05,length(q-vec2(-.10,.16))));
  float f1=dot(q,normalize(vec2(.5,-.86)))+.13, f2=dot(q,normalize(vec2(.94,.34)))-.33, f3=dot(q,normalize(vec2(-.80,.60)))-.40;   // three large soft folds
  c*=1.+.040*edge(f1)*(1.-smoothstep(0.,.55,f1))-.045*edge(-f1)*(1.-smoothstep(0.,.35,-f1)); c*=1.+.035*edge(f2)*(1.-smoothstep(0.,.5,f2))-.030*edge(-f2)*(1.-smoothstep(0.,.3,-f2)); c*=1.-.04*edge(f3)*(1.-smoothstep(0.,.4,f3));
  c*=1.-.38*exp(-pow((q.x-.055)/.17,2.)-pow((q.y+.222)/.017,2.)); c*=1.-.16*exp(-pow((q.x-.08)/.28,2.)-pow((q.y+.225)/.042,2.));   // the shadow on the floor
  gl_FragColor=vec4(haze(c,vec2(gl_FragCoord.x/R.x,1.-gl_FragCoord.y/R.y)),1.); }`;

// Every turn is a whole number of times in OG_LOOP seconds, so the time given to the shader stays small and exact however long the page is open
const OG_LOOP = 3600, OG_GL = { antialias: true, depth: true, premultipliedAlpha: true }, OG_F = 27;                              // OG_F: numbers of a vertex
const ogTurn = v => Math.round(v * OG_LOOP / (Math.PI * 2)) * Math.PI * 2 / OG_LOOP, ogNum = v => ogTurn(v).toFixed(9);
// a vertex knows its whole triangle: a0, a1, a2 its corners, their w: which corner it is, the paint, the tone. a3 the middle of a sheet on the ball, or the speeds of a scrap (orbit, two turns); a3.w: 0 a sheet, 1 a scrap
// a4 phase, lives a second, radius and height in the belt; a5 the place in the belt, three turns; a6 when a sheet lets go, or the size of a scrap
const OG_VS = `precision highp float; attribute vec4 a0,a1,a2,a3,a4,a5; attribute vec3 a6; uniform vec4 box; uniform vec3 at; uniform vec2 win; uniform float t,G; varying vec3 col,e; varying vec2 u;
vec3 turn(vec3 v, float a, float b, float c){ float x=cos(a)*v.x+sin(a)*v.z, z=-sin(a)*v.x+cos(a)*v.z, y=cos(b)*v.y-sin(b)*z; z=sin(b)*v.y+cos(b)*z; return vec3(cos(c)*x-sin(c)*y,sin(c)*x+cos(c)*y,z); }
vec3 tilt(vec3 v){ return turn(v,0.,.36,-.44); }
float sm(float a, float b, float x){ x=clamp((x-a)/(b-a),0.,1.); return x*x*(3.-2.*x); }
vec2 seen(vec3 p){ return at.xy+vec2(p.x,-p.y)*at.z*(1.+p.z*.10); }
float side(vec2 a, vec2 b, vec2 p){ return ((b.x-a.x)*(p.y-a.y)-(b.y-a.y)*(p.x-a.x))/max(length(b-a),1e-4); }
void main(){ vec3 w=a5.yzw, A, B, C;
  if(a3.w<.5){ float sp=t*${ogNum(.055)}, life=fract(t*a4.y+a4.x), an=a5.x+t*${ogNum(.16)}; vec3 m=turn(a3.xyz,sp,.25,0.);
    float k=sm(.18,-.30,m.x*.5+m.y*.62-m.z*.1+(a6.x-.5)*.5)*(1.-G)*sm(.02,.30,life)*(1.-sm(.72,.98,life)), z=k*(4.+life/a4.y*.5), s=(1.-.42*k)*.985;   // k: how far the sheet is from its place; its turn counts from the start of its life, not of the page
    vec3 c=mix(m,tilt(vec3(cos(an)*a4.z,a4.w,sin(an)*a4.z)),k)+m*sin(k*3.14159265)*.25;
    A=turn(turn(a0.xyz,sp,.25,0.),w.x*z,w.y*z,w.z*z)*s+c; B=turn(turn(a1.xyz,sp,.25,0.),w.x*z,w.y*z,w.z*z)*s+c; C=turn(turn(a2.xyz,sp,.25,0.),w.x*z,w.y*z,w.z*z)*s+c;
  } else { float an=a5.x+t*a3.x, r=a4.z*(1.+.06*sin(t*${ogNum(.3)}+a4.x)); vec3 c=tilt(vec3(cos(an)*r,a4.w+.03*sin(t*${ogNum(.5)}+a4.x),sin(an)*r)), g=vec3(w.x*5.+a4.x*w.y+t*a3.y,w.y*5.+a4.x*w.z+t*a3.z,a4.x);
    A=turn(a0.xyz,g.x,g.y,g.z)*a6.x+c; B=turn(a1.xyz,g.x,g.y,g.z)*a6.x+c; C=turn(a2.xyz,g.x,g.y,g.z)*a6.x+c; }
  vec3 n=normalize(cross(B-A,C-A)); float back=n.z<0.? 1.:0.; if(n.z<0.) n=-n; float li=clamp(dot(n,vec3(-.52,.68,.52))*.92+.16,0.,1.)*mix(1.,.74,back), k=clamp(li*1.08-.04+(a2.w-.5)*.07,0.,1.);
  vec3 hi=a1.w<.5? vec3(250.,243.,232.):a1.w<1.5? vec3(214.,92.,62.):vec3(72.,62.,58.), lo=a1.w<.5? vec3(150.,128.,112.):a1.w<1.5? vec3(116.,38.,26.):vec3(26.,21.,20.); col=mix(lo,hi,k)/255.;
  // the triangle is .4 px wider than itself for its pale edge; e: how deep the pixel is behind each side
  vec2 s0=seen(A), s1=seen(B), s2=seen(C), me=a0.w<.5? s0:a0.w<1.5? s1:s2, p1=a0.w<.5? s1:a0.w<1.5? s2:s0, p2=a0.w<.5? s2:a0.w<1.5? s0:s1, i=normalize(p1-me+1e-5), j=normalize(p2-me+1e-5), o=-(i+j)*.4/max(abs(i.x*j.y-i.y*j.x),1e-3);
  o/=max(length(o),1.); vec2 p=me+o; float sg=(s1.x-s0.x)*(s2.y-s0.y)-(s1.y-s0.y)*(s2.x-s0.x)<0.? -1.:1.; e=vec3(side(s0,s1,p),side(s1,s2,p),side(s2,s0,p))*sg; u=p/win;
  vec2 q=(p-box.xy)/box.zw; gl_Position=vec4(q.x*2.-1.,1.-q.y*2.,-(A.z+B.z+C.z)/12.,1.); }`;                                 // one depth for the whole triangle: the depth buffer sorts them as whole sheets
const OG_FS = `precision highp float; varying vec3 col,e; varying vec2 u; uniform float px; ` + OG_HAZE + `
void main(){ float s=clamp((.4-min(e.x,min(e.y,e.z)))*px+.5,0.,1.)*.75; gl_FragColor=vec4(haze(mix(col,min(col+26./255.,1.),s),u),1.); }`;
// the dark of the inside, seen where a sheet has left: a disc a little behind the middle, drawn last
const OG_VS2 = `precision highp float; attribute vec4 a0; uniform vec4 box; uniform vec3 at; uniform vec2 win; varying vec2 o,u; void main(){ o=a0.xy; vec2 p=at.xy+o*at.z, q=(p-box.xy)/box.zw; u=p/win; gl_Position=vec4(q.x*2.-1.,1.-q.y*2.,.03,1.); }`;
const OG_FS2 = `precision highp float; varying vec2 o,u; uniform float px; ` + OG_HAZE + `
void main(){ vec2 f=vec2(.2,.3), d=o+f; float a=-.68, b=dot(d,f), s=clamp((b-sqrt(max(0.,b*b-a*dot(d,d))))/a,0.,1.), k=clamp((.86-length(o))*px+.5,0.,1.); gl_FragColor=vec4(haze(mix(vec3(.478,.353,.282),vec3(.290,.200,.165),s),u)*k,k); }`;

function ogSheets() {                                                        // the vertices: 320 sheets, 520 scraps, the four corners of the disc
  const rng = s => () => (s = Math.imul(s ^ s >>> 15, 1 | s), s = s + Math.imul(s ^ s >>> 7, 61 | s) ^ s, ((s ^ s >>> 14) >>> 0) / 4294967296), out = [], f = (1 + Math.sqrt(5)) / 2, unit = a => { const l = Math.hypot(...a); return a.map(x => x / l); };
  const put = (P, ink, tone, mid, kind, belt, turns, last) => { for (let c = 0; c < 3; c++) out.push(...P[0], c, ...P[1], ink, ...P[2], tone, ...mid, kind, ...belt, ...turns, last, 0, 0); };
  let r = rng(21), V = [[-1, f, 0], [1, f, 0], [-1, -f, 0], [1, -f, 0], [0, -1, f], [0, 1, f], [0, -1, -f], [0, 1, -f], [f, 0, -1], [f, 0, 1], [-f, 0, -1], [-f, 0, 1]].map(unit);
  let F = [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8], [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]];
  for (let k = 0; k < 2; k++) {                                              // an icosahedron, every face cut in four, twice
    const M = {}, mid = (a, b) => { const q = Math.min(a, b) + '_' + Math.max(a, b); if (!(q in M)) { V.push(unit(V[a].map((x, i) => x + V[b][i]))); M[q] = V.length - 1; } return M[q]; };
    F = F.flatMap(([a, b, c]) => { const x = mid(a, b), y = mid(b, c), z = mid(c, a); return [[a, x, z], [b, y, x], [c, z, y], [x, y, z]]; });
  }
  V = V.map((v, i) => { const k = i < 12 ? 1.05 : i < 42 ? .93 : 1 + (r() - .5) * .1; return v.map(x => x * k); });                 // mountain and valley folds
  for (const s of F) {
    const P = s.map(i => V[i]), m = [0, 1, 2].map(i => (P[0][i] + P[1][i] + P[2][i]) / 3), c = r(), tone = r(), ph = r(), lives = Math.round(OG_LOOP / (26 + r() * 22)) / OG_LOOP, rad = 1.38 + r() * .62, up = (r() - .5) * .16, a = r() * 6.28, w = [r() - .5, r() - .5, r() - .5];
    put(P.map(v => v.map((x, i) => x - m[i])), c < .085 ? 1 : c < .125 ? 2 : 0, tone, m, 0, [ph, lives, rad, up], [a, ...w], r());
  }
  r = rng(5);
  for (let i = 0; i < 520; i++) {
    const s = .012 + Math.pow(r(), 3) * .055, k = r(), a = r() * 6.283, rad = 1.3 + Math.pow(r(), 1.6) * 1.05, up = (r() - .5) * .15, ph = r() * 6.28, sp = .7 + r() * .6, tone = r(), w = [r() - .5, r() - .5, r() - .5];
    put([[-1, -.7, 0], [1, -.5, 0], [.1, 1, 0]], k < .16 ? 1 : k < .27 ? 2 : 0, tone, [ogTurn(.16 * sp * (1.9 - rad * .5)), ogTurn(.6 * w[1]), ogTurn(.6 * w[2])], 1, [ph, 0, rad, up], [a, ...w], s);
  }
  for (const [x, y] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) out.push(x, y, ...Array(OG_F - 2).fill(0));
  return new Float32Array(out);
}
function ogSetup(g) {
  const data = ogSheets(), make = (vs, fs, names) => {
    const p = g.createProgram(), u = { p }; for (const [k, s] of [[g.VERTEX_SHADER, vs], [g.FRAGMENT_SHADER, fs]]) { const o = g.createShader(k); g.shaderSource(o, s); g.compileShader(o); if (!g.getShaderParameter(o, g.COMPILE_STATUS) && !g.isContextLost()) console.warn('origami: ' + g.getShaderInfoLog(o)); g.attachShader(p, o); }
    for (let i = 0; i < 7; i++) g.bindAttribLocation(p, i, 'a' + i); g.linkProgram(p); for (const n of names) u[n] = g.getUniformLocation(p, n); return u;
  };
  g.bindBuffer(g.ARRAY_BUFFER, g.createBuffer()); g.bufferData(g.ARRAY_BUFFER, data, g.STATIC_DRAW);
  for (let i = 0; i < 7; i++) { g.enableVertexAttribArray(i); g.vertexAttribPointer(i, i < 6 ? 4 : 3, g.FLOAT, false, OG_F * 4, i * 16); }
  g.enable(g.DEPTH_TEST); g.depthFunc(g.LEQUAL); g.enable(g.BLEND); g.blendFunc(g.ONE, g.ONE_MINUS_SRC_ALPHA);
  return { n: data.length / OG_F - 4, sheets: make(OG_VS, OG_FS, ['box', 'at', 'win', 't', 'G', 'px']), disc: make(OG_VS2, OG_FS2, ['box', 'at', 'win', 'px']) };
}
// how far the sheets are gathered, sv seconds after a save: from what it was at the moment of the save (ogAt), so a save on a whole ball leaves it whole
const ogEase = (a, b, x) => { x = Math.min(1, Math.max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); };
let ogAt = 0;
const ogGather = sv => sv < 0 ? 0 : (ogAt + (1 - ogAt) * ogEase(0, 1.6, sv)) * (1 - ogEase(5, 13, sv));
function ogDraw(out, t, dt, sv) {
  const o = ownGlFor(OG_GL, ogSetup); if (!o) return; const { c, g, u } = o, [x, y, w, h] = ownBox, k = c.width / w;
  g.viewport(0, 0, c.width, c.height); g.clear(g.COLOR_BUFFER_BIT | g.DEPTH_BUFFER_BIT);
  for (const s of [u.sheets, u.disc]) { g.useProgram(s.p); g.uniform4f(s.box, x, y, w, h); g.uniform3f(s.at, bx, by, RAD); g.uniform2f(s.win, W, H); if (s === u.disc) { g.uniform1f(s.px, RAD * k); g.drawArrays(g.TRIANGLE_STRIP, u.n, 4); } else { g.uniform1f(s.px, k); g.uniform1f(s.t, t % OG_LOOP); g.uniform1f(s.G, ogGather(sv)); g.drawArrays(g.TRIANGLES, 0, u.n); } }
  out.drawImage(c, x, y, w, h);
}
// the box: how far a scrap gets, theme_origami.py looks at its edges through the whole hour; rdCol is the colour before the inversion
const ORIGAMI = { fs: ORIGAMI_FS, own: 1, realT: 1, flat: 1, sharp: 1, gov: false, light: LIGHTS.origami, disc: 'rgba(237,231,221,.88)', rdIn: 1.12, rdCol: '#ffb04a', lamps: { M: '#e8860c', A: '#0fa35a', D: '#d81e3c' }, tagX: 1.73, box: [2.55, 1.35, 2.5, 1.75], px: 2e6, draw: ogDraw, saved(sv) { ogAt = ogGather(sv); } };
