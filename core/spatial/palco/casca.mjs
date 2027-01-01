// Casca do holograma: placas hexagonais independentes, com circuito gravado, que
// se abrem para onde ele olha, viram em espiral e se separam em duas metades.
import * as THREE from 'three';
import {NOISE,comum,seeded} from './ruido.mjs';
const TAU=Math.PI*2;
const luz={transparent:true,depthWrite:false,depthTest:true,blending:THREE.AdditiveBlending};

// Gravura: dezesseis placas de circuito diferentes numa unica imagem.
export function gravura(){
  const s=192,c=document.createElement('canvas');c.width=c.height=s*4;const g=c.getContext('2d'),r=seeded(733);g.fillStyle='#000';g.fillRect(0,0,c.width,c.height);g.lineCap='round';g.lineJoin='round';
  for(let k=0;k<16;k++){g.save();g.beginPath();g.rect((k%4)*s,Math.floor(k/4)*s,s,s);g.clip();g.translate((k%4)*s+s/2,Math.floor(k/4)*s+s/2);
    const hex=(R,w,a)=>{g.beginPath();for(let i=0;i<=6;i++)g.lineTo(Math.cos(i*TAU/6)*R,Math.sin(i*TAU/6)*R);g.lineWidth=w;g.globalAlpha=a;g.stroke();};g.strokeStyle=g.fillStyle='#fff';
    if(k%4!==3)hex(70,1.6,.5);const u=11;
    for(let n=0;n<15;n++){let x=Math.round((r()-.5)*10)*u,y=Math.round((r()-.5)*10)*u,d=Math.floor(r()*8);g.beginPath();g.moveTo(x,y);g.globalAlpha=.35+.6*r();g.lineWidth=r()<.25?4:2;for(let i=0;i<4;i++){if(i)d+=r()<.5?1:-1;const l=(1+Math.floor(r()*3))*u;x+=Math.cos(d*TAU/8)*l;y+=Math.sin(d*TAU/8)*l;g.lineTo(x,y);}g.stroke();g.beginPath();g.arc(x,y,r()<.4?6:4,0,TAU);r()<.5?g.fill():g.stroke();}
    if(k%3===0){const w=34+r()*26;g.globalAlpha=1;g.fillStyle='#000';g.fillRect(-w/2,-w/2,w,w);g.fillStyle='#fff';g.globalAlpha=.9;g.lineWidth=2.4;g.strokeRect(-w/2,-w/2,w,w);for(let i=0;i<6;i++)for(const q of [-1,1]){const at=-w/2+(i+.5)*w/6;g.fillRect(at-1.5,q*(w/2+4)-3,3,7);g.fillRect(q*(w/2+4)-3,at-1.5,7,3);}g.globalAlpha=.28;g.fillRect(-w/4,-w/4,w/2,w/2);}
    else if(k%3===1){for(let i=0;i<9;i++){g.globalAlpha=.25+.7*r();g.fillRect(-40+i*9,-12+r()*8,5,14+r()*18);}}
    else {hex(34,3,.9);hex(24,1.4,.6);g.globalAlpha=.9;g.beginPath();g.arc(0,0,7,0,TAU);g.fill();}
    g.restore();}
  const t=new THREE.CanvasTexture(c);t.generateMipmaps=true;t.minFilter=THREE.LinearMipmapLinearFilter;t.anisotropy=4;return t;
}
const VERTICE=`attribute vec3 aDir,aTan;attribute vec4 aSeed;attribute float aRim;
uniform float uTime,uBuild,uVoice,uLow,uSplit,uPeel,uCover,uAperture,uRadius,uReach,uOpen;uniform vec3 uGaze;uniform vec4 uScan;
varying vec3 vN,vV;varying vec2 vEtch;varying float vRim,vLift,vShow,vWave,vSeed;
${NOISE}
vec3 turn(vec3 v,vec3 a,float g){float s=sin(g),c=cos(g);return v*c+cross(a,v)*s+a*dot(a,v)*(1.-c);}
void main(){vec3 n=aDir,t=aTan,b=cross(n,t);vSeed=aSeed.x;
  float m=snoise(n*1.3+vec3(0.,uTime*.045,uTime*.065));float fast=snoise(n*2.5+vec3(uTime*.9,0.,uTime*.7));
  float show=smoothstep(-.11,.13,m+uCover*1.5-.86+(aSeed.w-.5)*.42);
  float near=dot(n,uGaze),hole=smoothstep(.50,.90,near)*uAperture;
  float front=clamp((uPeel*1.42-aSeed.y)*3.,0.,1.),flip=sin(front*3.14159);
  vWave=exp(-pow((dot(n,uScan.xyz)-uScan.w)*7.,2.));
  float lift=.17*smoothstep(.10,.60,m)*uReach+uVoice*(.03+.26*max(0.,fast+.2))+flip*.42+hole*.16+vWave*.05;
  float k=clamp(uBuild*1.7-aSeed.y*.7,0.,1.);k=1.-pow(1.-k,3.);
  vec3 p=(t*position.x+b*position.z)*aSeed.z*show*k*(1.-hole*.55)+n*position.y*aSeed.z*k;vec3 q=normalize(t*normal.x+b*normal.z+n*normal.y);
  float spin=front*6.28319+(1.-k)*5.*(aSeed.x-.5);p=turn(p,t,spin);q=turn(q,t,spin);
  // A placa que esta no campo de visao desliza para fora, como um diafragma.
  vec3 away=normalize(n-uGaze*near+1e-4);p=turn(p,normalize(cross(n,uGaze)+1e-4),hole*.75);
  vec3 c=n*(uRadius*uOpen+lift+(1.-k)*(1.2+2.6*aSeed.w))+away*hole*.40;
  float side=n.y>0.?1.:-1.;c.y+=side*uSplit*.30;float w=side*uSplit*.85;mat2 r=mat2(cos(w),-sin(w),sin(w),cos(w));p+=c;p.xz=r*p.xz;q.xz=r*q.xz;
  vEtch=(vec2(mod(floor(aSeed.x*16.),4.),floor(aSeed.x*4.))+.5+position.xz*.40)/4.;vRim=aRim;vLift=clamp(lift*3.,0.,1.);vShow=show*k;
  vec4 mv=modelViewMatrix*vec4(p,1.);vN=normalMatrix*q;vV=-mv.xyz;gl_Position=projectionMatrix*mv;}`;
