// Pecas fixadas: cada assunto tem um objeto vivo proprio, feito para ele, e numeros solidos
// que flutuam ao lado. Nada aqui e cartao: e geometria no mesmo espaco do holograma.
import * as THREE from 'three';
import {SVGLoader} from '../vendor/package/examples/jsm/loaders/SVGLoader.js';
import {LETRAS,UNIDADE,ALTURA} from './digitos.mjs';
import {forma,Hipercubo} from './solidos.mjs';
import {NOISE,comum,seeded,clamp,damp} from './ruido.mjs';
const TAU=Math.PI*2,loader=new SVGLoader(),letras=new Map(),V=(x=0,y=0,z=0)=>new THREE.Vector3(x,y,z),M=new THREE.Matrix4(),Q=new THREE.Quaternion(),E=new THREE.Euler(),P=V(),S=V(),COR=new THREE.Color();
const luz={transparent:true,depthWrite:false,depthTest:true,blending:THREE.AdditiveBlending},corpo={transparent:false,depthWrite:true,depthTest:true,blending:THREE.NoBlending};
const por=(mesh,i,x,y,z,sx=1,sy=sx,sz=sx,rx=0,ry=0,rz=0)=>mesh.setMatrixAt(i,M.compose(P.set(x,y,z),Q.setFromEuler(E.set(rx,ry,rz)),S.set(sx,sy,sz)));

const VERT=`attribute float aOrder;uniform float uTime,uBuild,uPulse;varying vec3 vN,vV,vP,vT;varying vec2 vUv;varying float vO;
void main(){vO=aOrder;vP=position;vUv=uv;vec3 p=position,n=normal;vT=vec3(1.);
#ifdef USE_INSTANCING
  p=(instanceMatrix*vec4(p,1.)).xyz;n=mat3(instanceMatrix)*n;
#endif
#ifdef USE_INSTANCING_COLOR
  vT=instanceColor;
#endif
  vec4 mv=modelViewMatrix*vec4(p,1.);vN=normalMatrix*n;vV=-mv.xyz;gl_Position=projectionMatrix*mv;}`;
const BASE=`uniform vec3 uTone,uHot,uTinta,uQuente;uniform float uTime,uBuild,uAlive,uPulse,uCalor,uLuz;varying vec3 vN,vV,vP,vT;varying vec2 vUv;varying float vO;`;
// Corpo solido: luz suave nas faces, brilho nas quinas e a frente de montagem acesa.
const SOLIDO=BASE+`void main(){float head=uBuild*1.3-vO;if(head<0.)discard;vec3 n=normalize(vN),v=normalize(vV);if(!gl_FrontFacing)n=-n;float f=pow(1.-clamp(dot(n,v),0.,1.),2.2),l=.5+.5*dot(n,normalize(vec3(-.45,.75,.5))),s=pow(max(0.,dot(reflect(-v,n),normalize(vec3(.35,.7,.6)))),38.);
  vec3 t=mix(uTone,uHot,uCalor)*vT;float fio=.80+.20*smoothstep(.25,.75,abs(fract(vP.y*26.)-.5)*2.),trama=smoothstep(.90,1.,max(abs(fract(vP.x*7.)-.5),abs(fract(vP.y*7.)-.5))*2.);vec3 c=t*((.030+.20*l*l)*fio+.95*f+trama*.05)*uLuz+mix(t,vec3(1.),.6)*(s*.50+uPulse*.40)+uHot*smoothstep(.16,0.,head)*step(uBuild,.99)*2.;gl_FragColor=vec4(c*uAlive,1.);}`;
const VIDRO=BASE+`void main(){vec3 n=normalize(vN),v=normalize(vV);float d=abs(dot(n,v)),f=pow(1.-d,3.2),s=pow(max(0.,dot(reflect(-v,n),normalize(vec3(-.45,.75,.5)))),90.),s2=pow(max(0.,dot(reflect(-v,n),normalize(vec3(.6,-.35,.6)))),26.);float faixa=exp(-pow((vP.x+vP.y*.55-mod(uTime*.28,5.)+2.5)*2.6,2.));
  gl_FragColor=vec4((uTone*(.012+.62*f+faixa*.05)+mix(uTone,vec3(1.),.8)*(s*.9+s2*.10)+uTone*uPulse*.25*f)*vT*uAlive*uBuild,1.);}`;
// Numero: face clara para ler de longe, lateral na cor do tema.
const DIGITO=BASE+`void main(){vec3 n=normalize(vN),v=normalize(vV);float frente=smoothstep(.55,.95,abs(dot(n,normalize(vec3(0.,0.,1.))))),f=pow(1.-clamp(dot(n,v),0.,1.),2.),s=pow(max(0.,dot(reflect(-v,n),normalize(vec3(.3,.75,.6)))),30.);float brilho=.86+.14*sin(vP.y*16.-uTime*2.2);
  vec3 face=mix(uTinta,uTone,.16+.20*(1.-vP.y))*(.80+.12*vP.y)*brilho,lado=uTone*(.16+.5*max(0.,n.y)+.6*f);vec3 c=mix(lado,mix(face,uQuente*1.25,uCalor*.60),frente)+vec3(1.)*(s*.22+uPulse*.35);gl_FragColor=vec4(c*uAlive*uBuild*vT,1.);}`;
const HALO_V=`uniform float uLado;varying vec2 vUv;void main(){vUv=uv*2.-1.;vec4 c=modelViewMatrix*vec4(0.,0.,0.,1.);float k=length(modelMatrix[0].xyz);c.xy+=position.xy*uLado*k;gl_Position=projectionMatrix*c;}`;
const HALO_F=`uniform vec3 uCor;uniform float uForca,uAlive,uBuild,uNitido;varying vec2 vUv;void main(){float r=length(vUv);gl_FragColor=vec4(uCor*(exp(-r*r*uNitido)*(1.-smoothstep(.7,1.,r)))*uForca*uAlive*uBuild,1.);}`;
const LINHA_V=`attribute float aFio;varying float vF;void main(){vF=aFio;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`;
const LINHA_F=`uniform vec3 uTone,uHot;uniform float uAlive,uBuild,uGanho,uTime,uCorre;varying float vF;void main(){float p=uCorre>0.?pow(fract(vF-uTime*uCorre),9.)*3.:0.;gl_FragColor=vec4(mix(uTone,uHot,clamp(p,0.,1.)*.6)*(uGanho*(1.+p*2.))*uAlive*smoothstep(.2,1.,uBuild),1.);}`;
// Poeira de luz: cada ponto sabe de onde sai, para onde vai e quando.
const POEIRA_V=`attribute vec3 aVai;attribute float aFase;uniform float uTime,uRitmo,uPix,uGrao,uSolta;varying float vA;void main(){float t=uSolta>=0.?clamp(uSolta*(1.1+aFase*.8),0.,1.):fract(aFase+uTime*uRitmo);vec3 p=position+aVai*t;vA=uSolta>=0.?(1.-t)*step(.001,uSolta):sin(t*3.14159);vec4 mv=modelViewMatrix*vec4(p,1.);gl_Position=projectionMatrix*mv;gl_PointSize=uPix*uGrao*length(modelMatrix[0].xyz)*(.6+aFase*.8)/max(.2,-mv.z);}`;
const POEIRA_F=`uniform vec3 uTone,uHot;uniform float uAlive,uBuild,uGanho;varying float vA;void main(){vec2 q=gl_PointCoord*2.-1.;float r=dot(q,q);if(r>1.)discard;gl_FragColor=vec4(mix(uTone,uHot,.35)*pow(1.-r,2.)*vA*uGanho*uAlive*uBuild,1.);}`;
const DISCO_F=(miolo)=>BASE+NOISE+`uniform float uA,uB,uC;uniform vec4 uArcos[8];\n`+miolo;

const geos=new Map(),geo=(nome,faz)=>{if(!geos.has(nome))geos.set(nome,faz());return geos.get(nome);};
const arredondado=(w,h,r)=>{const s=new THREE.Shape(),x=-w/2,y=-h/2;s.moveTo(x+r,y);s.lineTo(x+w-r,y);s.quadraticCurveTo(x+w,y,x+w,y+r);s.lineTo(x+w,y+h-r);s.quadraticCurveTo(x+w,y+h,x+w-r,y+h);s.lineTo(x+r,y+h);s.quadraticCurveTo(x,y+h,x,y+h-r);s.lineTo(x,y+r);s.quadraticCurveTo(x,y,x+r,y);return s;};
const grosso=(s,d=.1,b=.02)=>{const g=new THREE.ExtrudeGeometry(s,{depth:d,bevelEnabled:b>0,bevelThickness:b,bevelSize:b,bevelSegments:2,curveSegments:10});g.translate(0,0,-d/2);return ordem(g);};
// A ordem diz quando cada ponto aparece: de baixo para cima.
function ordem(g){g.computeBoundingBox();const b=g.boundingBox,p=g.attributes.position,h=Math.max(.001,b.max.y-b.min.y),o=new Float32Array(p.count);for(let i=0;i<p.count;i++)o[i]=(p.getY(i)-b.min.y)/h;g.setAttribute('aOrder',new THREE.BufferAttribute(o,1));return g;}

