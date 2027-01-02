// O holograma: um olho no centro, casca de placas autonomas, trilhas de circuito,
// particulas que assumem formas, aneis de instrumentos, sondas e a base que projeta
// tudo. Os movimentos sao calculados na placa de video.
import * as THREE from 'three';
import {NOISE,comum,prepararRuido,seeded,clamp,damp,ease} from './ruido.mjs';
import {form} from './formas.mjs';
import {Bodies} from './obras.mjs';
import {Casca,gravura,trilhas} from './casca.mjs';
import {olho} from './olho.mjs';
import {projetor} from './projetor.mjs';
import {Vida} from './vida.mjs';

const TAU=Math.PI*2;
const additive={transparent:true,depthWrite:false,depthTest:true,blending:THREE.AdditiveBlending};

const POINT_VERTEX=`
attribute vec4 aFrom,aTo,aSeed;
uniform float uTime,uMorph,uVoice,uLow,uHigh,uEnergy,uSize,uPix,uPull,uSpin,uGlitch,uAlive,uFlat;uniform vec4 uShock;
varying float vGlow;varying float vMix;varying float vFade;
${NOISE}
mat2 rot(float a){float c=cos(a),s=sin(a);return mat2(c,-s,s,c);}
void main(){
  float delay=aSeed.x*.55;float m=clamp((uMorph*1.55-delay),0.,1.);m=m*m*(3.-2.*m);
  float air=sin(m*3.14159);
  vec3 a=aFrom.xyz,b=aTo.xyz;vec3 p=mix(a,b,m);
  // No caminho entre duas formas as particulas giram e abrem como um redemoinho.
  p.xz=rot(air*(1.1+aSeed.y*1.9))*p.xz;p.xy=rot(air*(aSeed.z-.5)*1.3)*p.xy;
  p+=normalize(vec3(aSeed.x-.5,aSeed.y-.5,aSeed.z-.5))*air*(.35+1.25*aSeed.w*aSeed.w);
  float w=mix(aFrom.w,aTo.w,m);
  vec3 dir=normalize(p+1e-4);float r=length(p);
  float body=smoothstep(.15,.9,r)*(1.-smoothstep(1.9,2.7,r))*(1.-uFlat);
  // A voz empurra a superficie: graves movem massas, agudos arrepiam.
  float slow=snoise(dir*1.35+vec3(0.,uTime*.42,uTime*.31));
  float fast=snoise(dir*4.2-vec3(uTime*1.9,0.,uTime*1.3));
  p+=dir*body*(slow*(.035+.34*uLow)+fast*(.008+.17*uHigh)+.018*sin(uTime*1.15+r*2.));
  p+=drift(p*.9+uTime*.07)*(.012+.05*uEnergy)*(1.-uFlat*.75);
  // Choque: um anel de energia que percorre a forma.
  if(uShock.w>.001){float d=distance(p,uShock.xyz)-uShock.w*5.2;float k=exp(-d*d*16.)*(1.-uShock.w);p+=normalize(p-uShock.xyz+1e-4)*k*.42;w+=k*1.4;}
  p*=1.-uPull*(.93+.06*aSeed.y);
  if(uGlitch>.001){float row=floor((p.y+3.)*9.);float g=step(.72,hash11(row+floor(uTime*8.)*3.1));p.x+=g*uGlitch*(hash11(row*1.7+floor(uTime*8.))-.5)*1.1;}
  vec4 mv=modelViewMatrix*vec4(p,1.);gl_Position=projectionMatrix*mv;
  float twinkle=.86+.14*sin(uTime*(.6+aSeed.z)+aSeed.w*40.);
  float size=(.62+1.7*pow(aSeed.w,7.)+air*.5)*(1.+.55*uHigh*aSeed.z)*uSize;
  float px=size*uPix*(6.2/-mv.z);gl_PointSize=max(1.8,px);
  float fall=min(1.,px/1.8);
  vGlow=w*twinkle*1.45*(.42+.58*uAlive)*(1.+1.3*uVoice*body+uEnergy*.5)*fall*fall;
  vMix=clamp(.5+.55*slow+.35*uVoice-.25*(r-1.),0.,1.);
  vFade=smoothstep(.2,3.4,-mv.z)*(1.+uFlat*.55)*(1.-.42*smoothstep(-.9,1.6,-(modelMatrix*vec4(p,0.)).z));
}`;
const POINT_FRAGMENT=`
uniform vec3 uA,uB,uC;varying float vGlow;varying float vMix;varying float vFade;
void main(){vec2 q=gl_PointCoord-.5;float d=dot(q,q)*4.;if(d>1.)discard;float s=exp(-d*3.4);
  vec3 c=mix(uB,uA,smoothstep(.05,.55,vMix));c=mix(c,uC,smoothstep(.72,1.05,vMix)*.75);c=mix(c,vec3(1.),s*s*.35*min(1.,vGlow));
  gl_FragColor=vec4(c*vGlow*vFade*s,1.);}`;

