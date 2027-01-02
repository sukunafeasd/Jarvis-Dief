// Corpos solidos de cada modo. Montam peca por peca e desmontam do mesmo jeito.
import * as THREE from 'three';
import {NOISE,comum,seeded,damp,clamp} from './ruido.mjs';
const TAU=Math.PI*2;
const VERTEX=`attribute vec4 aSeed;uniform float uTime,uBuild,uVoice,uLow,uFold;varying vec3 vN,vV,vW;varying vec2 vUv;varying float vK,vS,vFold;${NOISE}
mat3 turn(vec3 a,float g){a=normalize(a);float s=sin(g),c=cos(g),o=1.-c;return mat3(o*a.x*a.x+c,o*a.x*a.y-a.z*s,o*a.z*a.x+a.y*s,o*a.x*a.y+a.z*s,o*a.y*a.y+c,o*a.y*a.z-a.x*s,o*a.z*a.x-a.y*s,o*a.y*a.z+a.x*s,o*a.z*a.z+c);}
void main(){vec3 p=position,n=normal;vUv=uv;vFold=0.;vS=0.;vK=uBuild;
#ifdef USE_INSTANCING
  vS=aSeed.x;float k=clamp(uBuild*1.9-aSeed.x*.9,0.,1.);k=1.-pow(1.-k,3.);vK=k;vec3 axis=aSeed.yzw-.5;mat3 r=turn(axis,(1.-k)*7.);p=r*p*mix(.2,1.,k);n=r*n;vec4 w=instanceMatrix*vec4(p,1.);
  vec3 c=instanceMatrix[3].xyz;vec3 out3=normalize(c+axis*1.6+1e-3);w.xyz+=out3*(1.-k)*(2.2+4.5*aSeed.y);w.xyz+=normalize(c+1e-3)*(.05*uLow+.012*sin(uTime*2.+aSeed.y*20.))*k;n=mat3(instanceMatrix)*n;
#else
  vFold=aSeed.x;p+=n*aSeed.x*uFold*(.0+.05*uLow);vec4 w=vec4(p,1.);
#endif
  vec4 mv=modelViewMatrix*w;vW=w.xyz;vN=normalize(normalMatrix*n);vV=normalize(-mv.xyz);gl_Position=projectionMatrix*mv;}`;
const FRAGMENT=`uniform vec3 uA,uB,uC;uniform float uTime,uBuild,uStyle,uVoice,uHigh,uAlive,uHeat,uGain,uEnergy;varying vec3 vN,vV,vW;varying vec2 vUv;varying float vK,vS,vFold;${NOISE}
void main(){vec3 n=normalize(vN);float f=pow(1.-clamp(abs(dot(n,vV)),0.,1.),2.);float o=0.;vec3 c=mix(uB,uA,.6);vec3 hot=vec3(0.);
  float scan=.72+.28*sin(vW.y*46.-uTime*3.);float key=pow(max(0.,dot(n,normalize(vec3(-.45,.75,.55)))),2.);
  if(uStyle<.5){float e=0.;vec2 d=abs(vUv-.5);e=smoothstep(.40,.49,max(d.x,d.y));float edge=smoothstep(.34,.5,length(vUv-.5));o=.05+.16*key+f*.5+edge*.85;float flick=step(.94,hash11(floor(vS*97.)+floor(uTime*.7)));hot=uC*(flick*.8+pow(max(0.,sin(vS*40.+uTime*1.6)),24.)*.9);}
  else if(uStyle<1.5){vec2 d=abs(vUv-.5);float e=smoothstep(.43,.495,max(d.x,d.y));o=.03+.10*key+f*.24+e*.5;hot=mix(uC,vec3(1.,.9,.7),.25)*e*(.55+1.5*pow(max(0.,sin(vS*30.-uTime*2.1)),6.))*uHeat+uC*(1.-vK)*1.4;}
  else if(uStyle<2.5){float cut=fbm2(vW.xy*2.6+vW.z)*.75+.12;if(cut>uBuild*1.02)discard;float front=smoothstep(.07,0.,uBuild*1.02-cut)*step(uBuild,.985);o=(.05+.28*key+f*.7)*scan;hot=mix(uA,vec3(1.),.5)*front*2.4;}
  else {float cut=vnoise(vW.xy*5.+vW.z*4.)*.8+.1;if(cut>uBuild*1.02)discard;float ridge=smoothstep(-.05,.85,vFold);float th=snoise(vW*2.1+vec3(0.,uTime*.22,uTime*.16));float wave=pow(max(0.,1.-abs(th)*3.4),9.);o=.010+f*.24+ridge*ridge*(.06+.30*key)+f*ridge*.2;hot=mix(uA,uC,.55)*wave*ridge*(.85+2.*uVoice+uEnergy);float front=smoothstep(.06,0.,uBuild*1.02-cut)*step(uBuild,.985);hot+=mix(uC,vec3(1.),.4)*front*.5;}
  gl_FragColor=vec4((c*o+hot)*uAlive*uGain*(1.+.7*uVoice),1.);}`;
