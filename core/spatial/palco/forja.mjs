// Modo Forja. O holograma sobrecarrega, racha, explode e o mundo vira espaco. Ali so fica a voz do
// Jarvis, e o que a pessoa pediu se constroi na frente dela: primeiro a planta em luz, depois a
// estrutura, depois cada bloco no lugar, ainda em brasa. Pronta, a obra se abre e mostra o resultado.
// Na saida tudo volta pelo mesmo caminho: os estilhacos refazem o holograma.
import * as THREE from 'three';
import {NOISE,comum,clamp,damp,ease,seeded} from './ruido.mjs';
import {avisar} from './entrada.mjs';
import {som} from './som.mjs';
import {ICONES} from './dados.mjs';

const soma={transparent:true,depthWrite:false,blending:THREE.AdditiveBlending},TAU=Math.PI*2;
const COLS=30,LINS=18,CEL=.17,LARG=COLS*CEL,ALT=LINS*CEL;
const QUENTE=`vec3 brasa(float k){return mix(vec3(1.,.16,.02),mix(vec3(1.,.55,.14),vec3(1.,.95,.82),smoothstep(.55,1.,k)),smoothstep(.05,.6,k))*k;}`;
// Raios que vazam pelas rachaduras.
export const RAIO_V=`attribute vec4 aS;uniform float uC,uTime;varying float vK,vL;void main(){float a=aS.x*6.28318+uTime*(.10+.25*(aS.y-.5)),c=smoothstep(aS.z*.62,aS.z*.62+.30,uC),L=(.9+3.6*aS.w)*c*(.85+.15*sin(uTime*23.+aS.x*50.)),w=(.03+.11*aS.y)*c;
  vec2 d=vec2(cos(a),sin(a)),n=vec2(-d.y,d.x);vec2 p=d*(.35+position.y*L)+n*position.x*w*(.35+position.y*1.9);vK=position.y;vL=c*(.5+.5*aS.w);gl_Position=projectionMatrix*(modelViewMatrix*vec4(0.,0.,0.,1.)+vec4(p,.1,0.));}`;
export const RAIO_F=`uniform vec3 uCor;varying float vK,vL;void main(){float k=1.-vK;gl_FragColor=vec4(mix(uCor,vec3(1.,.93,.80),k*k)*k*k*vL*1.15,1.);}`;
// Clarao do coracao e aneis de choque, num quadro virado para a camera.
export const CLARAO=`uniform float uC,uB,uTime;uniform vec3 uBase,uTopo;varying vec2 vQ;${NOISE}
void main(){float r=length(vQ),a=atan(vQ.y,vQ.x);float g=exp(-r*r*(11.-5.*uC))*uC*1.15;float c=uB>0.?1.:0.,t=uB;float on=exp(-pow((r-t*4.4)*(13.-5.*t),2.))*(1.-smoothstep(.35,1.,t))*1.0+exp(-pow((r-t*2.7)*11.,2.))*(1.-t)*.45;on*=.65+.55*fbm2(vec2(a*2.2,t*3.));
  float nuvem=exp(-r*(2.1-1.1*t))*(1.-smoothstep(.0,.85,t))*1.15*(.25+1.1*fbm2(vQ*1.9-t*1.6));vec3 q=mix(uBase,uTopo,clamp(exp(-r*3.0)*(1.-t)*.9+g*.30,0.,1.));gl_FragColor=vec4(q*(g+c*(on+nuvem)),1.);}`;
export const QUAD_V=`varying vec2 vQ;void main(){vQ=position.xy;gl_Position=projectionMatrix*(modelViewMatrix*vec4(0.,0.,0.,1.)+vec4(position.xy,0.,0.));}`;
// Estilhacos da casca: 0 no lugar, 1 longe. A volta usa o mesmo caminho ao contrario.
const CACO_V=`attribute vec3 aDir;attribute vec4 aS;uniform float uE,uTime,uJunta,uVer;varying vec3 vN,vV;varying float vCal,vA,vB;
mat3 gira(vec3 a,float g){float s=sin(g),c=cos(g),o=1.-c;return mat3(c+a.x*a.x*o,a.x*a.y*o+a.z*s,a.x*a.z*o-a.y*s,a.y*a.x*o-a.z*s,c+a.y*a.y*o,a.y*a.z*o+a.x*s,a.z*a.x*o+a.y*s,a.z*a.y*o-a.x*s,c+a.z*a.z*o);}
void main(){vec3 n=aDir,u=normalize(cross(n,vec3(.13,1.,.21))),w=cross(n,u);float s=.055+.085*aS.x*aS.x;vec3 p=(u*position.x+w*position.z)*s*(1.+uJunta*.25)+n*position.y*s;vec3 q=u*normal.x+w*normal.z+n*normal.y;
  float v=.55+aS.y*1.5;mat3 r=gira(normalize(aS.xyz-.5+.01),uE*(6.+16.*aS.z)+uTime*.25*uE);p=r*p;q=r*q;
  vec3 c=n*(1.52+uE*v*7.2)+vec3(aS.z-.5,(aS.w-.45)*.8,aS.x-.35)*uE*uE*5.;c+=n*sin(uTime*40.+aS.x*90.)*.05*uJunta;c.y+=sin(uTime*.35+aS.w*9.)*.12*uE;
  vCal=exp(-uE*(1.6+2.2*aS.y));vA=uVer*smoothstep(1.3,.55,uE*(.55+.7*aS.w));vB=length(position.xz);vec4 mv=modelViewMatrix*vec4(p+c,1.);vN=normalMatrix*q;vV=-mv.xyz;gl_Position=projectionMatrix*mv;}`;
