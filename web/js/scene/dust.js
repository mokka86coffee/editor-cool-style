'use strict';
// ---- «пыль»: the light theme. Half of the planet is always coming apart into ink dust, a small moon goes round it, coral ink runs along the cut; a save pulls the dust back and for a few seconds the planet is whole ----
// Loaded before scenes.js, like planet.js, whose noise it shares. The picture is drawn for a radius of .185 of the height; k brings any RAD to it.
// The page over it is dark by nature: SC().light puts html[data-light], and own.css inverts the layers of the main screen.
const DUST_FS = OWN_NOISE + `
void main(){ float k=.185/Q; vec2 pc=(gl_FragCoord.xy-B*R)/R.y*k, q=pc/.185; float d=length(q), g=V>=0.? smoothstep(0.,1.6,V)*(1.-smoothstep(5.,13.,V)):0.;   // g: how far the dust is gathered, dsGather below
  vec2 e=normalize(vec2(.50,-.866)), n=vec2(-e.y,e.x); float a=dot(q,e), b=dot(q,n);   // along the cut and across it; b<0 is the side that falls apart
  float lt=length((pc-vec2(.055,.16))*vec2(1.,1.05)); vec3 c=mix(vec3(.985,.985,.98),vec3(.80,.815,.815),smoothstep(.0,.62,lt)); c=mix(c,vec3(.745,.765,.768),smoothstep(.5,1.25,lt));
  float rn=length(pc-vec2(.03,.10)); c+=.016*(sin(rn*62.-T*.10)*.5+.5)*smoothstep(.2,.4,rn)*(1.-smoothstep(.45,.75,rn));
  for(int i=0;i<3;i++){ float j=float(i), w=dot(pc,n)-(j-1.)*.21-.05, l=dot(pc,e)+.10*(j-1.); c+=.16*(1.-smoothstep(.0,.030,w))*step(0.,w)*(1.-smoothstep(.05,.42,abs(l-.08*sin(T*.03+j*2.)))); }
  c-=.17*exp(-pow(pc.x/.18,2.)-pow((pc.y+.232)/.011,2.));   // the shadow on the floor
  // the ink runs behind the planet and past its ends: m is 0 outside .7<|a|<1.95 and |b|<1.25, so its noise is counted only there (a loop, not an if: see planet.js)
  for(int i=0;i<1;i++){ if(abs(a)<=.70||abs(a)>=1.95||abs(b)>1.25) break;
    vec2 p=vec2(a*1.1-T*.022,b*1.9), w=vec2(fb3(p+vec2(0.,T*.01)),fb3(p+vec2(4.7,2.2))); float ink=fb3(p*1.4+w*2.4), wd=.40*(1.-smoothstep(1.15,1.95,abs(a)))*(.55+.6*fb3(vec2(a*2.+3.,T*.015))), ed=abs(b+(w.x-.5)*.9)-wd+(.5-ink)*.55, m=(1.-smoothstep(-.015,.02,ed))*smoothstep(.70,1.0,abs(a));
    if(m<=0.) break; vec3 ic=mix(vec3(.985,.72,.63),vec3(1.,.93,.90),smoothstep(.35,.72,fb3(p*3.+w*5.))); ic=mix(ic,vec3(.93,.52,.42),(1.-smoothstep(.0,.03,abs(ed)))*.55); c=mix(c,ic,m*.92); }
  for(int i=0;i<1;i++){ if(d>=1.01) break; vec3 nn=vec3(q,sqrt(max(0.,1.-d*d))); float tx=fb3(nn.xy*(1.+.4*(1.-nn.z))*2.4+vec2(T*.01,0.)+fb3(nn.xy*2.)*1.2), li=pow(clamp(dot(nn,normalize(vec3(.32,.80,.42))),0.,1.),2.2);
    vec3 s=vec3(.105,.115,.120)+vec3(.30,.31,.31)*li*(.35+tx*.9)+vec3(.55)*pow(d,18.)*smoothstep(.1,1.,dot(q,normalize(vec2(.35,.9)))); float cr=smoothstep(.60,.66,tx)*(1.-smoothstep(-.9,-.2,dot(q,vec2(-.2,1.)))); s=mix(s,vec3(.80,.81,.80),cr*.35);
    float gr=fb3(q*9.+3.)*.55+h1(floor(q*230.))*.45, keep=1.-smoothstep(-.03,.03,gr-(1.12+b*1.25+g*1.4)); keep=max(keep,smoothstep(-.012,.004,b)); c=mix(c,s,keep*(1.-smoothstep(.992,1.008,d))); }
  c=mix(c,vec3(.13,.14,.145),(1.-smoothstep(.004,.0085,abs(b)))*step(abs(a),1.62)*(1.-g*.75));   // the cut
  vec2 mq=(pc-vec2(cos(T*.018+.9)*.33,sin(T*.018+.9)*.19+.02))/.017; float md=length(mq); if(md<1.05) c=mix(c,mix(vec3(.16),vec3(.62),clamp(dot(mq,vec2(.3,.8)),0.,1.)),1.-smoothstep(.92,1.05,md));   // the moon
  c+=(h1(gl_FragCoord.xy)-.5)*.012;
  // the haze under the code, the menu and the bottom line, in the colour of the background
  vec2 uv=gl_FragCoord.xy/R; float y=1.-uv.y;
  float x1=uv.x<.28? mix(.84,.72,uv.x/.28):.72*(1.-min(1.,(uv.x-.28)/.19)), y1=y<.34? mix(.82,.74,y/.34):.74*(1.-min(1.,(y-.34)/.22)), y2=.8*(1.-min(1.,uv.y/.10));
  gl_FragColor=vec4(mix(vec3(.8745,.8902,.8863),c,(1.-x1)*(1.-y1)*(1.-y2)),1.); }`;

