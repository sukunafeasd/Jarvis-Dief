// O dia comeca no holograma: as fontes se ligam a ele por filamentos, cada assunto ganha a
// propria peca, e as noticias sao arrancadas de dentro por tentaculos de um simbionte
// robotico. No fim ele puxa tudo de volta. O tempo de cada coisa e o tempo da fala.
import * as THREE from 'three';
import {geometry,ICON_VERTEX,ICON_FRAGMENT,beam} from './icones.mjs';
import {Fixos} from './fixos.mjs';
import {kit} from './pecas.mjs';
import {NOISE,comum,seeded,clamp,damp} from './ruido.mjs';
const {TAU,V,luz}=kit,el=(tag,classe,texto)=>{const n=document.createElement(tag);if(classe)n.className=classe;if(texto!==undefined)n.textContent=texto;return n;};
const mola=k=>{k=clamp(k);return k===0||k===1?k:1-Math.pow(2,-9*k)*Math.cos(k*10.2);},suave=k=>{k=clamp(k);return k*k*(3-2*k);};

// -- tentaculos: um tubo so, curvado na placa, repetido para cada braco ------------------------------
const BRACO_V=`attribute vec2 aTubo;attribute vec2 iPonta;attribute vec4 iTipo;uniform vec3 uDe,uAlvo;uniform vec2 uMeio;uniform float uTime,uCresce,uNucleo,uTenso,uFino;varying vec3 vN,vV;varying float vS,vG,vF;
vec3 curva(float s,vec3 A,vec3 B,vec3 C,vec3 D){float k=1.-s;return k*k*k*A+3.*k*k*s*C+3.*k*s*s*D+s*s*s*B;}
vec3 onde(float s,vec3 A,vec3 B,vec3 C,vec3 D,vec3 l){float m=sin(s*3.14159);return curva(s,A,B,C,D)+(l*sin(s*8.+iTipo.y*9.+uTime*2.1)+vec3(0.,0.,1.)*cos(s*6.-uTime*1.7+iTipo.y*5.))*m*(.045+.05*iTipo.w)*(1.-uTenso*.8);}
void main(){vec3 B=uAlvo+vec3(iPonta*uMeio,mix(.05,-.10,iTipo.w));vec3 rumo=normalize(vec3(B.xy-uDe.xy,.001));float gi=(iTipo.y-.5)*1.5;vec3 saida=vec3(rumo.x*cos(gi)-rumo.y*sin(gi),rumo.x*sin(gi)+rumo.y*cos(gi),mix(.35,-.25,iTipo.w));vec3 A=uDe+normalize(saida)*uNucleo;vec3 d=B-A;float c=length(d);vec3 l=normalize(vec3(-d.y,d.x,.0001));
  vec3 C=A+normalize(saida)*c*.34+l*iTipo.z*c*.30,D=B-vec3(iPonta*.5,mix(-.9,.6,iTipo.w))*c*.20+l*iTipo.z*c*.16;float s=aTubo.x*uCresce;vec3 p=onde(s,A,B,C,D,l),q=onde(min(1.,s+.012),A,B,C,D,l)-onde(max(0.,s-.012),A,B,C,D,l);vec3 T=normalize(q+vec3(1e-5)),n1=normalize(cross(T,vec3(.08,.12,1.))),n2=cross(T,n1);
  float a=aTubo.y*6.28318;vec3 r=n1*cos(a)+n2*sin(a);float elo=abs(fract(s*30.)-.5)*2.,grosso=1.-iTipo.w,raio=uFino*iTipo.x*mix(1.25,.55,s)*mix(1.,.80+.24*smoothstep(.12,.34,elo),grosso)*smoothstep(0.,.05,uCresce+.001-s*.999)*(1.+.25*sin(s*20.-uTime*5.)*iTipo.w);raio*=mix(1.,1.9,smoothstep(.90,1.,aTubo.x)*iTipo.w);
  p+=r*raio;vec4 mv=viewMatrix*vec4(p,1.);vN=mat3(viewMatrix)*r;vV=-mv.xyz;vS=s;vG=grosso;vF=iTipo.y;gl_Position=projectionMatrix*mv;}`;
