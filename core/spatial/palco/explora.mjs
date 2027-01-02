// Exploracao: o Sistema Solar inteiro na tela e, a um clique ou a uma palavra, cada astro de
// perto, com a superficie real (Solar System Scope, CC BY 4.0), a luz do Sol e um efeito so dele.
// O Jarvis encolhe para o canto e vira o guia. Tamanhos e distancias sao artisticos.
import * as THREE from 'three';
import {NOISE,comum,clamp,damp,ease,seeded} from './ruido.mjs';
import {PLANET_FACTS} from '../planet-facts.mjs';
import {ICONES} from './dados.mjs';
import {avisar} from './entrada.mjs';

const SOL=new THREE.Vector3(-5.35,.10,-1.4),PLANO=.30;
// d: distancia do Sol; a: angulo na orbita; r: raio na vista geral; tom; ar: forca da atmosfera;
// eixo: inclinacao; giro: voltas; tipo: ramos do material; vento: particulas dele; luas: [raio,distancia,velocidade,cor]
const ASTROS={
  sun:{d:0,a:0,r:1.75,tom:'#ffb24a',ar:0,eixo:.12,giro:.03,tipo:'SOL',vento:3,luas:[]},
  mercury:{d:2.50,a:-.36,r:.155,tom:'#d9b48c',ar:.10,eixo:.01,giro:.05,tipo:'ROCHA',vento:1,luas:[]},
  venus:{d:3.12,a:.44,r:.245,tom:'#ffd08a',ar:.95,eixo:.05,giro:-.05,tipo:'VENUS',vento:0,luas:[]},
  earth:{d:3.92,a:-.28,r:.275,tom:'#6fb8ff',ar:1,eixo:.41,giro:.07,tipo:'TERRA',vento:5,luas:[]},
  mars:{d:4.66,a:.30,r:.205,tom:'#ff9a66',ar:.42,eixo:.44,giro:.07,tipo:'MARTE',vento:2,luas:[[.045,1.46,1.1,'#b59a86'],[.03,1.78,.6,'#c7b3a2']]},
  jupiter:{d:5.80,a:-.09,r:.56,tom:'#ffd2a1',ar:.50,eixo:.05,giro:.13,tipo:'GAS',vento:0,luas:[[.052,1.34,.95,'#ffe08a'],[.046,1.50,.72,'#dfe9f2'],[.072,1.70,.50,'#b9a68e'],[.066,1.92,.36,'#8d8177']]},
  saturn:{d:7.48,a:.17,r:.44,tom:'#f4deb0',ar:.38,eixo:.47,giro:.12,tipo:'GAS',vento:4,luas:[[.060,2.62,.34,'#e8b25e']]},
  uranus:{d:8.98,a:-.15,r:.335,tom:'#9ceef0',ar:.60,eixo:1.71,giro:.08,tipo:'GELO',vento:6,luas:[[.036,1.62,.5,'#cfd8dc'],[.034,1.86,.38,'#b7c4cb']]},
  neptune:{d:10.05,a:.10,r:.325,tom:'#6d9dff',ar:.80,eixo:.49,giro:.10,tipo:'GELO',vento:7,luas:[[.055,1.74,-.45,'#e6d6d2']]},
  moon:{d:0,a:0,r:.080,tom:'#d7dee8',ar:0,eixo:.03,giro:.02,tipo:'ROCHA',vento:0,luas:[]},
};
export const ORDEM=['sun','mercury','venus','earth','moon','mars','jupiter','saturn','uranus','neptune'];
const V=`varying vec3 vN,vV,vP,vM;varying vec2 vUv;void main(){vUv=uv;vP=position;vec4 mv=modelViewMatrix*vec4(position,1.);vM=mv.xyz;vN=normalMatrix*normal;vV=-mv.xyz;gl_Position=projectionMatrix*mv;}`;
const F=`uniform sampler2D uMap,uNuvens;uniform vec3 uTom,uLuz;uniform float uTime,uHas,uFade,uFoco,uAr;varying vec3 vN,vV,vP,vM;varying vec2 vUv;${NOISE}
vec3 cru(vec2 u){return mix(vec3(.5),texture2D(uMap,u).rgb,uHas);}
float alto(vec2 u){return dot(cru(u),vec3(.3,.59,.11));}
void main(){vec3 g=normalize(vN),n=g,v=normalize(vV),L=normalize(uLuz);vec2 u=vUv;float lat=vP.y;
#ifdef GAS
  float corre=sin(lat*19.)*.6+sin(lat*7.3+1.7)*.4;u.x+=uTime*.0042*corre;vec3 w=vec3(vUv.x*46.+uTime*.10*corre,vUv.y*40.,uTime*.05);u+=vec2(snoise(w),snoise(w.yxz+7.))*vec2(.0040,.0032);
#endif
#ifdef GELO
  float corre=cos(lat*5.)*1.4;u.x+=uTime*.006*corre;
#endif
  vec3 c0=pow(cru(u),vec3(2.05))*.92;if(uHas<.5)c0=uTom*.42;
#if defined(ROCHA)||defined(MARTE)||defined(TERRA)
  float f=fbm3(vP*9.)*.5+fbm3(vP.zxy*23.)*.32+fbm3(vP.yzx*57.)*.18;c0*=1.+f*.50*(.35+.65*uFoco);
  vec2 dx=dFdx(u),dy=dFdy(u);if(abs(dx.x)+abs(dy.x)<.15){float h=alto(u)+f*.10;vec2 dh=vec2(alto(u+dx)+(f+dFdx(f))*.10-h,alto(u+dy)+(f+dFdy(f))*.10-h)*uFoco*.16;vec3 sx=dFdx(vM),sy=dFdy(vM),r1=cross(sy,n),r2=cross(n,sx);float d=dot(sx,r1);n=normalize(abs(d)*n-sign(d)*(dh.x*r1+dh.y*r2));}
#endif
  float luz=dot(n,L),dia=smoothstep(-.12,.24,dot(g,L)),dif=max(0.,luz)*dia;vec3 c=c0*(pow(dif,.86)*1.12+.008);
  c+=c0*vec3(1.,.40,.16)*smoothstep(-.02,.10,luz)*smoothstep(.34,.08,luz)*.35*uAr;
#ifdef TERRA
  vec3 k=cru(u);float agua=smoothstep(.015,.10,k.b-max(k.r,k.g*.88));vec2 nu=vec2(u.x-uTime*.0018,u.y);float nuvem=texture2D(uNuvens,nu).r*uHas,sombra=texture2D(uNuvens,nu+vec2(.0050,.0022)).r*uHas;
  c*=1.-.60*sombra*dia;c+=agua*pow(max(0.,dot(reflect(-L,n),v)),34.)*vec3(1.,.84,.58)*.75*dia;c=mix(c,vec3(.95,.98,1.04)*(max(0.,dot(g,L))*dia*.92+.006),smoothstep(.10,.80,nuvem)*.94);
  float cidade=(1.-agua)*pow(vnoise(vUv*vec2(900.,450.)),6.)*smoothstep(.46,.74,vnoise(vUv*vec2(70.,35.)+5.))*smoothstep(.93,.45,abs(lat));c+=vec3(1.,.62,.24)*cidade*26.*(1.-dia)*(1.-nuvem*.8);
  float pol=abs(lat),cort=fbm3(vec3(vUv.x*26.+uTime*.10,uTime*.12,3.))*.5+.5;c+=mix(vec3(.15,1.,.55),vec3(.55,.3,1.),smoothstep(.86,.96,pol))*smoothstep(.055,0.,abs(pol-.90-.02*sin(vUv.x*19.+uTime*.3)))*cort*cort*1.1*(1.-dia*.9);
#endif
#ifdef VENUS
  float ny=fbm3(vec3(vUv.x*11.-uTime*.05,vUv.y*15.,uTime*.03))*.5+fbm3(vec3(vUv.x*25.-uTime*.09,vUv.y*40.,4.+uTime*.05))*.35;c*=1.+ny*.85;float q=floor(uTime*6.),raio=step(.86,hash11(q*1.7))*smoothstep(.66,.90,vnoise(vP.xy*4.+q*3.7));c+=vec3(.80,.86,1.)*raio*1.5*(1.-dia*.75);
#endif
#ifdef MARTE
  float po=smoothstep(.50,.82,fbm2(vec2(vUv.x*13.-uTime*.07,vUv.y*9.)+fbm2(vUv*21.+uTime*.02)*.9))*smoothstep(.95,.35,abs(lat));c=mix(c,vec3(.66,.34,.16)*(dif*1.05+.010),po*.58);
#endif
#ifdef GELO
  float ris=smoothstep(.56,.86,vnoise(vec2(vUv.x*15.+uTime*.14*corre,lat*36.)))*smoothstep(.9,.3,abs(lat));c+=vec3(.85,.95,1.)*ris*dif*.28;
#endif
  float fr=pow(1.-clamp(dot(g,v),0.,1.),3.);c+=uTom*fr*(uAr*(.05+.80*dia)+.07);gl_FragColor=vec4(c*uFade,1.);}`;
