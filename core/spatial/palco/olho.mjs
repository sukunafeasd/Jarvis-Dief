// O olho: lente viva no centro do holograma, com iris de laminas e plasma por tras.
import * as THREE from 'three';
import {NOISE,comum} from './ruido.mjs';
const VERTICE=`uniform float uTime,uLow,uHigh;varying vec3 vN,vV,vP;${NOISE}
void main(){vec3 n=normalize(position);float lens=smoothstep(.45,.8,n.z);float d=(snoise(n*1.8+uTime*.5)*(.03+.24*uLow)+snoise(n*5.-uTime*1.1)*(.008+.08*uHigh))*(1.-lens);
  vec3 p=position*(1.+d)*(1.+.05*lens);vP=n;vec4 mv=modelViewMatrix*vec4(p,1.);vN=normalMatrix*n;vV=-mv.xyz;gl_Position=projectionMatrix*mv;}`;
const FRAGMENTO=`uniform float uTime,uVoice,uEnergy,uAlive,uPupil,uLid;uniform vec3 uA,uB,uC;varying vec3 vN,vV,vP;${NOISE}
float faixa(float x,float c,float k){return exp(-(x-c)*(x-c)*k);}
void main(){vec3 n=normalize(vP),N=normalize(vN),V=normalize(vV);float f=clamp(dot(N,V),0.,1.);float th=acos(clamp(n.z,-1.,1.)),an=atan(n.y,n.x);vec2 k2=normalize(n.xy+1e-5);float w=fwidth(th)*1.3;
  float a=fbm3(n*2.1+vec3(0.,uTime*.16,uTime*.05)),b=fbm3(n*3.3+a*1.5-vec3(uTime*.10,0.,uTime*.14));float veins=pow(1.-min(1.,abs(b)*1.5),7.),plasma=smoothstep(-.35,.75,a+b*.6);
  vec3 col=mix(uC*.10,uC,plasma)*(.03+.26*plasma*plasma)+mix(uB,uA,.5)*(.03+.10*plasma)+mix(uC,vec3(1.),.35)*veins*.16;
  // Iris: laminas que giram e fecham conforme a atencao.
  float pupil=mix(.13,.43,uPupil),s=6.28318/9.,turn=an+uPupil*1.9+uTime*.04,seg=floor(.5+turn/s)*s-turn,poly=cos(seg)*th;
  float lens=smoothstep(.98+w,.98-w,th),blade=smoothstep(pupil-w,pupil+w,poly);
  float fib=snoise(vec3(k2*6.5,th*1.2+uTime*.04))*.5+.5,fine=snoise(vec3(k2*15.,th*2.4));
  vec3 ir=mix(uB,uA,fib)*(.07+.80*pow(max(0.,fib),3.)+.30*max(0.,fine))*smoothstep(1.02,.45,th);
  ir+=mix(uA,vec3(1.),.35)*(faixa(poly,pupil,900.)*1.15+faixa(th,.66,2600.)*.55+faixa(th,.80,3800.)*.35);
  ir+=uA*smoothstep(.055,.0,abs(abs(seg)-s*.5)*th*3.)*.30*smoothstep(.70,.5,th);
  vec3 deep=uC*(faixa(th,0.,420.)*(1.6+2.2*uVoice)+faixa(th,.10+.03*uVoice,2600.)*.45)+uB*.03;
  col=mix(col,mix(deep,ir,blade),lens);
  float notch=smoothstep(.62,.46,abs(fract(an*48./6.28318)-.5)*2.)*smoothstep(.02,.0,abs(th-1.09)-.035),arc=step(.30,fract(an*3./6.28318-uTime*.05))*faixa(th,1.20,2600.);
  col+=mix(uA,vec3(1.),.35)*(faixa(th,.985,1100.)*1.35+notch*.65+arc*.75);
  float lid=smoothstep(.03,-.03,(1.-uLid)*1.08-abs(n.y));col*=1.-lid*.82*lens;
  vec3 h=reflect(-V,N);col+=vec3(1.)*pow(max(0.,dot(h,normalize(vec3(-.5,.62,.6)))),160.)*.7+uA*pow(1.-f,2.8)*1.15;
  gl_FragColor=vec4(col*uAlive*(.9+.45*uVoice+.25*uEnergy),1.);}`;
export function olho(shared){
  const u={uPupil:{value:.4},uLid:{value:0}};
  const m=new THREE.Mesh(new THREE.SphereGeometry(.56,56,40),new THREE.ShaderMaterial({uniforms:{...comum,...shared,...u},vertexShader:VERTICE,fragmentShader:FRAGMENTO,transparent:true,blending:THREE.NoBlending,depthTest:true,depthWrite:true}));m.frustumCulled=false;m.renderOrder=1;return {mesh:m,u};
}