const LINE_VERTEX=`attribute float aAt;attribute float aId;uniform float uTime,uBuild,uVoice;varying float vA;void main(){float run=fract(aAt*.8-uTime*(.25+.35*fract(aId*7.7))+aId*13.);vA=(.05+pow(run,14.)*(1.2+2.*uVoice))*smoothstep(0.,.3,uBuild-fract(aId*3.3)*.6);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`;
const LINE_FRAGMENT=`uniform vec3 uA,uC;uniform float uAlive,uGain;varying float vA;void main(){gl_FragColor=vec4(mix(uA,uC,smoothstep(.3,1.2,vA))*vA*uAlive*uGain,1.);}`;

const seedsFor=(n,r)=>{const s=new Float32Array(n*4);for(let i=0;i<s.length;i++)s[i]=r();return s;};
function plain(g){const n=g.attributes.position.count;if(!g.attributes.aSeed)g.setAttribute('aSeed',new THREE.BufferAttribute(new Float32Array(n*4),4));if(!g.attributes.uv)g.setAttribute('uv',new THREE.BufferAttribute(new Float32Array(n*2),2));return g;}
function outline(scale=1){const s=new THREE.Shape(),k=scale;s.moveTo(0,1.42*k);s.bezierCurveTo(.42*k,1.2*k,.86*k,1.12*k,1.26*k,1.1*k);s.bezierCurveTo(1.32*k,-.1*k,1.02*k,-1.02*k,0,-1.66*k);s.bezierCurveTo(-1.02*k,-1.02*k,-1.32*k,-.1*k,-1.26*k,1.1*k);s.bezierCurveTo(-.86*k,1.12*k,-.42*k,1.2*k,0,1.42*k);return s;}
function inside(points,x,y){let hit=false;for(let i=0,j=points.length-1;i<points.length;j=i++){const a=points[i],b=points[j];if((a.y>y)!==(b.y>y)&&x<(b.x-a.x)*(y-a.y)/(b.y-a.y)+a.x)hit=!hit;}return hit;}
const bend=(x,y)=>.42-.30*x*x-.06*y*y;
function curve(g){const p=g.attributes.position;for(let i=0;i<p.count;i++)p.setZ(i,p.getZ(i)+bend(p.getX(i),p.getY(i)));g.computeVertexNormals();return g;}
function gear(teeth,outer,root,hole,depth){const s=new THREE.Shape(),n=teeth*4;for(let i=0;i<n;i++){const a=(i+.5)/n*TAU,R=i%4===0||i%4===1?outer:root;s[i?'lineTo':'moveTo'](Math.cos(a)*R,Math.sin(a)*R);}s.closePath();const h=new THREE.Path();h.absarc(0,0,hole,0,TAU,true);s.holes.push(h);const g=new THREE.ExtrudeGeometry(s,{depth,bevelEnabled:true,bevelSize:.025,bevelThickness:.03,bevelSegments:1,curveSegments:64});g.translate(0,0,-depth/2);return g;}

