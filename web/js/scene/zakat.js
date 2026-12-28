'use strict';
// ---- «закат»: the third light theme. The evening sun in a golden ring behind a town, clouds and 24 blocks of frosted glass; a save makes the sun burn up, the clouds part, the glasses move away from
// the town, and in 13 seconds all is back ----
// Loaded before scenes.js, after light.js (its colours), planet.js (the noise) and origami.js (the haze, ogEase). The clouds, the town and what is seen through the glass are pictures (pics.js):
// till they come, or if they do not, there is only the paper. Lengths are in radii of its ring, RAD * ZK_K, y up
const ZK_K = .75;                                                              // the size of the object: its ring to RAD, by which the page puts the name along the circle, the buttons and the other themes' objects (D494: it was 1)
const ZK_BG = 'vec3(.8510,.8353,.8118)', ZK_HAZE = hazeOf(ZK_BG);
// the wall, the sky, the sun and the ring do not move: drawn once after a layout and again only while the glow changes. V is not the time here but the glow, 0…1 (zkDraw gives it); -1: no pictures, the paper alone
const ZAKAT_FS = OWN_NOISE + ZK_HAZE + `
const float A=.98;                                              // the radius of the ring
void main(){ vec2 q=(gl_FragCoord.xy-B*R)/R.y/(Q*${ZK_K}), p=q*${.185 * ZK_K}; float d=length(q), g=max(V,0.), fl=1.+g*.7; vec3 bg=${ZK_BG}, c=mix(bg*1.06,bg*vec3(.80,.80,.81),smoothstep(.25,1.35,length(p-.10))); c+=(fb3((p+vec2(.128,-.2))*2.)-.5)*.015;
  if(V>-.5){ vec2 S=vec2(.13,-.24); float sd=length((q-S)*vec2(1.,1.1)), up=smoothstep(-.75,.0,q.y), out1=step(A,d)*up;
    c=mix(c,vec3(1.,.63,.27),exp(-max(0.,d-A)*2.7)*.50*out1*min(1.3,fl)); c=mix(c,vec3(1.,.55,.16),exp(-max(0.,d-A)*11.)*.74*out1);
    c*=1.-.40*exp(-pow(abs(q.x+.12)/1.45,2.)-pow(abs(q.y+1.12)/.52,2.))*step(.55,d);   // the weight of the town and the glass on the wall
    vec3 sky=mix(vec3(1.,.46,.10),vec3(.93,.34,.13),smoothstep(-.35,.10,q.y)); sky=mix(sky,vec3(.80,.47,.35),smoothstep(.05,.50,q.y)); sky=mix(sky,vec3(.68,.60,.58),smoothstep(.35,.98,q.y)); sky=mix(sky,vec3(.88,.17,.05),1.-smoothstep(-.72,-.30,q.y));
    sky+=vec3(1.,.52,.08)*exp(-sd*3.4)*.75*fl; sky=mix(sky,vec3(1.,.93,.52),1.-smoothstep(.045,.150,sd)); sky*=1.-.10*smoothstep(.7,.98,d);
    c=mix(c,sky,(1.-smoothstep(A-.008,A+.004,d))*smoothstep(-.98,-.62,q.y));
    c+=vec3(1.,.50,.10)*exp(-abs(d-A)*20.)*.45*up*fl; c=mix(c,mix(vec3(1.,.70,.20),vec3(1.,.93,.62),smoothstep(-.2,.95,q.y)),(1.-smoothstep(.0075,.0155,abs(d-A)))*smoothstep(-.60,-.20,q.y)); }
  c+=(h1(gl_FragCoord.xy)-.5)*.016; gl_FragColor=vec4(haze(clamp(c,0.,1.),vec2(gl_FragCoord.x/R.x,1.-gl_FragCoord.y/R.y)),1.); }`;