const SOL_F=`uniform sampler2D uMap;uniform float uTime,uHas,uFade;varying vec3 vN,vV,vP,vM;varying vec2 vUv;${NOISE}
void main(){vec3 n=normalize(vN);float mu=clamp(dot(n,normalize(vV)),0.,1.);vec3 q=vP*3.;float a=fbm3(q+vec3(0.,0.,uTime*.09)),b=snoise(vP.zxy*13.+vec3(0.,uTime*.10,uTime*.22)),m=dot(texture2D(uMap,vUv+vec2(a,b)*.006+vec2(uTime*.0008,0.)).rgb,vec3(.34))*uHas;
  float t=clamp(.20+a*.62+b*.20+m*.52,0.,1.);vec3 c=mix(vec3(1.,.22,.02),vec3(1.,.62,.16),smoothstep(.05,.55,t));c=mix(c,vec3(1.,.95,.74),smoothstep(.50,.98,t));c*=.30+.62*pow(mu,.55);c+=vec3(1.,.36,.08)*pow(1.-mu,2.2)*.55;c*=.80+.34*a;gl_FragColor=vec4(c*uFade,1.);}`;
// Um quadro virado para a camera: coroa do Sol, ou atmosfera e mira dos outros astros.
const QV=`varying vec2 vQ;void main(){vQ=position.xy;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`;
const COROA=`uniform float uTime,uFade,uSil;varying vec2 vQ;${NOISE}
void main(){float d=length(vQ)/uSil,a=atan(vQ.y,vQ.x);vec2 k=vec2(cos(a),sin(a));float r=fbm3(vec3(k*2.6,uTime*.05+d*.35))*.5+.5,s=fbm3(vec3(k*8.,uTime*.08-d*.9))*.5+.5;float e=max(d-1.,0.),h=exp(-e*3.1)*(.45+.95*r*s)+exp(-e*11.)*.75;
  float l=smoothstep(.62,.95,fbm2(k*3.1+uTime*.03))*exp(-pow((d-1.10-.05*sin(uTime*.5+a*3.))*18.,2.))*1.5;vec3 c=mix(vec3(1.,.34,.07),vec3(1.,.72,.34),exp(-e*4.))*h*.62+vec3(1.,.36,.10)*l;gl_FragColor=vec4(c*step(.93,d)*smoothstep(2.95,1.9,d)*uFade,1.);}`;
