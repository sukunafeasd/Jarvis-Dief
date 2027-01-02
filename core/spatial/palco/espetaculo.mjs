// O que da peso a abertura: o retrato que se parte em 3D e vira o holograma, o tunel de luz que traz a
// palavra, as letras montadas em blocos que travam no lugar, e o choque de cada batida.
import * as THREE from 'three';
import {comum,clamp,damp,seeded} from './ruido.mjs';
import {RAIO_V,RAIO_F,CLARAO,QUAD_V,DESTOM} from './forja.mjs';

const soma={transparent:true,depthWrite:false,blending:THREE.AdditiveBlending};
const GIRA='mat3 gira(vec3 a,float g){float s=sin(g),c=cos(g),o=1.-c;return mat3(c+a.x*a.x*o,a.x*a.y*o+a.z*s,a.x*a.z*o-a.y*s,a.y*a.x*o-a.z*s,c+a.y*a.y*o,a.y*a.z*o+a.x*s,a.z*a.x*o+a.y*s,a.z*a.y*o-a.x*s,c+a.z*a.z*o);}';
// Cada hexagono da foto sai do lugar, passa perto da camera girando e pousa na casca do holograma.
const CACO_V=`attribute vec2 aTo;attribute vec3 aDir;attribute vec4 aS;uniform float uT,uR,uLado,uGiro;varying vec3 vN,vV;varying vec2 vUv;varying float vFrente,vK,vQ,vB;${GIRA}
void main(){float atraso=length(aTo)*.20+aS.x*.16,k=clamp((uT-atraso)/(1.15+.75*aS.y),0.,1.),e=k*k*(3.-2.*k);vec2 c=aTo*uR;
  vec3 a=vec3(c,.03),b=vec3(normalize(c+1e-3)*(1.6+2.9*aS.z)*(.35+length(aTo)),1.4+4.6*aS.w*aS.w),d=aDir*1.52;float g=e*e*(1.6+1.6*aS.x)+uGiro;d.xz=mat2(cos(g),-sin(g),sin(g),cos(g))*d.xz;b.xy=mat2(cos(e*1.3),-sin(e*1.3),sin(e*1.3),cos(e*1.3))*b.xy;
  vec3 p=mix(mix(a,b,e),mix(b,d,e),e);mat3 r=gira(normalize(aS.zxy-.49),sin(e*3.14159)*(1.2+5.*aS.y)+e*6.28*floor(1.+aS.w*2.));float tam=uLado*mix(.985,.55,e)*(1.-smoothstep(.84,1.,k));
  vec3 q=r*(position*vec3(tam,tam,tam*.9))+p;vec2 local=aTo+position.xy*uLado/uR;vUv=local*.5+.5;vFrente=step(.5,normal.z);vK=e;vQ=exp(-max(0.,uT-atraso)*3.2)*step(atraso,uT);vB=max(abs(position.x),length(position.xy));
  vec4 mv=modelViewMatrix*vec4(q,1.);vN=normalMatrix*(r*normal);vV=-mv.xyz;gl_Position=projectionMatrix*mv;}`;