// The object, all in css px of the window: P the place, at the centre and the radius, box the canvas, q the rectangle drawn, D its pixels in a css px. The haze goes on every layer by itself: the sum is the same as one over them all
const headOf = haze => 'precision highp float; varying vec2 P; uniform float D; uniform vec2 win; uniform vec3 at; ' + haze + ` vec4 veiled(vec4 c){ return vec4(c.a>0.? haze(c.rgb/c.a,P/win)*c.a:c.rgb,c.a); }`, ZK_HEAD = headOf(ZK_HAZE);   // headOf, ZK_VS, ownProg and ownTex: for «штукатурка» too
const ZK_VS = `precision highp float; attribute vec2 a0; uniform vec4 box, q; varying vec2 P; void main(){ P=q.xy+a0*q.zw; vec2 c=(P-box.xy)/box.zw*2.-1.; gl_Position=vec4(c.x,-c.y,0.,1.); }`;
const ZK_IMG = ZK_HEAD + `uniform sampler2D s; uniform vec4 q; uniform float clip; void main(){ vec4 c=texture2D(s,(P-q.xy)/q.zw); if(clip>0.) c*=clamp((clip-distance(P,at.xy))*D+.5,0.,1.); gl_FragColor=veiled(c); }`;
const ZK_GLOW = ZK_HEAD + `uniform float g; void main(){ float d=distance(P,at.xy)/at.z; vec3 a=vec3(1.,.769,.376), b=vec3(1.,.376,.094), e=vec3(1.,.275,.063); vec4 c=d<.4? mix(vec4(a,.30+g*.28),vec4(b,.13+g*.16),d/.4):mix(vec4(b,.13+g*.16),vec4(e,0.),min(1.,(d-.4)/.6)); gl_FragColor=veiled(vec4(c.rgb*c.a,c.a)); }`;
// the glasses: a0 the corner, a1 the middle, the side and how white, a2 its number and how warm its upper face is; Y the height each has moved by. r: its left top corner, its side, the radius of the object
const ZK_VS2 = `precision highp float; attribute vec2 a0; attribute vec4 a1; attribute vec2 a2; uniform vec4 box; uniform vec3 at; uniform float Y[24], g; varying vec2 P, kw; varying vec4 r;
void main(){ float s=a1.z*at.z; vec2 o=at.xy+vec2(a1.x,-a1.y-Y[int(a2.x+.5)])*at.z-s*.5; r=vec4(o,s,at.z); kw=vec2(a1.w,a2.y*(1.+g*.5)); P=o+vec2(.42,.62)*s+a0*s; vec2 c=(P-box.xy)/box.zw*2.-1.; gl_Position=vec4(c.x,-c.y,0.,1.); }`;
// a shadow, the ready blurred picture of what is behind (sb: where it lies), the milk, the light right and lower sides, the warm upper face, the edges: one over another as in the mock-up. cv: how much of the pixel a rectangle covers
const ZK_GLASS = ZK_HEAD + `varying vec4 r; varying vec2 kw; uniform sampler2D s; uniform vec4 sb;
float cv(vec2 a, vec2 b){ vec2 h=vec2(.5/D), c=clamp(min(P+h,b)-max(P-h,a),0.,1./D)*D; return c.x*c.y; }
void ov(inout vec4 d, vec3 c, float a){ d=vec4(c*a,a)+d*(1.-a); }
void main(){ vec2 o=r.xy, q=P-o; float S=r.z, k=kw.x, w=kw.y, e=max(1.,r.w*.008), z=r.w*.03, d=(length(q-vec2(.42,.62)*S)/S-.2)/.78; vec3 W=vec3(1.,.988,.973);
  float sh=d<.55? mix(.17,.07,clamp(d/.55,0.,1.)):mix(.07,0.,min(1.,(d-.55)/.45)), B=cv(o,o+S); vec4 c=vec4(vec3(.157,.118,.110)*sh,sh);
  if(B>0.){ ov(c,texture2D(s,(P-sb.xy)/sb.zw).rgb,.93*B);
    float l=clamp(dot(q,vec2(.5,1.))/(S*1.25),0.,1.); vec4 f=l<.5? mix(vec4(.980,.973,.965,k*.62),vec4(.886,.867,.851,k*.46),l*2.):mix(vec4(.886,.867,.851,k*.46),vec4(.988,.980,.973,k*.80),l*2.-1.); ov(c,f.rgb,f.a*B);
    ov(c,vec3(1.),(.50*k+.10)*(1.-clamp((S-q.x)/(S*.45),0.,1.))*B); ov(c,vec3(1.),(.42*k+.06)*(1.-clamp((S-q.y)/(S*.28),0.,1.))*B);
    vec4 u=mix(vec4(1.,(205.-25.*w)/255.,(165.-70.*w)/255.,min(1.,.35+.55*w)),vec4(1.,.839,.667,.10+.22*w),clamp(q.y/z,0.,1.)); ov(c,u.rgb,min(1.,u.a)*cv(o,o+vec2(S,z)));
    float p=.55+.40*k, m=.30+.25*k; ov(c,W,p*cv(o+vec2(0.,z),o+vec2(S,z+e*.7))); ov(c,W,p*cv(o+vec2(S-e,0.),o+S)); ov(c,W,p*cv(o+vec2(0.,S-e),o+S)); ov(c,W,m*cv(o,o+vec2(e*.8,S))); ov(c,W,m*cv(o,o+vec2(S,e*.6))); }
  gl_FragColor=veiled(c); }`;
