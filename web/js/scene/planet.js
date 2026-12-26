'use strict';
// ---- «планета»: a grey planet in the place of the beacon's ring: snow above, embers below, smoke torn off along the diagonal; a save sends gold round its edge ----
// Loaded before scenes.js, which takes PLANET into SCENES (what the fields mean is said there): the saved theme is compiled while scenes.js runs.
// The picture is drawn for a radius of .19 of the height; k brings any RAD to it, so the floor, the glow and the smoke grow with the planet.
const OWN_NOISE = `uniform float V;                             // seconds since the save, -1: none
float h1(vec2 p){ p=fract(p*vec2(123.34,456.21)); p+=dot(p,p+45.32); return fract(p.x*p.y); }
// h1 at the four corners of the cell in one go: its x and y parts are shared by the corners
float ns(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); vec2 X=fract(vec2(i.x,i.x+1.)*123.34), Y=fract(vec2(i.y,i.y+1.)*456.21), p0=vec2(X.x,Y.x), p1=vec2(X.y,Y.x), p2=vec2(X.x,Y.y), p3=vec2(X.y,Y.y);
  vec4 D=vec4(dot(p0,p0+45.32),dot(p1,p1+45.32),dot(p2,p2+45.32),dot(p3,p3+45.32)), h=fract((X.xyxy+D)*(Y.xxyy+D)); vec2 m=mix(h.xz,h.yw,f.x); return mix(m.x,m.y,f.y); }
float fb3(vec2 p){ float a=.5,s=0.; for(int i=0;i<4;i++){ s+=a*ns(p); p=mat2(1.6,1.2,-1.2,1.6)*p+9.; a*=.5; } return s/.94; }`;                             // shared with dust.js
const PLANET_FS = OWN_NOISE + `
float rdg(vec2 p){ float a=.5,s=0.; for(int i=0;i<5;i++){ s+=a*(1.-abs(2.*ns(p)-1.)); p=mat2(1.6,1.2,-1.2,1.6)*p+5.; a*=.5; } return s/.97; }
// the smoke is there where smoke() > -.01. Its noise is at most 1, so far from the band, and where the ridges are low, the answer is known before all 17 octaves are counted
vec2 W;
float smoke(vec2 q, float lim){ vec2 e=normalize(vec2(.72,.69)), s=vec2(dot(q,e),dot(q,vec2(-e.y,e.x)));
  float w=mix(.62,.40,smoothstep(.3,1.7,s.x)); w=mix(w,.30,smoothstep(-.4,-1.35,s.x)); float off=s.y+.02-.16*sin(s.x*1.7+.4), lo=.30+pow(abs(off)/w,1.7)*.42+max(s.x-1.05,0.)*.34+max(-s.x-.95,0.)*.75; if(1.-lo<lim) return -1.;
  vec2 k=vec2(s.x*1.05-T*.030,s.y*2.1); W=vec2(fb3(k+vec2(0.,T*.012)),fb3(k+vec2(5.2,1.3)-T*.010)); float f=rdg(k*vec2(.9,1.1)+2.1*W); if(f*.65+.35-lo<lim) return -1.;
  return mix(f,fb3(k*2.6+W*3.),.35)-lo; }
void main(){ float k=.19/Q; vec2 pc=(gl_FragCoord.xy-B*R)/R.y*k, q=pc/.19; float d=length(q);
  // the smoke and its two neighbours for the relief: one loop, left after the first turn where there is no smoke (a software renderer skips the turns of a loop, not the code under an if)
  float f=-1., cov=0., fx=0., fy=0.; vec2 w=vec2(0.); const float st=.022;
  for(int i=0;i<3;i++){ float g=max(abs(q.x),abs(q.y))<2.3? smoke(q+(i==0? vec2(0.):i==1? vec2(st,0.):vec2(0.,st)),i==0? -.01:-9.):-1.;
    if(i==0){ f=g; w=W; cov=smoothstep(-.01,.19,f)*mix(1.,.72,smoothstep(1.,1.9,d)); if(cov<=0.) break; } else if(i==1) fx=g-f; else fy=g-f; }   // cov 1: nothing is seen through the smoke
  float fl=-.223; vec3 c=mix(vec3(.265,.325,.335),vec3(.060,.082,.088),smoothstep(.1,1.05,length(pc*vec2(.85,1.))));
  if(pc.y<fl){ float g=(fl-pc.y)/.072; c=mix(vec3(.34,.40,.41),vec3(.10,.13,.135),pow(g,.6))*smoothstep(1.05,.15,abs(pc.x)); c+=vec3(.05,.07,.072); c*=1.-.72*exp(-pow((pc.x)/.22,2.)-pow((pc.y-fl+.020)/.010,2.)); c+=vec3(.5,.30,.10)*exp(-pow((pc.x-.12)/.2,2.)-pow((pc.y-fl+.045)/.03,2.))*.16; }
  c=mix(c,vec3(.31,.37,.38),exp(-abs(pc.y-fl)*60.)*.35*smoothstep(1.,.1,abs(pc.x)));
  vec2 gd=normalize(vec2(.56,-.83)); float ga=acos(clamp(dot(q/max(d,.001),gd),-1.,1.)); float sweep=V>0.? smoothstep(V*2.0,V*2.0-.9,ga)*exp(-max(V-1.2,0.)*.34):0.;
  float rimA=max(exp(-pow(ga/.78,2.)),sweep);
  c+=vec3(1.,.60,.24)*rimA*exp(-max(d-1.,0.)*7.5)*.42*step(1.,d)+vec3(1.,.62,.28)*rimA*exp(-abs(d-1.)*34.)*.5*step(1.,d);
  if(d<1.01&&cov<1.){ vec3 n=vec3(q,sqrt(max(0.,1.-d*d))); vec2 sp=n.xy*(1.+.45*(1.-n.z))+vec2(T*.012,T*.003); float tx=fb3(sp*vec2(2.2,4.5)+fb3(sp*3.)*1.3), cr=rdg(sp*vec2(3.2,3.6)+tx); 
    float li=pow(clamp(dot(n,normalize(vec3(-.42,.78,.30))),0.,1.),1.25); vec3 s=vec3(.020,.024,.026)+mix(vec3(.30,.35,.36),vec3(.92,.95,.95),smoothstep(.35,.75,tx))*li*(.45+.75*cr);
    float em=smoothstep(.05,1.05,dot(q,gd)); float vein=pow(smoothstep(.52,.95,cr),2.); s+=vec3(.55,.24,.06)*em*em*(.25+tx*.7)+vec3(1.,.55,.18)*vein*em*1.1*(.8+.2*sin(T*.4+tx*9.)); s+=vec3(1.,.66,.30)*rimA*pow(d,16.)*1.5+vec3(1.,.93,.78)*rimA*pow(d,70.)*1.1; s+=vec3(.75,.85,.86)*pow(d,14.)*smoothstep(.2,1.,dot(q,normalize(vec2(-.5,.8))))*.55;
    c=mix(c,s,smoothstep(1.008,.996,d)); }
  if(cov>0.){ vec3 n=normalize(vec3(-fx,-fy,st*1.9)); float up=clamp(dot(n,normalize(vec3(-.45,.75,.35))),0.,1.), dn=clamp(dot(n,normalize(vec3(.55,-.75,.25))),0.,1.);
      vec3 s=mix(vec3(.022,.027,.030),vec3(.40,.46,.47),pow(up,2.2)*(.35+w.x*.8)); float wm=smoothstep(.15,1.25,dot(q,gd))+sweep*.35; s+=vec3(1.,.50,.16)*pow(dn,2.)*wm*.95; s+=vec3(1.,.6,.25)*smoothstep(.05,.0,abs(f-.03))*wm*.35; float edge=smoothstep(.10,.0,f); s=mix(s,vec3(.62,.70,.71),edge*smoothstep(.1,1.5,dot(q,normalize(vec2(.5,.85))))*.5); c=mix(c,s,cov); }
  c+=(h1(gl_FragCoord.xy)-.5)*.014;
  // the dark under the code, the menu and the bottom line, in the colour of the background
  vec2 uv=gl_FragCoord.xy/R; float y=1.-uv.y;
  float a=uv.x<.28? mix(.84,.72,uv.x/.28):.72*(1.-min(1.,(uv.x-.28)/.19)), b=y<.34? mix(.82,.74,y/.34):.74*(1.-min(1.,(y-.34)/.22)), e=.8*(1.-min(1.,uv.y/.10));
  gl_FragColor=vec4(mix(vec3(.051,.0745,.0824),c,(1.-a)*(1.-b)*(1.-e)),1.); }`;

