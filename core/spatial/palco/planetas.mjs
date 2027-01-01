// Sistema solar holografico: o proprio nucleo vira o Sol; um planeta escolhido
// cresce ao centro com a superficie real (Solar System Scope, CC BY 4.0).
import * as THREE from 'three';
import {NOISE,comum,clamp,damp,seeded} from './ruido.mjs';
export const ORBITAS=[['mercury',2.05,.075,'#c9b09a',1.6],['venus',2.32,.11,'#ffc98a',1.17],['earth',2.62,.12,'#7cc8ff',1],['mars',2.92,.09,'#ff8a66',.8],['jupiter',3.35,.25,'#f0c39d',.43],['saturn',3.85,.21,'#ecd9a4',.32],['uranus',4.25,.15,'#97e6e8',.23],['neptune',4.6,.15,'#6b9cff',.18]];
const TONS={sun:'#ffb45c',moon:'#cfd8e4',...Object.fromEntries(ORBITAS.map(o=>[o[0],o[3]]))};
const VERTEX=`varying vec3 vN,vV,vP;varying vec2 vUv;uniform float uBuild;void main(){vUv=uv;vP=position;vec4 mv=modelViewMatrix*vec4(position*(.9+.1*uBuild),1.);vN=normalize(normalMatrix*normal);vV=normalize(-mv.xyz);gl_Position=projectionMatrix*mv;}`;
const FRAGMENT=`uniform sampler2D uMap;uniform vec3 uTone;uniform float uTime,uBuild,uHas,uSun;varying vec3 vN,vV,vP;varying vec2 vUv;${NOISE}
void main(){float edge=uBuild*2.4-1.2;float cut=edge-vP.y+(fbm2(vUv*vec2(30.,16.))-.5)*.25;if(cut<0.)discard;vec3 n=normalize(vN);float key=clamp(dot(n,normalize(vec3(-.65,.45,.6))),0.,1.),rim=pow(1.-clamp(dot(n,vV),0.,1.),2.6);
  vec3 map=mix(vec3(fbm2(vUv*vec2(12.,7.))),texture2D(uMap,vUv).rgb,uHas);map=pow(map,vec3(1.5));float scan=.86+.14*sin(vP.y*150.-uTime*3.);
  float grid=smoothstep(.035,0.,abs(fract(vUv.x*18.)-.5)*.5)*.0+step(.985,fract(vUv.y*18.))*.10+step(.99,fract(vUv.x*24.))*.10;
  vec3 c=map*(.035+.62*key+uSun*.6)*scan*mix(vec3(1.),uTone,.4)+uTone*(rim*.9+grid*(1.-key))+mix(uTone,vec3(1.),.6)*smoothstep(.10,0.,cut)*step(uBuild,.99)*2.;gl_FragColor=vec4(c,1.);}`;