// x, y of the middle, the side, how white; the first nine stand behind the town
const ZK_BACK = 9, ZK_BLOCKS = [[-.62, 1.10, .46, .62], [-.04, 1.30, .60, .80], [.26, 1.06, .40, .50], [.10, 1.72, .32, .40], [-1.22, .72, .24, .45], [-1.10, .20, .20, .5], [-1.02, .47, .17, .25], [1.10, .24, .50, .55], [1.02, .20, .28, .35],
  [-1.66, -.78, .32, .32], [-1.30, -.84, .56, .40], [-.98, -.70, .24, .40], [-.72, -1.02, .54, .48], [-.30, -.92, .24, .30], [.16, -1.00, .58, .66], [.50, -.84, .26, .44], [.62, -1.24, .44, .34], [1.12, -.86, .54, .82], [1.52, -.78, .36, .36],
  [1.02, -1.30, .40, .56], [-.36, -1.26, .20, .50], [-.94, -1.36, .24, .44], [.02, -1.42, .56, .60], [-.44, -1.50, .26, .30]];
const zkY = new Float32Array(ZK_BLOCKS.length);
function ownProg(g, vs, fs) {                                                 // a program of the object's canvas with its uniforms
  const p = g.createProgram(), u = { p }; for (const [k, s] of [[g.VERTEX_SHADER, vs], [g.FRAGMENT_SHADER, fs]]) { const o = g.createShader(k); g.shaderSource(o, s); g.compileShader(o); if (!g.getShaderParameter(o, g.COMPILE_STATUS) && !g.isContextLost()) console.warn(scene + ': ' + g.getShaderInfoLog(o)); g.attachShader(p, o); }
  for (let i = 0; i < 3; i++) g.bindAttribLocation(p, i, 'a' + i); g.linkProgram(p); for (const n of ['box', 'q', 'at', 'win', 'D', 'g', 'clip', 'sb', 'Y', 'rot', 'ed', 'tm']) u[n] = g.getUniformLocation(p, n); return u;
}
function zkSetup(g) {
  const buf = v => { const b = g.createBuffer(); g.bindBuffer(g.ARRAY_BUFFER, b); g.bufferData(g.ARRAY_BUFFER, new Float32Array(v), g.STATIC_DRAW); return b; }, quad = buf([0, 0, 1, 0, 0, 1, 1, 1]);
  const blocks = buf(ZK_BLOCKS.flatMap((b, i) => [[-1, -1], [1, -1], [-1, 1], [-1, 1], [1, -1], [1, 1]].flatMap(c => [...c, ...b, i, Math.exp(-(((b[0] - .1) / .8) ** 2)) * (b[1] < 0 ? 1 : .55)])));
  g.enableVertexAttribArray(0); g.enable(g.BLEND); g.blendFunc(g.ONE, g.ONE_MINUS_SRC_ALPHA); g.pixelStorei(g.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
  return { img: ownProg(g, ZK_VS, ZK_IMG), glow: ownProg(g, ZK_VS, ZK_GLOW), glass: ownProg(g, ZK_VS2, ZK_GLASS), quad, blocks, tex: {}, key: '' };
}
// the pictures in the size they have on the screen, once after a layout: WebGL 1 has no smaller copies of such ones, and without them the windows of the town would shimmer. The frost is stretched smoothly here, not by the card in flat steps
const ZK_WIDE = { in1: 2.4, in2: 2.6, out: 4.2, town: 4.1 };                   // the widths, in radii of the object
function zkTextures(g, u, im, k, R) {
  for (const n in im) u.tex[n] = ownTex(g, u.tex[n], im[n], n === 'soft' ? im[n].width * 4 : Math.min(im[n].width, Math.round(ZK_WIDE[n] * R * k)));
}
function ownTex(g, t, i, w) {                                                  // the picture i, w pixels wide, in the texture t or a new one
  const c = document.createElement('canvas'); c.width = w; c.height = Math.round(w * i.height / i.width); const x = c.getContext('2d'); x.imageSmoothingQuality = 'high'; x.drawImage(i, 0, 0, c.width, c.height);
  g.bindTexture(g.TEXTURE_2D, t = t || g.createTexture()); g.texImage2D(g.TEXTURE_2D, 0, g.RGBA, g.RGBA, g.UNSIGNED_BYTE, c);
  for (const p of [g.TEXTURE_MIN_FILTER, g.TEXTURE_MAG_FILTER]) g.texParameteri(g.TEXTURE_2D, p, g.LINEAR); for (const p of [g.TEXTURE_WRAP_S, g.TEXTURE_WRAP_T]) g.texParameteri(g.TEXTURE_2D, p, g.CLAMP_TO_EDGE); return t;
}
// the glow, sv seconds after a save: it starts from what there was at the moment of the save (zkAt), so a second one does not throw the clouds back
let zkAt = 0, zkSky = -2;                                                    // zkSky: the glow the sky was last drawn with
const zkGlow = sv => sv < 0 ? 0 : (zkAt + (1 - zkAt) * ogEase(0, 1.4, sv)) * (1 - ogEase(5, 13, sv));
function zkDraw(out, t, dt, sv) {
  const R = RAD * ZK_K, im = picsGot, ga = zkGlow(sv), v = im ? ga : -1;
  if (glDirty || v !== zkSky && (Math.abs(v - zkSky) >= 1 / 128 || v === 0 || v === 1)) { zkSky = v; glDirty = true; }   // a smaller step of the glow is not seen: the slow fade costs half the frames
  gl.uniform1f(uV, zkSky); if (!im) return;
  const o = ownGlFor({ antialias: false, depth: false, premultipliedAlpha: true }, zkSetup); if (!o) return; const { c, g, u } = o, [x, y, w, h] = ownBox, k = c.width / w, key = c.width + ' ' + c.height + ' ' + R;
  if (u.key !== key) { u.key = key; zkTextures(g, u, im, k, R); }
  g.viewport(0, 0, c.width, c.height); g.clear(g.COLOR_BUFFER_BIT); g.bindBuffer(g.ARRAY_BUFFER, u.quad); g.vertexAttribPointer(0, 2, g.FLOAT, false, 0, 0);
  const use = (s, X, Y, r) => { g.useProgram(s.p); g.uniform4f(s.box, x, y, w, h); g.uniform2f(s.win, W, H); g.uniform1f(s.D, k); g.uniform3f(s.at, X, Y, r); return s; };
  const pic = (n, px, py, clip) => { const s = use(u.img, bx, by, R), wd = ZK_WIDE[n] * R; g.bindTexture(g.TEXTURE_2D, u.tex[n]); g.uniform4f(s.q, bx + px * R, by - py * R, wd, wd * im[n].height / im[n].width); g.uniform1f(s.clip, clip); g.drawArrays(g.TRIANGLE_STRIP, 0, 4); };
  const glass = (from, n) => {
    const s = use(u.glass, bx, by, R); g.bindBuffer(g.ARRAY_BUFFER, u.blocks); g.enableVertexAttribArray(1); g.enableVertexAttribArray(2); g.vertexAttribPointer(0, 2, g.FLOAT, false, 32, 0); g.vertexAttribPointer(1, 4, g.FLOAT, false, 32, 8); g.vertexAttribPointer(2, 2, g.FLOAT, false, 32, 24);
    g.bindTexture(g.TEXTURE_2D, u.tex.soft); g.uniform4f(s.sb, bx - 3 * R, by - 2.5 * R, 5.5 * R, 5 * R); g.uniform1f(s.g, ga); g.uniform1fv(s.Y, zkY); g.drawArrays(g.TRIANGLES, from * 6, n * 6);
    g.disableVertexAttribArray(1); g.disableVertexAttribArray(2); g.bindBuffer(g.ARRAY_BUFFER, u.quad); g.vertexAttribPointer(0, 2, g.FLOAT, false, 0, 0);
  };
  for (let i = 0; i < zkY.length; i++) zkY[i] = .020 * Math.sin(t * .30 * (.5 + i * .37 % 1) + i * 2.4) + ga * .05 * Math.sign(ZK_BLOCKS[i][1] + .3);
  pic('in1', -1.2 + .05 * Math.sin(t * .05) - ga * .10, 1.05, R * .972); pic('in2', -1.25 + .06 * Math.sin(t * .037 + 2) + ga * .10, .72, R * .972); pic('out', -2.25 + .04 * Math.sin(t * .043 + 1) - ga * .03, .72, 0);
  glass(0, ZK_BACK); pic('town', -2.05, 1, 0);
  const X = bx + .13 * R, Y = by + .24 * R, s = use(u.glow, X, Y, R * (.75 + ga * .35)); g.uniform1f(s.g, ga); g.uniform4f(s.q, X - R * 1.2, Y - R * 1.2, R * 2.4, R * 2.4); g.drawArrays(g.TRIANGLE_STRIP, 0, 4);   // the light of the sun over the town
  glass(ZK_BACK, ZK_BLOCKS.length - ZK_BACK);
  out.drawImage(c, x, y, w, h);
}
const ZAKAT = { fs: ZAKAT_FS, own: 1, realT: 1, flat: 1, sharp: 1, gov: false, pics: 'zakat', light: LIGHTS.zakat, rdCol: '#ffb04a', lamps: { M: '#e8860c', A: '#0fa35a', D: '#d81e3c' }, tagX: 1.82, bare: [-1.9, .55, 1.75].map(v => v * ZK_K), box: [2.75, 2.3, 2.35, 2.15].map(v => v * ZK_K), px: 2.2e6, draw: zkDraw, saved(sv) { zkAt = zkGlow(sv); } };