function letra(c){
  if(letras.has(c))return letras.get(c);const [avanco,caminho]=LETRAS[c]||[.3,''];let g=null;
  if(caminho){const formas=[];for(const p of loader.parse(`<svg xmlns="http://www.w3.org/2000/svg"><path d="${caminho}"/></svg>`).paths)formas.push(...p.toShapes());
    g=new THREE.ExtrudeGeometry(formas,{depth:UNIDADE*.13,bevelEnabled:true,bevelThickness:UNIDADE*.016,bevelSize:UNIDADE*.010,bevelOffset:-UNIDADE*.004,bevelSegments:2,curveSegments:6});g.translate(0,0,-UNIDADE*.065);g.scale(1/ALTURA,1/ALTURA,1/ALTURA);g.computeBoundingSphere();}
  const r={g,w:avanco*UNIDADE/ALTURA};letras.set(c,r);return r;
}
const limpo=t=>String(t??'').replace(/\u2212/g,'-').split('').map(c=>LETRAS[c]?c:LETRAS[c.toUpperCase()]?c.toUpperCase():' ').join('');
export const larguraDe=t=>limpo(t).split('').reduce((n,c)=>n+(c===' '?.28:letra(c).w),0);
// Numero solido. Ao mudar, so o algarismo que mudou gira: o velho sai por cima, o novo entra.
export class Numero{
  constructor(u){this.root=new THREE.Group();this.u=u;this.mat=new THREE.ShaderMaterial({uniforms:u,vertexShader:VERT,fragmentShader:DIGITO,...corpo});this.casas=[];this.saindo=[];this.texto='';this.largura=0;this.ritmo=1;}
  por(texto,parado=false){
    texto=limpo(texto);if(texto===this.texto)return;const velhas=this.casas,novas=[];let x=0;const dif=texto.length-velhas.length;
    [...texto].forEach((c,i)=>{const w=c===' '?.28:letra(c).w,antiga=velhas[i-dif];if(antiga&&antiga.c===c&&!antiga.usada){antiga.usada=true;antiga.x=x;novas.push(antiga);}
      else{const casa={c,x,w,t:parado?1:-i*.07,mesh:null};if(c!==' '){casa.mesh=new THREE.Mesh(letra(c).g,this.mat);casa.mesh.position.x=x;casa.mesh.visible=false;this.root.add(casa.mesh);}novas.push(casa);}x+=w;});
    for(const a of velhas){if(!a.usada&&a.mesh)this.saindo.push({...a,t:0});delete a.usada;}for(const a of novas)delete a.usada;
    this.casas=novas;this.texto=texto;this.largura=x;
  }
  step(dt){
    for(const c of this.casas)if(c.mesh){c.t=Math.min(1,c.t+dt*1.9*this.ritmo);const k=clamp(c.t),m=1-Math.pow(1-k,3),mola=1+Math.sin(k*Math.PI)*.10;c.mesh.visible=k>0;c.mesh.position.set(damp(c.mesh.position.x,c.x,9,dt),(1-m)*-.75,0);c.mesh.rotation.x=(1-m)*1.5;c.mesh.scale.setScalar(mola*(.55+.45*m));}
    this.saindo=this.saindo.filter(c=>{c.t+=dt*2.6*this.ritmo;const k=clamp(c.t);c.mesh.position.y=k*k*.95;c.mesh.rotation.x=-k*1.5;c.mesh.scale.setScalar(Math.max(.01,1-k));if(c.t<1)return true;this.root.remove(c.mesh);return false;});
  }
  dispose(){this.mat.dispose();}
}

// -- base de todas ------------------------------------------------------------------------
export class Peca{
  constructor(u){this.u=u;this.root=new THREE.Group();this.mats=[];this.meus=[];this.d={};this.montar();}
  material(fragmentShader,estado=corpo,mais={},vertexShader=VERT,lado=THREE.FrontSide){const m=new THREE.ShaderMaterial({uniforms:{...this.u,...mais},vertexShader,fragmentShader,side:lado,...estado});this.mats.push(m);return m;}
  malha(g,m,pai=this.root){const o=new THREE.Mesh(g,m);o.frustumCulled=false;pai.add(o);return o;}
  solido(g,pai,mais,quina=.75){const o=this.malha(g,this.material(SOLIDO,corpo,mais),pai);if(quina)this.quinas(g,o,quina);return o;}
  quinas(g,pai,ganho){if(!g.quinas){g.quinas=new THREE.EdgesGeometry(g,32);}const m=this.material(LINHA_F,luz,{uGanho:{value:ganho},uCorre:{value:0}},LINHA_V),o=new THREE.LineSegments(g.quinas,m);o.frustumCulled=false;o.scale.setScalar(1.004);pai.add(o);return o;}
  vidro(g,pai,mais){const o=this.malha(g,this.material(VIDRO,luz,mais),pai);o.renderOrder=4;return o;}
  muitos(g,n,fragmentShader=SOLIDO,mais={},pai=this.root,estado=corpo){const o=new THREE.InstancedMesh(g,this.material(fragmentShader,estado,mais),n);o.instanceMatrix.setUsage(THREE.DynamicDrawUsage);o.frustumCulled=false;for(let i=0;i<n;i++){por(o,i,0,0,0,0);o.setColorAt(i,COR.setRGB(1,1,1));}pai.add(o);return o;}
  halo(cor,lado=1,forca=1,nitido=5,pai=this.root,fundo=false){const u={uCor:{value:cor},uLado:{value:lado},uForca:{value:forca},uNitido:{value:nitido},uAlive:this.u.uAlive,uBuild:this.u.uBuild},m=new THREE.ShaderMaterial({uniforms:u,vertexShader:HALO_V,fragmentShader:HALO_F,...luz,depthTest:fundo});this.mats.push(m);const o=this.malha(geo('quad',()=>new THREE.PlaneGeometry(2,2)),m,pai);o.u=u;return o;}
  linhas(pontos,{ganho=.6,corre=0,pai=this.root,solta=false}={}){const g=new THREE.BufferGeometry().setFromPoints(pontos),f=new Float32Array(pontos.length);for(let i=0;i<f.length;i++)f[i]=solta?(i>>1)*.618%1+(i&1)*.12:i/f.length;g.setAttribute('aFio',new THREE.BufferAttribute(f,1));this.meus.push(g);const m=this.material(LINHA_F,luz,{uGanho:{value:ganho},uCorre:{value:corre}},LINHA_V),o=new (solta?THREE.LineSegments:THREE.Line)(g,m);o.frustumCulled=false;o.u=m.uniforms;pai.add(o);return o;}
  poeira(n,faz,{ritmo=.2,grao=.03,ganho=1,pai=this.root}={}){const g=new THREE.BufferGeometry(),a=new Float32Array(n*3),b=new Float32Array(n*3),f=new Float32Array(n),r=seeded(n+7);for(let i=0;i<n;i++){const [de,vai]=faz(r,i,n);a.set(de,i*3);b.set(vai,i*3);f[i]=r();}g.setAttribute('position',new THREE.BufferAttribute(a,3));g.setAttribute('aVai',new THREE.BufferAttribute(b,3));g.setAttribute('aFase',new THREE.BufferAttribute(f,1));this.meus.push(g);
    const m=this.material(POEIRA_F,luz,{uRitmo:{value:ritmo},uGrao:{value:grao},uGanho:{value:ganho},uSolta:{value:-1}},POEIRA_V),o=new THREE.Points(g,m);o.frustumCulled=false;o.u=m.uniforms;pai.add(o);return o;}
  disco(miolo,raio=1,pai=this.root,estado=luz){const u={uA:{value:0},uB:{value:0},uC:{value:0},uArcos:{value:Array.from({length:8},()=>new THREE.Vector4(0,0,0,0))}},o=this.malha(geo('disco'+raio,()=>new THREE.PlaneGeometry(raio*2,raio*2)),this.material(DISCO_F(miolo),estado,u,VERT,THREE.DoubleSide),pai);o.u=u;o.rotation.x=-Math.PI/2;return o;}
  solto(g){this.meus.push(g);return g;}
  montar(){}
  dados(){}
  anda(){}
  dispose(){for(const m of this.mats)m.dispose();for(const g of this.meus)g.dispose();this.root.removeFromParent();}
}

// -- clima: um mundinho dentro do vidro ------------------------------------------------------
const CHAO=`void main(){vec2 p=vUv*2.-1.;float r=length(p),w=fwidth(r);if(r>1.)discard;float o=smoothstep(.012+w,0.,abs(r-.97))*.9+smoothstep(.006+w,0.,abs(r-.80))*.25;float luzes=.05+.10*fbm2(p*7.);
  for(int i=0;i<7;i++){float k=float(i),n=floor(uTime*1.7+k*.37),t=fract(uTime*1.7+k*.37);vec2 c=(vec2(hash11(n*3.1+k),hash11(n*7.7+k*2.3))*2.-1.)*.66;o+=smoothstep(.03,0.,abs(length(p-c)-t*.20))*(1.-t)*uA*1.3;}
  gl_FragColor=vec4((uTone*(o+luzes*(1.-r))+vec3(.75,.85,1.)*uB*(1.-r)*.6)*uAlive*uBuild*vT,1.);}`;
const CIDADE=BASE+`uniform float uNoite,uRaio;float h(vec2 p){return fract(sin(dot(p,vec2(41.3,289.1)))*43758.5);}void main(){float head=uBuild*1.3-vO;if(head<0.)discard;vec3 n=normalize(vN),v=normalize(vV);float l=.5+.5*dot(n,normalize(vec3(-.45,.75,.5))),f=pow(1.-clamp(dot(n,v),0.,1.),3.);
  float lado=step(abs(vP.y),.499);vec2 q=vec2((abs(vP.x)>.499?vP.z:vP.x)+.5,vP.y+.5)*vec2(3.,2.+vT.g*7.);vec2 id=floor(q),c=fract(q);float acesa=step(.42,h(id+vT.r*37.))*step(.22,c.x)*step(c.x,.78)*step(.28,c.y)*step(c.y,.74)*lado;
  vec3 col=uTone*(.05+.22*l+.35*f)+mix(vec3(1.,.72,.34),uTone,.15)*acesa*(.10+uNoite*.85)+vec3(.7,.8,1.)*uRaio*(.25+.6*l);gl_FragColor=vec4(col*uAlive,1.);}`;