const HALO=`uniform vec3 uTom,uLuz;uniform float uTime,uFade,uSil,uAr,uFoco;varying vec2 vQ;
void main(){float d=length(vQ)/uSil,w=fwidth(d);vec2 p=vQ/max(length(vQ),1e-4);float lado=.10+.90*smoothstep(-.55,.75,dot(p,normalize(uLuz.xy+1e-4)));float e=max(d-1.,0.),h=step(.93,d)*(exp(-e*20.)*.95+exp(-e*5.5)*.22)*uAr*lado;
  float a=atan(vQ.y,vQ.x)/6.28318+.5,r1=smoothstep(.006+w,.002,abs(d-1.36))*step(fract(a*2.+uTime*.018),.36),r2=smoothstep(.016+w,.010,abs(d-1.45))*step(.5,fract(a*120.))*.35,r3=smoothstep(.005+w,.0015,abs(d-1.52))*step(.72,fract(a*3.-uTime*.03));
  gl_FragColor=vec4(uTom*(h+(r1*.30+r2*.16+r3*.26)*uFoco)*uFade,1.);}`;
const ANEL_V=`varying vec3 vP;void main(){vP=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`;
const ANEL_F=`uniform vec3 uTom,uLuzL;uniform float uTime,uFade,uFino;varying vec3 vP;${NOISE}
void main(){float r=length(vP.xy),t=(r-1.24)/1.06;float b=.30+.70*vnoise(vec2(r*52.,1.))*(.55+.45*vnoise(vec2(r*190.,7.)));b*=smoothstep(0.,.06,t)*smoothstep(1.,.95,t);b*=1.-.94*smoothstep(.018,.008,abs(r-1.955));b*=mix(.42,1.,smoothstep(.20,.34,t));
  if(uFino>.5)b=.9*(smoothstep(.012,.003,abs(r-1.62))+smoothstep(.010,.003,abs(r-1.74))*.7+smoothstep(.016,.004,abs(r-1.98)));
  vec3 L=normalize(uLuzL);float ao=dot(vP,L),fora=length(cross(vP,L));float sombra=ao<0.?smoothstep(.96,1.05,fora):1.;float a=atan(vP.y,vP.x),brilha=step(.985,hash21(floor(vec2(a*260.+uTime*3./r,r*70.))))*b*2.2*step(uFino,.5);
  vec3 c=mix(uTom*.78,vec3(1.,.95,.86),b*.5)*b*(.10+1.05*sombra)+vec3(1.)*brilha*sombra;gl_FragColor=vec4(c*uFade,clamp(b*(uFino>.5?.8:1.15),0.,.94)*uFade);}`;