const BRACO_F=`uniform vec3 uTone,uHot,uCorpo;uniform float uTime,uAlive,uSentido,uTenso;varying vec3 vN,vV;varying float vS,vG,vF;void main(){vec3 n=normalize(vN),v=normalize(vV);float d=clamp(dot(n,v),0.,1.),f=pow(1.-d,2.4),l=.5+.5*dot(n,normalize(vec3(-.4,.8,.5))),s=pow(max(0.,dot(reflect(-v,n),normalize(vec3(.3,.75,.6)))),42.),s2=pow(max(0.,dot(reflect(-v,n),normalize(vec3(-.7,.2,.5)))),14.);
  float elo=abs(fract(vS*30.)-.5)*2.,vao=smoothstep(.30,.10,elo)*vG,corre=pow(fract(vS*1.4-uTime*.85*uSentido+vF),7.);vec3 c=uCorpo*(.30+.9*l)+uTone*f*(.55+.35*(1.-vG))+vec3(1.)*s*.75+mix(uTone,vec3(1.),.25)*s2*.16;c+=mix(uTone,uHot,.35)*(vao*(.30+corre*3.2+uTenso*.4)+(1.-vG)*corre*.9);gl_FragColor=vec4(c*uAlive,1.);}`;
// A pele da noticia: bolha que se abre em placa, com a borda viva.
const PELE_V=`varying vec2 vP;uniform vec2 uMeio;void main(){vP=position.xy*(uMeio+.30);vec4 mv=modelViewMatrix*vec4(vP,0.,1.);gl_Position=projectionMatrix*mv;}`;
const PELE_F=`uniform vec3 uTone,uHot,uCorpo,uFundo,uPeleMundo;uniform vec2 uMeio;uniform float uTime,uAlive,uTenso,uSemente;varying vec2 vP;${NOISE}
float caixa(vec2 p,vec2 b,float r){vec2 q=abs(p)-b+r;return length(max(q,0.))+min(max(q.x,q.y),0.)-r;}
float massa(vec2 p){float a=sin(p.x*3.1+uTime*.9+uSemente)+sin(p.y*4.3-uTime*.7+uSemente*2.)+sin((p.x-p.y)*5.2+uTime*1.3)*.6+sin((p.x+p.y)*9.1-uTime*1.9+uSemente)*.28;return a*.26;}
void main(){float n=.5+massa(vP)*.55,g=fbm3(vec3(vP*3.4,-uTime*.4+uSemente));float r=min(.20,min(uMeio.x,uMeio.y)*.95),d=caixa(vP,uMeio,r)-massa(vP)*(.060+.075*uTenso)-(g-.42)*.055-.02,w=fwidth(d);if(d>w)discard;float borda=-d;
#ifdef MUNDO
  gl_FragColor=vec4(mix(uFundo,uPeleMundo,smoothstep(.16,.03,borda)),1.);return;
#endif
  // Cordao liquido na borda: volume, brilho molhado e um fio de energia correndo por dentro.
  float k=clamp(borda/.115,0.,1.),volume=sqrt(max(0.,1.-pow(k*2.-1.,2.)))*step(borda,.115),lado=vP.y/max(.2,uMeio.y)*.5+.5,luzM=pow(clamp(volume*(.35+.65*lado),0.,1.),3.),molha=exp(-pow((k-.34-.12*sin(vP.x*6.+uTime))*7.,2.))*smoothstep(.25,.9,n)*step(borda,.115),fio=exp(-pow((borda-.118)*95.,2.)),corre=pow(fract(atan(vP.y/max(.1,uMeio.y),vP.x/max(.1,uMeio.x))/6.2832*2.-uTime*.22+uSemente),6.),fora=smoothstep(.016,.0,borda);
  vec3 c=vec3(0.);c+=uTone*(volume*.045+luzM*.20+fora*.42)+vec3(1.)*molha*.50*lado+mix(uTone,uHot,.35)*fio*(.40+corre*2.4)+uTone*smoothstep(.34,.115,borda)*step(.115,borda)*.050;gl_FragColor=vec4(c*uAlive,1.);}`;
const ANEL_F=`uniform vec3 uTone,uHot;uniform float uTime,uAlive,uN,uFeito;varying vec2 vUv;void main(){vec2 p=vUv*2.-1.;float r=length(p),a=fract(.25-atan(p.y,p.x)/6.28318+1.),w=fwidth(r);if(r>1.)discard;float seg=fract(a*uN),vao=smoothstep(.0,.03,seg)*smoothstep(1.,.97,seg),trilho=smoothstep(.012+w,0.,abs(r-.94))*vao,on=step(a*uN,uFeito),ponta=exp(-pow((a*uN-uFeito)*3.,2.))*step(.001,uFeito);
  float o=trilho*(.16+on*.95)+trilho*ponta*1.3+smoothstep(.030,0.,abs(r-.94))*on*vao*.22+step(.5,fract(a*180.))*step(abs(r-.885),.010)*.16;gl_FragColor=vec4(mix(uTone,uHot,ponta*.6)*o*uAlive,1.);}`;