const SOL=BASE+NOISE+`uniform vec3 uCor;uniform float uLua;void main(){vec3 n=normalize(vN),v=normalize(vV);float d=clamp(dot(n,v),0.,1.);float g=fbm3(vP*3.4+vec3(0.,uTime*.10,uTime*.06)),cr=smoothstep(.15,.55,fbm3(vP*5.))*.45;vec3 sol=mix(uCor*1.2,vec3(1.,.95,.75)*1.5,clamp(.45+g*.6,0.,1.))*(.55+.75*d)+uCor*pow(1.-d,2.)*1.6;vec3 lua=vec3(.80,.86,1.)*(.35+.75*max(0.,dot(n,normalize(vec3(-.5,.4,.75)))))*(1.-cr);gl_FragColor=vec4(mix(sol,lua,uLua)*uAlive*uBuild,1.);}`;
const NUVEM=BASE+NOISE+`uniform float uRaio,uPeso;void main(){vec3 n=normalize(vN),v=normalize(vV);float l=.5+.5*dot(n,normalize(vec3(-.35,.85,.35))),b=pow(1.-clamp(dot(n,v),0.,1.),2.5);float g=.82+.30*fbm3(vP*5.+vec3(uTime*.05));vec3 c=mix(vec3(.62,.72,.86),vec3(.16,.20,.28),uPeso)*(.10+.62*l*l)*g+mix(uTone,vec3(1.),.4)*b*.22+vec3(.75,.85,1.)*uRaio*(.35+.9*(1.-l));gl_FragColor=vec4(c*uAlive*uBuild*vT,1.);}`;
const CHUVA_V=`attribute vec4 aGota;attribute float aPonta;uniform float uTime,uVel,uVento,uQuanto,uNeve;varying float vA;void main(){float t=fract(aGota.z+uTime*uVel*(.75+.5*aGota.w));vec3 p=vec3(aGota.x,mix(.34,-.54,t),aGota.y);p.x+=uVento*(t-.5)*.5-aPonta*uVento*.05;p.y+=aPonta*(.05+.07*aGota.w)*(1.-uNeve*.8);if(uNeve>.5){p.x+=sin(uTime*1.3+aGota.z*20.)*.06;p.z+=cos(uTime*1.1+aGota.w*20.)*.05;p.x+=aPonta*.012;}vA=step(aGota.w,uQuanto)*smoothstep(0.,.08,t)*(1.-aPonta*.6);gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.);}`;
const CHUVA_F=`uniform vec3 uTone;uniform float uAlive,uBuild,uNeve;varying float vA;void main(){gl_FragColor=vec4(mix(mix(uTone,vec3(.75,.88,1.),.6)*.75,vec3(1.3),uNeve)*vA*uAlive*uBuild,1.);}`;
class Clima extends Peca{
  montar(){
    const r=seeded(41),casca=this.vidro(geo('redoma',()=>new THREE.SphereGeometry(1,56,40)));casca.scale.setScalar(.98);this.chao=this.disco(CHAO,.84);this.chao.position.y=-.55;
    this.cu={uNoite:{value:0},uRaio:{value:0}};this.cidade=this.muitos(geo('bloco',()=>ordem(new THREE.BoxGeometry(1,1,1))),42,CIDADE,this.cu);for(let i=0;i<42;i++){const a=i*2.39996,d=.10+.62*Math.sqrt(i/42),h=(.10+.42*Math.pow(r(),1.6))*(1.15-d);por(this.cidade,i,Math.cos(a)*d,-.55+h/2,Math.sin(a)*d,.055+r()*.045,h,.055+r()*.045,0,a);this.cidade.setColorAt(i,COR.setRGB(r(),h*1.6,r()));}
    this.su={uCor:{value:new THREE.Color('#ffb03a')},uLua:{value:0}};this.ceu=new THREE.Group();this.root.add(this.ceu);this.astro=this.malha(geo('astro',()=>new THREE.SphereGeometry(.21,32,22)),this.material(SOL,corpo,this.su),this.ceu);this.brilho=this.halo(new THREE.Color('#ffb03a'),.62,.85,4.5,this.astro);
    this.raios=this.linhas(Array.from({length:24},(_,i)=>{const a=(i>>1)/12*TAU,d=i&1?.40:.30;return V(Math.cos(a)*d,Math.sin(a)*d,0);}),{ganho:1.1,solta:true,pai:this.astro});
    this.nu={uRaio:this.cu.uRaio,uPeso:{value:0}};const nuvem=geo('nuvem',()=>new THREE.SphereGeometry(1,20,14));this.nuvens=this.muitos(nuvem,26,NUVEM,this.nu);this.bolas=Array.from({length:26},(_,i)=>{const g=i%3,k=Math.floor(i/3),n=(k/8-.5);return {g,x:n*.62+(r()-.5)*.08,y:(1-Math.abs(n)*1.7)*.10+(r()-.5)*.04,z:(r()-.5)*.20,s:.085+.085*(1-Math.abs(n)*1.5)*(.7+r()*.5)};});
    const n=170,g=this.solto(new THREE.BufferGeometry()),gota=new Float32Array(n*8),ponta=new Float32Array(n*2);for(let i=0;i<n;i++){const a=r()*TAU,d=Math.sqrt(r())*.64,q=[Math.cos(a)*d,Math.sin(a)*d,r(),r()];gota.set(q,i*8);gota.set(q,i*8+4);ponta[i*2+1]=1;}g.setAttribute('position',new THREE.BufferAttribute(new Float32Array(n*6),3));g.setAttribute('aGota',new THREE.BufferAttribute(gota,4));g.setAttribute('aPonta',new THREE.BufferAttribute(ponta,1));
    this.cs={uVel:{value:1.5},uVento:{value:0},uQuanto:{value:0},uNeve:{value:0}};const c=new THREE.LineSegments(g,this.material(CHUVA_F,luz,this.cs,CHUVA_V));c.frustumCulled=false;this.root.add(c);
    this.estrelas=this.poeira(46,R=>{const a=R()*TAU,e=.15+R()*1.2;return [[Math.cos(a)*Math.cos(e)*.84,Math.sin(e)*.84,Math.sin(a)*Math.cos(e)*.84],[0,.01,0]];},{ritmo:.35,grao:.030,ganho:1.4});
    this.raio=this.linhas(Array.from({length:9},(_,i)=>V((i%2?.07:-.05)*(1+i*.1),.16-i*.085,.05)),{ganho:5});this.raio.visible=false;this.flash=0;this.espera=2;this.vai={nuvem:0,peso:0,chuva:0,neve:0,noite:0};this.agora={...this.vai};
  }
  dados(d){
    const c=Number(d.codigo),v=this.vai;v.noite=d.dia===false||d.dia===0?1:0;v.nuvem=c===0?.0:c===1?.34:c===2?.67:c>=3?1:.5;v.peso=c>=95?1:c>=61?.72:c>=51?.5:c===3?.35:.05;v.neve=[71,73,75,77,85,86].includes(c)?1:0;v.chuva=c>=51?clamp(.35+(d.chuva||40)/110+(c>=63?.2:0)):0;this.trovao=c>=95;this.nevoa=c===45||c===48;
    this.vento=clamp((d.vento||6)/45,-1,1);const h=Number(d.hora);this.altura=v.noite?.62:Number.isFinite(h)?clamp(Math.sin((h-6)/12*Math.PI),.12,1):.8;this.lado=v.noite?.35:Number.isFinite(h)?clamp((h-12)/7,-1,1):-.35;
  }
  anda(dt,t,palco){
    const a=this.agora,v=this.vai;for(const k in a)a[k]=damp(a[k],v[k],1.8,dt);this.cu.uNoite.value=a.noite;this.su.uLua.value=a.noite;this.cs.uQuanto.value=a.chuva;this.cs.uNeve.value=a.neve>.5?1:0;this.cs.uVel.value=a.neve>.5?.16:1.35;this.cs.uVento.value=this.vento||0;this.chao.u.uA.value=a.chuva*(1-a.neve);this.chao.u.uB.value=this.flash;this.nu.uPeso.value=a.peso;
    const s=this.astro;s.position.set((this.lado??-.3)*.58,-.10+(this.altura??.8)*.66,-.22);s.rotation.y=t*.1;this.raios.rotation.z=t*.16;this.raios.scale.setScalar(1+.06*Math.sin(t*1.7));const aberto=1-a.nuvem*.55;this.raios.u.uGanho.value=1.1*(1-a.noite)*aberto*aberto;this.brilho.u.uForca.value=(a.noite?.35+.5*(1-a.noite):.85)*aberto;this.brilho.u.uCor.value.set(a.noite>.5?'#9fb8ff':'#ffb03a');this.estrelas.u.uGanho.value=1.5*a.noite*(1-a.nuvem*.7);
    for(let i=0;i<26;i++){const b=this.bolas[i],on=clamp(a.nuvem*3-b.g+.02+(this.nevoa?1:0)),x=[-.20,.28,.02][b.g]+Math.sin(t*(.10+.05*b.g)+b.g*2)*(.12+Math.abs(this.vento||0)*.1),y=(this.nevoa?-.28:.30)+[.02,.10,-.04][b.g],z=[.12,-.10,.26][b.g];por(this.nuvens,i,x+b.x*(this.nevoa?1.5:1),y+b.y*(this.nevoa?.5:1),z+b.z,b.s*on*(1+.04*Math.sin(t+i)));}this.nuvens.instanceMatrix.needsUpdate=true;
    this.flash=damp(this.flash,0,7,dt);this.espera-=dt;if(this.trovao&&this.espera<0){this.espera=1.4+Math.random()*4.5;this.flash=1.3;this.raio.rotation.y=Math.random()*3;this.raio.position.x=(Math.random()-.5)*.5;if(palco?.rig&&!palco.parado)palco.rig.flash=Math.max(palco.rig.flash,.05);}this.raio.visible=this.flash>.35;this.cu.uRaio.value=this.flash;
  }
  get ambiente(){return {chuva:this.agora.chuva*(1-this.agora.neve),neve:this.agora.neve*this.agora.chuva,vento:this.vento||0};}
}

