// Icones tridimensionais: tracos viram tubos de luz, marcas viram blocos chanfrados.
// Cada manifestacao nasce do nucleo por um feixe, se monta, trabalha e se resolve.
import * as THREE from 'three';
import {SVGLoader} from '../vendor/package/examples/jsm/loaders/SVGLoader.js';
import {ICONES} from './dados.mjs';
import {NOISE,comum,seeded,clamp,damp} from './ruido.mjs';
const TAU=Math.PI*2,loader=new SVGLoader(),cache=new Map();
const MARCA={whatsapp:'#35e27a',spotify:'#2fe07a',gmail:'#ff6258',googledrive:'#ffd24a',googlecalendar:'#6aa7ff',notion:'#f2f2f2',github:'#e8eefc',googlegemini:'#a99bff',homeassistant:'#46c8ff'};
class Trace extends THREE.Curve{
  constructor(points){super();this.points=points;this.lengths=[0];for(let i=1;i<points.length;i++)this.lengths.push(this.lengths[i-1]+points[i].distanceTo(points[i-1]));this.total=this.lengths.at(-1)||1;}
  getPoint(t,target=new THREE.Vector3()){const d=clamp(t)*this.total;let i=1;while(i<this.lengths.length-1&&this.lengths[i]<d)i++;const a=this.lengths[i-1],b=this.lengths[i];return target.lerpVectors(this.points[i-1],this.points[i],b>a?(d-a)/(b-a):0);}
}
function merge(list){
  const count=list.reduce((n,g)=>n+g.attributes.position.count,0),position=new Float32Array(count*3),normal=new Float32Array(count*3),order=new Float32Array(count);let at=0;
  list.forEach((g,k)=>{const n=g.attributes.position.count;position.set(g.attributes.position.array,at*3);normal.set(g.attributes.normal.array,at*3);for(let i=0;i<n;i++)order[at+i]=g.userData.order?g.userData.order[i]:k/list.length;at+=n;});
  const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(position,3));g.setAttribute('normal',new THREE.BufferAttribute(normal,3));g.setAttribute('aOrder',new THREE.BufferAttribute(order,1));return g;
}
export function geometry(name){
  if(cache.has(name))return cache.get(name);const spec=ICONES[name]||ICONES.sparkles||Object.values(ICONES)[0];
  const parsed=loader.parse(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" ${spec.marca?'fill="#fff"':'fill="none" stroke="#fff" stroke-width="2"'}>${spec.corpo}</svg>`),parts=[];
  for(const path of parsed.paths){
    if(spec.marca){for(const shape of path.toShapes()){const g=new THREE.ExtrudeGeometry(shape,{depth:3.2,bevelEnabled:true,bevelThickness:.5,bevelSize:.28,bevelSegments:3,curveSegments:14});g.translate(0,0,-1.6);const flat=g.index?g.toNonIndexed():g;const p=flat.attributes.position;flat.userData.order=Array.from({length:p.count},(_,i)=>1-p.getY(i)/24);parts.push(flat);}}
    else for(const sub of path.subPaths){const raw=sub.getPoints(14).map(p=>new THREE.Vector3(p.x,p.y,0)),pts=raw.filter((p,i)=>!i||p.distanceTo(raw[i-1])>.02);if(pts.length<2){const s=new THREE.SphereGeometry(1.05,14,10).toNonIndexed();if(pts[0])s.translate(pts[0].x,pts[0].y,0);parts.push(s);continue;}
      const curve=new Trace(pts),steps=Math.max(8,Math.min(150,Math.round(curve.total*4))),tube=new THREE.TubeGeometry(curve,steps,.78,9,false),flat=tube.toNonIndexed();const uv=flat.attributes.uv;const k=parts.length;flat.userData.order=Array.from({length:uv.count},(_,i)=>clamp((k%5)*.08+uv.getX(i)*.7));parts.push(flat);
      for(const end of [pts[0],pts.at(-1)]){const s=new THREE.SphereGeometry(.78,10,8).toNonIndexed();s.translate(end.x,end.y,0);s.userData.order=new Array(s.attributes.position.count).fill(end===pts[0]?(k%5)*.08:clamp((k%5)*.08+.7));parts.push(s);}}
  }
  const g=merge(parts);g.scale(1/12,-1/12,1/12);g.translate(-1,1,0);if(!spec.marca){}else{const n=g.attributes.position;for(let i=0;i<n.count;i+=3){for(const a of ['position','normal']){const v=g.attributes[a].array;for(let k=0;k<3;k++){const x=(i+1)*3+k,y=(i+2)*3+k,h=v[x];v[x]=v[y];v[y]=h;}}}}
  if(!spec.marca){const v=g.attributes;for(const a of ['position','normal']){const q=v[a].array;for(let i=0;i<v.position.count;i+=3)for(let k=0;k<3;k++){const x=(i+1)*3+k,y=(i+2)*3+k,h=q[x];q[x]=q[y];q[y]=h;}}const o=v.aOrder.array;for(let i=0;i<o.length;i+=3){const h=o[i+1];o[i+1]=o[i+2];o[i+2]=h;}}
  const nm=g.attributes.normal;for(let i=0;i<nm.count;i++)nm.setY(i,-nm.getY(i));g.computeBoundingSphere();cache.set(name,g);return g;
}
export const ICON_VERTEX=`attribute float aOrder;uniform float uTime,uBuild,uFail,uPulse;varying vec3 vN,vV,vP;varying float vO;${NOISE}
void main(){vO=aOrder;vP=position;vec3 p=position;float k=smoothstep(0.,.18,uBuild*1.2-aOrder);p+=normal*(1.-k)*.16;p*=1.+.05*uPulse;
  if(uFail>.01){float row=floor(p.y*9.);p.x+=(hash11(row+floor(uTime*19.))-.5)*uFail*.55*step(.55,hash11(row*3.1+floor(uTime*11.)));}
  vec4 mv=modelViewMatrix*vec4(p,1.);vN=normalize(normalMatrix*normal);vV=normalize(-mv.xyz);gl_Position=projectionMatrix*mv;}`;
export const ICON_FRAGMENT=`uniform vec3 uTone,uHot;uniform float uTime,uBuild,uAlive,uPulse,uFail;varying vec3 vN,vV,vP;varying float vO;${NOISE}
void main(){float head=uBuild*1.2-vO;if(head<0.)discard;vec3 n=normalize(vN);if(!gl_FrontFacing)n=-n;float f=pow(1.-clamp(dot(n,vV),0.,1.),1.8),key=pow(max(0.,dot(n,normalize(vec3(-.4,.8,.5)))),1.5),spec=pow(max(0.,dot(reflect(-vV,n),normalize(vec3(.35,.7,.6)))),26.);
  float scan=.80+.20*sin(vP.y*70.-uTime*5.);float sweep=exp(-pow((vP.x+vP.y*.4-mod(uTime*.55,4.)+1.6)*5.,2.));
  vec3 c=uTone*(.22+.55*key+f*.95)*scan+mix(uTone,vec3(1.),.75)*(spec*.8+sweep*.5+uPulse*.5)+uHot*smoothstep(.14,0.,head)*step(uBuild,.99)*3.;
  gl_FragColor=vec4(c*uAlive,1.);}`;
const BEAM_VERTEX=`attribute vec3 aStrand;uniform vec3 uFrom,uTo;uniform float uTime,uBuild,uFlow;varying float vA;${NOISE}
void main(){float s=aStrand.x;vec3 d=uTo-uFrom;vec3 side=normalize(cross(d,vec3(0.,1.,.2))),up=normalize(cross(side,d));float mid=sin(s*3.14159);float a=aStrand.y*6.283+s*5.-uTime*2.2;
  vec3 p=mix(uFrom,uTo,s)+up*mid*.42+(side*cos(a)+up*sin(a))*(.10*mid+.03)+drift(vec3(s*2.+aStrand.y*9.,uTime*.7,aStrand.z*4.))*.07*mid;
  float run=fract(s*1.3-uTime*(.55+.5*aStrand.z)+aStrand.y*5.);vA=(.16+pow(run,7.)*2.6*uFlow)*step(s,uBuild)*smoothstep(0.,.08,s);gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);}`;
const BASE_FRAGMENT=`uniform vec3 uTone,uHot;uniform float uTime,uBuild,uAlive,uProgress,uState,uDim;varying vec2 vUv;
void main(){vec2 p=vUv*2.-1.;float r=length(p),a=atan(p.y,p.x)/6.2832+.5;float w=fwidth(r);float o=0.;
  o+=smoothstep(.022+w,.0,abs(r-.82))*.55;float tick=step(.5,fract(a*60.))*step(abs(r-.91),.025);o+=tick*.35;
  float run=fract(a-uTime*.35);float arc=uState<.5?pow(run,3.)*step(abs(r-.70),.03):step(a,uProgress)*step(abs(r-.70),.03);o+=arc*1.4;o+=exp(-r*4.5)*.22+step(abs(r-.56),.006)*.3*step(.3,fract(a*3.+uTime*.1));
  gl_FragColor=vec4(mix(uTone,uHot,arc*.5)*o*uAlive*uDim*smoothstep(0.,.5,uBuild)*step(r,.98),1.);}`;
const additive={transparent:true,depthWrite:false,depthTest:false,blending:THREE.AdditiveBlending};
// Feixe de energia entre o nucleo e o que ele projeta.
export function beam(tone,seed=1,shared){
  const uniforms=shared||{...comum,uTone:{value:new THREE.Color(tone||'#58cfff')},uTime:{value:0},uBuild:{value:0},uAlive:{value:1},uFlow:{value:1},uFrom:{value:new THREE.Vector3()},uTo:{value:new THREE.Vector3()}};
  const n=5,k=44,strand=[],index=[],r=seeded(seed);for(let i=0;i<n;i++){const a=r(),b=r();for(let j=0;j<=k;j++){strand.push(j/k,a,b);if(j<k)index.push(i*(k+1)+j,i*(k+1)+j+1);}}
  const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(new Float32Array(strand.length),3));g.setAttribute('aStrand',new THREE.Float32BufferAttribute(strand,3));g.setIndex(index);
  const mesh=new THREE.LineSegments(g,new THREE.ShaderMaterial({uniforms,vertexShader:BEAM_VERTEX,fragmentShader:'uniform vec3 uTone;uniform float uAlive;varying float vA;void main(){gl_FragColor=vec4(uTone*vA*uAlive,1.);}',...additive}));mesh.frustumCulled=false;return {mesh,uniforms};
}
// Seis lugares, tres de cada lado; a altura depende de quantos estao em cena.
const VAGAS=6,lado=slot=>slot%2?-1:1;