const CORONA_FRAGMENT=`uniform float uTime,uVoice,uEnergy,uAlive;uniform vec3 uA,uB,uC;varying vec2 vUv;${NOISE}
void main(){vec2 p=vUv*2.-1.;float r=length(p),a=atan(p.y,p.x);if(r>1.)discard;
  float rays=.5+.5*snoise(vec3(cos(a)*2.4,sin(a)*2.4,uTime*.22));rays*=.55+.45*snoise(vec3(cos(a)*7.,sin(a)*7.,-uTime*.5));
  float halo=exp(-r*7.5)*.42+exp(-r*2.6)*.055;float beam=rays*exp(-r*3.4)*(.15+.85*uVoice+.34*uEnergy);
  vec3 c=mix(uC,uA,smoothstep(.04,.42,r));gl_FragColor=vec4(c*(halo*(.62+.45*uVoice)+beam)*uAlive*smoothstep(1.,.6,r),1.);}`;

const FIELD_VERTEX=`attribute vec4 aLine;attribute float aAt;uniform float uTime,uLow,uHigh,uEnergy,uOpen;varying float vA,vS;${NOISE}
void main(){float th=mix(.16,2.98,aAt),L=(1.10+aLine.y*.62)*(1.+.30*uLow)*uOpen;float r=L*pow(sin(th),2.);
  float ph=aLine.x+uTime*(.05+.16*uEnergy)*(aLine.z>.5?1.:-1.);ph+=.22*snoise(vec3(aLine.x*3.,th*1.3,uTime*.25))*(1.+2.*uHigh);
  vec3 p=vec3(r*sin(th)*cos(ph),r*cos(th)*1.12,r*sin(th)*sin(ph));
  vec4 mv=modelViewMatrix*vec4(p,1.);gl_Position=projectionMatrix*mv;
  float run=fract(aAt*1.5-uTime*(.12+aLine.w*.2+.35*uEnergy)+aLine.w*7.);float head=smoothstep(.72,1.,run)*step(run,.995);
  vS=aLine.y;vA=(.035+head*(.5+1.5*uHigh))*smoothstep(0.,.1,aAt)*smoothstep(1.,.9,aAt)*smoothstep(.2,.7,r);}`;
const FIELD_FRAGMENT=`uniform vec3 uA,uB,uC;uniform float uAlive,uField;varying float vA,vS;void main(){gl_FragColor=vec4(mix(uB,uA,vS)*vA*uAlive*uField,1.);}`;

const RING_FRAGMENT=`uniform float uTime,uKind,uVoice,uHigh,uEnergy,uAlive,uGain,uSeed,uSweep;uniform vec3 uA,uB,uC;varying vec2 vPolar;${NOISE}
void main(){float a=vPolar.x,r=vPolar.y,o=0.,hot=0.;
  if(a>uSweep)discard;
  // Mira: tres arcos colados na silhueta. uSeed diz quanto cada um se fecha.
  float g=fract(a*3.),meia=uSeed*.5,d=abs(g-.5),dentro=smoothstep(meia,meia-.012,d);float fio=smoothstep(.0,.35,r)*smoothstep(1.,.65,r);o=dentro*fio*(.55+.45*uVoice);
  float ponta=smoothstep(.030,.0,abs(d-meia+.016));o+=ponta*fio*.9;hot=ponta*.55;float corre=fract(a-uTime*.45);o+=dentro*fio*pow(corre,14.)*uEnergy*1.8;hot+=dentro*pow(corre,30.)*uEnergy;
  vec3 col=mix(uB,uA,.45+.55*o);col=mix(col,uC,hot*.85);gl_FragColor=vec4(col*o*uGain*uAlive*(1.+.8*uVoice),1.);}`;