// -- computador: reator com aneis de carga e o historico em volta --------------------------------
const ANEL=BASE+`uniform float uValor,uFatias;void main(){vec3 n=normalize(vN),v=normalize(vV);float f=pow(1.-clamp(abs(dot(n,v)),0.,1.),1.5),a=vUv.x,seg=step(.16,fract(a*uFatias)),on=step(a,uValor),ponta=exp(-pow((a-uValor)*60.,2.));vec3 quente=mix(uTone,uQuente,smoothstep(.72,.92,uValor));gl_FragColor=vec4((quente*seg*(on*(.55+.5*f)+.055)+mix(quente,vec3(1.),.6)*ponta*1.1)*uAlive*uBuild,1.);}`;
const NUCLEO=BASE+NOISE+`uniform float uForca;void main(){vec3 n=normalize(vN),v=normalize(vV);float d=clamp(dot(n,v),0.,1.),g=fbm3(vP*4.5+vec3(0.,-uTime*(.25+uForca),uTime*.2));vec3 c=mix(uTone,uQuente,smoothstep(.72,.92,uForca));gl_FragColor=vec4((c*(.10+.95*smoothstep(.0,.75,g)*(.45+uForca))+mix(c,vec3(1.),.5)*pow(1.-d,2.4)*.75)*uAlive*uBuild,1.);}`;
class Sistema extends Peca{
  montar(){
    this.nu={uForca:{value:.2}};this.miolo=this.malha(geo('bola',()=>new THREE.SphereGeometry(.27,36,26)),this.material(NUCLEO,corpo,this.nu));this.luzinha=this.halo(this.u.uTone.value,.85,.35,5);this.aneis=[[.46,54],[.64,72],[.82,90]].map(([r,n],i)=>{const u={uValor:{value:0},uFatias:{value:n}},pivo=new THREE.Group(),o=this.malha(geo('anel'+r,()=>new THREE.TorusGeometry(r,.045,10,160)),this.material(ANEL,corpo,u,VERT,THREE.DoubleSide),pivo);o.u=u;o.rotation.z=Math.PI/2;this.root.add(pivo);return {pivo,u,vai:0,i};});
    this.n=60;this.hist=new Float32Array(this.n);this.alto=new Float32Array(this.n);this.barras=this.muitos(geo('bloco',()=>ordem(new THREE.BoxGeometry(1,1,1))),this.n);this.base=this.disco('void main(){vec2 p=vUv*2.-1.;float r=length(p),a=atan(p.y,p.x)/6.2832+.5,w=fwidth(r);if(r>1.)discard;float o=smoothstep(.01+w,0.,abs(r-.985))*.6+smoothstep(.008+w,0.,abs(r-.80))*.3+pow(fract(a-uTime*.15),5.)*.16*smoothstep(.5,.9,r);gl_FragColor=vec4(uTone*o*uAlive*uBuild,1.);}',1.06);this.base.position.y=-.70;
    this.fluxo=this.poeira(60,(r,i)=>{const a=r()*TAU,s=i%2?1:-1;return s>0?[[Math.cos(a)*.1,.1,Math.sin(a)*.1],[Math.cos(a)*.25,1.05,Math.sin(a)*.25]]:[[Math.cos(a)*.95,-.66,Math.sin(a)*.95],[-Math.cos(a)*.85,.60,-Math.sin(a)*.85]];},{ritmo:.35,grao:.034,ganho:.9});
  }
  dados(d,novo){const v=[d.cpu,d.ram,d.gpu??d.disco].map(x=>clamp((Number(x)||0)/100));this.aneis.forEach((a,i)=>a.vai=v[i]);this.hist.copyWithin(0,1);this.hist[this.n-1]=v[0];if(novo&&!this.cheio){this.cheio=true;this.hist.fill(0);this.hist[this.n-1]=v[0];}this.forca=v[0];}
  anda(dt,t){
    const f=this.nu.uForca.value=damp(this.nu.uForca.value,this.forca||0,2.5,dt);this.miolo.rotation.y+=dt*(.3+f*2);this.miolo.scale.setScalar(1+.05*Math.sin(t*(2+f*7))*(.4+f));this.luzinha.u.uForca.value=.25+.55*f;this.fluxo.u.uRitmo.value=.25;
    for(const a of this.aneis){a.u.uValor.value=damp(a.u.uValor.value,a.vai,3.2,dt);a.pivo.rotation.set(.98+Math.sin(t*.31+a.i*2)*.22,Math.sin(t*.23+a.i)*.35,0);a.pivo.rotation.y+=a.i*.4-.4;}
    for(let i=0;i<this.n;i++){const k=(i/this.n)*TAU+t*.05,h=this.alto[i]=damp(this.alto[i],.02+this.hist[i]*.46,5,dt);por(this.barras,i,Math.cos(k)*.95,-.70+h/2,Math.sin(k)*.95,.036,h,.05,0,-k);const novo=i/this.n;this.barras.setColorAt(i,COR.setRGB(1,1,1).multiplyScalar(.35+1.1*novo*novo));}this.barras.instanceMatrix.needsUpdate=true;this.barras.instanceColor.needsUpdate=true;
  }
}

// -- tarefas: um jardim de cristais; cada pendencia e um, e concluir estilhaca --------------------
class Tarefas extends Peca{
  montar(){
    const g=geo('cristal',()=>{const s=[];const c=new THREE.CylinderGeometry(.10,.075,.55,6,1);c.translate(0,.275,0);s.push(c.toNonIndexed());const p=new THREE.ConeGeometry(.10,.20,6,1);p.translate(0,.65,0);s.push(p.toNonIndexed());const pos=new Float32Array(s.reduce((n,x)=>n+x.attributes.position.array.length,0));let at=0;for(const x of s){pos.set(x.attributes.position.array,at);at+=x.attributes.position.array.length;}const r=new THREE.BufferGeometry();r.setAttribute('position',new THREE.BufferAttribute(pos,3));r.computeVertexNormals();r.setAttribute('uv',new THREE.BufferAttribute(new Float32Array(pos.length/3*2),2));return ordem(r);});
    this.max=14;this.cristais=this.muitos(g,this.max,SOLIDO.replace('mix(uTone,uHot,uCalor)*vT','(vT.r>vT.g*1.02||vT.b>vT.g*1.02?vT:uTone*vT)'),{uLuz:{value:1.35}});this.itens=Array.from({length:this.max},(_,i)=>{const a=i*2.39996+.4,d=i?.20+.60*Math.sqrt(i/this.max):0;return {x:Math.cos(a)*d,z:Math.sin(a)*d,h:i?.95-d*.55:1.25,t:0,vai:0,q:0,a};});
    this.base=this.disco('void main(){vec2 p=vUv*2.-1.;float r=length(p),w=fwidth(r),a=atan(p.y,p.x)/6.2832+.5;if(r>1.)discard;float h=step(.5,fract(a*6.+r*.0));float o=smoothstep(.012+w,0.,abs(r-.97))*.8+smoothstep(.006+w,0.,abs(r-.62))*.22+exp(-r*2.6)*.20+step(.9,fract(a*36.))*step(abs(r-.90),.03)*.5;gl_FragColor=vec4(uTone*o*uAlive*uBuild,1.);}',1);this.base.position.y=-.62;
    this.cacos=this.poeira(110,r=>{const a=r()*TAU,e=r()*1.3;return [[(r()-.5)*.2,-.2+(r()-.5)*.5,(r()-.5)*.2],[Math.cos(a)*e*1.1,.3+r()*1.3,Math.sin(a)*e*1.1]];},{grao:.055,ganho:2.2});this.cacos.u.uSolta.value=0;this.solta=9;
    this.ar=this.poeira(36,r=>{const a=r()*TAU,d=r()*.9;return [[Math.cos(a)*d,-.6,Math.sin(a)*d],[0,1.3,0]];},{ritmo:.09,grao:.026,ganho:.7});
  }
  dados(d,novo){const n=Math.min(this.max,Math.max(0,Number(d.total)||0)),antes=this.total??n;this.itens.forEach((c,i)=>{const era=c.vai;c.vai=i<n?1:0;c.q=(d.itens||[])[i]?.atrasada?1:0;if(era&&!c.vai&&!novo){this.cacos.position.set(c.x,0,c.z);this.solta=0;}});if(n<antes&&this.solta>1)this.solta=0;this.total=n;this.vazio=n===0;}
  anda(dt,t){
    this.solta+=dt;this.cacos.u.uSolta.value=this.solta<1.6?this.solta/1.3:0;
    this.itens.forEach((c,i)=>{c.t=damp(c.t,c.vai,c.vai?2.6:9,dt);const treme=c.q*Math.sin(t*31+i*7)*.006,y=-.60+Math.sin(t*.9+c.a)*.03+(1-c.t)*-.1;por(this.cristais,i,c.x+treme,y,c.z,c.t,c.t*c.h*1.5,c.t,Math.sin(c.a)*.16*(i?1:0),t*.12+c.a,-Math.cos(c.a)*.16*(i?1:0));const p=.72+.28*Math.sin(t*1.4+i*1.9);this.cristais.setColorAt(i,c.q?COR.copy(this.u.uQuente.value).multiplyScalar(1.5*p):COR.setRGB(1,1,1).multiplyScalar(p));});
    this.cristais.instanceMatrix.needsUpdate=true;this.cristais.instanceColor.needsUpdate=true;this.cristais.rotation.y=t*.10;
  }
}

// -- agenda: o dia inteiro como um relogio orbital ------------------------------------------------
const DIAL=`void main(){vec2 p=vUv*2.-1.;float r=length(p),w=fwidth(r),a=fract(atan(p.x,p.y)/6.2832);if(r>1.)discard;float h=a*24.,d=abs(fract(h+.5)-.5)/24.*6.2832*r,seis=step(abs(fract(h/6.+.5)-.5)*6.,.5);float o=smoothstep(.008+w,0.,abs(r-.985))*.7+smoothstep(.006+w,0.,abs(r-.60))*.3+smoothstep(.008+w,0.,d-.004)*step(mix(.90,.82,seis),r)*step(r,.97)*.7;
  float passou=step(a,uA);o+=passou*.055*step(.60,r)+exp(-pow((a-uA)*90.,2.))*step(.56,r)*.9+pow(1.-fract(uA-a),14.)*passou*.25*step(.6,r);vec3 c=uTone*o;
  for(int i=0;i<8;i++){vec4 e=uArcos[i];if(e.z<.5)continue;float dentro=step(e.x,a)*step(a,e.y);c+=mix(uTone,uHot,e.w)*dentro*smoothstep(.60,.64,r)*smoothstep(.81,.78,r)*(.20+.10*sin(r*90.-uTime*3.));}gl_FragColor=vec4(c*uAlive*uBuild,1.);}`;