const PLANO=`varying vec2 vUv;void main(){vUv=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`;

function tubo(){const L=54,R=10,a=[],q=[];for(let i=0;i<=L;i++)for(let j=0;j<=R;j++)a.push(i/L,j/R);for(let i=0;i<L;i++)for(let j=0;j<R;j++){const p=i*(R+1)+j;q.push(p,p+1,p+R+1,p+1,p+R+2,p+R+1);}return {a:new Float32Array(a),q};}
const molde=tubo();
// Cinco bracos grossos seguram os cantos; fios finos completam a teia.
function bracos(seed,n=5,fios=10){
  const r=seeded(seed*17+3),p=[],t=[],cantos=[[-.98,.80],[-.98,-.78],[-.25,1.04],[-.10,-1.05],[.72,1.02],[.80,-1.0],[1.02,.1]];
  for(let i=0;i<n;i++){const [x,y]=cantos[i];p.push(x,y);t.push(.050+r()*.014,r(),(i%2?-1:1)*(.45+r()*.55),0);}
  for(let i=0;i<fios;i++){const a=r()*TAU,b=Math.cos(a),c=Math.sin(a),m=1/Math.max(Math.abs(b),Math.abs(c));p.push(b*m*(.9+r()*.12),c*m*(.9+r()*.12));t.push(.008+r()*.009,r(),(r()-.5)*2.2,1);}
  const g=new THREE.InstancedBufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(new Float32Array(molde.a.length/2*3),3));g.setAttribute('aTubo',new THREE.BufferAttribute(molde.a,2));g.setIndex(molde.q);g.setAttribute('iPonta',new THREE.InstancedBufferAttribute(new Float32Array(p),2));g.setAttribute('iTipo',new THREE.InstancedBufferAttribute(new Float32Array(t),4));g.instanceCount=n+fios;return {g,garras:Array.from({length:n},(_,i)=>[p[i*2],p[i*2+1]])};
}
const garraG=(()=>{const pts=[];for(let i=0;i<=8;i++){const k=i/8;pts.push(new THREE.Vector3(.015+.10*Math.sin(k*2.0),.02+k*.17,.07*Math.sin(k*2.6)));}const g=new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts),10,.019,7,false),p=g.attributes.position;for(let i=0;i<p.count;i++){const k=Math.floor(i/8)/10,c=pts[Math.min(8,Math.round(k*8))],m=1-.75*k;p.setXYZ(i,c.x+(p.getX(i)-c.x)*m,c.y+(p.getY(i)-c.y)*m,c.z+(p.getZ(i)-c.z)*m);}g.computeVertexNormals();return g;})();
const GARRA_V=`varying vec3 vN,vV;varying float vS,vG,vF;void main(){vec4 mv=modelViewMatrix*instanceMatrix*vec4(position,1.);vN=normalMatrix*mat3(instanceMatrix)*normal;vV=-mv.xyz;vS=.016;vG=.6;vF=0.;gl_Position=projectionMatrix*mv;}`;