// Espectro de voz em barras de verdade, em volta do nucleo.
const BARRA_V=`attribute float aId;uniform float uTime,uVoice,uHigh,uEnergy,uSweep;varying vec3 vN,vV;varying float vY,vH;${NOISE}
void main(){float a=aId*6.28318;vec2 k=vec2(cos(a),sin(a));float n=abs(snoise(vec3(k*2.4,uTime*1.1))),m=abs(snoise(vec3(k*7.,uTime*2.3+9.)));float voz=smoothstep(.015,.10,uVoice);float h=clamp(n*1.25*uVoice+m*uHigh*.75+.05,0.,1.)*.46*voz;h*=step(aId,uSweep);vH=h;vY=position.x;
  vec3 p=vec3(position.x*h,position.y,position.z);vec4 mv=modelViewMatrix*instanceMatrix*vec4(p,1.);vN=normalMatrix*mat3(instanceMatrix)*normal;vV=-mv.xyz;gl_Position=projectionMatrix*mv;}`;
const BARRA_F=`uniform vec3 uA,uB,uC;uniform float uAlive,uGain,uVoice;varying vec3 vN,vV;varying float vY,vH;void main(){vec3 n=normalize(vN);float f=pow(1.-abs(dot(n,normalize(vV))),2.);float key=max(0.,dot(n,normalize(vec3(-.35,.8,.5))));vec3 c=mix(uB,uA,vY)*(.05+.16*key+.26*f+.22*vY)+uC*smoothstep(.72,1.,vY)*(.06+vH*1.7);gl_FragColor=vec4(c*uAlive*uGain*(1.+.6*uVoice),1.);}`;
function barras(shared,n=132,R=1.83){
  const box=new THREE.BoxGeometry(1,.020,.030);box.translate(.5,0,0);const g=box,id=new Float32Array(n),u={uGain:{value:.8},uSweep:{value:1}};
  const mesh=new THREE.InstancedMesh(g,new THREE.ShaderMaterial({uniforms:{...comum,...shared,...u},vertexShader:BARRA_V,fragmentShader:BARRA_F,...additive}),n),m=new THREE.Matrix4(),q=new THREE.Quaternion(),z=new THREE.Vector3(0,0,1),one=new THREE.Vector3(1,1,1);
  for(let i=0;i<n;i++){const a=i/n*TAU;id[i]=i/n;q.setFromAxisAngle(z,a);m.compose(new THREE.Vector3(Math.cos(a)*R,Math.sin(a)*R,0),q,one);mesh.setMatrixAt(i,m);}
  g.setAttribute('aId',new THREE.InstancedBufferAttribute(id,1));mesh.frustumCulled=false;return mesh;
}
const RING_VERTEX=`attribute vec2 aPolar;varying vec2 vPolar;void main(){vPolar=aPolar;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`;