// the dust: 4400 specks, the place of each a pure function of time: it leaves its place on the lost half, drifts off across the cut and fades.
// The video card counts and draws them (one drawArrays on a canvas of its own, in full sharpness), the page only copies the result on #own; drawn one by one in 2D they cost more than the rest of the scene
const DS_N = 4400, DS_LOOP = 3600; let dsGl = null;                          // DS_LOOP, s: every life is a whole number of times in it, so the time stays small and exact however long the page is open
const DS_VS = `attribute vec4 p; attribute vec3 q; uniform vec4 box, at; uniform vec3 win; uniform float t, sway, G; varying float al, z; varying vec2 o;
float ez(float a, float b, float x){ x=clamp((x-a)/(b-a),0.,1.); return x*x*(3.-2.*x); }
void main(){ float life=fract(t*q.z+p.z), far=pow(life,1.25)*(.55+p.w*1.5)*G, RAD=at.z; al=ez(0.,.06,life+1.-G)*(1.-ez(.55,1.,life)*G)*(.9-far*.32); if(al<.02) al=0.;
  float u=p.x*(1.+far*.25)+sin(sway+q.y+life*5.)*.1*far+far*.16, v=p.y-far; vec2 c=at.xy+vec2(u*.5+v*.866,u*.866-v*.5)*RAD;
  al*=1.-.72*clamp((win.x*.47-c.x)/(win.x*.19),0.,1.); al*=1.-.8*clamp((c.y-win.y*.9)/(win.y*.1),0.,1.);   // the haze of the shader above
  z=q.x*RAD/166.5; if(z<1.7) c+=z*.5; z*=win.z; float s=ceil(z*1.4)+2.; vec2 px=(c-box.xy)*win.z; o=vec2(px.x,box.w*win.z-px.y);   // 166.5: the radius at 900 px of height, where the specks have their sizes
  gl_PointSize=s; gl_Position=al>0.? vec4(o/(box.zw*win.z)*2.-1.,0.,1.):vec4(2.,2.,0.,1.); }`;