// Particulas de cada astro. uModo: 1 vento solar, 2 poeira, 3 erupcao, 4 gelo dos aneis, 5 satelites, 6 diamantes, 7 rajadas.
const VENTO_V=`attribute vec4 aS;uniform float uTime,uModo,uPix,uFade;uniform vec3 uDir;varying float vA,vQuente;
void main(){vec3 p=vec3(0.);float t=uTime,a=1.,s=1.;vQuente=aS.w;
  if(uModo<1.5){vec3 u=normalize(cross(uDir,vec3(.1,1.,.2))),w=cross(uDir,u);float k=fract(aS.x+t*(.10+.10*aS.y)),x=mix(4.2,-4.8,k);float r=.1+aS.z*2.6,f=aS.w*6.283;float perto=exp(-x*x*.55)*step(r,1.9);r=mix(r,max(r,1.10+.35*aS.y)+.1,clamp(perto+step(x,0.)*exp(x*.35)*step(r,1.3),0.,1.));p=uDir*x+u*cos(f)*r+w*sin(f)*r;a=smoothstep(0.,.12,k)*smoothstep(1.,.75,k)*.8;s=.8;}
  else if(uModo<2.5){float r=1.02+.16*aS.y*aS.y,f=aS.x*6.283+t*(.16+.14*aS.z)/r,l=(aS.w-.5)*1.7+.10*sin(f*3.+t*.4);p=vec3(cos(f)*cos(l),sin(l),sin(f)*cos(l))*r;a=.55*(.4+.6*aS.z);s=1.5;}
  else if(uModo<3.5){float k=fract(aS.x+t*(.05+.07*aS.y)),f=aS.z*6.283,l=asin(aS.w*2.-1.)*.8,r=1.+k*k*1.5;f+=k*.6*(aS.y-.5);p=vec3(cos(f)*cos(l),sin(l),sin(f)*cos(l))*r;a=(1.-k)*(1.-k);s=1.5;}
  else if(uModo<4.5){float r=1.28+aS.y*1.0,f=aS.x*6.283+t*.16/pow(r,1.5);p=vec3(cos(f)*r,(aS.z-.5)*.02,sin(f)*r);a=step(.72,fract(aS.w+t*.35+aS.x*7.))*.95;s=.9;}
  else if(uModo<5.5){float i=aS.y*3.1416,f=aS.x*6.283+t*(.22+.25*aS.z),r=1.10+.42*aS.w*aS.w;vec3 q=vec3(cos(f),0.,sin(f))*r;p=vec3(q.x,q.z*sin(i),q.z*cos(i));a=step(aS.z,.34)*(.55+.45*sin(t*4.+aS.x*40.));s=.95;}
  else if(uModo<6.5){float k=fract(aS.x+t*.06*(.5+aS.y)),f=aS.z*6.283,l=(aS.w-.5)*2.4,r=1.50-.47*k;p=vec3(cos(f+t*.05)*cos(l),sin(l),sin(f+t*.05)*cos(l))*r;a=pow(abs(sin(t*2.6+aS.x*60.)),9.)*smoothstep(0.,.15,k)*smoothstep(1.,.85,k);s=1.5;}
  else{float l=(aS.w-.5)*2.2,f=aS.x*6.283-t*(.5+.9*aS.z)*(cos(l*2.2)),r=1.015+.05*aS.y;p=vec3(cos(f)*cos(l),sin(l),sin(f)*cos(l))*r;a=.5*aS.z;s=.8;}
  vA=a*uFade;vec4 mv=modelViewMatrix*vec4(p,1.);gl_Position=projectionMatrix*mv;gl_PointSize=clamp(uPix*s*2.3*(.6+.8*aS.y)*8.6/max(.5,-mv.z),1.,9.);}`;
const VENTO_F=`uniform vec3 uTom;uniform float uModo;varying float vA,vQuente;void main(){vec2 p=gl_PointCoord*2.-1.;float d=dot(p,p);if(d>1.)discard;vec3 c=uModo<3.5&&uModo>2.5?mix(vec3(1.,.30,.06),vec3(1.,.85,.5),vQuente):mix(uTom,vec3(1.),.35+.5*vQuente);gl_FragColor=vec4(c*vA*(1.-d)*1.5,1.);}`;
const ORB_V=`attribute float aA;uniform float uA;varying float vK;void main(){float d=abs(mod(aA-uA+3.14159,6.28318)-3.14159);vK=.07+.50*exp(-d*2.6);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`;
const ORB_F=`uniform vec3 uTom;uniform float uFade;varying float vK;void main(){gl_FragColor=vec4(uTom*vK*uFade,1.);}`;
const CEU_F=`uniform float uFade,uTime;varying vec3 vP;${NOISE}
void main(){vec3 d=normalize(vP);float faixa=exp(-pow((d.y*.86+d.x*.42)*2.6,2.));vec2 q=vec2(d.x-d.z*.3,d.y)*3.4;float a=fbm2(q+fbm2(q*1.7)*.9),b=fbm2(q*2.6+4.);vec3 c=mix(vec3(.006,.012,.034),vec3(.030,.018,.036),b)*faixa*a*1.25+vec3(.020,.030,.058)*faixa*pow(b,4.)*1.3;c*=1.-.75*smoothstep(.45,.75,fbm2(q*3.1+9.))*faixa;gl_FragColor=vec4(c*uFade,1.);}`;
const EST_V=`attribute vec4 aS;uniform float uTime,uPix,uFade;varying vec3 vC;void main(){vec4 mv=modelViewMatrix*vec4(position,1.);gl_Position=projectionMatrix*mv;float b=pow(aS.x,7.);gl_PointSize=uPix*(1.1+3.1*b);vC=mix(vec3(.62,.76,1.),vec3(1.,.86,.66),aS.y)*(.16+1.5*b)*(.80+.20*sin(uTime*(.5+2.*aS.z)+aS.w*40.))*uFade;}`;
const EST_F=`varying vec3 vC;void main(){vec2 p=gl_PointCoord*2.-1.;float d=dot(p,p);if(d>1.)discard;gl_FragColor=vec4(vC*(1.-d),1.);}`;
const soma={transparent:true,depthWrite:false,blending:THREE.AdditiveBlending};
const safe=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'})[c]),svg=n=>`<svg viewBox="0 0 24 24" aria-hidden="true">${ICONES[n]?.corpo||''}</svg>`;
const MEDIDAS=[['diameter','Diâmetro'],['distancia','Distância'],['gravidade','Gravidade'],['temperatura','Temperatura'],['dia','Um dia'],['year','Um ano'],['luas','Luas']];