export class Manifestations{
  constructor(palco,host){this.palco=palco;this.host=host;this.root=new THREE.Group();palco.scene.add(this.root);this.items=new Map();this.time=0;this.count=0;palco.hooks.push(dt=>this.step(dt));}
  free(){const used=new Set([...this.items.values()].filter(i=>!i.leaving).map(i=>i.slot));return Array.from({length:VAGAS},(_,i)=>i).find(i=>!used.has(i))??-1;}
  // Um exemplar de cada material, so para a placa compilar antes da hora.
  amostra(){const u={...comum,uTone:{value:new THREE.Color()},uHot:{value:new THREE.Color()},uTime:{value:0},uBuild:{value:0},uAlive:{value:0},uPulse:{value:0},uFail:{value:0},uProgress:{value:0},uState:{value:0},uFrom:{value:new THREE.Vector3()},uTo:{value:new THREE.Vector3(0,0,1)},uFlow:{value:0},uDim:{value:0}},g=new THREE.Group();
    g.add(new THREE.Mesh(geometry('sparkles'),new THREE.ShaderMaterial({uniforms:u,vertexShader:ICON_VERTEX,fragmentShader:ICON_FRAGMENT,transparent:true,blending:THREE.AdditiveBlending,depthWrite:true,depthTest:true,side:THREE.FrontSide})),new THREE.Mesh(new THREE.PlaneGeometry(1,1),new THREE.ShaderMaterial({uniforms:u,vertexShader:'varying vec2 vUv;void main(){vUv=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',fragmentShader:BASE_FRAGMENT,...additive,side:THREE.DoubleSide})),beam(null,1,u).mesh);return g;}
  // Os programas ficam guardados enquanto um material os usa: o grupo fica fora da cena.
  descartar(grupo){this.reserva=grupo;}
  // Posicao alvo de cada icone, recalculada quando entra ou sai alguem.
  arrange(){const on=[...this.items.values()].filter(i=>!i.leaving&&!i.fixed);for(const s of [1,-1]){const row=on.filter(i=>lado(i.slot)===s).sort((a,b)=>a.slot-b.slot),n=row.length;row.forEach((i,k)=>{const gap=n>2?1.62:1.95,y=((n-1)/2-k)*gap+.12;i.target.set(s*(3.35-.22*Math.abs(y)),y,.55);i.size=n>2?.50:n>1?.60:.78;});}}
  show({id,icon='sparkles',title='',detail='',state='info',slot,life=0,tone,at,size}){
    let item=this.items.get(id);if(item&&(item.leaving||item.icon!==icon)){this.hide(id);this.items.delete(id);item.id=id+'-saindo'+(++this.count);this.items.set(item.id,item);item=null;}
    if(item&&!item.leaving){Object.assign(item,{life:life||item.life,age:life?0:item.age});if(state!==item.state)this.resolve(id,state,detail);if(title)item.label.children[0].textContent=title;if(detail)item.label.children[1].textContent=detail;return item;}
    let place=at?-1:slot??this.free();if(at)place=9;if(place<0){const old=[...this.items.values()].filter(i=>!i.leaving).sort((a,b)=>b.age-a.age)[0];if(!old)return null;place=old.slot;this.hide(old.id);}
    const uniforms={...comum,uTone:{value:new THREE.Color()},uHot:{value:new THREE.Color()},uTime:{value:0},uBuild:{value:0},uAlive:{value:1},uPulse:{value:0},uFail:{value:0},uProgress:{value:0},uState:{value:state==='info'?1:0},uFrom:{value:new THREE.Vector3()},uTo:{value:new THREE.Vector3()},uFlow:{value:1},uDim:{value:.62}};
    const group=new THREE.Group(),body=new THREE.Mesh(geometry(icon),new THREE.ShaderMaterial({uniforms,vertexShader:ICON_VERTEX,fragmentShader:ICON_FRAGMENT,transparent:true,blending:THREE.AdditiveBlending,depthWrite:true,depthTest:true,side:THREE.FrontSide}));body.scale.setScalar(.86);
    const base=new THREE.Mesh(new THREE.PlaneGeometry(2.1,2.1),new THREE.ShaderMaterial({uniforms,vertexShader:'varying vec2 vUv;void main(){vUv=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',fragmentShader:BASE_FRAGMENT,...additive,side:THREE.DoubleSide}));base.rotation.x=-1.28;base.position.y=-1.02;base.scale.setScalar(.86);
    const halo=new THREE.Mesh(base.geometry,new THREE.ShaderMaterial({uniforms:{...uniforms,uDim:{value:.34}},vertexShader:base.material.vertexShader,fragmentShader:BASE_FRAGMENT,...additive,side:THREE.DoubleSide}));halo.position.set(0,0,-.45);halo.scale.setScalar(1.32);group.add(body,base,halo);
    const r=seeded(String(id).length*17+place*31+3),{mesh:line}=beam(null,place*31+String(id).length,uniforms);
    this.root.add(group,line);const label=document.createElement('div');label.className='selo';label.innerHTML='<strong></strong><span></span>';label.children[0].textContent=title;label.children[1].textContent=detail;this.host.append(label);
    item={id,icon,state,slot:place,group,body,base,halo,beam:line,uniforms,label,age:0,life,build:0,alive:1,tone:tone||(ICONES[icon]?.marca?MARCA[icon]:null),spin:r()*TAU,at:new THREE.Vector3(lado(place)*1.2,.1,.4),target:new THREE.Vector3(lado(place)*3.3,.1,.55),size:size||.6,scale:.3};if(at){item.fixed=true;item.target.set(...at);item.at.set(at[0]*.4,at[1]*.5,.4);}this.items.set(id,item);this.arrange();this.palco.holo.attend(id,item.at,state==='working'?99:2.4);this.palco.holo.pulse(lado(place)*1.5,.2,.4);return item;
  }
  resolve(id,state='done',detail=''){const i=this.items.get(id);if(!i||i.leaving)return;this.palco.holo.life.done(id);i.state=state;if(detail)i.label.children[1].textContent=detail;i.label.dataset.state=state;if(state==='done'){i.uniforms.uPulse.value=1;i.uniforms.uProgress.value=1;i.uniforms.uState.value=1;i.life=i.age+2.6;this.palco.holo.pulse(i.at.x,i.at.y,i.at.z);}else if(state==='failed'){i.uniforms.uFail.value=1;i.life=i.age+4.5;}}
  // Poe o numero falado em destaque e guarda o assunto embaixo.
  measure(id,value){const i=this.items.get(id);if(!i)return;const [strong,span]=i.label.children;if(i.label.dataset.valor!=='sim'){span.textContent=strong.textContent;i.label.dataset.valor='sim';}strong.textContent=value;i.uniforms.uPulse.value=.8;i.life=Math.max(i.life||0,i.age+4.2);}
  hide(id){const i=this.items.get(id);if(i&&!i.leaving){i.leaving=true;this.palco.holo.life.done(id);this.arrange();}}
  clear(){for(const id of this.items.keys())this.hide(id);}
  sumir(id){const i=this.items.get(id);if(!i)return;this.root.remove(i.group,i.beam);i.halo.material.dispose();i.body.material.dispose();i.base.geometry.dispose();i.base.material.dispose();i.beam.geometry.dispose();i.beam.material.dispose();i.label.remove();this.items.delete(id);}
  step(dt){
    this.time+=dt;const {palco}=this,core=palco.holo.root,tones=palco.toned||palco.tint,wide=clamp(palco.camera.aspect/1.6,.55,1.12),v=new THREE.Vector3();
    for(const [id,i] of [...this.items]){
      i.age+=dt;if(i.life&&i.age>i.life)this.hide(id);i.build=clamp(i.build+dt/(i.leaving?-.7:1.25));const u=i.uniforms;u.uTime.value=this.time;u.uBuild.value=i.build;u.uPulse.value=damp(u.uPulse.value,0,2.6,dt);u.uFail.value=damp(u.uFail.value,i.state==='failed'?.35:0,1.5,dt);if(i.state==='working')u.uProgress.value=(u.uProgress.value+dt*.12)%1;
      const tone=i.state==='failed'?v&&new THREE.Color('#ff4b55'):i.tone?new THREE.Color(i.tone).lerp(tones.a,.18):tones.a;u.uTone.value.copy(tone);u.uHot.value.copy(tones.c);const p=i.target;i.scale=damp(i.scale,i.size,3.4,dt);i.group.scale.setScalar(i.scale);
      v.set(p.x*wide+(i.fixed?0:core.position.x*.6),p.y+(i.fixed?0:core.position.y*.6)+Math.sin(this.time*.9+i.spin)*.05,p.z);i.at.lerp(v,1-Math.exp(-3.2*dt));i.group.position.copy(i.at);i.body.rotation.set(Math.sin(this.time*.6+i.spin)*.10,Math.sin(this.time*.7+i.spin)*.62+(1-i.build)*2.4,0);i.halo.material.uniforms;i.halo.rotation.z=-this.time*.12;
      u.uFrom.value.copy(v.copy(i.at).sub(core.position).normalize().multiplyScalar(1.35*core.scale.x)).add(core.position);u.uTo.value.copy(i.at);u.uFlow.value=damp(u.uFlow.value,i.state==='working'?1.6:.55,3,dt);
      v.copy(i.at);v.y-=1.16*i.scale;v.project(palco.camera);i.label.style.transform=`translate(-50%,0) translate(${((v.x*.5+.5)*innerWidth).toFixed(1)}px,${((.5-v.y*.5)*innerHeight).toFixed(1)}px)`;i.label.style.opacity=clamp(i.build*1.6-.6).toFixed(2);
      if(i.leaving&&i.build<=0)this.sumir(id);
    }
  }
}
