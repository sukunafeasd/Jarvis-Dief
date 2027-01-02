// Vida propria: para onde ele olha, o que faz quando ninguem pede nada e as
// sondas que saem do nucleo para inspecionar, montar e acompanhar trabalhos.
import * as THREE from 'three';
import {comum,seeded,clamp,damp,ease} from './ruido.mjs';
const TAU=Math.PI*2,V=(x=0,y=0,z=0)=>new THREE.Vector3(x,y,z);
const luz={transparent:true,depthWrite:false,depthTest:true,blending:THREE.AdditiveBlending};
const RASTRO=16;
const SONDA_V=`varying vec3 vN,vV;varying float vZ;void main(){vZ=position.z;vec4 mv=modelViewMatrix*instanceMatrix*vec4(position,1.);vN=normalMatrix*mat3(instanceMatrix)*normal;vV=-mv.xyz;gl_Position=projectionMatrix*mv;}`;
const SONDA_F=`uniform vec3 uA,uB,uC;uniform float uAlive,uTime;varying vec3 vN,vV;varying float vZ;void main(){vec3 n=normalize(vN),v=normalize(vV);if(!gl_FrontFacing)n=-n;float f=pow(1.-clamp(dot(n,v),0.,1.),2.),key=pow(max(0.,dot(n,normalize(vec3(-.4,.8,.5)))),2.),s=pow(max(0.,dot(reflect(-v,n),normalize(vec3(.3,.7,.6)))),24.);gl_FragColor=vec4((mix(uB,uA,.65)*(.10+.45*key+.9*f)+vec3(1.)*s*.7+uC*smoothstep(.02,.16,vZ)*1.3)*uAlive,1.);}`;
const RASTRO_V=`attribute float aAge;varying float vA;void main(){vA=aAge;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`;
const RASTRO_F=`uniform vec3 uA,uC;uniform float uAlive;varying float vA;void main(){gl_FragColor=vec4(mix(uA,uC,vA*vA)*pow(vA,3.)*.42*uAlive,1.);}`;
// Leque de leitura: um triangulo de luz da sonda ate o que ela examina.
const LEQUE_V=`attribute vec2 aFan;uniform vec3 uFrom,uTo,uSide;varying vec2 vF;void main(){vF=aFan;vec3 p=mix(uFrom,uTo+uSide*aFan.x,aFan.y);gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);}`;
const LEQUE_F=`uniform vec3 uA,uC;uniform float uAlive,uFan,uTime;varying vec2 vF;void main(){float y=vF.y;float scan=exp(-pow(vF.x-sin(uTime*3.1),2.)*26.);float o=(.05+.55*scan)*smoothstep(1.,.85,abs(vF.x))*(.25+.75*y)*smoothstep(0.,.05,y);gl_FragColor=vec4(mix(uA,uC,scan*.6)*(o*.5+smoothstep(.97,1.,y)*.6)*uAlive*uFan,1.);}`;