const CACO_F=`uniform vec3 uCor,uA;uniform float uE,uJunta;varying vec3 vN,vV;varying float vCal,vA,vB;${QUENTE}
void main(){vec3 n=normalize(vN),v=normalize(vV);float f=pow(1.-abs(dot(n,v)),2.),e=smoothstep(.80,.97,vB);vec3 c=mix(uA,uCor,.35+.65*vCal)*(.035+.35*f+.75*e)+brasa(vCal)*mix(.34+.75*e,.05+.55*e*uJunta,step(.0001,uJunta));gl_FragColor=vec4(c*vA,1.);}`;
const PO_V=`attribute vec3 aDir;attribute vec4 aS;uniform float uE,uTime,uPix,uVer;varying float vCal,vA;${NOISE}
void main(){float v=.35+aS.y*aS.y*2.6,r=1.1*aS.x+uE*v*6.;vec3 p=aDir*r;p+=vec3(snoise(p*.5+aS.w*3.),snoise(p.yzx*.5+7.),snoise(p.zxy*.5+13.))*(.25+1.1*uE);p+=vec3(sin(uTime*.11+aS.x*40.),sin(uTime*.09+aS.z*30.)+.02*uTime*0.,cos(uTime*.10+aS.w*50.))*.35*uE;
  vCal=exp(-uE*(1.2+2.6*aS.z));float pisca=.55+.45*sin(uTime*(1.+3.*aS.w)+aS.x*60.);vA=uVer*mix(1.,.24*pisca*step(.45,aS.z),smoothstep(.35,.95,uE));vec4 mv=modelViewMatrix*vec4(p,1.);gl_Position=projectionMatrix*mv;gl_PointSize=clamp(uPix*(1.+2.4*aS.w*aS.w)*(1.+1.2*vCal)*8.6/max(.6,-mv.z),1.,11.);}`;
const PO_F=`uniform vec3 uCor,uA;varying float vCal,vA;${QUENTE}
void main(){vec2 p=gl_PointCoord*2.-1.;float d=dot(p,p);if(d>1.)discard;gl_FragColor=vec4((brasa(vCal)*.62+mix(uA,uCor,.55)*.55)*vA*(1.-d),1.);}`;
const EST_V=`attribute vec4 aS;uniform float uTime,uPix,uVer;varying vec3 vC;void main(){vec4 mv=modelViewMatrix*vec4(position,1.);gl_Position=projectionMatrix*mv;float b=pow(aS.x,8.);gl_PointSize=uPix*(1.+2.6*b);vC=mix(vec3(.66,.78,1.),vec3(1.,.88,.72),aS.y)*(.10+1.1*b)*(.8+.2*sin(uTime*(.4+aS.z)+aS.w*40.))*uVer;}`;
const EST_F=`varying vec3 vC;void main(){vec2 p=gl_PointCoord*2.-1.;float d=dot(p,p);if(d>1.)discard;gl_FragColor=vec4(vC*(1.-d),1.);}`;
// A obra. aAt: a vez de cada bloco, de 0 a 1; antes dela ele e materia-prima girando em volta.
const BLOCO_V=`attribute vec3 aTo,aEsc,aTom;attribute vec4 aS;attribute float aAt;uniform float uP,uLag,uTime,uAbre,uVer;uniform vec3 uA,uB,uC;varying vec3 vN,vV,vBx,vTom;varying float vCal,vVer;
mat3 gira(vec3 a,float g){float s=sin(g),c=cos(g),o=1.-c;return mat3(c+a.x*a.x*o,a.x*a.y*o+a.z*s,a.x*a.z*o-a.y*s,a.y*a.x*o-a.z*s,c+a.y*a.y*o,a.y*a.z*o+a.x*s,a.z*a.x*o+a.y*s,a.z*a.y*o-a.x*s,c+a.z*a.z*o);}
void main(){float k=clamp((uP-aAt)/.030,0.,1.),q=k-1.,e=1.+2.4*q*q*q+1.4*q*q;float perto=smoothstep(.34,.0,aAt-uP)*step(.0005,uP);
  float g=aS.x*6.28318+uTime*(.10+.16*aS.y),R=3.0+1.5*aS.z;vec3 fora=vec3(cos(g)*R,(aS.w-.5)*3.5+.16*sin(uTime*.6+aS.x*20.),sin(g)*R*.72-.3);
  vec3 p=mix(fora,aTo,e);p.z+=sin(3.14159*k)*(.9+.8*aS.y);p.xy+=vec2(-p.y,p.x)*sin(3.14159*k)*.22;
  float abre=clamp(uAbre*1.9-length(aTo.xy)*.24-.18*aS.x,0.,1.);abre*=abre;p+=vec3(normalize(aTo.xy+1e-3)*(1.2+2.2*aS.y),1.6*aS.z+.4)*abre;
  mat3 r=gira(normalize(aS.zxy-.48),(1.-k)*(uTime*(.5+aS.y)+aS.x*9.)*step(k,.999)+abre*6.*(aS.w-.5));float tam=mix(.58,1.,k)*mix(perto,1.,step(.0001,k))*(1.-abre)*uVer;
  vBx=position*2.;vec3 b=position*aEsc*tam;vec4 mv=modelViewMatrix*vec4(r*b+p,1.);vN=normalMatrix*(r*normal);vV=-mv.xyz;gl_Position=projectionMatrix*mv;vTom=uA*aTom.x+uB*aTom.y+uC*aTom.z;vCal=max(k*smoothstep(uLag-.015,max(uP,uLag-.014),aAt),sin(3.14159*k)*.8);vVer=mix(.45,1.,k)*(1.+abre*1.4);}`;
const BLOCO_F=`uniform float uTime,uErro,uLuzTotal;varying vec3 vN,vV,vBx,vTom;varying float vCal,vVer;${QUENTE}
void main(){vec3 a=abs(vBx);float mx=max(a.x,max(a.y,a.z)),mn=min(a.x,min(a.y,a.z)),me=a.x+a.y+a.z-mx-mn,w=fwidth(me);float borda=smoothstep(.86-w,.94,me);vec3 n=normalize(vN),v=normalize(vV);float dif=max(0.,dot(n,normalize(vec3(-.35,.62,.70)))),f=pow(1.-clamp(dot(n,v),0.,1.),3.),spec=pow(max(0.,dot(reflect(-v,n),normalize(vec3(-.2,.5,.85)))),26.);
  vec3 tom=mix(vTom,vec3(1.,.14,.10),uErro*.7);vec3 c=tom*(.05+.30*dif+.55*f)+tom*borda*.62+vec3(1.)*spec*.28;c+=brasa(clamp(vCal,0.,1.))*(1.25+.9*borda);c+=tom*uLuzTotal;gl_FragColor=vec4(c*vVer,1.);}`;