const FRAGMENTO=`uniform vec3 uA,uB,uC;uniform sampler2D uEtch;uniform float uTime,uAlive,uGain,uVoice,uEnergy,uDetail;varying vec3 vN,vV;varying vec2 vEtch;varying float vRim,vLift,vShow,vWave,vSeed;
void main(){vec3 n=normalize(vN),v=normalize(vV);float face=dot(n,v),back=step(face,0.);n*=1.-2.*back;face=abs(face);
  float w=fwidth(vRim)*1.2,f=pow(1.-face,2.4);vec3 h=reflect(-v,n);
  float edge=smoothstep(.93-w,.955,vRim)*(1.-smoothstep(1.,1.+w,vRim)),line=smoothstep(w,0.,abs(vRim-.80))*step(.35,vSeed),bevel=smoothstep(1.,1.+w,vRim);
  float etch=texture2D(uEtch,vEtch).r*(1.-step(.99,vRim));float run=pow(.5+.5*sin(vEtch.x*90.+vEtch.y*70.-uTime*2.2+vSeed*40.),10.);
  float spec=pow(max(0.,dot(h,normalize(vec3(-.45,.75,.55)))),22.)+.35*pow(max(0.,dot(h,normalize(vec3(.7,-.2,.5)))),9.);
  vec3 tone=mix(uB,uA,.42+.5*vSeed);
  vec3 c=tone*(.010+f*.13+edge*.34+line*.10+bevel*(.05+.34*f))+tone*etch*uDetail*(.10+.55*run*(.4+uEnergy))+mix(uA,vec3(1.),.6)*spec*(.10+.30*etch);
  // Por baixo da placa erguida passa a luz do coracao.
  c+=uC*vLift*(edge*.60+bevel*.40+etch*.10*uDetail)+mix(uA,vec3(1.),.45)*vWave*(edge*1.1+etch*.8+.06);
  gl_FragColor=vec4(c*mix(1.,.20,back)*uAlive*uGain*vShow*(1.+.55*uVoice),1.);}`;

function placa(){
  // Tampo em leque (a borda cresce de 0 a 1), chanfro (1 a 2) e nada por baixo.
  const p=[],n=[],e=[],at=(a,R,y)=>[Math.cos(a)*R,y,Math.sin(a)*R],push=(q,m,k)=>{p.push(...q);n.push(...m);e.push(k);};
  for(let i=0;i<6;i++){const a=i*TAU/6,b=(i+1)*TAU/6,mid=(a+b)/2,up=[0,1,0],out=[Math.cos(mid)*.8,.6,Math.sin(mid)*.8];
    push([0,.10,0],up,0);push(at(b,.93,.10),up,1);push(at(a,.93,.10),up,1);
    for(const [ang,R,y,k] of [[a,.93,.10,1],[b,.93,.10,1],[b,1,-.02,2],[a,.93,.10,1],[b,1,-.02,2],[a,1,-.02,2]])push(at(ang,R,y),out,k);}
  const g=new THREE.InstancedBufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(p,3));g.setAttribute('normal',new THREE.Float32BufferAttribute(n,3));g.setAttribute('aRim',new THREE.Float32BufferAttribute(e,1));return g;
}
// Centros das placas: os vertices de um icosaedro subdividido.
function centros(detail){const q=new THREE.IcosahedronGeometry(1,detail).attributes.position,seen=new Map();for(let i=0;i<q.count;i++){const v=[q.getX(i),q.getY(i),q.getZ(i)],k=v.map(x=>Math.round(x*400)).join();if(!seen.has(k))seen.set(k,new THREE.Vector3(...v).normalize());}return [...seen.values()];}