// -- uma noticia presa ao simbionte ----------------------------------------------------------------------
class Simbionte{
  constructor(dia,item,n){
    this.dia=dia;this.item=item;this.n=n;this.t=0;this.modo='sai';this.k=0;this.cresce=0;this.abre=0;this.meio=[.1,.1];this.pos=null;this.vel=[0,0];
    const u=this.u={...comum,uTone:{value:new THREE.Color()},uHot:{value:new THREE.Color()},uCorpo:{value:new THREE.Color('#04070b')},uFundo:{value:new THREE.Color('#05090e')},uTime:{value:n*7},uDe:{value:V()},uAlvo:{value:V()},uMeio:{value:new THREE.Vector2(.1,.1)},uCresce:{value:0},uNucleo:{value:.9},uTenso:{value:1},uSentido:{value:1},uAlive:{value:1},uSemente:{value:n*3.3},uFino:{value:1},uMetal:{value:new THREE.Color()},uPeleMundo:{value:new THREE.Color()}};
    const {g,garras}=bracos(n+1);this.g=g;this.pontas=garras;const corpo={side:THREE.DoubleSide,depthWrite:true,depthTest:true};this.mats=[new THREE.ShaderMaterial({uniforms:u,vertexShader:BRACO_V,fragmentShader:BRACO_F,...corpo}),new THREE.ShaderMaterial({uniforms:u,vertexShader:PELE_V,fragmentShader:PELE_F,...corpo}),new THREE.ShaderMaterial({uniforms:u,vertexShader:GARRA_V,fragmentShader:BRACO_F,...corpo})];
    this.braco=new THREE.Mesh(g,this.mats[0]);this.pele=new THREE.Mesh(dia.placa,this.mats[1]);
    // O mesmo corpo, opaco, na camada do mundo: o que esta atras dele some de verdade.
    const fundo={uniforms:u,side:THREE.DoubleSide,transparent:true,depthTest:false,depthWrite:false};this.mats.push(new THREE.ShaderMaterial({...fundo,vertexShader:BRACO_V,fragmentShader:'uniform vec3 uMetal;varying vec3 vN,vV;varying float vG;void main(){if(vG<.5)discard;float l=.5+.5*dot(normalize(vN),normalize(vec3(-.4,.8,.5)));gl_FragColor=vec4(uMetal*(.35+l),1.);}'}),new THREE.ShaderMaterial({...fundo,vertexShader:PELE_V,fragmentShader:'#define MUNDO\n'+PELE_F}));this.costas=new THREE.Group();this.bracoM=new THREE.Mesh(g,this.mats[3]);this.peleM=new THREE.Mesh(dia.placa,this.mats[4]);this.costas.add(this.bracoM,this.peleM);for(const o of this.costas.children){o.frustumCulled=false;}this.peleM.renderOrder=900;this.bracoM.renderOrder=901;dia.palco.world?.scene.add(this.costas);
    this.garra=new THREE.InstancedMesh(garraG,this.mats[2],garras.length*3);this.garra.instanceMatrix.setUsage(THREE.DynamicDrawUsage);this.raiz=new THREE.Group();this.raiz.add(this.braco,this.pele,this.garra);for(const o of this.raiz.children)o.frustumCulled=false;this.braco.renderOrder=7;this.pele.renderOrder=8;this.garra.renderOrder=9;dia.palco.scene.add(this.raiz);
    const d=this.dom=el('article','noticia');if(item.imagem){const f=el('figure'),i=el('img');i.src=item.imagem;i.alt='';f.append(i);d.append(f);}const c=el('div','miolo'),p=el('p');c.append(el('h2','',item.titulo));
    // Cada palavra acende quando e dita.
    this.palavras=String(item.resumo||'').split(/\s+/).filter(Boolean).map(w=>{const s=el('span','',w+' ');p.append(s);return s;});this.pesos=[];let soma=0;const total=Math.max(1,(item.resumo||'').length+(item.inicio||0));soma=item.inicio||0;for(const s of this.palavras){this.pesos.push(soma/total);soma+=s.textContent.length;}
    if(this.palavras.length)c.append(p);const r=el('footer');r.append(el('span','',item.fonte||''),el('b','',`${n+1}`));c.append(r);d.append(c);const q=el('div','capsula');if(item.imagem){const i=el('img');i.src=item.imagem;i.alt='';q.append(i);}else q.append(el('b','',`${n+1}`));d.append(q);dia.dom.append(d);d.dataset.foto=item.imagem?'sim':'';
  }
  // Para onde vai agora: aberta em destaque, pequena em orbita ou de volta ao nucleo.
  destino(){
    const d=this.dia,c=d.centro,e=d.escala;if(this.modo==='volta')return {x:c.x,y:c.y,w:.03,h:.03};
    if(this.modo==='guarda'){const a=d.orbita(this.lugar,d.guardadas),R=1.66*d.rig.scale;return {x:c.x+Math.cos(a)*R*1.12,y:c.y+Math.sin(a)*R+Math.sin(this.t*1.1+this.n)*.03,w:.19*e,h:.19*e};}
    const [x,y,w,h]=d.palcoNoticia();return {x,y:y+Math.sin(this.t*.9)*.018,w,h};
  }
  step(dt,tones,time){
    this.t+=dt;const u=this.u,d=this.dia,q=d.centro,a=this.destino(),primeiro=!this.pos;if(primeiro)this.pos=[q.x,q.y];u.uTime.value+=dt;u.uTone.value.copy(tones.a);u.uHot.value.copy(tones.c);u.uCorpo.value.copy(d.corpo);u.uFundo.value.copy(d.fundo);u.uMetal.value.copy(d.metal);u.uPeleMundo.value.copy(d.metal);u.uNucleo.value=.86*d.rig.scale;
    const reduz=d.reduzido,t=this.t;let cresce,abre,puxa;
    if(this.modo==='sai'){cresce=suave(t/.42);puxa=reduz?suave(t/.3):mola((t-.16)/1.05);abre=suave((t-.34)/.52);u.uTenso.value=damp(u.uTenso.value,t<.9?1:0,5,dt);u.uSentido.value=1;this.pos[0]=q.x+(a.x-q.x)*puxa;this.pos[1]=q.y+(a.y-q.y)*puxa;}
    else if(this.modo==='volta'){const k=clamp((t-this.espera)/.62),e=k*k*k;if(!this.saiu)this.saiu=[...this.pos];cresce=1;puxa=1-e;abre=1;u.uTenso.value=1;u.uSentido.value=-1;const recua=Math.sin(clamp((t-this.espera+.16)/.22)*Math.PI)*.10*(t<this.espera+.1?1:0);this.pos[0]=this.saiu[0]+(q.x-this.saiu[0])*(e-recua);this.pos[1]=this.saiu[1]+(q.y-this.saiu[1])*(e-recua);this.some=k>=1;}
    else{cresce=1;abre=1;u.uTenso.value=damp(u.uTenso.value,.15,3,dt);u.uSentido.value=1;const f=reduz?14:7.5;this.pos[0]=damp(this.pos[0],a.x,f,dt);this.pos[1]=damp(this.pos[1],a.y,f,dt);}
    u.uCresce.value=Math.max(.02,cresce);const e0=.09,vai=this.modo==='volta'?[this.saiuMeio?.[0]??this.meio[0],this.saiuMeio?.[1]??this.meio[1]]:[a.w,a.h];if(this.modo==='volta'&&!this.saiuMeio)this.saiuMeio=[...this.meio];
    if(this.modo==='volta'){const k=clamp((t-this.espera)/.62);this.meio=[vai[0]*(1-k*k)+.02,vai[1]*(1-k*k)+.02];}else if(this.modo==='sai'){this.meio=[e0+(a.w-e0)*abre,e0+(a.h-e0)*abre*abre];}else{this.meio[0]=damp(this.meio[0],a.w,8,dt);this.meio[1]=damp(this.meio[1],a.h,8,dt);}
    u.uMeio.value.set(...this.meio);u.uAlvo.value.set(this.pos[0],this.pos[1],d.Z);u.uDe.value.copy(q);this.pele.position.set(this.pos[0],this.pos[1],d.Z);this.peleM.position.copy(this.pele.position);this.g.instanceCount=this.modo==='guarda'||this.pequena?2:15;if(this.modo==='guarda')this.pequena=true;u.uFino.value=damp(u.uFino.value,this.pequena?.42:1,5,dt);
    // Garras fechando na borda.
    const M=new THREE.Matrix4(),Q=new THREE.Quaternion(),E=new THREE.Euler(),S=V(),fecha=.75+.25*Math.sin(t*2)*(1-u.uTenso.value)+u.uTenso.value*.35;let i=0;const mostra=cresce>.96&&this.modo!=='guarda'?clamp((cresce-.96)*25):0,tam=mostra*clamp(Math.min(...this.meio)*2.4,.2,1.15);
    for(const [x,y] of this.pontas){const px=this.pos[0]+x*this.meio[0],py=this.pos[1]+y*this.meio[1],ang=Math.atan2(-y*this.meio[1],-x*this.meio[0])-Math.PI/2;for(let k=0;k<3;k++){Q.setFromEuler(E.set(-.55*fecha,0,ang+(k-1)*.62));M.compose(V(px,py,d.Z+.05),Q,S.set(tam*(k===2?-1:1),tam,tam));this.garra.setMatrixAt(i++,M);}}this.garra.instanceMatrix.needsUpdate=true;
    // O texto anda exatamente com a pele.
    const s=d.tela(this.pos[0],this.pos[1]),w=this.meio[0]*2*s.k,h=this.meio[1]*2*s.k,alvo=d.palcoNoticia(),W=alvo[2]*2*s.k,H=alvo[3]*2*s.k,z=Math.min(w/W,h/H);this.dom.style.width=W+'px';this.dom.style.height=H+'px';this.dom.style.fontSize=Math.min(W/33,H/15.5,26).toFixed(2)+'px';this.ajustar(W,H);this.dom.style.transform=`translate(${(s.x-W/2).toFixed(1)}px,${(s.y-H/2).toFixed(1)}px) scale(${Math.max(.02,z).toFixed(4)})`;
    const lendo=this.modo==='sai'&&abre>.55;this.dom.dataset.on=lendo?'sim':'';this.dom.dataset.modo=this.modo;this.dom.style.setProperty('--z',(1/Math.max(.05,z)).toFixed(3));
    if(this.dur&&lendo){const k=(performance.now()/1000-this.desde)/this.dur;this.palavras.forEach((n,j)=>{const on=k>=this.pesos[j];if(on!==n.dita){n.dita=on;n.classList.toggle('dita',on);}});}
  }
  // Titulo longo diminui a letra ate tudo caber; nunca corta uma linha ao meio.
  ajustar(W,H){const chave=Math.round(W)+'x'+Math.round(H);if(chave===this.medida){this.dom.style.fontSize=this.letra;return;}this.medida=chave;let f=parseFloat(this.dom.style.fontSize);const m=this.dom.querySelector('.miolo');for(let i=0;i<9&&m.scrollHeight>m.clientHeight+1;i++){f*=.94;this.dom.style.fontSize=f.toFixed(2)+'px';}this.letra=f.toFixed(2)+'px';}
  dispose(){this.dia.palco.scene.remove(this.raiz);this.costas.removeFromParent();this.g.dispose();for(const m of this.mats)m.dispose();this.garra.dispose();this.dom.remove();}
}