export class Bodies{
  constructor(shared,detail=1){this.shared=shared;this.detail=detail;this.root=new THREE.Group();this.items={};}
  material(style,extra={}){return new THREE.ShaderMaterial({uniforms:{...comum,...this.shared,uBuild:{value:0},uStyle:{value:style},uGain:{value:1},uHeat:{value:1},uFold:{value:0},...extra},vertexShader:VERTEX,fragmentShader:FRAGMENT,transparent:true,blending:THREE.AdditiveBlending,depthWrite:true,depthTest:true,side:style>1.5&&style<2.5?THREE.DoubleSide:THREE.FrontSide});}
  instanced(geometry,style,places,r){const mesh=new THREE.InstancedMesh(geometry,this.material(style),places.length);places.forEach((m,i)=>mesh.setMatrixAt(i,m));geometry.setAttribute('aSeed',new THREE.InstancedBufferAttribute(seedsFor(places.length,r),4));mesh.frustumCulled=false;return mesh;}
  lines(points,ids,ats,index){const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(points,3));g.setAttribute('aId',new THREE.Float32BufferAttribute(ids,1));g.setAttribute('aAt',new THREE.Float32BufferAttribute(ats,1));g.setIndex(index);const m=new THREE.LineSegments(g,new THREE.ShaderMaterial({uniforms:{...this.shared,uBuild:{value:0},uGain:{value:1}},vertexShader:LINE_VERTEX,fragmentShader:LINE_FRAGMENT,transparent:true,blending:THREE.AdditiveBlending,depthWrite:false,depthTest:false}));m.frustumCulled=false;return m;}
  // Placas hexagonais, moldura dupla e fechadura.
  escudo(){
    const g=new THREE.Group(),r=seeded(5),pts=outline(.9).getPoints(20),places=[],s=.165,q=new THREE.Quaternion(),look=new THREE.Matrix4(),up=new THREE.Vector3(0,1,0);
    const hex=new THREE.CylinderGeometry(s*.9,s*.84,.07,6,1);hex.rotateX(Math.PI/2);hex.rotateZ(Math.PI/6);const uv=hex.attributes.uv,pp=hex.attributes.position;for(let i=0;i<uv.count;i++)uv.setXY(i,.5+pp.getX(i)/s*.52,.5+pp.getY(i)/s*.52);
    for(let y=-9;y<=9;y++)for(let x=-8;x<=8;x++){const px=(x+(y&1?.5:0))*s*1.75,py=y*s*1.52-.1;if(!inside(pts,px,py)||Math.hypot(px,py-.18)<.46)continue;const z=bend(px,py);look.lookAt(new THREE.Vector3(.6*px,.12*py,1),new THREE.Vector3(),up);q.setFromRotationMatrix(look);places.push(new THREE.Matrix4().compose(new THREE.Vector3(px,py,z),q,new THREE.Vector3(1,1,1)));}
    const tiles=this.instanced(hex,0,places,r);const frame=(a,b,d)=>{const sh=outline(a);sh.holes.push(new THREE.Path(outline(b).getPoints(40).reverse()));const e=new THREE.ExtrudeGeometry(sh,{depth:d,bevelEnabled:true,bevelSize:.018,bevelThickness:.02,bevelSegments:1,curveSegments:40});return new THREE.Mesh(plain(curve(e)),this.material(2));};
    const outer=frame(1.12,1.02,.12),inner=frame(.985,.955,.05);const lock=new THREE.Group();const ring=new THREE.Mesh(plain(new THREE.TorusGeometry(.34,.045,10,64)),this.material(2));const hole=new THREE.Mesh(plain(new THREE.SphereGeometry(.12,20,14)),this.material(2));const slot=new THREE.Mesh(plain(new THREE.CylinderGeometry(.045,.10,.34,4)),this.material(2));hole.position.y=.06;slot.position.y=-.15;lock.add(ring,hole,slot);lock.position.set(0,.18,.5);
    g.add(tiles,outer,inner,lock);g.position.y=.1;return {root:g,step:(t,e)=>{lock.rotation.z=Math.sin(t*.4)*.05;ring.rotation.z=t*.5;outer.position.z=-.05+.02*Math.sin(t);}};
  }
  // Coroas dentadas e um cubo de blocos com arestas em brasa.
  forja(){
    const g=new THREE.Group(),r=seeded(8),n=4,s=.30,places=[];const big=new THREE.Mesh(plain(gear(20,1.92,1.70,1.46,.30)),this.material(2)),small=new THREE.Mesh(plain(gear(28,1.36,1.27,1.17,.14)),this.material(2));small.position.z=.02;
    for(let x=0;x<n;x++)for(let y=0;y<n;y++)for(let z=0;z<n;z++){if(x>0&&x<n-1&&y>0&&y<n-1&&z>0&&z<n-1)continue;places.push(new THREE.Matrix4().makeTranslation((x-1.5)*s,(y-1.5)*s,(z-1.5)*s));}
    const cube=this.instanced(new THREE.BoxGeometry(s*.9,s*.9,s*.9),1,places,r);const pivot=new THREE.Group();pivot.add(cube);pivot.rotation.set(.52,.62,0);
    const pts=[],ids=[],ats=[],index=[];for(let i=0;i<6;i++){const a=i/6*TAU;pts.push(Math.cos(a)*1.4,Math.sin(a)*1.4,0,Math.cos(a)*.42,Math.sin(a)*.42,0);ids.push(i*.37,i*.37);ats.push(0,1.2);index.push(i*2,i*2+1);}
    const beams=this.lines(pts,ids,ats,index);beams.material.uniforms.uGain.value=2.2;g.add(big,small,pivot,beams);
    return {root:g,step:(t,e,dt)=>{const k=dt*(.16+e*.9);big.rotation.z+=k;small.rotation.z-=k*1.7;pivot.rotation.y+=dt*(.22+e*.7);beams.rotation.z=big.rotation.z*.5;}};
  }
  // Cortex com dobras e ligacoes internas.
  cerebro(){
    const g=new THREE.Group(),r=seeded(21),detail=this.detail>.6?46:26;const build=side=>{const b=new THREE.IcosahedronGeometry(1,detail),p=b.attributes.position,seed=new Float32Array(p.count*4);
      const fold=(x,y,z)=>{const a=Math.sin(x*6.4+Math.sin(y*4.4+z*2.6)*2.2+Math.sin(z*5.3+x*2.)*1.1),c=Math.sin(z*6.6+Math.sin(x*3.9+y*5.2)*2.4+y*2.4);return 1-2*Math.pow(1-Math.min(Math.abs(a),Math.abs(c)),2.6);};
      for(let i=0;i<p.count;i++){let x=p.getX(i),y=p.getY(i),z=p.getZ(i);const f=fold(x+side*3,y,z);x=x<0?x*.16:x;const low=y<-.2?-.2+(y+.2)*.6:y;const R=1.06+f*.055;const temple=1+.13*Math.exp(-((z-.25)**2)*4-((y+.35)**2)*9);p.setXYZ(i,side*(x*R*.80*temple+.035),low*R*.93+.14,z*R*1.28);seed[i*4]=f*1.25;}
      b.setAttribute('aSeed',new THREE.BufferAttribute(seed,4));if(side<0){const a=p.array;for(let i=0;i<p.count;i+=3)for(let k=0;k<3;k++){const u=(i+1)*3+k,v=(i+2)*3+k,h=a[u];a[u]=a[v];a[v]=h;}for(let i=0;i<p.count;i+=3){const h=seed[(i+1)*4];seed[(i+1)*4]=seed[(i+2)*4];seed[(i+2)*4]=h;}}
      smooth(b);return new THREE.Mesh(b,this.material(3,{uFold:{value:1}}));};
    const l=build(-1),q=build(1);const pts=[],ids=[],ats=[],index=[];for(let i=0;i<150;i++){const p=()=>{const a=r()*TAU,b=Math.acos(2*r()-1),k=.35+r()*.5;return new THREE.Vector3(Math.sin(b)*Math.cos(a)*k*.85,Math.cos(b)*k*.8+.12,Math.sin(b)*Math.sin(a)*k*1.25);};const a=p(),c=p(),m=a.clone().add(c).multiplyScalar(.5).add(p().multiplyScalar(.35));const v=new THREE.QuadraticBezierCurve3(a,m,c).getPoints(12),base=pts.length/3,id=r();v.forEach((w,k)=>{pts.push(w.x,w.y,w.z);ids.push(id);ats.push(k/12);if(k<12)index.push(base+k,base+k+1);});}
    const net=this.lines(pts,ids,ats,index);net.material.uniforms.uGain.value=.42;const stem=new THREE.Mesh(plain(new THREE.CylinderGeometry(.17,.10,.95,18,1,true)),this.material(2));stem.position.set(0,-.98,-.42);stem.rotation.x=.22;const back=new THREE.Mesh(plain(new THREE.SphereGeometry(.44,34,40)),this.material(2));back.scale.set(1.35,.72,.9);back.position.set(0,-.58,-.92);
    g.add(l,q,net,stem,back);return {root:g,step:()=>{}};
  }
  // Iris de aneis concentricos no centro da galaxia.
  galaxia(){
    const g=new THREE.Group();const rings=[.62,.78,.98].map((R,i)=>{const m=new THREE.Mesh(plain(new THREE.TorusGeometry(R,.010+.006*i,6,120,TAU*(.72+.08*i))),this.material(2));m.rotation.x=Math.PI/2;g.add(m);return m;});
    return {root:g,step:(t,e,dt)=>rings.forEach((m,i)=>{m.rotation.z+=dt*(.35+.2*i)*(i%2?-1:1)*(1+e*2);})};
  }
  // Astral: um orbital giroscopico de outro mundo. Aneis em eixos inclinados, nos em orbita e um halo.
  astral(){
    const g=new THREE.Group(),r=seeded(41),AX=new THREE.Vector3(1,0,0),AZ=new THREE.Vector3(0,0,1),v=new THREE.Vector3(),tmp=new THREE.Matrix4();
    const rings=[[.66,.0,.0],[.9,1.1,.35],[1.14,2.0,-.6],[.5,1.57,1.1]].map(([R,ax,az],i)=>{const m=new THREE.Mesh(plain(new THREE.TorusGeometry(R,.012+.004*i,8,150)),this.material(2));m.rotation.set(ax,0,az);g.add(m);return [m,i];});
    const n=30,nodes=new THREE.InstancedMesh(new THREE.SphereGeometry(.032,10,8),this.material(1),n);g.add(nodes);
    const orb=[];for(let i=0;i<n;i++)orb.push({R:.5+r()*.72,a:r()*TAU,s:.3+r()*.85,tx:r()*Math.PI,tz:r()*Math.PI});
    return {root:g,step:(t,e,dt)=>{
      rings.forEach(([m,i])=>{m.rotation.z+=dt*(.3+.18*i)*(i%2?-1:1)*(1+e*1.6);m.rotation.x+=dt*.06*(i%2?1:-1);});
      for(let i=0;i<n;i++){const o=orb[i];o.a+=dt*o.s*(1+e);v.set(Math.cos(o.a)*o.R,Math.sin(o.a)*o.R,0).applyAxisAngle(AX,o.tx).applyAxisAngle(AZ,o.tz);const k=(.5+.8*e)*(1+.3*Math.sin(t*2+i));tmp.makeScale(k,k,k).setPosition(v);nodes.setMatrixAt(i,tmp);}
      nodes.instanceMatrix.needsUpdate=true;
    }};
  }
  show(name){this.current=name;if(this[name]&&!this.items[name]&&['escudo','forja','cerebro','galaxia','astral'].includes(name)){const item=this[name]();item.build=0;this.items[name]=item;this.root.add(item.root);}}
  // Prepara fora da hora do uso, para a transformacao nao engasgar.
  warm(renderer,scene,camera){for(const n of ['escudo','forja','cerebro','galaxia','astral']){const now=this.current;this.show(n);this.current=now;}renderer.compile(scene,camera);}
  step(dt,time,energy,reduced){for(const [name,item] of Object.entries(this.items)){const on=this.current===name;item.build=reduced?(on?1:0):clamp(item.build+dt/(on?2.1:-1.1));const k=item.build;item.root.visible=k>.002;if(!item.root.visible)continue;item.root.traverse(n=>{if(n.material?.uniforms?.uBuild)n.material.uniforms.uBuild.value=k;});item.step(time,energy,reduced?0:dt);}}
  dispose(){this.root.traverse(n=>{n.geometry?.dispose();n.material?.dispose();if(n.isInstancedMesh)n.dispose();});}
}
// Normais suaves em malha sem indice: soma por posicao.
function smooth(g){g.computeVertexNormals();const p=g.attributes.position,n=g.attributes.normal,map=new Map();for(let i=0;i<p.count;i++){const k=`${p.getX(i).toFixed(3)},${p.getY(i).toFixed(3)},${p.getZ(i).toFixed(3)}`;const v=map.get(k)||[0,0,0];v[0]+=n.getX(i);v[1]+=n.getY(i);v[2]+=n.getZ(i);map.set(k,v);}for(let i=0;i<p.count;i++){const v=map.get(`${p.getX(i).toFixed(3)},${p.getY(i).toFixed(3)},${p.getZ(i).toFixed(3)}`),l=Math.hypot(...v)||1;n.setXYZ(i,v[0]/l,v[1]/l,v[2]/l);}}
export {damp};