const CACO_F=`uniform sampler2D uFoto;uniform vec3 uA,uC;uniform float uClaro;varying vec3 vN,vV;varying vec2 vUv;varying float vFrente,vK,vQ,vB;${DESTOM}
void main(){if(vK>=1.)discard;vec3 n=normalize(vN),v=normalize(vV);float f=pow(1.-abs(dot(n,v)),2.5),luz=.55+.45*abs(dot(n,normalize(vec3(-.3,.5,.8))));vec3 foto=destom(texture2D(uFoto,vUv).rgb)*luz,lado=uA*(.10+.9*f)+uA*smoothstep(.80,.99,vB)*.5;vec3 c=mix(lado,foto,vFrente*(1.-smoothstep(.25,.85,vK)*(1.-.35*uClaro)));c+=mix(uA,vec3(1.),.55)*vQ*(.55-.30*uClaro)+uA*smoothstep(.35,.95,vK)*(.35+1.2*f)*(1.-.6*uClaro);gl_FragColor=vec4(c,1.);}`;
const FIO_V='attribute vec4 aS;uniform float uZ,uLonga,uVer;varying float vY,vA;void main(){float a=aS.x*6.28318,r=1.5+6.5*aS.y*aS.y+aS.y,z=mod(aS.z*46.+uZ*(.75+.5*aS.w),46.)-38.;vec3 p=vec3(cos(a)*r,sin(a)*r,z);p.z-=(1.-position.y)*uLonga*(.5+aS.w);vec4 mv=modelViewMatrix*vec4(p,1.);vec2 n=vec2(-sin(a),cos(a));mv.xy+=n*position.x*(.010+.018*aS.w);vY=position.y;vA=uVer*(.35+.65*aS.w)*smoothstep(-38.,-26.,z)*smoothstep(7.,2.5,z);gl_Position=projectionMatrix*mv;}';
const FIO_F='uniform vec3 uA,uB;varying float vY,vA;void main(){gl_FragColor=vec4(mix(uB,mix(uA,vec3(1.),.45),vY)*vY*vY*vA*1.5,1.);}';
// Letreiro: uK traz os blocos do fundo do tunel, uTrava e o brilho do encaixe, uSai os puxa para o centro.
const LETRA_V=`attribute vec3 aTo;attribute vec4 aS;attribute float aAt;uniform float uK,uSai,uTime,uCel,uTrava;varying vec3 vN,vV,vBx;varying float vCal,vVer,vAt;${GIRA}
void main(){float k=clamp((uK-aAt*.52)/.46,0.,1.),q=1.-k,e=1.-q*q*q;float g=aS.x*6.28318;vec3 fora=vec3(cos(g)*(2.5+5.*aS.y),sin(g)*(1.6+3.6*aS.y),-26.-16.*aS.z);vec3 p=mix(fora,aTo,e);float vira=q*q*(2.+4.*aS.w);p.xy=mat2(cos(vira),-sin(vira),sin(vira),cos(vira))*p.xy;
  float s=clamp(uSai*1.5-length(aTo.xy)*.10-.18*aS.y,0.,1.);s=s*s*s;float h=s*4.6;p.xy=mat2(cos(h),-sin(h),sin(h),cos(h))*p.xy*(1.-s);p.z=p.z*(1.-s)+sin(3.14159*min(1.,s*1.1))*1.3;
  p.z+=exp(-pow((aTo.x+3.4-uTrava*9.)*1.7,2.))*.16*step(.0001,uTrava)*(1.-s);mat3 r=gira(normalize(aS.wzx-.49),q*9.+s*7.);float tam=uCel*(1.-s*.75)*smoothstep(.0,.06,k)*(1.-step(.999,s));
  vBx=position*2.;vec4 mv=modelViewMatrix*vec4(r*(position*vec3(tam,tam,tam*(1.9+1.2*aS.z)))+p,1.);vN=normalMatrix*(r*normal);vV=-mv.xyz;gl_Position=projectionMatrix*mv;vCal=smoothstep(.55,1.,k)*(1.-smoothstep(.0,.55,uTrava))+s*.7;vAt=exp(-pow((aTo.x+3.4-uTrava*9.)*1.3,2.))*step(.0001,uTrava);vVer=smoothstep(0.,.25,k);}`;
const LETRA_F=`uniform vec3 uA,uB,uTopo;uniform float uClaro;varying vec3 vN,vV,vBx;varying float vCal,vVer,vAt;void main(){vec3 a=abs(vBx);float mx=max(a.x,max(a.y,a.z)),mn=min(a.x,min(a.y,a.z)),me=a.x+a.y+a.z-mx-mn,w=fwidth(me);float borda=smoothstep(.80-w,.93,me);vec3 n=normalize(vN),v=normalize(vV);float dif=max(0.,dot(n,normalize(vec3(-.35,.7,.65)))),f=pow(1.-clamp(dot(n,v),0.,1.),3.),spec=pow(max(0.,dot(reflect(-v,n),normalize(vec3(-.25,.55,.8)))),22.);
  vec3 base=mix(uB,uA,.72);vec3 c=mix(base*(.10+.52*dif+.5*f)+base*borda*.55+uTopo*spec*.35+mix(uA,uTopo,.6)*(vCal*.85+vAt*1.25)*(.45+.8*borda),uA*(.25+.5*dif)+uB*.15*borda,uClaro);gl_FragColor=vec4(c*vVer,1.);}`;