class Agenda extends Peca{
  montar(){this.mesa=new THREE.Group();this.mesa.rotation.x=.52;this.root.add(this.mesa);this.dial=this.disco(DIAL,1,this.mesa);this.dial.position.y=-.30;this.blocos=new THREE.Group();this.blocos.position.y=-.30;this.mesa.add(this.blocos);this.cometa=this.halo(this.u.uHot.value,.26,1.5,7,this.mesa);this.fio=this.linhas([V(0,0,0),V(0,.62,0)],{ganho:1.2,pai:this.mesa});
    this.num=new Numero({...this.u,uTinta:this.u.uTinta});this.mats.push(this.num.mat);this.dia=new THREE.Group();this.dia.add(this.num.root);this.root.add(this.dia);this.aro=this.linhas(Array.from({length:97},(_,i)=>{const a=i/96*TAU;return V(Math.cos(a)*.40,Math.sin(a)*.40,0);}),{ganho:.5,corre:.22,pai:this.dia});}
  dados(d){
    this.num.por(String(d.dia_mes??new Date().getDate()).padStart(2,'0'));const ev=(d.eventos||[]).slice(0,8),chave=JSON.stringify(ev);this.proximo=ev.findIndex(e=>e.proximo);if(chave===this.chave)return;this.chave=chave;
    for(const o of [...this.blocos.children]){this.blocos.remove(o);o.geometry.dispose();}this.mb||=this.material(SOLIDO,corpo,{uLuz:{value:1.2}});this.mq||=this.material(SOLIDO,corpo,{uLuz:{value:1.6},uCalor:{value:.75}});
    this.dial.u.uArcos.value.forEach((v,i)=>{const e=ev[i];if(!e){v.set(0,0,0,0);return;}const ini=clamp(e.ini/24),fim=clamp(Math.max(e.ini+.5,e.fim)/24);v.set(ini,fim,1,e.proximo?1:0);const s=new THREE.Shape(),a0=Math.PI/2-ini*TAU-.02,a1=Math.PI/2-fim*TAU+.02;s.absarc(0,0,.80,a0,a1,true);s.absarc(0,0,.63,a1,a0,false);const alto=e.proximo?.30:.15,g=ordem(new THREE.ExtrudeGeometry(s,{depth:alto,bevelEnabled:true,bevelThickness:.012,bevelSize:.012,bevelSegments:1,curveSegments:20}));g.rotateX(-Math.PI/2);const o=new THREE.Mesh(g,e.proximo?this.mq:this.mb);o.frustumCulled=false;o.position.y=.012;this.blocos.add(o);});
  }
  anda(dt,t){const n=new Date(),h=(n.getHours()+n.getMinutes()/60+n.getSeconds()/3600)/24,a=Math.PI/2-h*TAU;this.dial.u.uA.value=h;this.cometa.position.set(Math.cos(a)*.90,-.26+.02*Math.sin(t*3),-Math.sin(a)*.90);this.fio.position.set(Math.cos(a)*.90,-.30,-Math.sin(a)*.90);this.fio.u.uGanho.value=.6+.3*Math.sin(t*3);this.num.step(dt);const w=this.num.largura;this.num.root.scale.setScalar(.40);this.num.root.position.set(-w*.20,-.20,0);this.dia.position.set(0,.30+.03*Math.sin(t*.9),.05);this.dia.rotation.y=Math.sin(t*.5)*.35;this.aro.rotation.z=t*.25;this.mesa.rotation.y=Math.sin(t*.17)*.16;
    this.blocos.children.forEach((o,i)=>{o.scale.y=damp(o.scale.y,1+(i===this.proximo?.16*Math.sin(t*2.4):0),6,dt);});}
}

// -- e-mail: envelope que abre quando ha carta --------------------------------------------------------
class Correio extends Peca{
  montar(){
    const w=1.50,h=.98;this.env=new THREE.Group();this.root.add(this.env);this.corpoE=this.solido(geo('envelope',()=>grosso(arredondado(w,h,.07),.10,.02)),this.env,{uLuz:{value:.62}});
    const aba=geo('aba',()=>{const s=new THREE.Shape();s.moveTo(-w/2+.03,0);s.lineTo(w/2-.03,0);s.lineTo(.07,-.56);s.quadraticCurveTo(0,-.62,-.07,-.56);s.closePath();return grosso(s,.03,.012);});this.dobra=new THREE.Group();this.dobra.position.set(0,h/2-.01,.075);this.env.add(this.dobra);this.solido(aba,this.dobra,{uLuz:{value:1.15}});
    this.linhas([V(-w/2+.06,-h/2+.06,.075),V(-.12,-.02,.075),V(.12,-.02,.075),V(w/2-.06,-h/2+.06,.075)],{ganho:.8,pai:this.env});
    this.cartas=Array.from({length:4},(_,i)=>{const o=this.malha(geo('carta',()=>grosso(arredondado(1.16,.74,.04),.012,.006)),this.material(BASE+`void main(){vec3 n=normalize(vN),v=normalize(vV);float f=pow(1.-clamp(abs(dot(n,v)),0.,1.),2.);vec2 p=vec2(vP.x/1.16+.5,vP.y/.74+.5);float l=step(.14,p.x)*step(p.x,.5+.34*fract(floor(p.y*8.)*.37))*step(.45,fract(p.y*8.))*step(.2,p.y)*step(p.y,.8);gl_FragColor=vec4((uTinta*(.20+.12*p.y)+uTone*(l*.55+f*.6))*uAlive*uBuild*vT,1.);}`,corpo),this.env);return {o,f:i/4};});
    this.ar=this.poeira(40,r=>{const a=r()*TAU;return [[Math.cos(a)*.5,.3,Math.sin(a)*.2],[Math.cos(a)*.7,.9,Math.sin(a)*.5]];},{ritmo:.22,grao:.03,ganho:0});this.abre=0;this.brilho=this.halo(this.u.uHot.value,1.0,0,4,this.env,true);this.brilho.position.set(0,.42,-.30);
  }
  dados(d,novo){const n=Number(d.total)||0;if(!novo&&n>(this.n||0))this.chegou=1;this.n=n;}
  anda(dt,t){
    this.chegou=damp(this.chegou||0,0,.9,dt);this.abre=damp(this.abre,this.n?1:0,2.2,dt);this.dobra.rotation.x=-this.abre*2.55;this.env.rotation.set(.10+Math.sin(t*.6)*.05,Math.sin(t*.45)*.42,Math.sin(t*.5)*.03);this.env.position.y=-.22+Math.sin(t*.9)*.04;this.ar.u.uGanho.value=this.abre*.9;this.brilho.u.uForca.value=this.abre*(.25+this.chegou*1.4);
    const q=Math.min(4,this.n||0);this.cartas.forEach((c,i)=>{const on=i<q,k=(t*.11+c.f)%1,sobe=Math.sin(Math.min(1,k*1.35)*Math.PI);c.o.visible=this.abre>.05;const y=on?.05+this.abre*(.18+sobe*.72):0,z=-.012*(i-1.5)-.01;c.o.position.set(Math.sin(t*.4+i*2)*.05*sobe,y,z);c.o.rotation.set(-sobe*.25,Math.sin(t*.5+i)*.25*sobe,(i-1.5)*.10*sobe);c.o.scale.setScalar(on?.96:.9);});
  }
}

// -- WhatsApp: balao de conversa com a turma orbitando ----------------------------------------------------
class Conversa extends Peca{
  montar(){
    const g=geo('balao',()=>{const s=arredondado(1.34,.94,.30);const c=new THREE.Shape();c.moveTo(-.44,-.30);c.lineTo(-.58,-.74);c.lineTo(-.06,-.42);c.closePath();const a=new THREE.ExtrudeGeometry([s,c],{depth:.30,bevelEnabled:true,bevelThickness:.06,bevelSize:.05,bevelSegments:5,curveSegments:14});a.translate(0,0,-.15);return ordem(a);});
    this.b=new THREE.Group();this.root.add(this.b);this.solido(g,this.b,{uLuz:{value:.85}});this.pontos=this.muitos(geo('ponto',()=>new THREE.SphereGeometry(.082,18,14)),3,BASE+'void main(){vec3 n=normalize(vN),v=normalize(vV);gl_FragColor=vec4((uTinta*(.45+.6*max(0.,dot(n,normalize(vec3(-.3,.8,.5)))))+uTone*pow(1.-clamp(dot(n,v),0.,1.),2.))*uAlive*uBuild*vT,1.);}',{},this.b);
    this.max=7;this.turma=this.muitos(geo('mini',()=>{const a=new THREE.ExtrudeGeometry(arredondado(.34,.24,.10),{depth:.07,bevelEnabled:true,bevelThickness:.02,bevelSize:.02,bevelSegments:2,curveSegments:8});a.translate(0,0,-.035);return ordem(a);}),this.max,SOLIDO,{uLuz:{value:1.5}});this.q=new Float32Array(this.max);this.onda=this.linhas(Array.from({length:97},(_,i)=>{const a=i/96*TAU;return V(Math.cos(a)*1.02,Math.sin(a)*-.46-.06,Math.sin(a)*.86);}),{ganho:.35,corre:.3});
  }
  dados(d,novo){if(!novo&&(d.total||0)>(this.n||0))this.pula=1;this.n=d.total||0;this.c=Math.min(this.max,d.conversas||0);}
  anda(dt,t){
    this.pula=damp(this.pula||0,0,1.6,dt);this.b.position.y=.05+Math.sin(t*.9)*.035+Math.abs(Math.sin(t*8))*this.pula*.14;this.b.rotation.set(.05,Math.sin(t*.5)*.38,0);for(let i=0;i<3;i++){const s=this.n?Math.max(0,Math.sin(t*4.2-i*.75)):.12;por(this.pontos,i,(i-1)*.27,.02+s*.12,.24,1+s*.16);}this.pontos.instanceMatrix.needsUpdate=true;
    for(let i=0;i<this.max;i++){this.q[i]=damp(this.q[i],i<(this.c||0)?1:0,3,dt);const a=i/Math.max(1,this.c||1)*TAU+t*.32;por(this.turma,i,Math.cos(a)*1.02,Math.sin(a)*-.46-.06+.02*Math.sin(t*2+i),Math.sin(a)*.86,this.q[i]*(.75+.2*Math.sin(a)),undefined,undefined,0,Math.sin(t*.6+i)*.5);}this.turma.instanceMatrix.needsUpdate=true;
  }
}

