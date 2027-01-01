// Ruido compartilhado pelos materiais do palco. Ele e calculado uma vez, no
// processador, e guardado numa textura: cada consulta custa uma leitura em vez de
// cem instrucoes, e os programas graficos compilam em instantes no DirectX.
import * as THREE from 'three';
const LADO=256;
let textura=null;
export const comum={uNoise:{value:null}};
export function prepararRuido(){
  if(textura)return textura;
  const r=seeded(20260),suave=t=>t*t*t*(t*(t*6-15)+10);
  const malha=cells=>{const g=new Float32Array(cells*cells*2);for(let i=0;i<cells*cells;i++){const a=r()*Math.PI*2;g[i*2]=Math.cos(a);g[i*2+1]=Math.sin(a);}return g;};
  const camada=(out,cells,gain)=>{const g=malha(cells),k=cells/LADO;for(let y=0;y<LADO;y++){const v=y*k,j=Math.floor(v),fy=v-j,wy=suave(fy),j1=(j+1)%cells;for(let x=0;x<LADO;x++){const u=x*k,i=Math.floor(u),fx=u-i,wx=suave(fx),i1=(i+1)%cells,d=(a,b,px,py)=>{const n=(b*cells+a)*2;return g[n]*px+g[n+1]*py;};
    const a=d(i,j,fx,fy),b=d(i1,j,fx-1,fy),c=d(i,j1,fx,fy-1),e=d(i1,j1,fx-1,fy-1);out[y*LADO+x]+=((a+(b-a)*wx)*(1-wy)+(c+(e-c)*wx)*wy)*gain;}}};
  const liso=new Float32Array(LADO*LADO),rico=new Float32Array(LADO*LADO);camada(liso,16,1.45);[[8,.72],[16,.36],[32,.18],[64,.09],[128,.045]].forEach(([c,g])=>camada(rico,c,g*1.45));
  // O segundo canal de cada par e a mesma imagem deslocada: a fatia seguinte em z.
  const data=new Uint16Array(LADO*LADO*4),h=THREE.DataUtils.toHalfFloat;
  for(let y=0;y<LADO;y++)for(let x=0;x<LADO;x++){const a=y*LADO+x,b=((y+17)%LADO)*LADO+(x+37)%LADO,n=a*4;data[n]=h(liso[a]);data[n+1]=h(liso[b]);data[n+2]=h(rico[a]);data[n+3]=h(rico[b]);}
  textura=new THREE.DataTexture(data,LADO,LADO,THREE.RGBAFormat,THREE.HalfFloatType);textura.wrapS=textura.wrapT=THREE.RepeatWrapping;textura.magFilter=THREE.LinearFilter;textura.minFilter=THREE.LinearFilter;textura.needsUpdate=true;comum.uNoise.value=textura;return textura;
}
export const NOISE = /* glsl */`
uniform sampler2D uNoise;
const vec2 FATIA=vec2(37.,17.)/256.;
float snoise(vec3 p){float i=floor(p.z),f=p.z-i;vec2 c=texture2D(uNoise,p.xy*.0625+i*FATIA).rg;return mix(c.x,c.y,f*f*(3.-2.*f));}
float fbm3(vec3 p){float i=floor(p.z),f=p.z-i;vec2 c=texture2D(uNoise,p.xy*.125+i*FATIA).ba;return mix(c.x,c.y,f*f*(3.-2.*f))*1.25;}
float fbm2(vec2 p){return clamp(.5+texture2D(uNoise,p*.125).b*.62,0.,1.);}
float vnoise(vec2 p){return clamp(.5+texture2D(uNoise,p*.0625).r*.62,0.,1.);}
vec3 drift(vec3 p){vec4 c=texture2D(uNoise,p.xy*.0625+p.z*vec2(.041,.027));return vec3(c.r,c.g,c.b);}
float hash11(float p){p=fract(p*.1031);p*=p+33.33;p*=p+p;return fract(p);}
float hash21(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
`;
export const HASH=`float hash11(float p){p=fract(p*.1031);p*=p+33.33;p*=p+p;return fract(p);}`;
export function seeded(seed=1){return ()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};}
export const clamp=(v,a=0,b=1)=>Math.min(b,Math.max(a,v));
export const damp=(a,b,k,dt)=>a+(b-a)*(1-Math.exp(-k*dt));
export const ease=t=>t<.5?4*t*t*t:1-Math.pow(-2*t+2,3)/2;