export class Espetaculo{
  constructor(palco){this.palco=palco;this.t=0;this.treme=0;this.choque=9;this.sujo=false;palco.hooks.push(dt=>this.passo(dt));}
  construir(){
    if(this.root)return this.root;const r=seeded(57),{palco}=this;this.root=new THREE.Group();this.root.visible=false;palco.scene.add(this.root);
    const cor=n=>({value:new THREE.Color(n)}),c=this.cor={uA:cor('#4cf'),uB:cor('#26f'),uC:cor('#fa4'),uTopo:cor('#fff'),uClaro:{value:0},uTime:{value:0}};
    const inst=(g,n,nomes)=>{const q=new THREE.InstancedBufferGeometry();q.index=g.index;for(const k of ['position','normal'])if(g.attributes[k])q.setAttribute(k,g.attributes[k]);q.instanceCount=n;for(const [k,d,f] of nomes){const a=new Float32Array(n*d);for(let i=0;i<n;i++)f(a,i*d,i);q.setAttribute(k,new THREE.InstancedBufferAttribute(a,d));}return q;};
    const sem=(a,i)=>{for(let k=0;k<4;k++)a[i+k]=r();},mesh=(g,v,f,u,o={})=>{const m=new THREE.Mesh(g,new THREE.ShaderMaterial({uniforms:{...comum,...c,...u},vertexShader:v,fragmentShader:f,...o}));m.frustumCulled=false;this.root.add(m);return m;};
    // Retrato: um favo de hexagonos do tamanho exato do medalhao.
    const favo=[],lado=1/15;for(let y=-20;y<=20;y++)for(let x=-20;x<=20;x++){const u=(x+(y&1)*.5)*lado*1.732,v=y*lado*1.5;if(Math.hypot(u,v)<1-lado*.3)favo.push([u,v]);}const nf=favo.length,hexa=new THREE.CylinderGeometry(1,1,.42,6,1);hexa.rotateX(Math.PI/2);
    this.uf={uT:{value:0},uR:{value:1},uLado:{value:.1},uGiro:{value:0},uFoto:{value:null}};this.lado=lado;this.cacos=mesh(inst(hexa,nf,[['aTo',2,(a,i,n)=>{a[i]=favo[n][0];a[i+1]=favo[n][1];}],['aDir',3,(a,i,n)=>{const z=1-2*(n+.5)/nf,f=n*2.39996,s=Math.sqrt(1-z*z);a[i]=Math.cos(f)*s;a[i+1]=z;a[i+2]=Math.sin(f)*s;}],['aS',4,sem]]),CACO_V,CACO_F,this.uf);
    const fita=new THREE.PlaneGeometry(1,1);fita.translate(0,.5,0);this.ut={uZ:{value:0},uLonga:{value:.2},uVer:{value:0}};this.tunel=mesh(inst(fita,760,[['aS',4,sem]]),FIO_V,FIO_F,this.ut,{...soma,side:THREE.DoubleSide});
    this.ui={uC:{value:0},uB:{value:0}};this.raios=mesh(inst(fita,22,[['aS',4,sem]]),RAIO_V,RAIO_F,{uC:this.ui.uC,uCor:c.uA},{...soma,side:THREE.DoubleSide});this.clarao=mesh(new THREE.PlaneGeometry(9,9),QUAD_V,CLARAO,{...this.ui,uBase:c.uA,uTopo:c.uTopo},soma);this.clarao.renderOrder=6;
    this.ul={uK:{value:0},uSai:{value:0},uCel:{value:.035},uTrava:{value:0}};this.caixa=new THREE.BoxGeometry(1,1,1);this.letras=mesh(this.escrita('JARVIS'),LETRA_V,LETRA_F,this.ul);
    for(const m of [this.cacos,this.tunel,this.raios,this.clarao,this.letras])m.visible=false;return this.root;
  }
  // Antes da abertura, com calma: nenhuma peca estreia compilando no meio da cena.
  async preparar(){if(this.pronto||this.sujo)return;this.pronto=true;await document.fonts?.load("700 40px 'Chakra Petch'").catch(()=>{});const r=this.construir(),m=r.children;r.visible=true;for(const x of m)x.visible=true;await this.palco.preparar?.(r);if(!this.sujo){for(const x of m)x.visible=false;r.visible=false;}}
  escrita(palavra){
    const L=168,H=44,c=document.createElement('canvas');c.width=L;c.height=H;const g=c.getContext('2d',{willReadFrequently:true}),f=getComputedStyle(document.documentElement).getPropertyValue('--display')||"'Chakra Petch'";let px=40;g.font=`700 ${px}px 'Chakra Petch',${f},sans-serif`;const larg=g.measureText(palavra).width;px=Math.min(40,px*(L-6)/Math.max(1,larg));g.font=`700 ${px}px 'Chakra Petch',${f},sans-serif`;g.textAlign='center';g.textBaseline='middle';g.fillStyle='#fff';g.fillText(palavra,L/2,H/2+1);
    const d=g.getImageData(0,0,L,H).data,ok=[];for(let y=0;y<H;y++)for(let x=0;x<L;x++)if(d[(y*L+x)*4+3]>118)ok.push([x,y]);const cel=.0352,r=seeded(19),n=ok.length,q=new THREE.InstancedBufferGeometry();q.index=this.caixa.index;for(const k of ['position','normal'])q.setAttribute(k,this.caixa.attributes[k]);q.instanceCount=n;
    const pega=(k,w,f)=>{const a=new Float32Array(n*w);ok.forEach((o,i)=>f(a,i*w,o));q.setAttribute(k,new THREE.InstancedBufferAttribute(a,w));};pega('aTo',3,(a,i,o)=>{a[i]=(o[0]+.5-L/2)*cel;a[i+1]=(H/2-.5-o[1])*cel;});pega('aAt',1,(a,i,o)=>{a[i]=clamp(o[0]/L*.72+r()*.28);});pega('aS',4,(a,i)=>{for(let k=0;k<4;k++)a[i+k]=r();});this.palavra=palavra;this.cel=cel;return q;
  }
  cores(){const c=this.palco.theme.colors,claro=this.palco.theme.tone==='light';this.cor.uA.value.set(c.accent);this.cor.uB.value.set(c.accent2);this.cor.uC.value.set(c.warm);this.cor.uClaro.value=claro?1:0;this.claro=claro;}
  // -- o que a abertura chama ---------------------------------------------------------------
  quebrar(canvas,raio){
    this.construir();this.cores();this.foto?.dispose();const t=this.foto=new THREE.CanvasTexture(canvas);t.colorSpace=THREE.NoColorSpace;this.uf.uFoto.value=t;this.uf.uR.value=raio;this.uf.uLado.value=raio*this.lado*.995;this.uf.uT.value=0;this.cacos.visible=true;this.impacto(1);this.acordar();
  }
  impacto(forca=1,raios=true){if(!this.root||this.palco.state.motion==='reduced')return;this.cores();this.choque=0;this.forca=forca;this.comRaios=raios&&!this.claro;this.treme=.075*forca;this.acordar();}
  correr(velocidade,ver){if(!this.root||this.claro)return;this.velAlvo=velocidade;this.verAlvo=ver;this.tunel.visible=true;this.acordar();}
  parar(){this.velAlvo=.6;this.verAlvo=0;this.vel*=.10;}
  chegar(palavra,segundos){this.construir();this.cores();if(palavra!==this.palavra){const antes=this.letras.geometry;this.letras.geometry=this.escrita(palavra);antes.dispose();}this.ul.uCel.value=this.cel*.93;this.ul.uK.value=this.ul.uSai.value=this.ul.uTrava.value=0;this.kDur=segundos;this.travou=false;this.sai=false;this.letras.visible=true;this.acordar();}
  travar(){this.ul.uK.value=1;this.travou=true;this.impacto(.85);this.treme=.10;}
  implodir(segundos){this.sai=segundos;}
  acordar(){if(!this.root)return;this.root.visible=true;this.sujo=true;}
  limpar(){if(!this.root)return;for(const m of this.root.children)m.visible=false;this.root.visible=false;this.sujo=false;this.velAlvo=this.verAlvo=this.vel=0;this.ut.uVer.value=0;this.choque=9;if(this.treme){this.treme=0;this.palco.tremor=0;}}
  passo(dt){
    if(!this.sujo)return;const {palco}=this,p=palco.holo.root.position;this.t+=dt;this.cor.uTime.value=this.t;
    if(this.cacos.visible){this.uf.uT.value+=dt;this.uf.uGiro.value=palco.holo.turn||0;this.cacos.position.copy(p);if(this.uf.uT.value>2.5)this.cacos.visible=false;}
    if(this.tunel.visible){this.vel=damp(this.vel||0,this.velAlvo||0,3.2,dt);this.ut.uZ.value+=this.vel*dt;this.ut.uLonga.value=.25+this.vel*.085;this.ut.uVer.value=damp(this.ut.uVer.value,this.verAlvo||0,this.verAlvo?2.6:6,dt);if(!this.verAlvo&&this.ut.uVer.value<.01)this.tunel.visible=false;}
    if(this.letras.visible){const u=this.ul;this.letras.position.set(p.x,p.y-.03,.42);this.letras.scale.setScalar(1.16*Math.min(1,innerWidth/innerHeight/1.55));this.letras.rotation.set(-palco.rig.py*.10,palco.rig.px*.16,0);if(!this.travou)u.uK.value=Math.min(.995,u.uK.value+dt/this.kDur);else u.uTrava.value+=dt;if(this.sai){u.uSai.value+=dt/this.sai;if(u.uSai.value>1.25)this.letras.visible=false;}}
    if(this.choque<2){this.choque+=dt;const t=this.choque,f=this.forca;this.ui.uB.value=this.claro?0:clamp(t/1.5);this.ui.uC.value=this.comRaios?.62*f*Math.exp(-t*3.6):0;this.raios.visible=this.ui.uC.value>.02;this.clarao.visible=!this.claro&&t<1.5;this.raios.position.copy(p);this.clarao.position.copy(p);this.clarao.scale.setScalar(.72+.20*f);}else this.raios.visible=this.clarao.visible=false;
    if(this.treme>.0006){palco.tremor=this.treme;this.treme*=Math.exp(-dt*5.2);}else if(this.treme){this.treme=0;palco.tremor=0;}
    if(!this.root.children.some(m=>m.visible)&&!this.treme){this.root.visible=false;this.sujo=false;}
  }
}