function ringGeometry(inner,outer,segments=300){
  const position=[],polar=[],index=[];
  for(let i=0;i<=segments;i++){const u=i/segments,a=u*TAU;for(const [k,R] of [[0,inner],[1,outer]]){position.push(Math.cos(a)*R,Math.sin(a)*R,0);polar.push(u,k);}
    if(i<segments){const b=i*2;index.push(b,b+1,b+2,b+1,b+3,b+2);}}
  const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(position,3));g.setAttribute('aPolar',new THREE.Float32BufferAttribute(polar,2));g.setIndex(index);return g;
}
// Em volta dele so a mira e, quando ha voz, o espectro. Nada solto no ar.
const RINGS=[
  {inner:1.735,outer:1.775,kind:0,gain:.62,speed:.045,tilt:[0,0,0]},
  {kind:9,gain:.95,speed:-.012,tilt:[0,0,0]},
];
// Quanto a mira se fecha: em descanso ela nao existe, escutando fica inteira.
const MIRA={idle:0,listening:.97,speaking:.62,thinking:.20,executing:.46,sleeping:0,error:.24,warning:.5};
const POSES={
  idle:{spread:1,speed:1,face:0,open:1},listening:{spread:1.04,speed:.55,face:.62,open:1.03},thinking:{spread:.92,speed:4.2,face:.12,open:.97,chaos:1},
  executing:{spread:1.12,speed:2.8,face:.34,open:1.05,chaos:.35},speaking:{spread:1.08,speed:1.3,face:.18,open:1.05},sleeping:{spread:.72,speed:.18,face:0,open:.9},
  error:{spread:1.1,speed:.4,face:0,open:1,chaos:.7},warning:{spread:1.06,speed:.9,face:.2,open:1},
};
// Quanto de cada camada aparece em cada forma.
const LOOKS={
  nucleo:{heart:1,heartScale:1,corona:1,field:.42,shell:1,rings:1,spin:.12,flat:0,tilt:[.18,0]},
  cerebro:{heart:.0,heartScale:.4,corona:.5,field:.10,shell:0,rings:.42,spin:0,flat:.72,tilt:[.24,-1.02],sway:.5},
  escudo:{heart:0,heartScale:.3,corona:.6,field:.12,shell:.10,rings:.8,spin:0,flat:.9,tilt:[.04,-.22],sway:.42},
  forja:{heart:1,heartScale:.5,corona:.95,field:0,shell:0,rings:.4,spin:0,flat:.86,tilt:[.12,-.42],sway:.22},
  galaxia:{heart:.75,heartScale:.36,corona:.9,field:.1,shell:0,rings:.2,spin:.3,flat:.92,tilt:[.62,0]},
  astral:{heart:.9,heartScale:.34,corona:1,field:.3,shell:0,rings:.9,spin:.5,flat:.3,tilt:[.34,-.2],sway:.4},
  onda:{heart:.7,heartScale:.62,corona:.8,field:.25,shell:0,rings:.55,spin:.3,flat:.2,tilt:[.7,0]},
  globo:{heart:.12,heartScale:.4,corona:.35,field:.25,shell:.2,rings:.5,spin:.24,flat:.9,tilt:[.28,0]},
  texto:{heart:0,heartScale:.2,corona:.15,field:0,shell:0,rings:0,spin:0,flat:1,tilt:[0,0]},
  foto:{heart:0,heartScale:.2,corona:.22,field:0,shell:0,rings:.5,spin:0,flat:1,tilt:[0,0],sway:.24},
  ponto:{heart:.6,heartScale:.08,corona:.35,field:0,shell:0,rings:0,spin:0,flat:1,tilt:[0,0]},
};