// small specks are squares, larger ones discs; a speck is often less than a pixel, so what it covers of each pixel is counted exactly
const DS_FS = `precision highp float; uniform vec3 win; varying float al, z; varying vec2 o;
void main(){ vec2 d=abs(gl_FragCoord.xy-o); float k; if(z<1.7*win.z){ vec2 c=clamp(min(d+.5,z*.5)-max(d-.5,-z*.5),0.,1.); k=c.x*c.y; } else k=clamp(z*.7+.5-length(d),0.,1.); k*=al; gl_FragColor=vec4(vec3(.106,.125,.133)*k,k); }`;
const dsEase = (a, b, x) => { x = (x - a) / (b - a); x = x < 0 ? 0 : x > 1 ? 1 : x; return x * x * (3 - 2 * x); };
const dsGather = sv => sv >= 0 && sv < 14 ? dsEase(0, 1.6, sv) * (1 - dsEase(5, 13, sv)) : 0;
// No context: one try, the next after the page's own picture comes back (below) or a change of the theme (dsDrop). A lost one is waited for on the same canvas
function dsMake() {
  const c = document.createElement('canvas'), g = c.getContext('webgl', { antialias: false, depth: false, premultipliedAlpha: true }), o = { c, g, u: null }; if (!g) return o;
  c.addEventListener('webglcontextlost', e => { if (dsGl === o) e.preventDefault(); });   // without it the browser never gives it back
  c.addEventListener('webglcontextrestored', () => { if (dsGl !== o) return; o.u = dsSetup(g); if (still) drawFrame(performance.now()); });
  if (!g.isContextLost()) o.u = dsSetup(g); return o;
}
document.getElementById('gl').addEventListener('webglcontextrestored', () => { if (dsGl && !dsGl.g) dsGl = null; });
function dsSetup(g) {
  const pr = g.createProgram(); for (const [k, s] of [[g.VERTEX_SHADER, DS_VS], [g.FRAGMENT_SHADER, DS_FS]]) { const o = g.createShader(k); g.shaderSource(o, s); g.compileShader(o); if (!g.getShaderParameter(o, g.COMPILE_STATUS) && !g.isContextLost()) console.warn('dust: ' + g.getShaderInfoLog(o)); g.attachShader(pr, o); }
  g.bindAttribLocation(pr, 0, 'p'); g.bindAttribLocation(pr, 1, 'q'); g.linkProgram(pr); g.useProgram(pr);
  let s = 8; const r = () => (s = Math.imul(s ^ s >>> 15, 1 | s), s = s + Math.imul(s ^ s >>> 7, 61 | s) ^ s, ((s ^ s >>> 14) >>> 0) / 4294967296), P = new Float32Array(DS_N * 7);
  for (let i = 0; i < DS_N * 7;) {                                           // along the cut, across it, phase, reach; size, sway, lives a second
    const u = r() * 2 - 1, v = -Math.pow(r(), .8), z = r(); if (u * u + v * v > 1) continue;
    P[i++] = u; P[i++] = v; P[i++] = r(); P[i++] = r(); P[i++] = z < .94 ? .5 + r() * 1.1 : 1.6 + r() * 2.6; P[i++] = r() * 6.28; P[i++] = Math.round(DS_LOOP / (14 + r() * 26)) / DS_LOOP;
  }
  g.bindBuffer(g.ARRAY_BUFFER, g.createBuffer()); g.bufferData(g.ARRAY_BUFFER, P, g.STATIC_DRAW);
  g.enableVertexAttribArray(0); g.vertexAttribPointer(0, 4, g.FLOAT, false, 28, 0); g.enableVertexAttribArray(1); g.vertexAttribPointer(1, 3, g.FLOAT, false, 28, 16);
  g.enable(g.BLEND); g.blendFunc(g.ONE, g.ONE_MINUS_SRC_ALPHA);
  const u = {}; for (const n of ['box', 'at', 'win', 't', 'sway', 'G']) u[n] = g.getUniformLocation(pr, n); return u;
}
function dsDraw(out, t, dt, sv) {
  if (!dsGl) dsGl = dsMake(); const { c, g, u } = dsGl, [x, y, w, h] = ownBox; if (!u || g.isContextLost()) return;
  if (c.width !== ownC.width || c.height !== ownC.height) { c.width = ownC.width; c.height = ownC.height; }
  g.viewport(0, 0, c.width, c.height); g.clear(g.COLOR_BUFFER_BIT);
  g.uniform4f(u.box, x, y, w, h); g.uniform4f(u.at, bx, by, RAD, 0); g.uniform3f(u.win, W, H, c.width / w); g.uniform1f(u.t, t % DS_LOOP); g.uniform1f(u.sway, t * .22 % (Math.PI * 2)); g.uniform1f(u.G, 1 - dsGather(sv));
  g.drawArrays(g.POINTS, 0, DS_N); out.drawImage(c, x, y, w, h);
}
function dsDrop() { if (SC() === DUST || !dsGl) return; const x = dsGl.g && dsGl.g.getExtension('WEBGL_lose_context'); if (x) x.loseContext(); dsGl = null; }   // a new layout of the same theme keeps them
// the box: how far a speck gets before it fades, to the left and down; rdCol is the colour before the inversion
const DUST = { fs: DUST_FS, own: 1, realT: 1, light: 1, rdIn: 1.12, rdCol: '#ffb04a', lamps: { M: '#e8860c', A: '#0fa35a', D: '#d81e3c' }, tagX: 1.55, box: [2.7, .9, .6, 2.7], draw: dsDraw, drop: dsDrop };