// -- noticias: o planeta com as manchetes acesas ----------------------------------------------------------
const TERRA_V=`attribute float aTerra;uniform float uPix,uTime,uBuild;varying float vA;void main(){vec3 n=normalize(normalMatrix*position);vec4 mv=modelViewMatrix*vec4(position*(1.+.012*sin(uTime*1.5+position.y*9.)),1.);float frente=smoothstep(-.45,.7,n.z);vA=(.10+.90*aTerra)*(.14+.86*frente);gl_Position=projectionMatrix*mv;gl_PointSize=uPix*(.020+.014*aTerra)*length(modelMatrix[0].xyz)/max(.2,-mv.z);}`;
class Noticias extends Peca{
  montar(){
    const n=2600,p=new Float32Array(n*3),q=new Float32Array(n),s=(x,y,z)=>Math.sin(x*2.1+1.3)*Math.cos(y*2.7-.4)+Math.sin(z*2.3+y*1.9)*.8+Math.sin(x*4.7-z*3.1)*.45+Math.cos(y*5.3+x*2.2)*.3;for(let i=0;i<n;i++){const y=1-2*(i+.5)/n,r=Math.sqrt(1-y*y),a=i*2.39996,x=Math.cos(a)*r,z=Math.sin(a)*r;p.set([x*.80,y*.80,z*.80],i*3);q[i]=s(x*1.5,y*1.5,z*1.5)>.28?1:0;}
    const g=this.solto(new THREE.BufferGeometry());g.setAttribute('position',new THREE.BufferAttribute(p,3));g.setAttribute('aTerra',new THREE.BufferAttribute(q,1));this.globo=new THREE.Group();this.globo.rotation.z=.32;this.root.add(this.globo);const pts=new THREE.Points(g,this.material('uniform vec3 uTone;uniform float uAlive,uBuild;varying float vA;void main(){vec2 q=gl_PointCoord*2.-1.;float r=dot(q,q);if(r>1.)discard;gl_FragColor=vec4(uTone*(1.-r)*vA*1.5*uAlive*uBuild,1.);}',luz,{},TERRA_V));pts.frustumCulled=false;this.gira=new THREE.Group();this.gira.add(pts);this.globo.add(this.gira);this.vidro(geo('ar',()=>new THREE.SphereGeometry(.83,40,28)),this.globo);
    this.max=8;this.faroI=this.muitos(geo('farol',()=>{const c=new THREE.CylinderGeometry(.004,.018,.34,8,1,true);c.translate(0,.17,0);return c;}),this.max,BASE+'void main(){gl_FragColor=vec4(mix(uTone,uHot,.5)*vT*(1.-vUv.y)*1.6*uAlive*uBuild,1.);}',{},this.gira,luz);this.lugares=Array.from({length:this.max},(_,i)=>{const r=seeded(i*31+5),y=r()*1.3-.55,a=i/this.max*TAU+r(),k=Math.sqrt(1-y*y);return V(Math.cos(a)*k,y,Math.sin(a)*k).multiplyScalar(.80);});this.pulsos=this.lugares.map(l=>{const h=this.halo(this.u.uHot.value,.10,0,4,this.gira);h.position.copy(l);return h;});
    const arco=(a,b)=>{const pts=[];for(let i=0;i<=40;i++){const k=i/40;pts.push(V().lerpVectors(a,b,k).normalize().multiplyScalar(.80+Math.sin(k*Math.PI)*.30));}return pts;};[[0,3],[2,5],[1,6],[4,7]].forEach(([a,b])=>this.linhas(arco(this.lugares[a],this.lugares[b]),{ganho:.35,corre:.35,pai:this.gira}));
    this.anel=this.linhas(Array.from({length:129},(_,i)=>{const a=i/128*TAU;return V(Math.cos(a)*1.10,0,Math.sin(a)*1.10);}),{ganho:.4,corre:.18});this.anel.rotation.set(.35,0,-.18);this.sat=this.solido(geo('sat',()=>ordem(new THREE.OctahedronGeometry(.055))));this.quem=0;
  }
  dados(d){this.n=Math.min(this.max,d.n||0);this.quem=d.foco||0;}
  anda(dt,t){
    const alvo=this.lugares[this.quem%this.max],quer=-Math.atan2(alvo.x,alvo.z);let dif=(quer-this.gira.rotation.y)%TAU;if(dif>Math.PI)dif-=TAU;if(dif<-Math.PI)dif+=TAU;this.gira.rotation.y+=dif*(1-Math.exp(-1.6*dt))+dt*.03;this.globo.rotation.x=.12+Math.sin(t*.3)*.06;
    const up=V(0,1,0),q=new THREE.Quaternion();for(let i=0;i<this.max;i++){const on=i<(this.n||0)?1:0,f=i===this.quem?1.5+.2*Math.sin(t*4):.7;q.setFromUnitVectors(up,P.copy(this.lugares[i]).normalize());this.faroI.setMatrixAt(i,M.compose(this.lugares[i],q,S.set(on,on*f,on)));this.faroI.setColorAt(i,COR.setRGB(1,1,1).multiplyScalar(i===this.quem?1.6:.6));this.pulsos[i].u.uForca.value=on*(i===this.quem?1.3+.6*Math.sin(t*4):.35);this.pulsos[i].u.uLado.value=i===this.quem?.17:.09;}this.faroI.instanceMatrix.needsUpdate=true;this.faroI.instanceColor.needsUpdate=true;
    const a=t*.5;this.sat.position.set(Math.cos(a)*1.10,Math.sin(a)*.38-Math.cos(a)*.19,Math.sin(a)*1.03);this.sat.rotation.set(t,t*1.3,0);
  }
}

