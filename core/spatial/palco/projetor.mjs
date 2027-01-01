// A origem do holograma: uma base no chao que projeta um cone de luz ate o nucleo.
import * as THREE from 'three';
import {NOISE,comum,seeded} from './ruido.mjs';
const luz={transparent:true,depthWrite:false,depthTest:true,blending:THREE.AdditiveBlending};
const TAU=Math.PI*2;
const BASE=`uniform vec3 uA,uB,uC;uniform float uTime,uAlive,uVoice,uEnergy,uBuild;varying vec2 vUv;
float aro(float r,float c,float w,float k){return smoothstep(k+w,k,abs(r-c));}
void main(){vec2 p=vUv*2.-1.;float r=length(p),a=atan(p.y,p.x)/6.28318+.5,w=fwidth(r);float o=0.,hot=0.;
  o+=aro(r,.96,w,.004)*.34+aro(r,.60,w,.003)*.26+aro(r,.34,w,.004)*.42;
  o+=aro(r,.89,w,.028)*smoothstep(.46,.40,abs(fract(a*90.)-.5))*.30;
  float s=fract(a*3.+uTime*.035);o+=aro(r,.755,w,.030)*step(.16,s)*(.05+.34*pow(s,3.));
  float s2=fract(a*5.-uTime*.06);o+=aro(r,.47,w,.022)*step(.35,s2)*(.08+.26*s2);
  float wave=fract(uTime*.22);hot=exp(-pow((r-wave)*22.,2.))*(1.-wave)*(.25+.9*uVoice+.4*uEnergy);
  float lens=exp(-r*r*70.)*(.8+1.1*uVoice)+exp(-r*r*9.)*.10;
  vec3 c=mix(uB,uA,.6)*o+uA*hot+mix(uA,vec3(1.),.45)*lens;gl_FragColor=vec4(c*uAlive*uBuild*step(r,.99),1.);}`;
const CONE_V=`varying vec3 vN,vV;varying vec2 vUv;void main(){vUv=uv;vec4 mv=modelViewMatrix*vec4(position,1.);vN=normalMatrix*normal;vV=-mv.xyz;gl_Position=projectionMatrix*mv;}`;
const CONE_F=`uniform vec3 uA,uB;uniform float uTime,uAlive,uVoice,uEnergy,uBuild;varying vec3 vN,vV;varying vec2 vUv;${NOISE}
void main(){float side=abs(dot(normalize(vN),normalize(vV)));float y=vUv.y,a=vUv.x*6.28318;vec2 k=vec2(cos(a),sin(a));
  float raio=.35+.95*max(0.,snoise(vec3(k*4.5,uTime*.10)))+.5*max(0.,snoise(vec3(k*13.,uTime*.07+7.)));
  float sobe=pow(.5+.5*sin(y*44.-uTime*2.4),6.)*.28;float o=side*side*(raio*.16+sobe*.10)*pow(1.-y,.8)*smoothstep(0.,.06,y);
  gl_FragColor=vec4(mix(uB,uA,.7)*o*uAlive*uBuild*(1.+1.6*uVoice+.5*uEnergy),1.);}`;
const DENTE_V=`attribute float aId;uniform float uTime,uBuild,uEnergy;varying vec3 vN,vV;varying float vG;void main(){vec3 p=position;float k=smoothstep(0.,.35,uBuild*1.3-aId*.9);p.y*=k;vG=pow(.5+.5*sin(aId*37.7-uTime*(.7+uEnergy*2.)),6.)*step(.02,position.y);vec4 mv=modelViewMatrix*instanceMatrix*vec4(p,1.);vN=normalMatrix*mat3(instanceMatrix)*normal;vV=-mv.xyz;gl_Position=projectionMatrix*mv;}`;
const DENTE_F=`uniform vec3 uA,uB,uC;uniform float uAlive;varying vec3 vN,vV;varying float vG;void main(){vec3 n=normalize(vN);float f=pow(1.-abs(dot(n,normalize(vV))),2.);float key=max(0.,dot(n,normalize(vec3(-.3,.8,.5))));gl_FragColor=vec4((mix(uB,uA,.6)*(.02+.07*key+.22*f)+uC*vG*.40)*uAlive,1.);}`;
export function projetor(shared){
  const root=new THREE.Group(),u={uBuild:{value:1}},m=(vertexShader,fragmentShader,o={})=>new THREE.ShaderMaterial({uniforms:{...comum,...shared,...u},vertexShader,fragmentShader,...luz,...o});
  const base=new THREE.Mesh(new THREE.PlaneGeometry(3.3,3.3),m('varying vec2 vUv;void main(){vUv=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',BASE,{side:THREE.DoubleSide}));base.rotation.x=-Math.PI/2;
  const g=new THREE.CylinderGeometry(1.5,.30,1.75,72,1,true);g.translate(0,.90,0);const cone=new THREE.Mesh(g,m(CONE_V,CONE_F,{side:THREE.DoubleSide}));
  const n=36,box=new THREE.BoxGeometry(.17,.10,.085);box.translate(0,.05,0);const teeth=new THREE.InstancedMesh(box,m(DENTE_V,DENTE_F),n),id=new Float32Array(n),r=seeded(3),mx=new THREE.Matrix4(),q=new THREE.Quaternion(),up=new THREE.Vector3(0,1,0);
  for(let i=0;i<n;i++){const a=i/n*TAU;id[i]=i/n;q.setFromAxisAngle(up,-a+Math.PI/2);mx.compose(new THREE.Vector3(Math.cos(a)*1.78,0,Math.sin(a)*1.78),q,new THREE.Vector3(i%6?1:1.25,i%6?.6+r()*.5:1.9,1));teeth.setMatrixAt(i,mx);}
  box.setAttribute('aId',new THREE.InstancedBufferAttribute(id,1));for(const x of [base,cone,teeth])x.frustumCulled=false;root.add(base,teeth,cone);return {root,u,teeth,base};
}