// a few sparks rise off the ember side, many more for 5 s after a save
const plSparks = [];
function plDraw(g, t, dt, sv) {
  const boost = sv >= 0 && sv < 5 ? 1 - sv / 5 : 0, r = Math.random;
  if (plSparks.length < 34 + boost * 60 && r() < .5 + boost) {
    const a = -.98 + (r() - .5) * (1.7 + boost * 4), d = RAD * (.86 + r() * .18);
    plSparks.push({ x: bx + Math.cos(a) * d, y: by - Math.sin(a) * d, a: 0, l: 4 + r() * 6, p: r() * 6, s: .6 + r() * 1.1 });
  }
  for (let i = plSparks.length - 1; i >= 0; i--) {
    const s = plSparks[i]; s.a += dt; if (s.a > s.l) { plSparks.splice(i, 1); continue; }
    s.x += (Math.sin(s.a * .9 + s.p) * 5 + 5) * dt; s.y -= (4 + s.s * 5) * dt;
    const h = Math.sin(Math.PI * s.a / s.l); g.fillStyle = `rgba(255,${170 + 60 * h | 0},${90 + 70 * h | 0},${h * .85})`;
    g.beginPath(); g.arc(s.x, s.y, s.s, 0, 7); g.fill();
  }
}
const PLANET = { fs: PLANET_FS, own: 1, realT: 1, rdIn: 1.12, rdCol: '#f3b46a', tagX: 1.55, box: 3.2, draw: plDraw, drop() { plSparks.length = 0; } };
