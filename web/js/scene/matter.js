'use strict';
const hero = document.querySelector('.hero'), glC = document.getElementById('gl'), hudC = document.getElementById('hud'), hud = hudC.getContext('2d'), dgC = document.getElementById('dg'), dg = dgC.getContext('2d');
const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
function mulberry(a) { return function () { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }

/* ---------- the matter: domain-warped noise on the GPU, drawn as fluid relief with bright filaments ---------- */
const gl = glC.getContext('webgl', { antialias: false, alpha: false });
const VS = 'attribute vec2 p;void main(){gl_Position=vec4(p,0.,1.);}';
const FS = `precision highp float;
uniform vec2 R, B; uniform float T, S, E; uniform vec3 C, M;
float hash(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float noise(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
  return mix(mix(hash(i),hash(i+vec2(1.,0.)),f.x),mix(hash(i+vec2(0.,1.)),hash(i+vec2(1.,1.)),f.x),f.y);}
float fbm(vec2 p){float v=0.,a=.5;mat2 m=mat2(1.6,1.2,-1.2,1.6);
  for(int i=0;i<6;i++){v+=a*noise(p);p=m*p;a*=.5;}return v;}
float fbm4(vec2 p){float v=0.,a=.5;mat2 m=mat2(1.6,1.2,-1.2,1.6);
  for(int i=0;i<4;i++){v+=a*noise(p);p=m*p;a*=.5;}return v;}
float fbm5(vec2 p){float v=0.,a=.5;mat2 m=mat2(1.6,1.2,-1.2,1.6);
  for(int i=0;i<5;i++){v+=a*noise(p);p=m*p;a*=.5;}return v;}
float fbm3(vec2 p){float v=0.,a=.5;mat2 m=mat2(1.6,1.2,-1.2,1.6);
  for(int i=0;i<3;i++){v+=a*noise(p);p=m*p;a*=.5;}return v;}
void main(){
  vec2 uv=gl_FragCoord.xy/R;float ar=R.x/R.y;vec2 p=(uv-.5)*vec2(ar,1.);
  vec3 bg=mix(vec3(.022,.032,.052),vec3(.035,.07,.085),smoothstep(.3,1.,uv.x)*.8+uv.y*.15);
  // fine dot grid and film grain, in screen units so they do not change with the render scale
  vec2 gp=fract(gl_FragCoord.xy/(S*max(14.,R.x/S/96.)))-.5;
  vec3 deco=vec3(.25,.45,.47)*(1.-smoothstep(.0,.09,length(gp)))*.3+(hash(gl_FragCoord.xy+floor(T*12.)*7.3)-.5)*.035;
  if(uv.y>.7){gl_FragColor=vec4(bg+deco,1.);return;}   // the top third is kept clear for the code: no matter there, so no noise to compute
  // two passes of warping: the shapes fold into each other instead of sliding
  vec2 q=vec2(fbm4(p*2.1+vec2(0.,T*.11)),fbm4(p*2.1+vec2(5.2,1.3)-vec2(T*.085,0.)));
  vec2 r=vec2(fbm5(p*2.1+q*2.4+vec2(1.7,9.2)+T*.07),fbm5(p*2.1+q*2.4+vec2(8.3,2.8)-vec2(0.,T*.06)));
  float d=fbm(p*2.1+r*2.9);
  // where the matter gathers: big slow masses, heavier to the left and below like on the frame
  float place=fbm3(p*.75+vec2(3.1,7.4)+vec2(T*.012,0.))+(.5-uv.x)*.16+(.5-uv.y)*.1;
  float low=smoothstep(.63,.5,uv.y+(q.x-.5)*.12);   // matter keeps to the lower part, the top stays clear for the code
  float mass=smoothstep(.33,.56,place+.1*exp(-dot(uv-B,uv-B)*5.))*low;
  float body=smoothstep(.40,.78,d)*mass;
  // bright wavy filaments: level lines of the warped field, thick at the shore and thin inside
  float lv=d*11.;float w=fwidth(lv)*1.2+.035;
  float lines=1.-smoothstep(0.,w,abs(fract(lv)-.5));
  float shore=1.-smoothstep(0.,.022,abs(d-.47));
  float fil=(lines*.55*smoothstep(.44,.6,d)+shore*.9)*mass;
  // an out-of-focus layer in front: same matter, bigger and soft
  vec2 p2=p*.9+vec2(.3,-.2);
  float nearL=smoothstep(.52,.9,fbm3(p2*1.6+r*1.4+vec2(T*.05,-T*.03)))*smoothstep(.42,.62,place);
  vec3 col=bg;
  col+=vec3(.20,.31,.34)*M*body*(.35+.65*smoothstep(.45,.8,d));
  col+=vec3(.78,.9,.93)*M*pow(body,3.)*.55;
  col+=vec3(.86,.95,.97)*mix(vec3(1.),M,.6)*fil;
  col+=vec3(.55,.68,.72)*M*nearL*.2*low;
  // the beacon lights the matter around it
  float bd=length((uv-B)*vec2(ar,1.));
  col+=C*exp(-bd*bd*(26.-E*12.))*(.12+.5*body+.5*fil)*(1.+E*1.6);   // typing: the beacon throws more light on the matter
  gl_FragColor=vec4(col+deco,1.);
}`;