// Planta: o desenho em luz que aparece antes de qualquer peca.
const PLANTA_V=`attribute float aD;uniform float uD;varying float vD;void main(){vD=aD;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`;
const PLANTA_F=`uniform float uD,uVer;uniform vec3 uA;varying float vD;void main(){float d=uD-vD;if(d<0.)discard;gl_FragColor=vec4((uA*.42+vec3(1.)*exp(-d*55.)*1.6)*uVer,1.);}`;
const CHAO_F=`uniform float uVer,uTime,uVoz;uniform vec3 uA,uCor;varying vec2 vQ;void main(){float r=length(vQ),a=atan(vQ.y,vQ.x)/6.28318+.5,w=fwidth(r);float o=smoothstep(.010+w,.003,abs(r-.92))*.5+smoothstep(.008+w,.002,abs(r-.70))*.28*step(fract(a*3.+uTime*.03),.7)+smoothstep(.035+w,.028,abs(r-.81))*step(.5,fract(a*96.))*.20+exp(-r*r*3.2)*(.10+.5*uVoz);gl_FragColor=vec4(mix(uA,uCor,.35)*o*uVer*step(r,1.),1.);}`;
const PLANO_V='varying vec2 vQ;void main(){vQ=position.xy;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}';
const LASER_V='attribute float aI;uniform vec3 uDe[3],uPara;varying float vY;varying float vX;void main(){vec3 a=uDe[int(aI)],b=uPara;vY=position.y;vX=position.x;vec4 p=modelViewMatrix*vec4(mix(a,b,position.y),1.),q=modelViewMatrix*vec4(b-a,0.);vec2 n=normalize(vec2(-q.y,q.x)+1e-5);p.xy+=n*position.x*.022;gl_Position=projectionMatrix*p;}';
const LASER_F='uniform vec3 uCor;uniform float uVer,uTime;varying float vY,vX;void main(){float k=1.-abs(vX)*2.;gl_FragColor=vec4(mix(uCor,vec3(1.),k*k)*k*(.10+.90*vY*vY)*(.75+.25*sin(vY*60.-uTime*40.))*uVer,1.);}';
const FAISCA_V='attribute vec4 aV;uniform float uPix;varying float vA;void main(){vA=aV.w;vec4 mv=modelViewMatrix*vec4(position,1.);gl_Position=projectionMatrix*mv;gl_PointSize=clamp(uPix*2.5*(.4+vA)*8.6/max(.6,-mv.z),1.,9.);}';
const FAISCA_F=`varying float vA;${QUENTE}void main(){vec2 p=gl_PointCoord*2.-1.;float d=dot(p,p);if(d>1.||vA<=0.)discard;gl_FragColor=vec4(brasa(clamp(vA*1.15,0.,1.))*2.*(1.-d),1.);}`;

// O retrato do resultado, atras dos blocos: aparece inteiro quando eles se abrem.
// O caminho inverso da curva de tom: a imagem sai com as cores dela, sem estourar.
export const DESTOM='vec3 destom(vec3 s){vec3 y=pow(s,vec3(2.2))*.74,a=2.51-2.43*y,b=.03-.59*y;return (sqrt(b*b+.56*a*y)-b)/(2.*a);}';
const FOTO_F=`uniform sampler2D uFoto;uniform float uLuz;varying vec2 vU;${DESTOM}void main(){vec3 c=destom(texture2D(uFoto,vU).rgb);gl_FragColor=vec4(c*(.92+.9*uLuz)+uLuz*vec3(.16,.09,.03),1.);}`;
const FOTO_V='varying vec2 vU;void main(){vU=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}';

const svg=n=>`<svg viewBox="0 0 24 24" aria-hidden="true">${ICONES[n]?.corpo||''}</svg>`,ETAPAS=['Planta','Estrutura','Peças','Conferência'];
const relogio=s=>s<60?`${Math.floor(s)} s`:`${Math.floor(s/60)} min ${String(Math.floor(s%60)).padStart(2,'0')} s`;
// O desenho de cada obra sai do nome do projeto: cabecalho, destaque, cartoes, rodape.
function desenho(semente){
  let h=7;for(const c of String(semente||'obra'))h=Math.imul(h^c.charCodeAt(0),16777619)>>>0;const r=seeded(h||7),vira=r()<.5,n=2+Math.floor(r()*3),celas=new Map(),pecas=[];
  const por=(nome,x0,y0,x1,y1,f)=>{pecas.push({nome,x0,y0,x1,y1});const i=pecas.length-1;for(let y=y0;y<=y1;y++)for(let x=x0;x<=x1;x++){const v=f(x-x0,y-y0,x1-x0,y1-y0);if(v)celas.set(x+y*COLS,{...v,peca:i,ordem:(x-x0+(y-y0)*.7)/(x1-x0+1+(y1-y0+1)*.7)});}};
  const A=[1,0,0],B=[0,1,0],C=[0,0,1],T=[.35,.35,.45],F=[.10,.14,.03],esp=x=>vira?COLS-1-x:x,faixa=(a,b)=>{const p=esp(a),q=esp(b);return [Math.min(p,q),Math.max(p,q)];};
  por('cabecalho',0,0,COLS-1,1,(x,y)=>({tom:y===0&&x>0&&x<3?C:y===0&&x>19&&x%3?T:F,z:y===0&&(x>0&&x<3||x>19&&x%3)?.13:.08}));
  const [a0,a1]=faixa(1,13),[b0,b1]=faixa(16,28);por('texto',a0,3,a1,10,(x,y)=>{const l={1:.92,2:.62,4:.5,5:.44,7:.34}[y];return l&&x/12<l?{tom:y===7?A:y<3?T:F,z:y===7?.20:y<3?.15:.09}:{tom:F,z:.05};});
  const fa=.35+r()*.5,fb=r()*6;por('imagem',b0,3,b1,10,(x,y,w,t)=>{const m=Math.sin(x*fa+fb)*.5+Math.cos(y*.8+fb)*.5;return {tom:x===0||y===0||x===w||y===t?B:m>.15?A:B,z:x===0||y===0||x===w||y===t?.12:.10+.22*Math.max(0,m)};});
  const larg=Math.floor((COLS-2-(n-1))/n);for(let i=0;i<n;i++){const x0=1+i*(larg+1);por('cartao',x0,12,x0+larg-1,16,(x,y,w,t)=>x===0||y===0||x===w||y===t?{tom:B,z:.12}:x<3&&y<3?{tom:i%2?C:A,z:.20}:y===3&&x<w*.8?{tom:T,z:.12}:{tom:F,z:.06});}
  por('rodape',0,17,COLS-1,17,x=>({tom:x%7===3?A:F,z:.07}));for(let y=0;y<LINS;y++)for(let x=0;x<COLS;x++)if(!celas.has(x+y*COLS))celas.set(x+y*COLS,{tom:F,z:.04,peca:-1,ordem:r()});return {celas,pecas,r};
}