export class Explora{
  constructor(palco,host){
    this.palco=palco;this.host=host;this.nos=new Map();this.ativo=false;this.foco=null;this.mix=0;this.chega=0;this.t=0;this.c=new THREE.Vector3();this.s=0;this.viagem=null;this.giro={x:0,y:0,vx:0,vy:0};this.zoom=1;this.zoomAlvo=1;this.sobre=null;this.fc=0;
    this.root=new THREE.Group();this.ceu=new THREE.Group();this.root.visible=this.ceu.visible=false;palco.scene.add(this.ceu,this.root);this.montarTela();palco.hooks.push(dt=>this.passo(dt));
  }
  // -- tela -----------------------------------------------------------------
  montarTela(){
    const r=this.dom=document.createElement('div');r.className='explora';r.innerHTML=`<header><p><b>Sistema Solar</b><span>Clique num astro ou diga o nome dele. Diga "próximo", "outra" ou "sair".</span></p></header><div class="nomes"></div><aside aria-live="polite"></aside>`;
    this.host.append(r);this.nomes=r.querySelector('.nomes');this.ficha=r.querySelector('aside');this.titulo=r.querySelector('header p');
    for(const id of ORDEM){const b=document.createElement('button');b.type='button';b.dataset.x='ir';b.dataset.id=id;b.innerHTML=`<b>${safe(PLANET_FACTS[id].name)}</b><span>${safe(PLANET_FACTS[id].type)}</span>`;this.nomes.append(b);}
    r.addEventListener('click',e=>{const b=e.target.closest('[data-x]');if(!b)return;e.stopPropagation();this.acao(b.dataset.x,b.dataset.id);});
    r.addEventListener('pointerover',e=>{const b=e.target.closest('[data-x=ir]');this.sobre=b?b.dataset.id:null;});
    const h=this.host;
    h.addEventListener('pointerdown',e=>{if(!this.ativo||e.target.closest('button,aside,nav'))return;this.puxa={x:e.clientX,y:e.clientY,andou:0};});
    addEventListener('pointermove',e=>{if(!this.ativo)return;const p=this.puxa;if(p){const dx=e.clientX-p.x,dy=e.clientY-p.y;p.x=e.clientX;p.y=e.clientY;p.andou+=Math.abs(dx)+Math.abs(dy);if(this.foco){this.giro.vx=dx*.006;this.giro.vy=dy*.004;this.giro.x+=this.giro.vx;this.giro.y=clamp(this.giro.y+this.giro.vy,-.9,.9);}}else if(!e.target.closest?.('button,aside,nav'))this.sobre=this.foco?null:this.achar(e.clientX,e.clientY);document.body.style.cursor=p&&this.foco?'grabbing':this.sobre&&!this.foco?'pointer':this.foco?'grab':'';});
    addEventListener('pointerup',e=>{const p=this.puxa;this.puxa=null;if(!this.ativo||!p||p.andou>7)return;const id=this.achar(e.clientX,e.clientY);if(id&&id!==this.foco)this.acao('ir',id);});
    addEventListener('wheel',e=>{if(!this.ativo)return;this.zoomAlvo=clamp(this.zoomAlvo*Math.exp(-e.deltaY*.0011),.62,1.75);if(this.foco&&this.zoomAlvo<.66&&e.deltaY>0){this.zoomAlvo=1;this.acao('geral');}},{passive:true});
    addEventListener('keydown',e=>{if(!this.ativo)return;const a={Escape:this.foco?'geral':'sair',ArrowRight:'depois',ArrowLeft:'antes'}[e.key];if(a){e.preventDefault();this.acao(a);}});
  }
  // Tudo que a pessoa faz aqui passa pelo aplicativo: a voz e a tela contam a mesma historia.
  acao(nome,id){
    if(nome==='ir'&&id){avisar('explorar',id);this.show(id);}
    else if(nome==='geral'){avisar('explorar','sistema');this.show(true);}
    else if(nome==='sair'){avisar('explorar','sair');this.show(null);}
    else if(nome==='antes'||nome==='depois'){const i=this.foco?ORDEM.indexOf(this.foco):nome==='depois'?-1:1,n=ORDEM.length;this.acao('ir',ORDEM[(i+(nome==='depois'?1:-1)+n)%n]);}
    else if(nome==='outra'){this.fc++;this.curiosidade();}
    else if(nome==='contar')avisar('explorar','contar:'+this.foco);
  }
  preencher(id){
    const f=PLANET_FACTS[id];this.fc=0;this.ficha.innerHTML=`<h2>${safe(f.name)}</h2><p class="tipo">${safe(f.type)}</p><p class="frase">${safe(f.frase)}</p><dl>${MEDIDAS.map(([k,n])=>`<div><dt>${safe(f.rotulos?.[k]||n)}</dt><dd>${safe(f[k])}</dd></div>`).join('')}</dl><div class="saber"><h3>${svg('sparkles')}Você sabia?<span></span></h3><p></p></div><p class="dica">${svg('mic')}Diga "outra", "conta mais" ou "ver todos".</p>`;this.curiosidade();
    this.ficha.style.setProperty('--c',ASTROS[id].tom);
  }
  curiosidade(){const l=PLANET_FACTS[this.foco]?.curiosidades||[],p=this.ficha.querySelector('.saber p');if(!p||!l.length)return;const i=this.fc%l.length;p.textContent=l[i];this.ficha.querySelector('.saber h3 span').textContent=`${i+1} de ${l.length}`;p.animate?.([{opacity:0,transform:'translateY(8px)'},{opacity:1,transform:'none'}],{duration:380,easing:'cubic-bezier(.2,.8,.2,1)'});}
  // -- cena -----------------------------------------------------------------
  textura(nome,u,tem){import(`./planetas/${nome}.mjs`).then(m=>{const im=new Image();im.onload=()=>{const t=new THREE.Texture(im);t.colorSpace=THREE.NoColorSpace;t.anisotropy=8;t.wrapS=THREE.RepeatWrapping;t.needsUpdate=true;u.value=t;if(tem)tem.value=1;};im.src=m.default;}).catch(()=>{});}
  construir(){
    if(this.nos.size)return;const r=seeded(31),pix=this.pix={value:1},T=this.tempo={value:0},bola=new THREE.SphereGeometry(1,112,72),quad=new THREE.PlaneGeometry(6,6),nada=new THREE.DataTexture(new Uint8Array([0,0,0,255]),1,1);nada.needsUpdate=true;
    const fade=this.fadeCeu={value:0},dome=new THREE.Mesh(new THREE.SphereGeometry(62,40,24),new THREE.ShaderMaterial({uniforms:{...comum,uFade:fade,uTime:T},vertexShader:ANEL_V,fragmentShader:CEU_F,side:THREE.BackSide,...soma,depthTest:false}));dome.renderOrder=-20;
    const n=2600,pos=new Float32Array(n*3),sem=new Float32Array(n*4),d=new THREE.Vector3();for(let i=0;i<n;i++){d.set(r()*2-1,r()*2-1,r()*2-1).normalize().multiplyScalar(58);if(i%3===0)d.y=d.y*.28-d.x*.42;pos.set([d.x,d.y,d.z],i*3);sem.set([r(),r(),r(),r()],i*4);}
    const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(pos,3));g.setAttribute('aS',new THREE.BufferAttribute(sem,4));const est=new THREE.Points(g,new THREE.ShaderMaterial({uniforms:{uTime:T,uPix:pix,uFade:fade},vertexShader:EST_V,fragmentShader:EST_F,...soma,depthTest:false}));est.renderOrder=-19;est.frustumCulled=dome.frustumCulled=false;this.ceu.add(dome,est);
    const gv=new THREE.BufferGeometry(),m=1100,sv=new Float32Array(m*4);for(let i=0;i<sv.length;i++)sv[i]=r();gv.setAttribute('position',new THREE.BufferAttribute(new Float32Array(m*3),3));gv.setAttribute('aS',new THREE.BufferAttribute(sv,4));
    for(const id of ORDEM){
      const a=ASTROS[id],u={...comum,uMap:{value:nada},uNuvens:{value:nada},uTom:{value:new THREE.Color(a.tom)},uLuz:{value:new THREE.Vector3(0,0,1)},uLuzL:{value:new THREE.Vector3(1,0,0)},uTime:T,uHas:{value:0},uFade:{value:0},uFoco:{value:0},uAr:{value:a.ar},uSil:{value:1},uPix:pix,uModo:{value:a.vento},uDir:{value:new THREE.Vector3(-1,0,0)},uFino:{value:id==='uranus'?1:0}};
      const no=new THREE.Group(),eixo=new THREE.Group(),corpo=new THREE.Mesh(bola,new THREE.ShaderMaterial({uniforms:u,defines:{[a.tipo]:1},vertexShader:V,fragmentShader:id==='sun'?SOL_F:F,transparent:true}));eixo.rotation.z=-a.eixo;eixo.add(corpo);no.add(eixo);this.textura(id,u.uMap,u.uHas);if(id==='earth')this.textura('nuvens',u.uNuvens);
      const halo=new THREE.Mesh(quad,new THREE.ShaderMaterial({uniforms:u,vertexShader:QV,fragmentShader:id==='sun'?COROA:HALO,...soma}));halo.renderOrder=3;no.add(halo);
      if(id==='saturn'||id==='uranus'){const anel=new THREE.Mesh(new THREE.RingGeometry(1.24,2.30,160,1),new THREE.ShaderMaterial({uniforms:u,vertexShader:ANEL_V,fragmentShader:ANEL_F,side:THREE.DoubleSide,transparent:true,depthWrite:false}));anel.rotation.x=Math.PI/2;anel.renderOrder=2;eixo.add(anel);eixo.rotation.x=id==='saturn'?.30:0;}
      let vento=null;if(a.vento){vento=new THREE.Points(gv,new THREE.ShaderMaterial({uniforms:u,vertexShader:VENTO_V,fragmentShader:VENTO_F,...soma}));vento.frustumCulled=false;vento.renderOrder=4;(a.vento===4||a.vento===2||a.vento===7?eixo:no).add(vento);}
      const luas=a.luas.map(([raio,dist,vel,tom],i)=>{const lu={...u,uMap:{value:nada},uHas:{value:0},uTom:{value:new THREE.Color(tom)},uAr:{value:0},uFoco:{value:0}},l=new THREE.Mesh(bola,new THREE.ShaderMaterial({uniforms:lu,defines:{ROCHA:1},vertexShader:V,fragmentShader:F,transparent:true}));l.scale.setScalar(raio);no.add(l);return {l,dist,vel,f:i*2.1+r()*3};});
      let orbita=null;if(a.d){const q=new Float32Array(361*3),an=new Float32Array(361);for(let i=0;i<=360;i++){const t=i/360*Math.PI*2;this.lugar(a.d,t,d);q.set([d.x,d.y,d.z],i*3);an[i]=t;}const go=new THREE.BufferGeometry();go.setAttribute('position',new THREE.BufferAttribute(q,3));go.setAttribute('aA',new THREE.BufferAttribute(an,1));orbita=new THREE.Line(go,new THREE.ShaderMaterial({uniforms:{uTom:u.uTom,uFade:{value:0},uA:{value:a.a}},vertexShader:ORB_V,fragmentShader:ORB_F,...soma}));orbita.frustumCulled=false;this.root.add(orbita);}
      this.root.add(no);this.nos.set(id,{id,a,u,no,eixo,corpo,halo,vento,luas,orbita,pos:new THREE.Vector3(),tela:{x:0,y:0,r:0},rotulo:this.nomes.querySelector(`[data-id=${id}]`),cresce:1,fade:0});
    }
    this.palco.preparar?.(this.ceu,this.root);
  }
  lugar(d,t,v){return v.set(SOL.x+d*Math.cos(t),SOL.y-d*Math.sin(t)*Math.sin(PLANO),SOL.z+d*Math.sin(t)*Math.cos(PLANO));}
  largo(){return innerWidth/innerHeight>1.25;}
  // Onde o astro em foco pousa, e com que raio.
  alvo(id){const w=this.largo(),k=Math.min(1,innerWidth/innerHeight/1.7);return {f:new THREE.Vector3(w?-1.42*k:0,w?.16:.85,0),r:(id==='saturn'?1.16:id==='uranus'?1.28:id==='sun'?1.62:1.66)*(w?Math.max(.7,k):.66)};}
  show(which){
    const id=typeof which==='string'&&ASTROS[which]?which:null,{rig,holo}=this.palco;
    if(!which){if(!this.ativo)return;this.ativo=false;this.foco=null;this.fim=0;delete this.dom.dataset.on;delete this.dom.dataset.foco;delete document.body.dataset.explorando;document.body.style.cursor='';this.viagem=null;this.palco.pulse(2.2);rig.worldTarget=1;return;}
    this.construir();if(!this.ativo){this.ativo=true;this.chega=0;this.c.set(0,0,0);this.s=0;this.mix=0;this.viagem=null;this.foco=null;this.zoom=this.zoomAlvo=1;this.dom.dataset.on='sim';document.body.dataset.explorando='sim';this.root.visible=this.ceu.visible=true;this.palco.pulse(3);}
    if(id!==this.foco||!this.viagem&&!id){const antes=this.foco;this.foco=id;this.giro={x:0,y:0,vx:0,vy:0};this.zoomAlvo=1;this.viagem={k:0,c:this.c.clone(),s:this.s,de:antes,T:antes&&id?2.1:1.7};if(id)this.preencher(id);}
    if(id)this.dom.dataset.foco=id;else delete this.dom.dataset.foco;for(const b of this.dom.querySelectorAll('nav [data-id]'))b.toggleAttribute('data-aqui',b.dataset.id===id);
    this.titulo.querySelector('span').textContent=id?'Arraste para girar. A roda do mouse aproxima.':'Clique num astro ou diga o nome dele';
  }
  achar(x,y){let melhor=null,menor=1e9;for(const n of this.nos.values()){if(n.fade<.3)continue;const d=Math.hypot(x-n.tela.x,y-n.tela.y),lim=Math.max(n.tela.r*1.2,20);if(d<lim&&d/lim<menor){menor=d/lim;melhor=n.id;}}return melhor;}
  passo(dt){
    const palco=this.palco,{rig,camera}=palco;palco.escuro=this.ativo||this.chega>.02;if(!this.ativo&&this.chega<=0){if(this.root.visible){this.root.visible=this.ceu.visible=false;this.s=0;this.c.set(0,0,0);}return;}
    // Pequeno no canto, o Jarvis precisa de menos pontos: todos eles juntos virariam um borrao.
    const gh=palco.holo.geometry,cheio=Math.min(palco.holo.count,palco.ritmo.nivel.count);gh.setDrawRange(0,Math.round(cheio*(this.ativo?.16:1)));palco.light.final.uniforms.uBloomGain.value=damp(palco.light.final.uniforms.uBloomGain.value,this.ativo?.25:.40,3,dt);
    this.t+=dt;this.tempo.value=this.t;const reduz=palco.state.motion==='reduced';this.chega=clamp(this.chega+(this.ativo?dt/1.9:-dt/.95));if(this.ativo)rig.worldTarget=0;
    const ce=this.fadeCeu.value=damp(this.fadeCeu.value,this.ativo?1:0,this.ativo?1.8:4.5,dt);this.ceu.rotation.y=this.t*.0025+rig.px*.02;this.ceu.rotation.x=rig.py*.012;this.pix.value=palco.ratio*palco.ritmo.nivel.scale*innerHeight/900;
    // A viagem: afasta, atravessa e pousa, sem nunca trocar de cena.
    this.mix=damp(this.mix,this.foco?1:0,reduz?30:2.6,dt);this.zoom=damp(this.zoom,this.zoomAlvo,6,dt);const k0=Math.min(1,innerWidth/innerHeight/1.72),destino=this.foco?this.alvo(this.foco):{f:new THREE.Vector3(),r:0},no=this.foco&&this.nos.get(this.foco),cA=no?no.pos:new THREE.Vector3(),sA=no?Math.log(destino.r/ASTROS[this.foco].r):Math.log(k0);
    this.F??=new THREE.Vector3();
    if(this.viagem){const v=this.viagem;v.k=Math.min(1,v.k+dt/(reduz?.01:v.T));const e=ease(v.k),fundo=v.de&&this.foco?Math.min(v.s,sA,1.1)*.0+Math.min(1.5,Math.abs(v.s)*.62)*Math.sin(Math.PI*e):0;this.c.lerpVectors(v.c,cA,e);this.s=v.s+(sA-v.s)*e-fundo;v.f??=this.F.clone();this.F.lerpVectors(v.f,destino.f,e);if(v.k>=1)this.viagem=null;}
    else{this.c.copy(cA);this.s=sA;this.F.copy(destino.f);}
    const S=Math.exp(this.s)*this.zoom;this.root.scale.setScalar(S);this.root.position.copy(this.F).addScaledVector(this.c,-S);
    const px=innerHeight/2/Math.tan(rig.fov*Math.PI/360),w=new THREE.Vector3(),vl=new THREE.Vector3(),q=new THREE.Quaternion();let ordem=0;
    for(const n of this.nos.values()){
      const {a,u}=n,quando=clamp(this.chega*1.9-.10*ordem++),sai=ease(quando),foco=n.id===this.foco;
      if(n.id==='moon'){const t=this.nos.get('earth'),f=this.t*.25+1.2;n.pos.copy(t.pos).add(w.set(Math.cos(f)*.50,.14*Math.sin(f*.9)+.06,Math.sin(f)*.40).multiplyScalar(sai));}
      else this.lugar(a.d*(.02+.98*sai),a.a+.035*Math.sin(this.t*.07+a.d)+(1-sai)*1.6,n.pos);
      n.no.position.copy(n.pos);n.cresce=damp(n.cresce,this.sobre===n.id&&!this.foco?1.16:1,8,dt);n.no.scale.setScalar(a.r*n.cresce*(.15+.85*sai));
      // Perto de um, os outros saem de cena; a Terra e a Lua continuam se vendo.
      const par=this.foco==='earth'&&n.id==='moon'||this.foco==='moon'&&n.id==='earth';n.fade=damp(n.fade,(foco||!this.foco||par?1:Math.max(0,1-this.mix*2.2))*smooth(quando),5,dt);u.uFade.value=n.fade;u.uFoco.value=damp(u.uFoco.value,foco?1:0,2.4,dt);n.no.visible=n.fade>.012;
      if(n.orbita){n.orbita.material.uniforms.uFade.value=(1-this.mix)*sai*ce*(this.sobre===n.id?2.2:1);n.orbita.material.uniforms.uA.value=a.a;n.orbita.visible=this.mix<.98;}
      if(!n.no.visible){n.rotulo.style.opacity=0;n.rotulo.style.pointerEvents='none';continue;}
      // Luz: a direcao do Sol, com um toque de frente para a superficie aparecer.
      vl.copy(SOL).sub(n.pos).normalize().multiplyScalar(.92).add(w.set(0,.26,.74)).normalize();u.uLuz.value.copy(vl).transformDirection(camera.matrixWorldInverse);u.uDir.value.set(-1,.06,.30).normalize();
      if(!reduz)n.corpo.rotation.y+=dt*a.giro*(foco?.62:1);if(foco){const g=this.giro;if(!this.puxa){g.x+=g.vx;g.vx*=Math.exp(-3*dt);g.vy*=Math.exp(-3*dt);g.y=damp(g.y,0,.5,dt);}n.no.rotation.set(g.y,g.x,0);}else n.no.rotation.set(0,0,0);
      n.halo.quaternion.copy(n.no.quaternion).invert().multiply(camera.quaternion);u.uLuzL.value.copy(vl).applyQuaternion(n.eixo.getWorldQuaternion(q).invert());u.uLuzL.value.set(u.uLuzL.value.x,-u.uLuzL.value.z,u.uLuzL.value.y);
      if(n.vento)n.vento.visible=u.uFoco.value>.05||n.id==='sun';for(const l of n.luas){l.f+=dt*l.vel*.5;l.l.visible=u.uFoco.value>.05;l.l.position.set(Math.cos(l.f)*l.dist,Math.sin(l.f)*l.dist*.16,Math.sin(l.f)*l.dist);}
      // Em perspectiva a beirada do globo aparece um fio maior que o raio.
      n.no.getWorldPosition(w);const R=a.r*n.cresce*S,D=w.distanceTo(camera.position),sil=1/Math.sqrt(Math.max(.05,1-(R/D)**2));u.uSil.value=sil;w.project(camera);const t=n.tela;t.x=(w.x*.5+.5)*innerWidth;t.y=(.5-w.y*.5)*innerHeight;t.r=R*sil*px/D;
      const ver=(1-this.mix*1.4)*clamp(this.chega*2.4-1.3);n.rotulo.style.opacity=Math.max(0,ver).toFixed(2);n.rotulo.style.pointerEvents=ver>.4?'auto':'none';if(ver>0){const baixo=n.id==='sun'?Math.min(t.r*.55,innerHeight*.2):t.r*(n.id==='saturn'?1.25:1)+10;n.rotulo.style.transform=`translate(${(n.id==='sun'?Math.max(86,t.x+t.r*.36):t.x).toFixed(1)}px,${(t.y+(n.id==='moon'?-t.r-44:baixo)).toFixed(1)}px) translateX(-50%)`;n.rotulo.toggleAttribute('data-sobre',this.sobre===n.id);}
    }
  }
}
const smooth=k=>k*k*(3-2*k);