const RING=`uniform vec3 uTone;uniform float uTime,uBuild;varying vec3 vP;${NOISE}
void main(){float r=length(vP.xy);float b=.35+.65*vnoise(vec2(r*38.,1.))*step(.12,abs(r-1.93));float a=atan(vP.y,vP.x)/6.2832+.5;gl_FragColor=vec4(uTone*b*.4*smoothstep(1.32,1.4,r)*smoothstep(2.3,2.2,r)*step(a,uBuild*1.02),1.);}`;
export class Planets{
  constructor(palco){this.palco=palco;this.root=new THREE.Group();this.root.visible=false;palco.scene.add(this.root);this.mix=0;this.target=0;this.focus=null;this.big=null;this.clock=0;this.sphere=new THREE.SphereGeometry(1,56,36);palco.hooks.push(dt=>this.step(dt));}
  material(id,sun=0){return new THREE.ShaderMaterial({uniforms:{...comum,uMap:{value:null},uTone:{value:new THREE.Color(TONS[id])},uTime:{value:0},uBuild:{value:0},uHas:{value:0},uSun:{value:sun}},vertexShader:VERTEX,fragmentShader:FRAGMENT,transparent:true});}
  texture(id,material){import(`./planetas/${id}.mjs`).then(m=>{const image=new Image();image.onload=()=>{const t=new THREE.Texture(image);t.colorSpace=THREE.NoColorSpace;t.anisotropy=4;t.wrapS=THREE.RepeatWrapping;t.needsUpdate=true;material.uniforms.uMap.value=t;material.uniforms.uHas.value=1;};image.src=m.default;}).catch(()=>{});}
  build(){
    if(this.nodes)return;this.nodes=[];const r=seeded(8);
    for(const [id,radius,size,tone,speed] of ORBITAS){const m=this.material(id),mesh=new THREE.Mesh(this.sphere,m);mesh.scale.setScalar(size);this.texture(id,m);const points=[];for(let i=0;i<=160;i++){const a=i/160*Math.PI*2;points.push(Math.cos(a)*radius,0,Math.sin(a)*radius);}
      const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(points,3));const line=new THREE.Line(g,new THREE.LineBasicMaterial({color:tone,transparent:true,opacity:.28,blending:THREE.AdditiveBlending,depthWrite:false}));this.root.add(line,mesh);if(id==='saturn')mesh.add(this.rings());this.nodes.push({id,mesh,m,line,radius,speed,angle:r()*6.283});}
  }
  rings(){const mesh=new THREE.Mesh(new THREE.RingGeometry(1.32,2.3,96,1),new THREE.ShaderMaterial({uniforms:{...comum,uTone:{value:new THREE.Color(TONS.saturn)},uTime:{value:0},uBuild:{value:1}},vertexShader:'varying vec3 vP;void main(){vP=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',fragmentShader:RING,side:THREE.DoubleSide,transparent:true,depthWrite:false,blending:THREE.AdditiveBlending}));mesh.rotation.x=Math.PI/2-.35;return mesh;}
  // null fecha, true mostra o sistema, um nome aproxima aquele mundo.
  show(which){
    const id=typeof which==='string'?which:null;this.target=which?1:0;if(which)this.build();if(id===this.focus&&this.big)return;this.focus=id;if(this.big){const old=this.big;old.leaving=true;(this.old||=[]).push(old);this.big=null;}
    if(id){const m=this.material(id,id==='sun'?1:0),mesh=new THREE.Mesh(this.sphere,m);this.texture(id,m);if(id==='saturn')mesh.add(this.rings());mesh.rotation.z=.32;this.palco.scene.add(mesh);this.big={mesh,m,build:0,at:new THREE.Vector3(1.4,.1,-1)};}
  }
  step(dt){
    this.clock+=dt;const {palco}=this,core=palco.holo.root;this.mix=damp(this.mix,this.focus?0:this.target,2.2,dt);this.root.visible=this.mix>.01;
    if(this.root.visible){this.root.position.copy(core.position);this.root.rotation.set(.42,0,-.10);this.root.scale.setScalar(.35+.65*this.mix);for(const n of this.nodes){n.angle+=dt*n.speed*.32;n.mesh.position.set(Math.cos(n.angle)*n.radius,0,Math.sin(n.angle)*n.radius);n.mesh.rotation.y+=dt*.5;n.m.uniforms.uBuild.value=this.mix;n.m.uniforms.uTime.value=this.clock;n.line.material.opacity=.28*this.mix;}}
    for(const b of [this.big,...(this.old||[])]){if(!b)continue;b.build=clamp(b.build+dt/(b.leaving?-.7:1.9));b.m.uniforms.uBuild.value=b.build;b.m.uniforms.uTime.value=this.clock;b.mesh.rotation.y+=dt*.16;b.at.lerp(new THREE.Vector3(.55,.12,.3),1-Math.exp(-2.4*dt));b.mesh.position.copy(b.at);b.mesh.scale.setScalar(1.42*(.6+.4*b.build));if(b.leaving&&b.build<=0){palco.scene.remove(b.mesh);b.m.dispose();b.gone=true;}}
    if(this.old)this.old=this.old.filter(b=>!b.gone);
  }
}