export class Forja{
  constructor(palco,host){
    this.palco=palco;this.fase='fora';this.enc=0;this.t=0;this.T=0;this.p=0;this.alvo=0;this.lag=0;this.erro=0;this.abre=0;this.ver=0;this.trabalho=null;this.nome=null;this.vistas=new Set();
    const q=(c,h)=>{const e=document.createElement('div');e.className=c;e.innerHTML=h;host.append(e);return e;},onda='<svg viewBox="-100 -14 200 28" aria-hidden="true"><path/></svg>';
    this.dom=q('forja-diz',onda+'<b></b><span></span>');this.fio=q('forja-voz',onda);this.ondas=[...document.querySelectorAll('.forja-diz path,.forja-voz path')];
    this.quadro=q('forja-moldura','<b></b><p>Diga o que quer mudar</p><i></i><i></i><i></i><i></i>');
    this.painel=q('forja-painel',`<header>${svg('hammer')}<span>Forja</span><time></time></header><b></b><div class="faz"><strong></strong><p></p></div><ol>${ETAPAS.map(e=>`<li><i></i>${e}</li>`).join('')}</ol><ul></ul><p class="dica">${svg('mic')}Peça pela voz. Diga "sair da forja" para voltar.</p>`);
    palco.hooks.push(dt=>this.passo(dt));
  }
  get ativa(){return this.fase!=='fora';}
  construir(){
    if(this.root)return;const r=seeded(91),p=this.palco,T=this.tempo={value:0},pix=this.pix={value:1},A=this.cA={value:new THREE.Color('#58cfff')},B=this.cB={value:new THREE.Color('#2f7dff')},C=this.cC={value:new THREE.Color('#ffa14a')},cor={value:new THREE.Color('#ff8a3d')};
    this.root=new THREE.Group();this.root.visible=false;p.scene.add(this.root);this.u={uC:{value:0},uB:{value:0},uE:{value:0},uVer:{value:0},uJunta:{value:0}};const u=this.u,base={uTime:T,uPix:pix,uA:A,uB:B,uC:C,uCor:cor};
    const inst=(g,n,nomes)=>{const q=new THREE.InstancedBufferGeometry();q.index=g.index;for(const k of ['position','normal'])if(g.attributes[k])q.setAttribute(k,g.attributes[k]);q.instanceCount=n;for(const [k,d,f] of nomes){const a=new Float32Array(n*d);for(let i=0;i<n;i++)f(a,i*d,i);q.setAttribute(k,new THREE.InstancedBufferAttribute(a,d));}return q;};
    const sem=(a,i)=>{for(let k=0;k<4;k++)a[i+k]=r();},dir=(a,i,n)=>{const z=1-2*(n+.5)/340,f=n*2.39996,s=Math.sqrt(Math.max(0,1-z*z));a[i]=Math.cos(f)*s;a[i+1]=z;a[i+2]=Math.sin(f)*s;},livre=(a,i)=>{const v=new THREE.Vector3(r()*2-1,r()*2-1,r()*2-1).normalize();a[i]=v.x;a[i+1]=v.y;a[i+2]=v.z;};
    const fita=new THREE.PlaneGeometry(1,1);fita.translate(0,.5,0);const quad=new THREE.PlaneGeometry(9,9),mesh=(g,v,f,x={},o=soma)=>{const m=new THREE.Mesh(g,new THREE.ShaderMaterial({uniforms:{...comum,...base,...x},vertexShader:v,fragmentShader:f,...o}));m.frustumCulled=false;this.root.add(m);return m;};
    this.raios=mesh(inst(fita,26,[['aS',4,sem]]),RAIO_V,RAIO_F,{uC:u.uC},{...soma,side:THREE.DoubleSide});this.clarao=mesh(quad,QUAD_V,CLARAO,{uC:u.uC,uB:u.uB,uBase:{value:new THREE.Color(1,.30,.05)},uTopo:{value:new THREE.Color(1,.92,.78)}});this.clarao.renderOrder=6;
    this.cacos=mesh(inst(new THREE.CylinderGeometry(1,1,.34,6,1),340,[['aDir',3,dir],['aS',4,sem]]),CACO_V,CACO_F,{uE:u.uE,uVer:u.uVer,uJunta:u.uJunta});
    const pontos=(n,nomes,v,f,x)=>{const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(new Float32Array(n*3),3));for(const [k,d,fn] of nomes){const a=new Float32Array(n*d);for(let i=0;i<n;i++)fn(a,i*d,i);g.setAttribute(k,new THREE.BufferAttribute(a,d));}const m=new THREE.Points(g,new THREE.ShaderMaterial({uniforms:{...comum,...base,...x},vertexShader:v,fragmentShader:f,...soma}));m.frustumCulled=false;this.root.add(m);return m;};
    this.po=pontos(7000,[['aDir',3,livre],['aS',4,sem]],PO_V,PO_F,{uE:u.uE,uVer:u.uVer});this.verCeu={value:0};const ceu=this.ceu=pontos(1500,[['aS',4,sem]],EST_V,EST_F,{uVer:this.verCeu}),q=ceu.geometry.attributes.position.array;for(let i=0;i<1500;i++){const v=new THREE.Vector3(r()*2-1,r()*2-1,r()*2-1).normalize().multiplyScalar(55);q.set([v.x,v.y,v.z],i*3);}
    // Arcos eletricos em volta da casca.
    const ng=10*24*2;this.arco=new THREE.LineSegments(new THREE.BufferGeometry().setAttribute('position',new THREE.BufferAttribute(new Float32Array(ng*3),3)),new THREE.LineBasicMaterial({color:'#ffd9a8',...soma}));this.arco.frustumCulled=false;this.root.add(this.arco);
    // Mesa de trabalho: tudo que se constroi mora aqui.
    this.mesa=new THREE.Group();this.root.add(this.mesa);this.uo={uP:{value:0},uLag:{value:0},uAbre:{value:0},uErro:{value:0},uLuzTotal:{value:0},uVer:{value:1}};this.verPlanta={value:0};this.uD={value:0};this.voz={value:0};this.verChao={value:0};
    this.caixa=new THREE.BoxGeometry(1,1,1);this.chao=mesh(new THREE.PlaneGeometry(2,2),PLANO_V,CHAO_F,{uVer:this.verChao,uVoz:this.voz},{...soma,side:THREE.DoubleSide});this.chao.rotation.x=-Math.PI/2;this.chao.scale.setScalar(3.1);this.chao.position.y=-2.12;
    const gl=inst(new THREE.PlaneGeometry(1,1).translate(0,.5,0),3,[['aI',1,(a,i,n)=>{a[i]=n;}]]);this.uDe={value:[new THREE.Vector3(-4.4,2.9,2.4),new THREE.Vector3(4.6,2.7,2.2),new THREE.Vector3(.4,-3.1,3.0)]};this.uPara={value:new THREE.Vector3()};this.verLaser={value:0};this.laser=new THREE.Mesh(gl,new THREE.ShaderMaterial({uniforms:{...base,uDe:this.uDe,uPara:this.uPara,uVer:this.verLaser},vertexShader:LASER_V,fragmentShader:LASER_F,...soma,side:THREE.DoubleSide}));this.laser.frustumCulled=false;this.mesa.add(this.laser);
    const nf=this.nf=420;this.fa=new THREE.BufferGeometry();this.fa.setAttribute('position',new THREE.BufferAttribute(new Float32Array(nf*3),3));this.fa.setAttribute('aV',new THREE.BufferAttribute(new Float32Array(nf*4),4));this.faiscas=new THREE.Points(this.fa,new THREE.ShaderMaterial({uniforms:{...comum,...base},vertexShader:FAISCA_V,fragmentShader:FAISCA_F,...soma}));this.faiscas.frustumCulled=false;this.mesa.add(this.faiscas);this.fi=0;
    this.base=base;
  }
  // Com a cena parada, a placa ja deixa tudo pronto: entrar na Forja nao pode engasgar.
  async aquecer(){if(this.ativa||this.root)return;this.construir();this.projetar('obra');await this.palco.preparar(this.root);if(!this.ativa)this.root.visible=false;}
  // Blocos e planta novos para cada projeto.
  projetar(nome){
    if(this.nome===nome&&this.obra)return;this.nome=nome;for(const m of [this.obra,this.planta]){if(m){this.mesa.remove(m);m.geometry.dispose();m.material.dispose();}}
    const {celas,pecas,r}=desenho(nome),lista=[],ordem=pecas.map((_,i)=>i).sort(()=>r()-.5),N=pecas.length+1;
    for(const [k,v] of celas){const x=k%COLS,y=Math.floor(k/COLS),vez=v.peca<0?0:1+ordem.indexOf(v.peca),at=.30+.66*(vez+v.ordem*.92)/N;lista.push({to:[(x+.5)*CEL-LARG/2,ALT/2-(y+.5)*CEL,v.z/2],esc:[CEL*.94,CEL*.94,v.z],tom:v.tom,at});}
    // A estrutura por tras, erguida primeiro.
    for(let i=0;i<=10;i++)for(const y of [-1,0,1])lista.push({to:[(i/10-.5)*(LARG+.24),y*(ALT/2+.10),-.16],esc:[LARG/10*.96,.085,.14],tom:[.28,.42,.0],at:.06+.12*(i/10)+.05*Math.abs(y)});
    for(let i=0;i<=6;i++)for(let j=0;j<5;j++)lista.push({to:[(i/6-.5)*(LARG+.24),((j+.5)/5-.5)*(ALT+.16),-.16],esc:[.085,ALT/5*.94,.14],tom:[.16,.50,.0],at:.14+.12*(j/5)+.02*(i%3)});
    this.lista=lista.sort((a,b)=>a.at-b.at);const n=lista.length,g=new THREE.InstancedBufferGeometry();g.index=this.caixa.index;for(const k of ['position','normal'])g.setAttribute(k,this.caixa.attributes[k]);g.instanceCount=n;
    const pega=(k,d,f)=>{const a=new Float32Array(n*d);lista.forEach((o,i)=>{const v=f(o);for(let q=0;q<d;q++)a[i*d+q]=d===1?v:v[q];});g.setAttribute(k,new THREE.InstancedBufferAttribute(a,d));};
    pega('aTo',3,o=>o.to);pega('aEsc',3,o=>o.esc);pega('aTom',3,o=>o.tom);pega('aAt',1,o=>o.at);pega('aS',4,()=>[r(),r(),r(),r()]);
    this.obra=new THREE.Mesh(g,new THREE.ShaderMaterial({uniforms:{...this.base,...this.uo},vertexShader:BLOCO_V,fragmentShader:BLOCO_F}));this.obra.frustumCulled=false;
    const P=[],D=[],seg=(x0,y0,x1,y1,d0,d1)=>{const k=24;for(let i=0;i<k;i++)for(const q of [i/k,(i+1)/k]){P.push(x0+(x1-x0)*q,y0+(y1-y0)*q,.02);D.push(d0+(d1-d0)*q);}},ret=(a,b,c,d,t,l)=>{seg(a,b,c,b,t,t+l*.25);seg(c,b,c,d,t+l*.25,t+l*.5);seg(c,d,a,d,t+l*.5,t+l*.75);seg(a,d,a,b,t+l*.75,t+l);};
    ret(-LARG/2-.12,ALT/2+.12,LARG/2+.12,-ALT/2-.12,0,.30);pecas.forEach((o,i)=>ret(o.x0*CEL-LARG/2,ALT/2-o.y0*CEL,(o.x1+1)*CEL-LARG/2,ALT/2-(o.y1+1)*CEL,.22+.55*i/pecas.length,.28));
    for(const [x,y] of [[-1,1],[1,1],[1,-1],[-1,-1]]){seg(x*(LARG/2+.42),y*(ALT/2+.42),x*(LARG/2+.10),y*(ALT/2+.42),.7,.85);seg(x*(LARG/2+.42),y*(ALT/2+.42),x*(LARG/2+.42),y*(ALT/2+.10),.7,.85);}
    const gp=new THREE.BufferGeometry();gp.setAttribute('position',new THREE.Float32BufferAttribute(P,3));gp.setAttribute('aD',new THREE.Float32BufferAttribute(D,1));this.planta=new THREE.LineSegments(gp,new THREE.ShaderMaterial({uniforms:{uA:this.cA,uD:this.uD,uVer:this.verPlanta},vertexShader:PLANTA_V,fragmentShader:PLANTA_F,...soma}));this.planta.frustumCulled=false;this.mesa.add(this.obra,this.planta);
  }
  // -- entrada e saida ------------------------------------------------------
  entrar(explodiu,{reduzido=false}={}){
    this.construir();this.fase=reduzido?'espaco':'carga';this.t=0;this.explodiu=explodiu;this.saiu=null;this.root.visible=true;this.trabalho=null;this.p=this.lag=this.alvo=this.abre=this.enc=0;this.piso=0;this.revelando=this.refaz=null;this.nome=null;this.vistas.clear();this.u.uB.value=0;this.u.uE.value=reduzido?1:0;const {state,rig}=this.palco;rig.targetX=rig.targetY=0;rig.targetScale=1;state.resting=false;
    if(reduzido){this.sumir(true);rig.worldGain=rig.worldTarget=0;explodiu?.();}else som.tocar('forja_entra').catch(()=>{});
  }
  sumir(on){const h=this.palco.holo;h.root.visible=!on;h.base.root.visible=!on;}
  sair(voltou,{reduzido=false}={}){
    this.saiu=voltou;this.fase='volta';this.t=0;this.trabalho=null;for(const e of [this.dom,this.painel,this.quadro])delete e.dataset.on;if(!reduzido)som.tocar('forja_sai').catch(()=>{});if(reduzido)this.t=9;
  }
  // O que o motor da forja esta fazendo agora.
  estado(v={}){
    if(!this.ativa||this.fase==='volta')return;const antes=this.trabalho?.state,s=v.state||'idle',faz=v.activities?.[0]||{};if(s==='running'||v.has_preview||v.generation_verified)this.projetar(v.project||'obra');this.erro=s==='error'?1:0;
    if(s==='running'&&antes!=='running'){this.comeco=this.T;this.fim=0;this.vistas.clear();if(this.abre>0||this.p>=.9){this.refaz={t:0};this.alvo=this.piso=.42;}else if(!this.p)this.piso=0;if(!this.refaz)this.revelando=null;this.palco.pulse(1.4);}
    if(s!=='running'&&antes==='running')this.fim=this.T-this.comeco;
    // Cada arquivo escrito de verdade adianta a obra e solta uma leva de pecas.
    for(const a of v.arquivos||[])if(!this.vistas.has(a)){this.vistas.add(a);if(s==='running'){this.impulso=(this.impulso||0)+.035;this.palco.pulse(1.1);}}
    this.trabalho={...v,state:s};const liga=/Conex/.test(faz.title||''),pede=s==='idle'&&!v.has_preview&&!v.generation_verified&&(faz.status==='pending'||!faz.status||liga);
    this.dom.querySelector('b').textContent=liga?'Falta conectar o motor da Forja':'Diga o que você quer criar';this.dom.querySelector('span').textContent=liga?faz.detail||'':'Um site, um jogo, um painel, um aplicativo';if(pede)this.dom.dataset.on='sim';else delete this.dom.dataset.on;
    const P=this.painel,mostra=!pede&&Boolean(faz.title);if(mostra)P.dataset.on='sim';else delete P.dataset.on;P.dataset.estado=faz.status||'pending';P.querySelector(':scope>b').textContent=v.project||'Nova criação';P.querySelector('strong').textContent=faz.title||'';P.querySelector('.faz p').textContent=faz.detail||'';
    P.querySelector('ul').replaceChildren(...(v.arquivos||[]).slice(-5).map(n=>{const l=document.createElement('li');l.textContent=n;return l;}));this.quadro.querySelector('b').textContent=v.project||'';this.andamento();
  }
  andamento(){
    const j=this.trabalho;if(!j)return;const f=j.activities?.[0]?.status,seg=j.state==='running'?this.T-this.comeco:this.fim||0;this.painel.querySelector('time').textContent=seg>=1?relogio(seg):'';
    const cheia=[this.p/.06,(this.p-.06)/.22,(this.p-.28)/.66,f==='completed'?1:/Conferindo|Verificando/.test(j.activities?.[0]?.title||'')?.5:0];this.painel.querySelectorAll('ol li').forEach((l,i)=>{const k=clamp(cheia[i]);l.style.setProperty('--k',k.toFixed(3));l.toggleAttribute('data-feito',k>=1);});
  }
  // Pronta: a obra encara a pessoa, encaixa na moldura (em pixels) e se abre para o retrato do resultado.
  revelar(caixa,foto=''){
    if(!this.ativa||this.fase==='volta')return;this.projetar(this.trabalho?.project||this.nome||'obra');this.refaz=null;this.abre=0;this.enc=0;this.revelando={caixa,t:-1};this.alvo=1;if(this.foto)this.foto.visible=false;
    if(foto){const img=new Image();img.onload=()=>{this.retrato??=new THREE.Texture();this.retrato.dispose();this.retrato=new THREE.Texture(img);this.retrato.colorSpace=THREE.NoColorSpace;this.retrato.needsUpdate=true;if(!this.foto){this.foto=new THREE.Mesh(new THREE.PlaneGeometry(LARG,ALT),new THREE.ShaderMaterial({uniforms:{uFoto:{value:null},uLuz:{value:0}},vertexShader:FOTO_V,fragmentShader:FOTO_F}));this.foto.visible=false;this.mesa.add(this.foto);}this.foto.material.uniforms.uFoto.value=this.retrato;this.temFoto=true;};this.temFoto=false;img.src=foto;}else this.temFoto=false;
  }
  moldura(caixa){if(this.revelando){this.revelando.caixa=caixa;this.emoldurar();}}
  emoldurar(){const q=this.quadro,c=this.revelando?.caixa,on=c&&this.abre>=1;if(on){Object.assign(q.style,{left:c.x+'px',top:c.y+'px',width:c.w+'px',height:c.h+'px'});q.dataset.on='sim';}else delete q.dataset.on;}
  passo(dt){
    if(this.fase==='fora')return;const p=this.palco,{rig,holo,state}=p,u=this.u;this.T+=dt;this.t+=dt;this.tempo.value=this.T;this.pix.value=p.ratio*p.ritmo.nivel.scale*innerHeight/900;p.calmo=this.abre>=1;p.escuro=p.escuro||this.fase!=='carga'&&!(this.fase==='volta'&&this.t>1.3);
    const c=p.theme.colors;this.cA.value.set(c.accent);this.cB.value.set(c.accent2);this.cC.value.set(c.warm);
    if(this.fase==='carga'){
      // Dois segundos e meio de carga, um instante de silencio, e estoura.
      const k=clamp(this.t/2.55),f=k*k;p.humor=this.t>.35?'forja':null;u.uC.value=this.t<2.55?f:Math.max(0,1-(this.t-2.55)/.22);p.tremor=.010*f+.050*Math.max(0,k-.55);state.glitch=.55*f;rig.targetScale=this.t<2.55?1+.16*f:.34;if(this.t>2.55)rig.scale+=(.30-rig.scale)*Math.min(1,dt*16);rig.dollyTarget=-.9*f;rig.dollySpeed=2;rig.worldTarget=1-.72*f;
      u.uVer.value=clamp((k-.35)/.3)*(this.t<2.55?1:.4);u.uJunta.value=f;u.uE.value=this.t<2.55?.030*f:0;if(Math.floor(this.t/.42)!==Math.floor((this.t-dt)/.42)&&k<1)p.pulse(.6+2*f);this.arcos(f,dt);
      if(this.t>=2.80){this.fase='explode';this.t=0;this.sumir(true);p.tremor=.16;rig.flash=.45;rig.shock=0;rig.dolly-=.5;state.glitch=0;u.uVer.value=1;u.uJunta.value=0;this.arco.visible=false;avisar('forja','explodiu');}
    }else if(this.fase==='explode'||this.fase==='espaco'){
      if(this.fase==='explode'){u.uB.value=clamp(this.t/1.9);u.uC.value=Math.max(0,.9-this.t*3.2);u.uE.value=1-Math.exp(-this.t*1.15);p.tremor=.16*Math.exp(-this.t*3.4);rig.worldGain=damp(rig.worldGain,0,6.5,dt);rig.worldTarget=0;rig.dollyTarget=.2;rig.dollySpeed=1.3;if(this.t>1.25&&this.explodiu){const f=this.explodiu;this.explodiu=null;f();}if(this.t>3.4){this.fase='espaco';u.uB.value=0;}}
      else{u.uE.value=damp(u.uE.value,1,1,dt);u.uC.value=0;u.uB.value=0;rig.worldTarget=0;u.uVer.value=damp(u.uVer.value,1,2,dt);}
      p.humor='forja';this.verCeu.value=damp(this.verCeu.value,1,1.4,dt);this.trabalhar(dt);
    }else this.voltar(dt);
    this.cacos.visible=u.uVer.value>.01;this.po.visible=u.uVer.value>.01;this.raios.visible=u.uC.value>.01;this.clarao.visible=u.uC.value>.01||u.uB.value>0&&u.uB.value<1;
    for(const o of [this.raios,this.clarao,this.cacos,this.po])o.position.copy(holo.root.position);for(const o of [this.cacos])o.scale.setScalar(this.fase==='carga'?rig.scale:1);
  }
  arcos(f,dt){
    this.arco.visible=f>.06;this.arco.position.copy(this.palco.holo.root.position);this.arco.scale.setScalar(this.palco.rig.scale);this.arco.material.opacity=.55+.45*Math.random();this.ja=(this.ja||0)-dt;if(this.ja>0)return;this.ja=.045;const q=this.arco.geometry.attributes.position,a=q.array;let o=0;const v=new THREE.Vector3(),w=new THREE.Vector3(),e=new THREE.Vector3();
    for(let i=0;i<10;i++){const on=Math.random()<.25+.75*f;v.randomDirection();e.randomDirection();let ant=null;for(let k=0;k<=24;k++){w.copy(v).addScaledVector(e,k/24*.95).normalize().multiplyScalar(1.56+.10*Math.sin(k/24*Math.PI)+(Math.random()-.5)*.16);if(ant&&k<=24){a.set(on?[...ant,w.x,w.y,w.z]:[0,0,0,0,0,0],o);o+=6;}ant=[w.x,w.y,w.z];}}q.needsUpdate=true;
  }
  trabalhar(dt){
    const p=this.palco,{rig}=p,j=this.trabalho,rod=j?.state==='running',u=this.uo;this.voz.value=damp(this.voz.value,p.state.phase==='speaking'?p.state.level:0,10,dt);this.ondear();
    const feito=j?.activities?.[0]?.status,val=j&&/Conferindo/.test(j.activities?.[0]?.title||'');if(Math.floor(this.T*2)!==Math.floor((this.T-dt)*2))this.andamento();
    if(!this.revelando&&j){if(rod){const t=this.T-this.comeco;this.impulso=this.impulso||0;this.alvo=Math.min(.92,Math.max(this.piso||0,.08+.74*(1-Math.exp(-t/62))+this.impulso));}else if(val)this.alvo=Math.max(this.alvo,.96);else if(feito==='completed')this.alvo=1;}
    if(this.refaz)this.refazer(dt);const vel=this.revelando||feito==='completed'?.62:this.p<.30?.075:.040;if(this.p<this.alvo)this.p=Math.min(this.alvo,this.p+dt*vel);this.lag+=(this.p-this.lag)*(1-Math.exp(-dt*(this.revelando?3.2:1.05)));if(this.p-this.lag<.0004)this.lag=this.p;
    const on=this.p>0||rod;this.verPlanta.value=damp(this.verPlanta.value,on&&this.abre<.05?clamp(1.1-this.p*.55):0,2.4,dt);this.uD.value=on?Math.min(1.1,this.uD.value+dt*.42):0;this.verChao.value=damp(this.verChao.value,on&&!this.revelando?1:.30,1.6,dt);
    u.uP.value=this.p;u.uLag.value=Math.min(this.lag,this.p);u.uErro.value=damp(u.uErro.value,this.erro,4,dt);u.uAbre.value=this.abre;if(this.obra)this.obra.visible=this.p>0&&this.abre<1;
    // A mesa gira devagar, mostrando as costas da estrutura; na revelacao ela encara.
    const larga=innerWidth/innerHeight>1.2,half=Math.tan(rig.fov*Math.PI/360)*(rig.z),ax=innerWidth/innerHeight;let x=larga?.84:0,y=.14,s=larga?.84:.56,ry=Math.sin(this.T*.21)*.50-.12,rx=.10+.05*Math.sin(this.T*.17),e=0;
    const caixa=()=>{const b=this.revelando.caixa,W=b.w/innerWidth*2*half*ax,H=b.h/innerHeight*2*half;this.alvoCaixa={x:((b.x+b.w/2)/innerWidth-.5)*2*half*ax,y:(.5-(b.y+b.h/2)/innerHeight)*2*half,sx:W/LARG,sy:H/ALT};};
    if(this.revelando&&!this.refaz&&this.p>=1){const v=this.revelando;if(v.t<0)v.t=0;v.t+=dt;this.enc=ease(clamp(v.t/1.15));
      u.uLuzTotal.value=v.t>1.0?Math.exp(-Math.pow((v.t-1.22)*9,2))*2.2:0;if(!v.som){v.som=true;som.tocar('forja_pronta').catch(()=>{});}if(v.t>1.22&&!v.abriu){v.abriu=true;p.pulse(3.4);rig.flash=.25;}if(v.t>1.22)this.abre=clamp((v.t-1.22)/1.35);
      if(this.foto)this.foto.material.uniforms.uLuz.value=Math.max(0,1-(v.t-1.22)/.9);if(this.abre>=1&&!v.avisou){v.avisou=true;this.emoldurar();avisar('forja','aberta');}}else u.uLuzTotal.value=damp(u.uLuzTotal.value,0,6,dt);
    e=this.enc;if(this.revelando)caixa();if(this.foto)this.foto.visible=Boolean(this.temFoto)&&this.abre>.01;
    const m=this.mesa,a=this.alvoCaixa;m.position.set(x+(e?(a.x-x)*e:0),y+(e?(a.y-y)*e:0),.35*(1-e));m.rotation.set(rx*(1-e)-rig.py*.05*(1-e),(ry+rig.px*.10)*(1-e),0);m.scale.set(s+(e?(a.sx-s)*e:0),s+(e?(a.sy-s)*e:0),s);
    this.fundir(dt,rod||this.p<this.alvo);
  }
  // Um ajuste no que ja estava pronto: os blocos voltam, a obra se solta da moldura e reabre o canteiro.
  refazer(dt){const r=this.refaz;r.t+=dt;if(r.t<.85){this.abre=Math.max(0,Math.min(this.abre,1-r.t/.85));this.emoldurar();return;}this.abre=0;this.enc=Math.min(this.enc,1-ease(clamp((r.t-.85)/1.1)));this.p=Math.max(this.piso,this.p-dt*.55);this.lag=Math.min(this.lag,this.p);if(r.t>2.1){this.enc=0;this.refaz=this.revelando=null;}}
  // Lasers na peca da vez, e faiscas que saltam dela.
  fundir(dt,ativo){
    const l=this.lista;this.faisca??=0;let alvo=null;if(l&&ativo&&this.p>.045&&this.p<1){let i=l.findIndex(o=>o.at>this.p-.012);if(i<0)i=l.length-1;alvo=l[Math.min(l.length-1,i+Math.floor(Math.random()*4))];}
    this.verLaser.value=damp(this.verLaser.value,alvo?.85:0,9,dt);if(alvo){const t=this.uPara.value;t.x+=(alvo.to[0]-t.x)*Math.min(1,dt*22);t.y+=(alvo.to[1]-t.y)*Math.min(1,dt*22);t.z=alvo.to[2]+.08;}
    const P=this.fa.attributes.position,V=this.fa.attributes.aV,a=P.array,b=V.array;if(alvo)for(let n=Math.round(dt*170*(1+Math.random()));n>0;n--){const i=this.fi=(this.fi+1)%this.nf,t=this.uPara.value;a.set([t.x,t.y,t.z],i*3);b.set([(Math.random()-.5)*3.2,Math.random()*2.6-.5,.4+Math.random()*2.4,1],i*4);}
    for(let i=0;i<this.nf;i++){const q=i*4;if(b[q+3]<=0)continue;b[q+1]-=dt*3.4;a[i*3]+=b[q]*dt;a[i*3+1]+=b[q+1]*dt;a[i*3+2]+=b[q+2]*dt;b[q+3]-=dt*(.9+(i%7)*.12);}P.needsUpdate=V.needsUpdate=true;
  }
  // So a voz fica: uma linha que respira e salta quando ele fala.
  ondear(){const n=140,v=this.voz.value,pts=[],pede=this.dom.dataset.on==='sim';this.fio.style.opacity=pede||this.abre>=1?0:Math.min(1,v*5).toFixed(2);if(!pede&&v<.01)return;for(let i=0;i<=n;i++){const x=i/n*2-1,env=Math.pow(1-x*x,1.6),y=(Math.sin(x*9+this.T*3)*.9+Math.sin(x*23-this.T*9)*9*v+Math.sin(x*41+this.T*14)*5*v)*env;pts.push((i?'L':'M')+(x*98).toFixed(1)+' '+y.toFixed(2));}for(const o of this.ondas)o.setAttribute('d',pts.join(''));}
  voltar(dt){
    const p=this.palco,{rig,holo}=p,u=this.u,t=this.t;
    // Tudo corre para o centro; do ponto de luz o holograma se refaz, placa por placa.
    this.mesa.scale.multiplyScalar(Math.exp(-dt*(1+t*9)));this.mesa.rotation.y+=dt*(2+t*8);this.mesa.visible=t<.75;if(this.foto)this.foto.visible=false;this.fio.style.opacity=0;this.verChao.value=damp(this.verChao.value,0,5,dt);this.verPlanta.value=damp(this.verPlanta.value,0,8,dt);this.verCeu.value=damp(this.verCeu.value,0,2.2,dt);u.uE.value=Math.max(0,1-ease(clamp((t-.12)/1.55)));u.uVer.value=t<1.6?1:Math.max(0,1-(t-1.6)/.7);u.uC.value=.85*Math.exp(-Math.pow((t-1.45)*2.6,2));p.tremor=.05*Math.exp(-Math.pow((t-1.62)*6,2));p.humor=t<2?'forja':null;
    if(t>1.30&&!this.nasceu){this.nasceu=true;this.sumir(false);holo.root.visible=true;holo.form='';holo.become('ponto',{seconds:.01,burst:false});holo.morph=1;holo.assembly=0;holo.assemblyTarget=1;holo.assemblySpeed=1.7;holo.become('nucleo',{seconds:1.5});rig.scale=.5;rig.targetScale=1;rig.dolly=1.1;rig.dollyTarget=0;rig.dollySpeed=1.6;rig.flash=.45;p.pulse(3.2);p.world?.dawn();rig.worldGain=Math.max(rig.worldGain,.15);rig.worldTarget=1;}
    if(t>2.75){this.fase='fora';this.nasceu=false;this.root.visible=false;this.mesa.visible=true;this.mesa.rotation.set(0,0,0);p.humor=null;p.tremor=0;p.calmo=false;u.uVer.value=0;this.uD.value=0;this.revelando=null;this.sumir(false);const f=this.saiu;this.saiu=null;f?.();}
  }
}