export class Casca{
  constructor(shared,etch,{detail=3,radius=1.42,cover=.6,size=.9,seed=5,gain=1,reach=1}={}){
    const dirs=centros(detail),n=dirs.length,g=placa(),r=seeded(seed),dir=new Float32Array(n*3),tan=new Float32Array(n*3),sd=new Float32Array(n*4);
    dirs.forEach((d,i)=>{let best=9,to=null;for(const o of dirs){const l=o.distanceTo(d);if(l>.001&&l<best){best=l;to=o;}}const t=to.clone().sub(d);t.addScaledVector(d,-t.dot(d)).normalize().applyAxisAngle(d,TAU/12);dir.set(d.toArray(),i*3);tan.set(t.toArray(),i*3);
      const turn=(Math.atan2(d.z,d.x)/TAU+1)%1;sd.set([r(),((1-d.y)*.5*4+turn)/5,best*radius/Math.sqrt(3)*size,r()],i*4);});
    g.instanceCount=n;g.setAttribute('aDir',new THREE.InstancedBufferAttribute(dir,3));g.setAttribute('aTan',new THREE.InstancedBufferAttribute(tan,3));g.setAttribute('aSeed',new THREE.InstancedBufferAttribute(sd,4));
    this.u={uBuild:{value:1},uSplit:{value:0},uPeel:{value:0},uCover:{value:cover},uAperture:{value:0},uRadius:{value:radius},uReach:{value:reach},uGaze:{value:new THREE.Vector3(0,0,1)},uScan:{value:new THREE.Vector4(0,1,0,3)},uEtch:{value:etch},uGain:{value:gain},uDetail:{value:1}};
    this.cover=cover;this.gain=gain;this.mesh=new THREE.Mesh(g,new THREE.ShaderMaterial({uniforms:{...comum,...shared,...this.u},vertexShader:VERTICE,fragmentShader:FRAGMENTO,...luz,side:THREE.DoubleSide}));this.mesh.frustumCulled=false;
  }
}
// Trilhas de circuito numa esfera interna, com pulsos que correm por elas.
const TRILHA_V=`attribute float aAt,aId;uniform float uTime,uBuild,uVoice,uEnergy,uOpen;varying float vA,vH;${NOISE}
void main(){float run=fract(aAt*.9-uTime*(.10+.16*fract(aId*7.7)+.22*uEnergy)+aId*13.);float m=smoothstep(-.35,.45,snoise(position*1.1+vec3(uTime*.06,0.,0.)));vH=pow(run,16.);vA=(.10+vH*(1.5+2.*uVoice))*mix(.25,1.,m)*smoothstep(0.,.3,uBuild-fract(aId*3.3)*.6);gl_Position=projectionMatrix*modelViewMatrix*vec4(position*uOpen,1.);}`;
const TRILHA_F=`uniform vec3 uA,uB,uC;uniform float uAlive,uGain;varying float vA,vH;void main(){gl_FragColor=vec4(mix(mix(uB,uA,.6),uC,smoothstep(.2,.9,vH))*vA*uAlive*uGain,1.);}`;
export function trilhas(shared,{radius=1.14,n=64,seed=19}={}){
  const r=seeded(seed),pos=[],at=[],id=[],index=[],put=(lat,lon,k,i)=>{const c=Math.cos(lat);pos.push(Math.cos(lon)*c*radius,Math.sin(lat)*radius,Math.sin(lon)*c*radius);at.push(k);id.push(i);return at.length-1;};
  for(let i=0;i<n;i++){const step=TAU/48;let lat=Math.round((r()-.5)*18)*step*.6,lon=Math.round(r()*48)*step,d=Math.floor(r()*4)*2,k=0;const q=r();let last=put(lat,lon,0,q);
    for(let a=0;a<5;a++){const len=2+Math.floor(r()*4),dx=[1,1,0,-1,-1,-1,0,1][d&7],dy=[0,1,1,1,0,-1,-1,-1][d&7];for(let j=0;j<len;j++){lat=Math.max(-1.35,Math.min(1.35,lat+dy*step*.6));lon+=dx*step/Math.max(.35,Math.cos(lat));k+=.045;const now=put(lat,lon,k,q);index.push(last,now);last=now;}d+=r()<.5?1:-1;}
    // Ilha de solda no fim de cada trilha.
    const o=[];for(let j=0;j<=6;j++){const a=j*TAU/6;o.push(put(lat+Math.sin(a)*.022,lon+Math.cos(a)*.022/Math.max(.35,Math.cos(lat)),k,q));if(j)index.push(o[j-1],o[j]);}}
  const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));g.setAttribute('aAt',new THREE.Float32BufferAttribute(at,1));g.setAttribute('aId',new THREE.Float32BufferAttribute(id,1));g.setIndex(index);
  const u={uBuild:{value:1},uGain:{value:1}},m=new THREE.LineSegments(g,new THREE.ShaderMaterial({uniforms:{...comum,...shared,...u},vertexShader:TRILHA_V,fragmentShader:TRILHA_F,...luz}));m.frustumCulled=false;return {mesh:m,u};
}