export class Hologram{
  constructor({count=42000,quality=1}={}){
    this.count=count;this.root=new THREE.Group();this.body=new THREE.Group();this.root.add(this.body);
    this.clock=0;this.phase='idle';this.level=0;this.low=0;this.high=0;this.alive=1;this.energy=0;this.morph=1;this.morphTime=1.8;this.pull=0;this.pullTarget=0;this.glitch=0;this.form='nucleo';this.look={...LOOKS.nucleo,tilt:[.18,0]};this.shock={age:2,at:new THREE.Vector3(0,-1.6,0)};this.assembly=1;this.assemblyTarget=1;
    prepararRuido();const shared=this.shared={uTime:{value:0},uVoice:{value:0},uLow:{value:0},uHigh:{value:0},uEnergy:{value:0},uAlive:{value:1},uA:{value:new THREE.Color('#58cfff')},uB:{value:new THREE.Color('#2f7dff')},uC:{value:new THREE.Color('#ffa14a')},uPix:{value:1},uOpen:{value:1},uShockAge:{value:2}};
    const shader=(vertexShader,fragmentShader,own={},options={})=>new THREE.ShaderMaterial({uniforms:{...comum,...shared,...own},vertexShader,fragmentShader,...additive,...options});
    // particulas
    const r=seeded(9),seeds=new Float32Array(count*4);for(let i=0;i<seeds.length;i++)seeds[i]=r();
    const start=form('nucleo',count),g=this.geometry=new THREE.BufferGeometry();
    g.setAttribute('position',new THREE.BufferAttribute(new Float32Array(count*3),3));g.setAttribute('aFrom',new THREE.BufferAttribute(start.slice(),4));g.setAttribute('aTo',new THREE.BufferAttribute(start.slice(),4));g.setAttribute('aSeed',new THREE.BufferAttribute(seeds,4));
    this.points=new THREE.Points(g,shader(POINT_VERTEX,POINT_FRAGMENT,{uMorph:{value:1},uSize:{value:2.3},uPull:{value:0},uSpin:{value:0},uGlitch:{value:0},uFlat:{value:0},uShock:{value:new THREE.Vector4(0,-1.6,0,1)}}));this.points.frustumCulled=false;this.body.add(this.points);
    // coroa ao fundo, olho por cima dela
    this.corona=new THREE.Mesh(new THREE.PlaneGeometry(6.4,6.4),shader('varying vec2 vUv;void main(){vUv=uv;vec4 c=modelViewMatrix*vec4(0.,0.,0.,1.);float s=length(modelMatrix[0].xyz);gl_Position=projectionMatrix*(c+vec4(position.xy*s,0.,0.));}',CORONA_FRAGMENT,{uAlive:{value:1}},{depthTest:false}));this.corona.frustumCulled=false;this.corona.renderOrder=0;this.root.add(this.corona);
    const eye=olho(shared);this.eye=eye.u;this.heart=eye.mesh;this.root.add(this.heart);
    // campo de energia
    const lines=quality>.6?46:28,steps=quality>.6?60:40,line=[],at=[],index=[];for(let i=0;i<lines;i++){const v=[r()*TAU,r(),r(),r()];for(let k=0;k<=steps;k++){line.push(...v);at.push(k/steps);if(k<steps)index.push(i*(steps+1)+k,i*(steps+1)+k+1);}}
    const fg=new THREE.BufferGeometry();fg.setAttribute('position',new THREE.BufferAttribute(new Float32Array(at.length*3),3));fg.setAttribute('aLine',new THREE.Float32BufferAttribute(line,4));fg.setAttribute('aAt',new THREE.Float32BufferAttribute(at,1));fg.setIndex(index);
    this.field=new THREE.LineSegments(fg,shader(FIELD_VERTEX,FIELD_FRAGMENT,{uField:{value:1}}));this.field.frustumCulled=false;this.field.rotation.z=.32;this.body.add(this.field);
    // casca em duas camadas e circuito interno
    this.etch=gravura();this.shell=new THREE.Group();this.inner=new Casca(shared,this.etch,{detail:3,radius:1.40,cover:.66,seed:5});this.outer=new Casca(shared,this.etch,{detail:1,radius:1.56,cover:.30,size:.62,seed:11,gain:.55,reach:.5});
    this.circuit=trilhas(shared,{n:quality>.6?70:44});this.shell.add(this.circuit.mesh,this.inner.mesh,this.outer.mesh);this.body.add(this.shell);
    this.base=projetor(shared);this.life=new Vida(this,{drones:3});this.root.add(this.life.root);
    this.bodies=new Bodies(shared,quality);this.body.add(this.bodies.root);
    // aneis
    this.rings=new THREE.Group();this.root.add(this.rings);
    this.ringSet=RINGS.map((spec,i)=>{const mesh=spec.kind===9?barras(shared):new THREE.Mesh(ringGeometry(spec.inner,spec.outer),shader(RING_VERTEX,RING_FRAGMENT,{uKind:{value:spec.kind},uGain:{value:spec.gain},uSeed:{value:spec.seed||0},uSweep:{value:1}},{side:THREE.DoubleSide}));const pivot=new THREE.Group();pivot.add(mesh);this.rings.add(pivot);return {spec,mesh,pivot,angle:r()*TAU,velocity:spec.speed,scale:1,wobble:r()*TAU,quaternion:new THREE.Quaternion()};});
    this.target=new THREE.Quaternion();this.euler=new THREE.Euler();this.local=new THREE.Vector3();this.front=new THREE.Vector3(0,0,1);this.quat=new THREE.Quaternion();
    this.root.traverse(n=>{if(n!==this.heart&&n!==this.corona&&(n.isMesh||n.isPoints||n.isLine))n.renderOrder=2;});
  }
  palette(a,b,c){this.shared.uA.value.copy(a);this.shared.uB.value.copy(b);this.shared.uC.value.copy(c);}
  // Troca de forma sem salto: o ponto de partida e onde cada particula esta agora.
  become(name,{seconds=1.9,word,font,width,photo,burst=true}={}){
    const key=name;if(this.form===key&&key!=='texto')return;
    const from=this.geometry.attributes.aFrom,to=this.geometry.attributes.aTo,seed=this.geometry.attributes.aSeed.array,m=this.morph;
    if(m>=1)from.array.set(to.array);else for(let i=0;i<this.count;i++){let k=clamp(m*1.55-seed[i*4]*.55);k=k*k*(3-2*k);for(let j=0;j<4;j++){const n=i*4+j;from.array[n]+=(to.array[n]-from.array[n])*k;}}
    to.array.set(key==='ponto'?new Float32Array(this.count*4).map((_,i)=>i%4===3?.6:(seed[i]-.5)*.05):form(name,this.count,{word,font,width,photo}));from.needsUpdate=to.needsUpdate=true;
    this.morph=0;this.morphTime=seconds;this.form=key;this.bodies.show(name);if(burst)this.pulse();
  }
  // Um ponto da cena vira trabalho: ele olha e manda duas sondas para la.
  attend(id,world,seconds=2.4){this.life.work(id,world,{seconds,drones:2,space:this.root});this.life.notice(world,1.5,this.root);}
  pulse(x=0,y=-1.6,z=0){this.shock.age=0;this.shock.at.set(x,y,z);}
  step(dt,state={}){
    const reduced=state.motion==='reduced',s=this.shared,phase=this.phase=state.phase||'idle',pose=POSES[phase]||POSES.idle,look=LOOKS[this.form]||LOOKS.nucleo;
    const level=clamp(Number(state.level)||0);this.level=damp(this.level,level,level>this.level?26:9,dt);this.low=damp(this.low,level,7,dt);this.high=damp(this.high,clamp(Math.abs(level-this.low)*2.2+level*.5),18,dt);
    const energy={thinking:.75,executing:1,speaking:.35,listening:.22,error:.6,warning:.5}[phase]||0;this.energy=damp(this.energy,energy,3,dt);
    const alive=(phase==='sleeping'||state.resting?.34:phase==='offline'?.72:1)*this.assembly;this.alive=damp(this.alive,alive,2.4,dt);
    this.glitch=damp(this.glitch,phase==='error'?.7:state.glitch||0,6,dt);
    if(!reduced)this.clock+=dt*(1+this.energy*.5);const t=this.clock;
    if(this.morph<1)this.morph=Math.min(1,this.morph+dt/(reduced?.25:this.morphTime));
    this.shock.age=Math.min(2,this.shock.age+dt/1.15);this.pull=damp(this.pull,this.pullTarget,this.pullSpeed||5,dt);
    s.uTime.value=t;s.uVoice.value=this.level;s.uLow.value=this.low;s.uHigh.value=this.high;s.uEnergy.value=this.energy;s.uAlive.value=this.alive;s.uOpen.value=damp(s.uOpen.value,pose.open*(1+.07*this.low),6,dt);s.uShockAge.value=this.shock.age*1.25-.12;
    const soft=(k,v,rate=3)=>{look===undefined;this.look[k]=damp(this.look[k]??0,v??0,rate,dt);return this.look[k];};
    const p=this.points.material.uniforms;p.uMorph.value=this.morph;p.uPull.value=this.pull;p.uGlitch.value=this.glitch;p.uFlat.value=soft('flat',look.flat);p.uShock.value.set(this.shock.at.x,this.shock.at.y,this.shock.at.z,this.shock.age>=1?0:Math.max(.002,this.shock.age));
    const life=this.life;life.step(dt,{phase,level:this.level,reduced,pointer:state.pointer,form:this.form,build:this.assembly});
    const heart=soft('heart',look.heart),scale=soft('heartScale',look.heartScale);this.heart.visible=heart>.02;this.heart.scale.setScalar(Math.max(.001,scale*(1-this.pull*.8)*(1+.07*this.low+.012*Math.sin(t*1.7))*Math.min(1,heart*1.6)));
    // Espiar: o olho sai da casca e chega perto de quem esta olhando.
    const espia=this.espia=damp(this.espia||0,this.espiaAlvo||0,this.espiaAlvo?4.6:7,dt);this.heart.position.set(life.gaze.x*.30*espia,life.gaze.y*.22*espia,espia*1.18);if(espia>.01)this.heart.scale.multiplyScalar(1+.34*espia);
    this.eye.uPupil.value=life.pupil;this.eye.uLid.value=life.lid;this.heart.quaternion.setFromUnitVectors(this.front,life.gaze);
    this.corona.material.uniforms.uAlive.value=this.alive*soft('corona',look.corona);this.field.material.uniforms.uField.value=soft('field',look.field)*(1-this.pull);this.field.visible=this.look.field>.02;
    // casca: olha, abre e se reorganiza conforme a vida propria
    const shell=soft('shell',look.shell)*(1-this.pull),built=clamp(this.assembly*1.15-.1)*shell;this.shell.visible=built>.02;if(!reduced){this.shellTurn=(this.shellTurn||0)+dt*(.05+.22*this.energy);}
    this.shell.rotation.set(0,this.shellTurn||0,0);this.inner.mesh.rotation.set(Math.sin(t*.11)*.16,0,Math.sin(t*.09)*.12);this.outer.mesh.rotation.set(Math.sin(t*.07)*.3,-(this.shellTurn||0)*2.1,.2);this.circuit.mesh.rotation.set(.1,-(this.shellTurn||0)*1.7,0);
    this.body.updateMatrixWorld(true);for(const c of [this.inner,this.outer]){const u=c.u;this.local.copy(life.gaze).applyQuaternion(c.mesh.getWorldQuaternion(this.quat).invert());u.uGaze.value.copy(this.local);u.uAperture.value=life.aperture;u.uSplit.value=life.split;u.uPeel.value=life.peel;u.uCover.value=c.cover*life.cover*(1-.45*espia)+.10*this.low;u.uScan.value.fromArray(life.scan);u.uBuild.value=built;u.uGain.value=c.gain*Math.min(1,shell*1.3);u.uReach.value=damp(u.uReach.value,{speaking:1.25,thinking:1.5,sleeping:.2}[phase]??1,2,dt);}
    this.circuit.u.uBuild.value=built;this.circuit.u.uGain.value=shell;
    this.bodies.step(dt,t,this.energy,reduced);
    // corpo
    const spin=soft('spin',look.spin)*(phase==='thinking'?3.2:phase==='executing'?2:phase==='sleeping'?.3:1);this.turn=(this.turn||0)+(reduced?0:dt*spin);
    const tx=soft('tx',look.tilt[0]),ty=soft('ty',look.tilt[1]),sway=soft('sway',look.sway);
    this.body.rotation.set(tx+Math.sin(t*.23)*.05,(look.spin?this.turn:this.turn-Math.round(this.turn/TAU)*TAU)+ty+Math.sin(t*.55)*sway,Math.sin(t*.17)*.03);
    if(!look.spin)this.turn=damp(this.turn-Math.round(this.turn/TAU)*TAU,0,2.5,dt);
    // aneis
    const gain=soft('rings',look.rings);this.rings.visible=gain>.02&&this.assembly>.01;
    this.ringSet.forEach((ring,i)=>{const {spec,mesh,pivot}=ring;const appear=ease(clamp(this.assembly*2.1-i*.16));ring.velocity=damp(ring.velocity,spec.speed*pose.speed*(1+.8*this.high),2,dt);if(!reduced)ring.angle+=ring.velocity*dt*TAU*.35;mesh.rotation.z=ring.angle;
      const chaos=0,face=pose.face;const w=t*(.4+i*.11)+ring.wobble;
      this.euler.set(spec.tilt[0]*(1-face)+Math.sin(w)*.02+chaos*Math.sin(t*(.5+i*.13)+i*1.7)*1.25,spec.tilt[1]*(1-face)+Math.cos(w*.8)*.02+chaos*Math.cos(t*(.42+i*.09)+i)*1.1,spec.tilt[2]);this.target.setFromEuler(this.euler);ring.quaternion.slerp(this.target,1-Math.exp(-2.6*dt));pivot.quaternion.copy(ring.quaternion);
      ring.scale=damp(ring.scale,pose.spread*(1+.06*this.low*(1+i*.2)),5,dt);pivot.scale.setScalar(Math.max(.001,ring.scale*(.55+.45*appear)*(1-this.pull*.95)));mesh.material.uniforms.uGain.value=spec.gain*gain*appear;mesh.material.uniforms.uSweep.value=appear>.995?1.01:appear;if(spec.kind===9)mesh.visible=this.level>.012;if(spec.kind===0){const u=mesh.material.uniforms;u.uSeed.value=damp(u.uSeed.value,MIRA[phase]??0,4,dt);u.uGain.value*=clamp((u.uSeed.value-.02)*12);mesh.visible=u.uSeed.value>.03;}});
    this.assembly=damp(this.assembly,this.assemblyTarget,this.assemblySpeed||2,dt);
  }
  dispose(){this.bodies.dispose();const seen=new Set();this.root.traverse(n=>{if(n.geometry&&!seen.has(n.geometry)){seen.add(n.geometry);n.geometry.dispose();}n.material?.dispose();});this.etch.dispose();this.life.dispose();}
}