// -- arquivos: gavetas de luz deslizando --------------------------------------------------------------------
class Arquivos extends Peca{
  montar(){this.max=6;this.fios=[];this.g=this.muitos(geo('gaveta',()=>{const g=new THREE.ExtrudeGeometry(arredondado(1.30,.86,.08),{depth:.06,bevelEnabled:true,bevelThickness:.014,bevelSize:.014,bevelSegments:2,curveSegments:8});g.rotateX(-Math.PI/2);return ordem(g);}),this.max,SOLIDO,{uLuz:{value:1.05}});this.leds=this.muitos(geo('led',()=>new THREE.BoxGeometry(.05,.018,.02)),this.max*3,BASE+'void main(){gl_FragColor=vec4(uHot*vT*1.6*uAlive*uBuild,1.);}',{},this.root,luz);this.corre=this.poeira(50,r=>[[(r()-.5)*1.1,-.62,(r()-.5)*.6],[0,1.35,0]],{ritmo:.28,grao:.026,ganho:.8});this.q=new Float32Array(this.max);this.root.rotation.x=.28;const eg=geo('gavetaQ',()=>new THREE.EdgesGeometry(geos.get('gaveta'),32));for(let i=0;i<this.max;i++){const o=new THREE.LineSegments(eg,this.material(LINHA_F,luz,{uGanho:{value:.7},uCorre:{value:0}},LINHA_V));o.frustumCulled=false;this.g.add(o);this.fios.push(o);}}
  dados(d){this.n=Math.min(this.max,Math.max(1,d.n||0));}
  anda(dt,t){for(let i=0;i<this.max;i++){this.q[i]=damp(this.q[i],i<(this.n||1)?1:0,3,dt);const y=-.52+i*.22,abre=Math.pow(Math.max(0,Math.sin(t*.55-i*1.05)),3)*.34;por(this.g,i,0,y+.01*Math.sin(t+i),abre,this.q[i]);this.fios[i].position.set(0,y+.01*Math.sin(t+i),abre);this.fios[i].scale.setScalar(Math.max(.001,this.q[i]));this.g.setColorAt(i,COR.setRGB(1,1,1).multiplyScalar(.7+abre*2));for(let k=0;k<3;k++){por(this.leds,i*3+k,-.52+k*.09,y+.03,abre+.445,this.q[i]);this.leds.setColorAt(i*3+k,COR.setRGB(1,1,1).multiplyScalar(Math.sin(t*(5+k*3)+i*2)>0?1:.15));}}for(const m of [this.g,this.leds]){m.instanceMatrix.needsUpdate=true;m.instanceColor.needsUpdate=true;}this.g.rotation.y=this.leds.rotation.y=-.5+Math.sin(t*.3)*.25;}
}
// -- memoria: rede de lembrancas com impulsos ------------------------------------------------------------------
class Memoria extends Peca{
  montar(){const r=seeded(77),n=this.n=54,p=[];while(p.length<n){const x=r()*2-1,y=r()*2-1,z=r()*2-1;if(x*x+y*y*1.5+z*z*1.2<1&&Math.abs(x)>.05)p.push(V(x*.92,y*.78+(1-x*x)*.06,z*.72));}this.p=p;this.nos=this.muitos(geo('no',()=>ordem(new THREE.IcosahedronGeometry(1,1))),n,SOLIDO,{uLuz:{value:1.5}});const l=[];p.forEach((a,i)=>p.map((b,j)=>[a.distanceTo(b),j]).filter(([d,j])=>j>i&&d<.62).sort((a,b)=>a[0]-b[0]).slice(0,3).forEach(([,j])=>l.push(a,p[j])));this.linhas(l,{ganho:.30,corre:.32,solta:true});this.vivo=0;this.halo(this.u.uTone.value,1.05,.16,3);}
  dados(d,novo){if(!novo)this.vivo=1;}
  anda(dt,t){this.vivo=damp(this.vivo,0,.8,dt);this.p.forEach((a,i)=>{const k=Math.pow(Math.max(0,Math.sin(t*1.1+i*2.4)),8);por(this.nos,i,a.x,a.y,a.z,.026+.020*k+.02*this.vivo);this.nos.setColorAt(i,COR.setRGB(1,1,1).multiplyScalar(.55+1.8*k));});this.nos.instanceMatrix.needsUpdate=true;this.nos.instanceColor.needsUpdate=true;this.root.rotation.y=Math.sin(t*.22)*.9;}
}
// -- busca e dados: hipercubo com um prisma dentro -------------------------------------------------------------------
class Dados extends Peca{
  montar(){this.h=new Hipercubo();this.meus.push(this.h.geometry);const m=this.material(LINHA_F,luz,{uGanho:{value:1.0},uCorre:{value:0}},LINHA_V),l=new THREE.LineSegments(this.h.geometry,m);l.frustumCulled=false;l.scale.setScalar(1.15);this.root.add(l);this.c=this.solido(geo('prismaD',()=>ordem(new THREE.OctahedronGeometry(.34))));this.halo(this.u.uTone.value,.9,.25,4);this.poeira(50,r=>{const a=r()*TAU,y=r()*2-1;return [[Math.cos(a)*1.1,y,Math.sin(a)*1.1],[-Math.cos(a)*1.0,-y*.9,-Math.sin(a)*1.0]];},{ritmo:.16,grao:.03,ganho:.8});}
  anda(dt,t){this.h.step(t);this.c.rotation.set(t*.5,t*.8,0);this.c.scale.setScalar(1+.07*Math.sin(t*1.8));}
}
// -- nota: folha de luz presa por um ponto, mexendo com o ar -----------------------------------------------------------
const FOLHA_V=`uniform float uTime;varying vec3 vN,vV,vP,vT;varying vec2 vUv;varying float vO;void main(){vUv=uv;vO=uv.y;vT=vec3(1.);vec3 p=position;float k=1.-uv.y;p.z+=sin(p.x*1.7+uTime*1.1+uv.y*2.)*.055*k+pow(k,3.)*.20*(.7+.3*sin(uTime*.7));p.x+=sin(uTime*.6)*.03*k;vP=p;vec3 n=normalize(vec3(-cos(p.x*1.7+uTime*1.1+uv.y*2.)*.09*k,k*k*.5,1.));vec4 mv=modelViewMatrix*vec4(p,1.);vN=normalMatrix*n;vV=-mv.xyz;gl_Position=projectionMatrix*mv;}`;
const FOLHA=BASE+`void main(){vec3 n=normalize(vN),v=normalize(vV);if(!gl_FrontFacing)n=-n;float l=.5+.5*dot(n,normalize(vec3(-.45,.75,.5)));vec2 e=min(vUv,1.-vUv)*vec2(1.9,1.);float b=min(e.x,e.y),w=fwidth(b),pauta=smoothstep(.02,0.,abs(fract(vUv.y*9.)-.5))*.0;float canto=step(vUv.x+ (1.-vUv.y),1.94);if(canto<.5)discard;float head=uBuild*1.3-(1.-vUv.y);if(head<0.)discard;gl_FragColor=vec4((uTone*(.035+.075*l*l+pauta)+uTone*smoothstep(.012+w,0.,abs(b-.018))*.8+uHot*smoothstep(.12,0.,head)*step(uBuild,.99)*1.5)*uAlive,1.);}`;
class Nota extends Peca{
  montar(){this.folha=this.malha(geo('folha',()=>new THREE.PlaneGeometry(2,1,36,22)),this.material(FOLHA,corpo,{},FOLHA_V,THREE.DoubleSide));this.pino=this.malha(geo('pino',()=>new THREE.SphereGeometry(.05,16,12)),this.material(SOLIDO,corpo,{uLuz:{value:2},uCalor:{value:.6}}));this.pino.position.set(0,.46,.05);this.halo(this.u.uHot.value,.16,1,4,this.pino);}
  proporcao(p){this.folha.scale.set(p,1,1);this.pino.position.y=.46;}
  anda(dt,t){this.folha.rotation.z=Math.sin(t*.7)*.008;}
}
// -- foto: a imagem flutua entre cantoneiras, com uma varredura passando -------------------------------------------------
class Foto extends Peca{
  montar(){const l=[],c=.16;for(const [x,y] of [[-1,-1],[1,-1],[1,1],[-1,1]])l.push(V(x,y*.5,0),V(x-x*c,y*.5,0),V(x,y*.5,0),V(x,y*.5-y*c,0));this.tras=this.linhas(l,{ganho:.5,solta:true});this.frente=this.linhas(l,{ganho:1.3,solta:true});this.feixe=this.linhas([V(-1,0,0),V(1,0,0)],{ganho:1.2});this.po=this.poeira(40,r=>[[(r()*2-1)*1.05,-.55,(r()-.5)*.3],[0,1.1,0]],{ritmo:.10,grao:.022,ganho:.7});}
  proporcao(p){for(const o of [this.tras,this.frente,this.feixe,this.po])o.scale.x=p;}
  anda(dt,t){this.tras.position.z=-.16;this.frente.position.z=.12+.03*Math.sin(t);const k=(t*.16)%1;this.feixe.position.set(0,.5-k,.06);this.feixe.u.uGanho.value=Math.sin(k*Math.PI)*.9;}
}
// -- cotacao: a serie vira cidade de barras e a seta diz para onde vai ---------------------------------------------------------
class Mercado extends Peca{
  montar(){this.n=26;this.h=new Float32Array(this.n);this.v=new Float32Array(this.n);this.b=this.muitos(geo('bloco',()=>ordem(new THREE.BoxGeometry(1,1,1))),this.n,SOLIDO,{uLuz:{value:1.2}});this.seta=new THREE.Group();this.ms=this.material(SOLIDO,corpo,{uLuz:{value:1.5}});const s=new THREE.Mesh(geo('setaM',()=>{const a=new THREE.ConeGeometry(.20,.30,4,1);a.translate(0,.15,0);return ordem(a);}),this.ms);this.seta.add(s);this.root.add(this.seta);this.fio=this.linhas(Array.from({length:this.n},()=>V()),{ganho:1.3,corre:.25});this.piso=this.disco('void main(){vec2 p=vUv*2.-1.;vec2 g=abs(fract(p*6.)-.5),w=fwidth(p*6.);float o=smoothstep(w.x+.02,0.,.5-g.x)+smoothstep(w.y+.02,0.,.5-g.y);gl_FragColor=vec4(uTone*o*.22*(1.-smoothstep(.45,1.,length(p)))*uAlive*uBuild,1.);}',1.3);this.piso.position.y=-.62;this.root.rotation.x=.16;}
  dados(d){const s=(d.serie||[]).map(Number).filter(Number.isFinite),a=Math.min(...s),b=Math.max(...s);for(let i=0;i<this.n;i++){const k=s.length?s[Math.min(s.length-1,Math.round(i/(this.n-1)*(s.length-1)))]:0;this.v[i]=s.length>1&&b>a?.12+.95*(k-a)/(b-a):.30;}this.sobe=Number(d.variacao)>=0;this.forte=Math.min(1,Math.abs(Number(d.variacao)||0)/3);}
  anda(dt,t){const q=this.fio.geometry.attributes.position;for(let i=0;i<this.n;i++){const h=this.h[i]=damp(this.h[i],this.v[i],2.6+i*.1,dt),x=(i/(this.n-1)-.5)*1.86;por(this.b,i,x,-.60+h/2,0,.046,h,.16);this.b.setColorAt(i,COR.setRGB(1,1,1).multiplyScalar(.35+.9*Math.pow(i/(this.n-1),2)));q.setXYZ(i,x,-.56+h,.12);}q.needsUpdate=true;this.b.instanceMatrix.needsUpdate=true;this.b.instanceColor.needsUpdate=true;const y=-.60+this.h[this.n-1];this.seta.position.set(.93,y+(this.sobe?.10:.44)+Math.sin(t*2.6)*.04,0);this.seta.rotation.set(this.sobe?0:Math.PI,t*1.1,0);this.ms.uniforms.uTone={value:COR.clone().set(this.sobe?'#45f59a':'#ff5b62')};this.root.rotation.y=-.42+Math.sin(t*.35)*.16;}
}
// -- placar: dois escudos e a bola entre eles ------------------------------------------------------------------------------------
class Placar extends Peca{
  montar(){const g=geo('escudoP',()=>{const s=new THREE.Shape();s.moveTo(-.34,.42);s.quadraticCurveTo(0,.50,.34,.42);s.lineTo(.34,.02);s.quadraticCurveTo(.30,-.30,0,-.50);s.quadraticCurveTo(-.30,-.30,-.34,.02);s.closePath();return grosso(s,.12,.03);});this.e=[-1,1].map(l=>{const p=new THREE.Group(),m=this.solido(g,p,{uLuz:{value:1.1}});m.material.uniforms.uTone={value:new THREE.Color()};this.linhas([V(-.24,.30,.10),V(.24,.30,.10)],{ganho:.9,pai:p});p.position.set(l*.58,.02,0);this.root.add(p);return {p,m,l,pulo:0};});this.bola=this.solido(geo('bolaF',()=>ordem(new THREE.IcosahedronGeometry(.15,1))),this.root,{uLuz:{value:1.5}});this.bola.add(new THREE.LineSegments(geo('bolaL',()=>new THREE.EdgesGeometry(new THREE.IcosahedronGeometry(.153,1),1)),this.material(LINHA_F,luz,{uGanho:{value:.9},uCorre:{value:0}},LINHA_V)));this.campo=this.disco('void main(){vec2 p=(vUv*2.-1.)*vec2(1.,1.5);float w=fwidth(p.x)*1.4;vec2 a=abs(p);float o=smoothstep(w+.006,0.,abs(max(a.x-.92,a.y-.66)))+smoothstep(w+.006,0.,a.x)*step(a.y,.66)+smoothstep(w+.006,0.,abs(length(p)-.22))+smoothstep(w+.006,0.,abs(max(abs(a.x-.80)-.12,a.y-.30)))*step(a.x,.93);float vivo=exp(-pow(fract(uTime*.4)*1.4-length(p),2.)*60.)*uA;gl_FragColor=vec4(uTone*(o*.5+vivo*.5)*uAlive*uBuild,1.);}',1.1);this.campo.position.y=-.62;}
  dados(d,novo){const g=[Number(d.a),Number(d.b)];if(!novo&&this.g)g.forEach((v,i)=>{if(v>this.g[i])this.e[i].pulo=1;});this.g=g;this.vivo=d.aovivo?1:0;this.cores=[d.cor_a,d.cor_b];}
  anda(dt,t){this.campo.u.uA.value=damp(this.campo.u.uA.value,this.vivo||0,2,dt);for(const [i,e] of this.e.entries()){e.pulo=damp(e.pulo,0,1.1,dt);const c=this.cores?.[i];e.m.material.uniforms.uTone.value.set(c||'#ffffff').lerp(this.u.uTone.value,c?.25:1);e.p.position.y=.04+Math.sin(t*1.1+i*2)*.03+Math.abs(Math.sin(t*9))*e.pulo*.20;e.p.rotation.set(0,-e.l*.28+Math.sin(t*.6+i)*.16+e.pulo*Math.sin(t*12)*.4,0);e.p.scale.setScalar(1+e.pulo*.12);}const k=Math.sin(t*(this.vivo?1.7:.7));this.bola.position.set(k*.24,-.44+Math.abs(Math.cos(t*(this.vivo?1.7:.7)*2))*.14,.34);this.bola.rotation.set(t*2,0,-k*4);}
}
// -- casa: maquete com as luzes de verdade ---------------------------------------------------------------------------------------
class Casa extends Peca{
  montar(){this.c=new THREE.Group();this.c.rotation.x=.20;this.root.add(this.c);const s=(g,x,y,z,m={})=>{const o=this.solido(g,this.c,{uLuz:{value:.62},...m});o.position.set(x,y,z);return o;};s(geo('paredes',()=>ordem(new THREE.BoxGeometry(1.05,.62,.80))),0,-.25,0);s(geo('telhado',()=>{const t=new THREE.Shape();t.moveTo(-.66,0);t.lineTo(0,.46);t.lineTo(.66,0);t.closePath();return grosso(t,.96,.015);}),0,.07,0,{uLuz:{value:1.0}});s(geo('chamine',()=>ordem(new THREE.BoxGeometry(.11,.30,.11))),.32,.38,-.12);s(geo('anexo',()=>ordem(new THREE.BoxGeometry(.46,.40,.56))),.74,-.36,.06,{uLuz:{value:.5}});
    this.j=[[-.30,-.20,.405],[.30,-.20,.405],[0,-.34,.405],[.74,-.34,.345],[-.53,-.20,0,1],[-.30,-.20,-.405],[.30,-.20,-.405],[.975,-.34,.06,1]];this.janelas=this.muitos(geo('janela',()=>new THREE.PlaneGeometry(.19,.20)),this.j.length,BASE+'void main(){vec2 q=abs(vUv-.5);float cruz=1.-max(smoothstep(.05,.02,q.x),smoothstep(.05,.02,q.y))*.75,f=smoothstep(.5,.42,max(q.x,q.y));gl_FragColor=vec4((vec3(1.,.74,.36)*vT.r*2.0*cruz+uTone*.10)*f*uAlive*uBuild,1.);}',{},this.c,luz);this.janelas.material.side=THREE.DoubleSide;this.acesa=new Float32Array(this.j.length);this.luzes=this.j.map(([x,y,z])=>{const h=this.halo(new THREE.Color('#ffb55a'),.26,0,3.5,this.c);h.position.set(x,y,z*1.1);return h;});
    this.chao=this.disco('void main(){vec2 p=vUv*2.-1.;float r=length(p),w=fwidth(r);if(r>1.)discard;gl_FragColor=vec4(uTone*(smoothstep(.012+w,0.,abs(r-.97))*.8+smoothstep(.006+w,0.,abs(r-.86))*.3+(1.-r)*.05)*uAlive*uBuild,1.);}',1.12,this.c);this.chao.position.y=-.57;this.fumaca=this.poeira(22,r=>[[.32+(r()-.5)*.06,.55,-.12],[.15+r()*.2,.55,(r()-.5)*.2]],{ritmo:.18,grao:.05,ganho:.35,pai:this.c});this.wifi=[.20,.30,.40].map((r,i)=>{const l=this.linhas(Array.from({length:17},(_,k)=>{const a=Math.PI*(.25+.5*k/16);return V(Math.cos(a)*r,Math.sin(a)*r,0);}),{ganho:1,pai:this.c});l.position.set(0,.46,0);return l;});}
  dados(d){const n=Math.max(0,Number(d.acesas)||0);this.q=n?Math.max(1,Math.min(this.j.length,n)):0;}
  anda(dt,t){this.j.forEach(([x,y,z,lado],i)=>{const on=i<(this.q||0)?1:0;this.acesa[i]=damp(this.acesa[i],on,on?4:2.2,dt);const pisca=on&&this.acesa[i]<.6?(Math.sin(t*50)>0?1:.4):1;por(this.janelas,i,x,y,z,1,undefined,undefined,0,lado?Math.PI/2:0);this.janelas.setColorAt(i,COR.setRGB(this.acesa[i]*pisca,0,0));this.luzes[i].u.uForca.value=this.acesa[i]*.5;});this.janelas.instanceMatrix.needsUpdate=true;this.janelas.instanceColor.needsUpdate=true;this.wifi.forEach((l,i)=>{l.u.uGanho.value=.15+1.1*Math.max(0,Math.sin(t*2.4-i*.8));});this.c.rotation.y=-.55+Math.sin(t*.22)*.55;}
}
// -- relogio: engrenagens e a volta dos segundos -----------------------------------------------------------------------------------
class Relogio extends Peca{
  montar(){const g=forma('engrenagem');this.g=[[0,.02,.46,1,0],[.60,.36,.27,-1.7,.16],[-.52,-.42,.30,-1.55,.10],[.46,-.52,.20,2.3,.05]].map(([x,y,s,v,f])=>{const o=this.solido(g,this.root,{uLuz:{value:.85}});o.position.set(x,y,(s-.3)*.3);o.scale.setScalar(s);o.v=v;o.f=f;return o;});this.seg=this.muitos(geo('tique',()=>ordem(new THREE.BoxGeometry(.018,.085,.05))),60);this.root.rotation.set(-.12,.30,0);this.ponta=this.halo(this.u.uHot.value,.22,1.4,6);this.min=new Numero(this.u);}
  anda(dt,t){const n=new Date(),s=n.getSeconds()+n.getMilliseconds()/1000,passo=Math.floor(s)+Math.min(1,(s%1)*6);for(const o of this.g){o.rotation.z=(passo*.105+o.f)*o.v;}for(let i=0;i<60;i++){const a=Math.PI/2-i/60*TAU,d=(s-i+60)%60,on=i<=s,l=(on?.55:.10)+1.4*Math.exp(-d*.9),cheio=i%5===0;por(this.seg,i,Math.cos(a)*.98,Math.sin(a)*.98,0,1,cheio?1.5:1,1,0,0,a-Math.PI/2);this.seg.setColorAt(i,COR.setRGB(1,1,1).multiplyScalar(l));}this.seg.instanceMatrix.needsUpdate=true;this.seg.instanceColor.needsUpdate=true;const a=Math.PI/2-s/60*TAU;this.ponta.position.set(Math.cos(a)*.98,Math.sin(a)*.98,.03);this.root.rotation.y=.28+Math.sin(t*.4)*.14;}
}
// -- contagem: ampulheta que esvazia no tempo certo ------------------------------------------------------------------------------------
class Ampulheta extends Peca{
  montar(){const perfil=[[.02,0],[.10,.10],[.34,.36],[.46,.62],[.47,.86]],pts=[...perfil.slice().reverse().map(([r,y])=>new THREE.Vector2(r,-y)),...perfil.slice(1).map(([r,y])=>new THREE.Vector2(r,y))];this.a=new THREE.Group();this.root.add(this.a);this.vidro(geo('ampola',()=>new THREE.LatheGeometry(new THREE.SplineCurve(pts).getPoints(60),48)),this.a);for(const y of [-.90,.90]){const b=this.solido(geo('tampa',()=>ordem(new THREE.CylinderGeometry(.56,.56,.07,6,1))),this.a,{uLuz:{value:1.0}});b.position.y=y;}for(let i=0;i<3;i++){const c=this.solido(geo('haste',()=>ordem(new THREE.CylinderGeometry(.022,.022,1.8,8,1))),this.a);const a=i/3*TAU;c.position.set(Math.cos(a)*.52,0,Math.sin(a)*.52);}
    const n=1500,p=new Float32Array(n*3),r=seeded(8),f=new Float32Array(n);for(let i=0;i<n;i++){const a=r()*TAU,d=Math.sqrt(r());p.set([Math.cos(a)*d,(i+.5)/n,Math.sin(a)*d],i*3);f[i]=r();}const g=this.solto(new THREE.BufferGeometry());g.setAttribute('position',new THREE.BufferAttribute(p,3));g.setAttribute('aFase',new THREE.BufferAttribute(f,1));this.ar={uResta:{value:1}};
    const pts2=new THREE.Points(g,this.material('uniform vec3 uTone,uHot;uniform float uAlive,uBuild;varying float vA,vQ;void main(){vec2 q=gl_PointCoord*2.-1.;float r=dot(q,q);if(r>1.||vA<.01)discard;gl_FragColor=vec4(mix(uTone,uHot,vQ)*(1.-r)*vA*.55*uAlive*uBuild,1.);}',luz,this.ar,`attribute float aFase;uniform float uTime,uPix,uResta;varying float vA,vQ;float raio(float y){y=abs(y);return .05+.40*smoothstep(.02,.62,y);}void main(){float id=position.y;vec3 p;vA=1.;vQ=.15;float volta=1.-uResta;if(id>.94){float t=fract(aFase+uTime*1.3);p=vec3(position.x*.018,mix(.02,-.80+volta*.35,t*t),position.z*.018);vA=step(.002,uResta)*2.;vQ=.8;}else if(id<uResta*.94){float y=id/.94*.62+.06;p=vec3(position.x*raio(y)*.92,y,position.z*raio(y)*.92);}else{float k=(.94-id)/.94;float d=length(position.xz);float y=-.80+k*.62*(1.-.35*d);p=vec3(position.x*raio(y)*.94,y,position.z*raio(y)*.94);}vec4 mv=modelViewMatrix*vec4(p,1.);gl_Position=projectionMatrix*mv;gl_PointSize=uPix*.030*length(modelMatrix[0].xyz)/max(.2,-mv.z);}`));pts2.frustumCulled=false;this.a.add(pts2);this.a.scale.setScalar(.95);}
  dados(d){this.fim=Number(d.fim)||0;this.total=Math.max(1,Number(d.total)||60);}
  anda(dt,t){const r=clamp((this.fim-Date.now()/1000)/this.total);this.ar.uResta.value=r;this.a.rotation.set(.16,t*.35,Math.sin(t*.8)*.03+(r<=0?Math.sin(t*22)*.05:0));}
}

// Ferramentas para as pecas do acervo, em outro arquivo.
export const kit={TAU,V,COR,luz,corpo,por,geo,ordem,arredondado,grosso,VERT,BASE,SOLIDO,VIDRO,LINHA_V,LINHA_F,P,Q,S,M};
export const PECAS={weather:Clima,system:Sistema,tasks:Tarefas,calendar:Agenda,gmail:Correio,whatsapp:Conversa,news:Noticias,files:Arquivos,memory:Memoria,search:Dados,data:Dados,note:Nota,photo:Foto,market:Mercado,score:Placar,home:Casa,clock:Relogio,timer:Ampulheta};
// Estas sao a propria moldura: o texto ou a imagem vai por dentro delas.
export const CHEIAS=new Set(['note','photo']);