export class Dia{
  constructor(palco,host){
    this.palco=palco;this.rig=palco.rig;this.Z=.95;this.dom=el('section','dia');host.append(this.dom);this.placa=new THREE.PlaneGeometry(2,2);this.noticias=[];this.fontes=new Map();this.ativo=false;this.centro=V();this.corpo=new THREE.Color();this.fundo=new THREE.Color();this.metal=new THREE.Color();this.escala=1;this.etapa='';
    this.frase=el('p','dia-frase');this.trilha=el('div','dia-trilha');this.dom.append(this.frase,this.trilha);this.caps=new Fixos(palco,host,{sempre:true});this.caps.dom.classList.add('capitulos');palco.hooks.push(dt=>this.step(dt));
    this.au={...comum,uTone:{value:new THREE.Color()},uHot:{value:new THREE.Color()},uTime:{value:0},uAlive:{value:0},uN:{value:5},uFeito:{value:0}};this.anel=new THREE.Mesh(this.placa,new THREE.ShaderMaterial({uniforms:this.au,vertexShader:PLANO,fragmentShader:ANEL_F,...luz,side:THREE.DoubleSide}));this.anel.visible=false;this.anel.frustumCulled=false;palco.scene.add(this.anel);
  }
  get reduzido(){return this.palco.state.motion==='reduced';}
  get guardadas(){return this.noticias.filter(n=>n.modo==='guarda').length;}
  orbita(i,n){const meio=Math.PI*1.03,leque=Math.min(1.9,.52*Math.max(1,n-1));return meio+leque/2-(n>1?i/(n-1):.5)*leque;}
  // Ponto do mundo para a tela, no plano das noticias.
  tela(x,y,z=this.Z){const c=this.palco.camera,p=V(x,y,z).project(c),k=innerHeight/(2*Math.tan(c.fov*Math.PI/360)*(c.position.z-this.Z));return {x:(p.x*.5+.5)*innerWidth,y:(.5-p.y*.5)*innerHeight,k};}
  quadro(){const c=this.palco.camera,h=Math.tan(c.fov*Math.PI/360)*(c.position.z-this.Z);return [h*innerWidth/innerHeight,h];}
  palcoNoticia(){const [w,h]=this.quadro(),largo=innerWidth/innerHeight>1.15;return largo?[w*.34,h*.06,Math.min(w*.50,1.62*1.28),Math.min(h*.56,1.2)]:[0,-h*.42,w*.86,h*.40];}
  // -- comandos ------------------------------------------------------------------------------------
  preparar(){return this.palco.preparar?Promise.resolve(this.aquecido??=(async()=>{const s=new Simbionte(this,{titulo:'',resumo:''},0);await this.palco.preparar(s.raiz,this.anel).catch(()=>{});s.dispose();})()):null;}
  comecar({fontes=[],frase=''}={}){
    this.sumir(true);this.ativo=true;this.etapa='fontes';this.palco.reposicionar?.();this.dizer(frase);const n=fontes.length;this.au.uN.value=Math.max(1,n);this.au.uFeito.value=0;this.feitas=0;
    fontes.forEach((f,i)=>{const u={...comum,uTone:{value:new THREE.Color()},uHot:{value:new THREE.Color()},uTime:{value:i*3},uBuild:{value:0},uAlive:{value:1},uPulse:{value:0},uFail:{value:0}},m=new THREE.Mesh(geometry(f.icone||'sparkles'),new THREE.ShaderMaterial({uniforms:u,vertexShader:ICON_VERTEX,fragmentShader:ICON_FRAGMENT,...luz})),b=beam('#fff',i+3);b.uniforms.uAlive.value=0;const g=new THREE.Group();g.add(m);m.frustumCulled=false;this.palco.scene.add(g,b.mesh);const r=el('span','dia-fonte',f.nome);this.dom.append(r);this.fontes.set(f.id,{g,m,u,b,r,i,n,estado:'indo',t:-i*.10,k:0});});
  }
  fonte(id,estado){const f=this.fontes.get(id);if(!f||f.estado===estado)return;f.estado=estado;f.u.uPulse.value=1.4;f.r.dataset.estado=estado;this.feitas=[...this.fontes.values()].filter(x=>x.estado!=='indo').length;if(estado==='ok'){this.palco.holo?.pulse(f.g.position.x*.4,f.g.position.y*.4,.6);}}
  absorver(){if(this.etapa!=='fontes')return;this.etapa='absorve';this.abs=0;this.dizer('');}
  dizer(texto){const f=this.frase;if(f.textContent===texto)return;f.dataset.on='';setTimeout(()=>{f.textContent=texto||'';f.dataset.on=texto?'sim':'';},texto?180:0);}
  passos(n,atual,dur){const t=this.trilha;if(t.children.length!==n){t.replaceChildren(...Array.from({length:n},()=>{const s=el('i');s.append(el('u'));return s;}));}[...t.children].forEach((s,i)=>{s.dataset.q=i<atual?'foi':i===atual?'agora':'';const u=s.firstChild;u.getAnimations?.().forEach(a=>a.cancel());if(i===atual&&dur)u.animate([{transform:'scaleX(0)'},{transform:'scaleX(1)'}],{duration:dur*1000,fill:'forwards'});});t.dataset.on=n>1?'sim':'';}
  // Um assunto: a peca dele nasce ao lado, grande, e vai embora quando a fala acaba.
  capitulo(item,{n=1,total=1,dur=6}={}){if(this.etapa==='fontes')this.absorver();this.ativo=true;this.etapa='capitulo';this.palco.reposicionar?.();const largo=innerWidth/innerHeight>1.15;this.caps.set([{...item,id:'dia-'+item.tipo,caixa:largo?[.49,.25,.45,.48]:[.06,.54,.88,.38]}]);this.passos(total,n-1,dur);}
  noticia(item,{n=1,total=1,dur=7,atraso=0}={}){
    if(this.etapa==='fontes')this.absorver();this.ativo=true;this.etapa='noticias';this.palco.reposicionar?.();this.caps.set([]);for(const x of this.noticias)if(x.modo==='sai'){x.modo='guarda';x.t=0;x.lugar=this.guardadas-1;}
    const s=new Simbionte(this,item,this.noticias.length);s.dur=Math.max(1,dur);s.desde=performance.now()/1000+atraso;this.noticias.push(s);this.passos(total,n-1,dur+atraso);this.palco.holo?.pulse(.9,.1,.7);this.rig.flash=Math.max(this.rig.flash,.03);if(this.palco.holo)this.palco.holo.glitch=Math.max(this.palco.holo.glitch||0,.35);this.palco.acordar?.();
  }
  // Puxa tudo de volta para dentro, uma a uma, e o nucleo engole.
  recolher(){this.caps.set([]);this.passos(0,0);this.dizer('');if(this.etapa==='fontes')this.absorver();let i=0;for(const n of this.noticias)if(n.modo!=='volta'){n.modo='volta';n.t=0;n.espera=.08+.15*i++;}this.etapa='fim';this.fim=i?.9+.15*i:.5;if(!i)this.palco.reposicionar?.();return this.fim;}
  sumir(ja=false){for(const n of this.noticias)n.dispose();this.noticias=[];for(const f of this.fontes.values())this.tirar(f);this.fontes.clear();this.caps.set([]);this.passos(0,0);this.frase.textContent='';this.frase.dataset.on='';this.etapa='';this.ativo=false;if(!ja)this.palco.reposicionar?.();}
  tirar(f){this.palco.scene.remove(f.g,f.b.mesh);f.m.material.dispose();f.b.mesh.geometry.dispose();f.b.mesh.material.dispose();f.r.remove();}
  step(dt){
    const p=this.palco,tones=p.toned||p.tint;if(!tones||!p.holo)return;this.anel.visible=this.au.uAlive.value>.004;if(!this.ativo&&!this.noticias.length&&!this.fontes.size&&!this.anel.visible)return;this.centro.copy(p.holo.root.position);this.centro.z=.35;this.escala=clamp(innerWidth/innerHeight/1.7,.6,1.1);const claro=p.theme?.tone==='light';this.fundo.set(p.theme?.colors?.bg||'#05090e').multiplyScalar(claro?1:.55);this.corpo.set(claro?'#0a0e16':'#020406').lerp(tones.a,claro?.05:.03);this.metal.set(claro?'#343c4c':'#010203').lerp(tones.a,claro?.12:.02);
    const a=this.au,quer=this.etapa==='fontes'?1:0;a.uTime.value+=dt;a.uTone.value.copy(tones.a);a.uHot.value.copy(tones.c);a.uAlive.value=damp(a.uAlive.value,quer,3.4,dt);a.uFeito.value=damp(a.uFeito.value,this.feitas||0,3.2,dt);const R=1.86*this.rig.scale;this.anel.position.copy(p.holo.root.position);this.anel.scale.setScalar(R*(1+(1-a.uAlive.value)*.25));
    if(this.etapa!=='fontes'&&this.fontes.size)this.abs=(this.abs||0)+dt;
    for(const [id,f] of this.fontes){f.t+=dt;const indo=this.etapa==='fontes',k=suave(f.t/.7),ang=Math.PI/2-(f.i+.5)/f.n*TAU,RR=R*1.27,cai=indo?0:Math.pow(clamp(((this.abs||0)-f.i*.05)/.55),3);f.k=k*(1-cai);const x=p.holo.root.position.x+Math.cos(ang)*RR*f.k*1.12,y=p.holo.root.position.y+Math.sin(ang)*RR*f.k*.86+Math.sin(f.t*1.2+f.i)*.03*f.k;f.g.position.set(x,y,.5);f.g.rotation.y=Math.sin(f.t*.8+f.i)*.35;f.m.scale.setScalar(Math.max(.001,.155*this.escala*f.k*(1+.12*f.u.uPulse.value)));
      f.u.uTime.value+=dt;f.u.uBuild.value=clamp(f.t/.9);f.u.uPulse.value=damp(f.u.uPulse.value,0,2.6,dt);f.u.uTone.value.copy(f.estado==='falhou'?p.quente||tones.b:tones.a);f.u.uHot.value.copy(tones.c);f.u.uAlive.value=f.estado==='indo'?.62+.28*Math.sin(f.t*4):f.estado==='falhou'?.35:1.15;
      const b=f.b.uniforms;b.uFrom.value.copy(f.estado==='ok'?f.g.position:p.holo.root.position);b.uTo.value.copy(f.estado==='ok'?p.holo.root.position:f.g.position);b.uTime.value+=dt;b.uBuild.value=clamp(f.t/.6);b.uFlow.value=f.estado==='ok'?1.1:1.8;b.uTone.value.copy(tones.a);b.uAlive.value=damp(b.uAlive.value,indo?(f.estado==='ok'?.55:f.estado==='falhou'?.08:.38):0,4,dt);
      const s=this.tela(x,y-.30*this.escala,.5);f.r.style.transform=`translate(-50%,-50%) translate(${s.x.toFixed(1)}px,${s.y.toFixed(1)}px)`;f.r.dataset.on=indo&&k>.6?'sim':'';if(cai>=1){p.holo.pulse(0,0,.6);this.tirar(f);this.fontes.delete(id);}}
    if(this.noticias.length){let g=0;for(const n of this.noticias)if(n.modo==='guarda')n.lugar=g++;for(const n of this.noticias)n.step(dt,tones);this.noticias=this.noticias.filter(n=>{if(!n.some)return true;n.dispose();p.holo.pulse(0,.2,.7);this.rig.flash=Math.max(this.rig.flash,.035);if(p.world)p.world.beat=0;return false;});}
    if(this.etapa==='fim'){this.fim-=dt;if(this.fim<=0&&!this.noticias.length){this.rig.shock=0;p.holo.pulse(0,0,.8);this.sumir();}}
  }
}