function sonda(){
  const parts=[new THREE.OctahedronGeometry(1,0).scale(.055,.034,.17),new THREE.TorusGeometry(.115,.010,6,28),new THREE.BoxGeometry(.20,.008,.05).translate(0,0,-.05),new THREE.BoxGeometry(.008,.13,.05).translate(0,.02,-.07)].map(g=>g.index?g.toNonIndexed():g);
  const n=parts.reduce((s,g)=>s+g.attributes.position.count,0),p=new Float32Array(n*3),m=new Float32Array(n*3);let at=0;for(const g of parts){p.set(g.attributes.position.array,at*3);m.set(g.attributes.normal.array,at*3);at+=g.attributes.position.count;}
  const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(p,3));g.setAttribute('normal',new THREE.BufferAttribute(m,3));return g;
}
// Quanto ele se mexe sozinho: .5 calmo, 1 normal, 2 animado.
export const animo={v:1};
export class Vida{
  constructor(holo,{drones=4}={}){
    this.holo=holo;this.clock=0;this.r=seeded(4177);this.gaze=V(0,0,1);this.goal=V(0,0,1);this.nextLook=1;this.nextAct=7;this.nextBlink=5;this.act=null;this.pupil=.45;this.lid=0;this.cover=1;this.split=0;this.peel=0;this.scan=[0,1,0,3];this.aperture=0;this.interest=null;this.point=V();
    this.root=new THREE.Group();const shared={...comum,...holo.shared},n=this.n=drones;
    this.mesh=new THREE.InstancedMesh(sonda(),new THREE.ShaderMaterial({uniforms:shared,vertexShader:SONDA_V,fragmentShader:SONDA_F,...luz,depthWrite:true,side:THREE.DoubleSide}),n);this.mesh.frustumCulled=false;
    const g=new THREE.BufferGeometry(),age=[],index=[];for(let i=0;i<n;i++)for(let k=0;k<RASTRO;k++){age.push(1-k/(RASTRO-1));if(k)index.push(i*RASTRO+k-1,i*RASTRO+k);}
    this.track=new Float32Array(n*RASTRO*3);g.setAttribute('position',new THREE.BufferAttribute(this.track,3).setUsage(THREE.DynamicDrawUsage));g.setAttribute('aAge',new THREE.Float32BufferAttribute(age,1));g.setIndex(index);
    this.trail=new THREE.LineSegments(g,new THREE.ShaderMaterial({uniforms:shared,vertexShader:RASTRO_V,fragmentShader:RASTRO_F,...luz}));this.trail.frustumCulled=false;
    const f=new THREE.BufferGeometry(),fan=[],fi=[];for(let i=0;i<=16;i++){const x=i/8-1;fan.push(x,0,x,1);if(i<16){const b=i*2;fi.push(b,b+1,b+2,b+1,b+3,b+2);}}f.setAttribute('position',new THREE.BufferAttribute(new Float32Array(34*3),3));f.setAttribute('aFan',new THREE.Float32BufferAttribute(fan,2));f.setIndex(fi);
    this.fan={uFrom:{value:V()},uTo:{value:V()},uSide:{value:V(.4,0,0)},uFan:{value:0}};this.fanMesh=new THREE.Mesh(f,new THREE.ShaderMaterial({uniforms:{...shared,...this.fan},vertexShader:LEQUE_V,fragmentShader:LEQUE_F,...luz,side:THREE.DoubleSide}));this.fanMesh.frustumCulled=false;this.fanMesh.visible=false;
    this.root.add(this.mesh,this.trail,this.fanMesh);
    this.drones=Array.from({length:n},(_,i)=>({at:V(Math.cos(i*TAU/n)*2.2,0,Math.sin(i*TAU/n)*2.2),speed:V(),radius:1.84+.05*i,tilt:V(.35+.5*this.r(),0,(this.r()-.5)*1.3),phase:i*TAU/n,rate:(.34+.12*this.r())*(i%2?-1:1),task:null,look:V(0,0,1),scale:1,fresh:true}));
    this.m=new THREE.Matrix4();this.q=new THREE.Quaternion();this.e=new THREE.Euler();this.tmp=V();this.want=V();
  }
  // Algo novo apareceu na cena: ele olha, e as sondas vao ate la.
  local(ref,space){const v=V();return {live:ref,space,v};}
  place(p){if(!p.live)return p;p.v.copy(p.live);p.space.worldToLocal(p.v);return p.v;}
  notice(point,seconds=1.6,space=null){this.interest={at:space?this.local(point,space):point,until:this.clock+seconds};this.nextLook=this.clock+seconds;}
  work(id,point,{seconds=99,drones=2,space=null}={}){const at=space?this.local(point,space):point;let free=this.drones.filter(d=>!d.task||d.task.id===id).slice(0,drones);free.forEach((d,i)=>{d.task={id,kind:'monta',at,since:this.clock,until:this.clock+seconds,side:i};});}
  done(id){for(const d of this.drones)if(d.task?.id===id)d.task.until=Math.min(d.task.until,this.clock+.4);}
  // Roteiro: enquanto houver cena, e ela quem diz para onde ele olha.
  olhe(onde,{palpebra=0,pupila=.5}={}){this.cena={onde:V(...onde),palpebra,pupila};this.interest=null;this.follow=null;this.act=null;}
  idle(phase,pointer,moved){
    const r=this.r;if(this.clock>this.nextLook){this.nextLook=this.clock+(1.4+r()*3.6)/animo.v;const pick=r();
      if(phase==='thinking')this.goal.set((r()-.5)*1.5,.25+r()*.7,.9);else if(phase==='listening'||phase==='speaking')this.goal.set((r()-.5)*.16,(r()-.5)*.12,1);
      else if(pick<.42)this.goal.set((r()-.5)*.12,0,1);else if(pick<.68){const d=this.drones[Math.floor(r()*this.n)];this.follow=d;this.nextLook=this.clock+1.8;}else this.goal.set((r()-.5)*1.7,(r()-.5)*.9,.75);if(pick<.42||pick>=.68)this.follow=null;}
    if(moved&&phase!=='thinking'){this.follow=null;this.goal.set(pointer[0]*1.15,-pointer[1]*.75,1);this.nextLook=this.clock+1.6;}
    if(phase==='sleeping')this.goal.set(0,-.8,.8);
  }
  start(kind){this.act={kind,at:0,axis:V(this.r()-.5,.6+this.r()*.6,this.r()-.5).normalize()};if(kind==='inspeciona'){const d=this.drones[Math.floor(this.r()*this.n)];if(!d.task)d.task={kind,id:'ronda',until:this.clock+4.6,at:V(this.r()-.5,(this.r()-.5)*.8,.55+this.r()*.5).normalize().multiplyScalar(1.44)};}}
  step(dt,{phase='idle',level=0,reduced=false,pointer=[0,0],form='nucleo',build=1}={}){
    if(reduced)dt=Math.min(dt,.0001);this.clock+=dt;const t=this.clock,r=this.r;const moved=Math.hypot(pointer[0]-(this.lx||0),pointer[1]-(this.ly||0))>.012;this.lx=pointer[0];this.ly=pointer[1];
    const cena=this.cena;if(!cena)this.idle(phase,pointer,moved);let aim=cena?cena.onde:this.goal;if(cena);else if(this.interest){if(t>this.interest.until)this.interest=null;else aim=this.tmp.copy(this.place(this.interest.at));}else if(this.follow)aim=this.tmp.copy(this.follow.at);
    const d=this.want.copy(aim).normalize();d.z=Math.max(d.z,cena?.5:.70);d.normalize();this.gaze.lerp(d,1-Math.exp(-(phase==='thinking'?7:9)*dt)).normalize();
    if(!cena&&t>this.nextBlink){this.nextBlink=t+5+r()*8;this.blink=.26;}this.blink=Math.max(0,(this.blink||0)-dt);
    const lid=cena?.palpebra?cena.palpebra:phase==='sleeping'?.86:this.blink>0?Math.sin(this.blink/.26*Math.PI):0;this.lid=damp(this.lid,lid,phase==='sleeping'?3:30,dt);
    const pupil={listening:.95,thinking:.12,speaking:.5,executing:.25,sleeping:.1,error:.05,warning:.7}[phase]??(.45+.14*Math.sin(t*.37));this.pupil=damp(this.pupil,(cena?cena.pupila:pupil)+level*.35,cena?8:5,dt);
    // Gestos espontaneos, um de cada vez; trabalho e pensamento tem ritmo proprio.
    let split=0,peel=0,cover=1,scan=3,open=phase==='sleeping'?0:phase==='listening'?1:.82;
    if(!this.act){if(phase==='thinking')this.start(r()<.5?'espiral':'metades');else if(phase==='executing')this.start(r()<.6?'varredura':'espiral');else if(phase==='idle'&&!cena&&build>.95&&t>this.nextAct)this.start(['espiral','metades','varredura','inspeciona','abre','inspeciona'][Math.floor(r()*6)]);}
    if(this.act){const a=this.act,long={espiral:3.4,metades:4.4,varredura:2.6,inspeciona:4.6,abre:4.6}[a.kind]/(phase==='thinking'?1.7:1);a.at+=dt/long;const k=Math.min(1,a.at),bell=Math.sin(k*Math.PI);
      if(a.kind==='espiral')peel=k;else if(a.kind==='metades')split=ease(Math.min(1,bell*1.35));else if(a.kind==='varredura')scan=-1.3+2.6*k;else if(a.kind==='abre')cover=1-.55*ease(bell);
      if(a.at>=1){this.act=null;this.nextAct=t+(6+r()*9)/animo.v;}}
    this.peel=peel;this.split=damp(this.split,split,6,dt);this.cover=damp(this.cover,cover*({sleeping:.72,error:.8,executing:.92}[phase]||1),3,dt);this.aperture=damp(this.aperture,open,3,dt);if(this.act)this.scan=[...this.act.axis.toArray(),scan];
    this.fly(dt,t,phase,build,form);
  }
  fly(dt,t,phase,build,form){
    const q=this.q,e=this.e,p=this.want;let scanning=null;
    this.drones.forEach((d,i)=>{
      if(d.task&&t>d.task.until)d.task=null;const k=d.task,goal=k&&this.place(k.at);d.phase+=dt*d.rate*(phase==='thinking'?2.6:phase==='executing'?1.8:phase==='sleeping'?.25:1);
      if(k?.kind==='monta'){const a=t*1.5+k.side*Math.PI;p.copy(goal).add(this.tmp.set(Math.cos(a)*.86,Math.sin(a*1.3)*.34,Math.sin(a)*.86));if(k.side===0&&t-k.since<2.2)scanning=[d,goal];}
      else if(k){p.copy(goal).multiplyScalar(1.52).add(this.tmp.set(.25,.18,.55));scanning=[d,goal];}
      else {const R=d.radius*(phase==='sleeping'?.86:1);p.set(Math.cos(d.phase)*R,Math.sin(d.phase*2.)*.10,Math.sin(d.phase)*R).applyEuler(e.set(d.tilt.x,0,d.tilt.z));}
      if(d.fresh)d.at.copy(p);const old=this.tmp.copy(d.at);d.at.lerp(p,1-Math.exp(-(k?3.4:5)*dt));const v=d.at.clone().sub(old);
      if(k)d.look.lerp(goal.clone().sub(d.at).normalize(),1-Math.exp(-7*dt));else if(v.lengthSq()>1e-8)d.look.lerp(v.normalize(),1-Math.exp(-6*dt));
      q.setFromUnitVectors(new THREE.Vector3(0,0,1),d.look.clone().normalize());d.scale=damp(d.scale,build>.6?1:0,4,dt);this.m.compose(d.at,q,this.tmp.setScalar(Math.max(.001,d.scale)));this.mesh.setMatrixAt(i,this.m);
      const o=i*RASTRO*3,T=this.track;if(d.fresh){for(let j=0;j<RASTRO;j++)T.set([d.at.x,d.at.y,d.at.z],o+j*3);d.fresh=false;}
      d.step=(d.step||0)+dt;if(d.step>.022){d.step=0;T.copyWithin(o+3,o,o+(RASTRO-1)*3);}T[o]=d.at.x;T[o+1]=d.at.y;T[o+2]=d.at.z;});
    this.mesh.instanceMatrix.needsUpdate=true;this.trail.geometry.attributes.position.needsUpdate=true;
    this.fan.uFan.value=damp(this.fan.uFan.value,scanning?1:0,5,dt);this.fanMesh.visible=this.fan.uFan.value>.02;
    if(scanning){const [d,goal]=scanning;this.root.updateWorldMatrix(true,false);this.fan.uFrom.value.copy(d.at).applyMatrix4(this.root.matrixWorld);this.fan.uTo.value.copy(goal).applyMatrix4(this.root.matrixWorld);this.fan.uSide.value.set(.42,.10,0);}
  }
  dispose(){for(const m of [this.mesh,this.trail,this.fanMesh]){m.geometry.dispose();m.material.dispose();}this.mesh.dispose();}
}
