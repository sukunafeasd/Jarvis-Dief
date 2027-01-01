// O mundo em volta do holograma: ceu e piso sob medida para cada tema, particulas
// de ambiente e estruturas instanciadas. A troca de tema sai do nucleo em onda.
import * as THREE from 'three';
import {NOISE,HASH,comum,seeded,clamp,damp} from './ruido.mjs';
import {cenario} from './cenarios.mjs';

const TAU=Math.PI*2;
const FLOOR_Y=-2.55;

// Cada tema monta o proprio ceu: so entra no programa o que aquele mundo usa.
const PARTES={
nebula:w=>`{vec3 q=vec3(p*1.05,t*.028);float a=fbm3(q),b=fbm3(q*1.6+a*1.3+4.);float m=smoothstep(-.25,.9,a+b*.55);c+=${w}*(ac*m*m*.055*(.55+.45*b)+ac2*pow(max(0.,b*.5+.5),4.)*.070+wm*pow(max(0.,a*.5+.35),6.)*.18);}`,
stars:w=>`{float s=stars(p+t*.0008,26.)+stars(p*1.3+9.,47.)*.6+stars(p+3.,90.)*.35;c+=${w}*s*mix(vec3(.85,.92,1.),ac,.25)*smoothstep(-.12,.12,up+.05);}`,
aurora:w=>`for(int i=0;i<4;i++){float fi=float(i);float y=.02+fi*.045+.075*snoise(vec3(p.x*.9+fi*3.,t*.05,fi))+.03*sin(p.x*5.+t*.4+fi);float h=p.y-y;float fold=.5+.5*snoise(vec3(p.x*4.+fi*7.,t*.16,2.));float curtain=smoothstep(-.015,.02,h)*exp(-max(0.,h)*(6.+7.*fold));c+=${w}*mix(mix(ac,ac2,fi*.33),wm,smoothstep(.05,.24,h))*curtain*(.05+.5*fold*fold);}`,
rays:w=>`{float a=(p.x+p.y*.32)*3.;float r=snoise(vec3(a,t*.09,0.))*.6+snoise(vec3(a*2.7,t*.13,4.))*.4;c+=${w}*ac*pow(max(0.,r*.5+.5),5.)*smoothstep(-.6,.95,p.y)*.34;c+=${w}*ac*exp(-max(0.,.95-p.y)*2.6)*.10;}`,
veins:()=>`{vec2 q=p*1.1;float a=fbm2(q*1.4),b=fbm2(q*2.+a*3.2+7.);float v=pow(1.-abs(b-.5)*2.,18.),v2=pow(1.-abs(fbm2(q*4.+b*2.)-.5)*2.,22.);c+=bg2*a*.6+ac*v*.24+ac2*v2*.08;c+=ac*v*.55*pow(.5+.5*sin(t*.35+p.x*2.+a*7.),8.);}`,
liquid:(w,light)=>`{vec3 q=vec3(p*.85,t*.05);float a=fbm3(q),b=fbm3(q*1.7+a*1.9);float h=a*1.4+b;vec3 band=.5+.5*cos(6.283*(h*.9+vec3(0.,.33,.67))+t*.12);vec3 metal=mix(mix(ac,ac2,smoothstep(-.6,.7,h)),wm,smoothstep(.2,1.,b));float spec=pow(max(0.,1.-abs(fract(h*2.2)-.5)*2.),5.);${light?'c=mix(bg,mix(bg2,mix(metal,band,.35),.22),.9)+spec*.05;':`c+=${w}*(metal*(.012+.10*pow(max(0.,h*.5+.5),2.4))+mix(metal,band,.45)*spec*.17);`}}`,
circuit:w=>`{vec2 q=p*5.5;float l=circuit(q),l2=circuit(q*2.+31.);float w=fwidth(q.x)*1.1;float run=pow(.5+.5*sin(q.x*.9+q.y*1.3-t*1.4+hash21(floor(q))*3.),14.);c+=${w}*(ac*smoothstep(w,0.,l)*(.05+.75*run)+ac2*smoothstep(w*1.6,0.,l2)*.035)*smoothstep(-.1,.4,abs(p.x)+abs(p.y)*.4);}`,
plates:w=>`{vec2 q=p*vec2(2.6,3.4);q.x+=.5*mod(floor(q.y),2.);vec2 f=fract(q),i=floor(q);float e=min(min(f.x,1.-f.x),min(f.y,1.-f.y));c*=1.-${w}*.5*smoothstep(.035,0.,e);c+=${w}*ac*.055*smoothstep(.05,.03,abs(e-.045));vec2 r=abs(f-.5)-.43;c+=${w}*wm*.2*smoothstep(.02,.008,length(r));c+=${w}*bg2*.7*hash21(i);}`,
contour:()=>`{float h=fbm2(p*1.7+3.)*9.;float w=fwidth(h);c+=ac2*smoothstep(1.3,.2,abs(fract(h)-.5)/w)*.055;c+=ac*smoothstep(1.4,.2,abs(fract(h*.2)-.5)/(w*.2))*.05;}`,
ridge:w=>`for(int i=0;i<4;i++){float fi=float(i);float x=p.x+uEye.x*.02*(4.-fi);float y=.085-fi*.042+(fbm2(vec2(x*(.9+fi*.55)*1.5+(fi+1.)*11.,(fi+1.)*3.7))-.46)*.36*(1.-fi*.12)*${w};float m=smoothstep(.004,-.004,p.y-y);vec3 far=mix(mix(bg2*1.25,mix(ac2,ac,.5),.055-.012*fi),bg*.35,.15+fi*.27);far+=mix(ac2,ac,.6)*exp(-max(0.,y-p.y)*16.)*.045*(1.-fi*.22);c=mix(c,far,m*(.62+.1*fi));}`,
};
const DISCO=[
'',`{float face=smoothstep(1.,.985,d);float m=.78+.22*fbm2(q/R*3.+5.);c=mix(c,mix(vec3(1.),wm,.35)*m*.62,face*.94);c+=mix(wm,ac,.4)*exp(-max(0.,d-1.)*3.2)*.13*(1.-face);}`,
`{float bands=step(.0,sin((q.y/R+.02)*34.)+(q.y/R)*2.6+.62);float face=smoothstep(1.,.99,d)*bands;vec3 sun=mix(ac,wm,smoothstep(-.9,.9,q.y/R));sun=mix(sun,ac2,smoothstep(.1,1.,q.y/R)*.65);c=mix(c,sun*.95,face);c+=ac*exp(-max(0.,d-1.)*3.4)*.2*(1.-smoothstep(1.,.98,d));}`,
`{float z=sqrt(max(0.,1.-min(1.,d*d)));vec3 n=vec3(q/R,z);float lit=clamp(dot(n,normalize(vec3(-.7,.55,.35))),0.,1.);float cl=fbm2(n.xy*vec2(2.2,5.)+vec2(t*.006,0.)+fbm2(n.xy*3.)*1.2);vec3 land=mix(bg2*1.8,ac*.75,smoothstep(.35,.75,cl));land=mix(land,vec3(1.),smoothstep(.62,.9,cl)*.45);float face=smoothstep(1.,.994,d);float night=step(.72,vnoise(n.xy*46.))*smoothstep(.25,0.,lit);c=mix(c,land*(.04+1.25*lit)+wm*night*.7,face);c+=ac*pow(clamp(1.-abs(d-1.)*7.,0.,1.),3.)*.95*(.25+.75*smoothstep(-.6,.8,dot(q/R,normalize(vec2(-.7,.55)))));}`];
const PISO={
aneis:`float ring=abs(fract(R*.72)-.5)/(.72*aa);float an=atan(x.y,x.x)/6.2832;float seg=step(.22,fract(an*(6.+floor(R*.72)*4.)+uTime*.01*(mod(floor(R*.72),2.)*2.-1.)));e+=ac*smoothstep(1.5,.2,ring)*(.05+.30*seg);float tick=step(.82,fract(an*72.))*step(abs(fract(R*.36)-.5),.05);e+=ac2*tick*.26;float wave=exp(-pow((R-fract(uTime*.13)*19.)*2.4,2.));e+=ac*wave*.10*(.4+.6*smoothstep(1.5,.2,ring))*(1.-fract(uTime*.13))+wm*exp(-pow((R-uBeat*13.)*2.,2.))*(1.-uBeat)*.75;gloss=1.;`,
malha:`vec2 q=h.xz*.72+vec2(0.,uTime*.5);float g=grid(q,1.3);e+=ac*g*(.34+.25*exp(-R*.12));e+=ac*exp(-abs(fract(q.y*.125-uTime*.02)-.5)*26.)*.05;gloss=.8;`,
lava:`vec2 q=h.xz*.42;float a=fbm2(q+vec2(uTime*.045,0.)),c2=fbm2(q*2.3+a*2.6-uTime*.06);float crack=pow(1.-abs(c2-.5)*2.,5.);b=bg*.45;e+=mix(ac2,wm,crack*crack)*crack*crack*.85+ac2*pow(a,5.)*.75;gloss=.35;`,
agua:`vec2 q=h.xz*.9;float w1=snoise(vec3(q,uTime*.22)),w2=snoise(vec3(q*2.6,uTime*.36));n=normalize(vec3((w1*.05+w2*.03),1.,(w2*.05-w1*.03)));e+=ac*pow(max(0.,w1*.5+w2*.5),5.)*.10;gloss=1.25;`,
circuito:`vec2 q=h.xz*1.15;float l=circuit(q);float w=fwidth(q.x)*1.2;float run=pow(.5+.5*sin(R*1.6-uTime*2.6+hash21(floor(q))*2.),12.);e+=ac*smoothstep(w+.012,0.,l)*(.09+1.05*run);gloss=.9;`,
marmore:`vec2 q=h.xz*.5;vec2 f=fract(q);float s=mod(floor(q.x)+floor(q.y),2.);float v=pow(1.-abs(fbm2(h.xz*1.4+fbm2(h.xz*2.)*2.)-.5)*2.,16.);b=mix(bg*.35,bg2*.7,s);e+=ac*v*.16;float ed=min(min(f.x,1.-f.x),min(f.y,1.-f.y));e+=ac*smoothstep(.012,.0,ed)*.2;gloss=1.1;`,
placas:`vec2 q=h.xz*.62;vec2 f=fract(q),i=floor(q);float ed=min(min(f.x,1.-f.x),min(f.y,1.-f.y));b=mix(bg*.7,bg2*1.7,hash21(i)*.6);b*=1.-.65*smoothstep(.03,0.,ed);vec2 rv=abs(f-.5)-.42;e+=wm*smoothstep(.035,.01,length(rv))*.35;gloss=.6;`,
neve:`float a=fbm2(h.xz*.6),s=step(.93,hash21(floor(h.xz*38.)))*step(.9,hash21(floor(h.xz*38.)+3.));b=mix(bg2*.8,mix(bg2*1.7,vec3(.62,.66,.78),.12),smoothstep(.3,.75,a));e+=vec3(1.)*s*.22*(.5+.5*sin(uTime*2.+R*7.));gloss=.3;`,
rua:`vec2 q=h.xz*.8;float w1=snoise(vec3(q*vec2(1.4,.35),uTime*.4));n=normalize(vec3(w1*.09,1.,0.));float line=smoothstep(.05,.02,abs(fract(h.x*.17)-.5))*step(.5,fract(h.z*.22+uTime*.35));e+=ac*line*.55;float neon=pow(max(0.,snoise(vec3(h.x*.42,h.z*.07,uTime*.04))),3.);e+=mix(ac2,wm,step(0.,sin(h.x)))*neon*.5;gloss=1.3;`,
radar:`float ring=abs(fract(R*.5)-.5)/(.5*aa);e+=ac2*smoothstep(1.4,.2,ring)*.2+ac2*grid(h.xz*.33,1.)*.06;float a=atan(x.y,x.x);float sw=fract((a+uTime*.55)/6.2832);e+=ac*pow(sw,14.)*.10*step(R,13.);float blip=step(.985,hash21(floor(h.xz*.6)));e+=wm*blip*pow(sw,5.)*.7*smoothstep(.25,.1,length(fract(h.xz*.6)-.5));gloss=.5;`,
};
const f1=v=>Number(v).toFixed(4);
function ceu(spec,light){
  const w=spec.ceu,all=['nebula','stars','aurora','disc','rays','veins','liquid','circuit','plates','contour','ridge'];let body='';
  for(const k of all){if(!w[k])continue;if(k==='disc'){const kind=w.disc>2.5?3:w.disc>1.5?2:1;body+=`{const float R=${f1(w.discSize||.1)};vec2 q=p-vec2(${f1(w.discX||0)},${f1(w.discY||0)});float d=length(q)/R;${DISCO[kind]}}\n`;}else body+=PARTES[k](f1(w[k]),light)+'\n';}
  body+=`c+=${f1(w.horizon||0)}*(ac2*.075+ac*.05)*(exp(-abs(up+.02)*13.)+.35*exp(-abs(up+.02)*4.))*(.9+.45*uVoice);\n`;
  if(w.fog)body+=`{float f=fbm2(p*vec2(1.1,2.4)+vec2(t*.025,0.));c+=${f1(w.fog)}*mix(ac2,ac,.35)*f*f*exp(-abs(up+.05)*5.2)*.19;}\n`;
  const floor=PISO[spec.piso]?`{float below=step(rd.y,-.004);float d=(${FLOOR_Y.toFixed(2)}-uEye.y)/min(rd.y,-.004);vec3 h=uEye+rd*d;vec2 x=h.xz-uCore.xz;float R=length(x),fade=exp(-d*.052)*below,aa=fwidth(R);vec3 b=mix(bg*.4,bg2*.42,.5),e=vec3(0.),n=vec3(0.,1.,0.);float gloss=.55;
    ${PISO[spec.piso]}
    vec3 rr=reflect(rd,n);vec3 to=uCore-h;float al=max(0.,dot(to,rr));float near=length(to-rr*al);float mirror=exp(-near*near*.62)*gloss;
    e+=mix(ac,wm,exp(-near*near*2.6))*mirror*(.17+.6*uVoice)*uDim;e+=ac*exp(-R*R*.22)*.05*gloss*uDim*(1.+1.4*uVoice);
    ${light?'b=mix(bg*.92,bg2,.25);vec3 ink=clamp(e*1.6,0.,1.);float q=max(ink.r,max(ink.g,ink.b));c=mix(c,mix(b,mix(ac,ac2,.4),q*.75),smoothstep(.05,.75,fade));':'c=mix(c*mix(1.,.8,below),b+e,smoothstep(.05,.62,fade));'}}`:'';
  const use=(name,code)=>body.includes(name)||floor.includes(name)?code:'';
  return `precision highp float;uniform vec3 uC[5];uniform float uTime,uWipe,uVoice,uDim,uBeat,uAspect,uAlert;uniform vec3 uCore,uEye;uniform mat4 uInverse;varying vec2 vUv;
${NOISE}
${use('grid(','float grid(vec2 p,float w){vec2 g=abs(fract(p-.5)-.5)/fwidth(p);return 1.-min(min(g.x,g.y)/w,1.);}')}
${use('stars(','float stars(vec2 p,float scale){vec2 q=p*scale,i=floor(q),f=fract(q)-.5;float h=hash21(i);vec2 o=vec2(hash21(i+7.),hash21(i+13.))-.5;float d=length(f-o*.7);return step(.86,h)*smoothstep(.12*h,.0,d)*(.75+.25*sin(uTime*(.5+h)+h*60.));}')}
${use('circuit(','float circuit(vec2 p){vec2 i=floor(p),f=fract(p);float h=hash21(i);if(h>.5)f.x=1.-f.x;float a=abs(length(f)-.5),b=abs(length(f-1.)-.5);float l=min(a,b);if(h<.22)l=min(abs(f.x-.5),1.);if(h>.8)l=min(abs(f.y-.5),1.);return l;}')}
void main(){vec4 far=uInverse*vec4(vUv*2.-1.,1.,1.);vec3 rd=normalize(far.xyz/far.w-uEye);vec3 bg=uC[0],bg2=uC[1],ac=uC[2],ac2=uC[3],wm=uC[4];vec2 p=rd.xy/max(.25,-rd.z);float up=rd.y,t=uTime;
  vec3 c=mix(bg2*.95,bg*.62,smoothstep(-.05,.6,up));
  ${body}${floor}
  vec2 k=(vUv-.5)*vec2(uAspect,1.);${light?'':'c*=mix(.56,1.,smoothstep(.10,.95,length(k*vec2(.8,1.1))));c=c*c*(1.5/(c+.5))+c*.26;'}
  c+=ac*uAlert*.05*(.5+.5*sin(uTime*2.6))*smoothstep(.2,1.1,length(p));
  // A troca de tema sai do nucleo em celulas hexagonais que acendem a borda e viram o
  // mundo novo. A frente e fina de proposito: um anel claro e largo parecia um clarao.
  vec2 q=(vUv-.5)*vec2(uAspect,1.)*17.,s=vec2(1.,1.7320508);vec4 k4=floor(vec4(q,q-vec2(.5,.8660254))/s.xyxy)+.5;vec2 ha=q-k4.xy*s,hb=q-vec2(.5,.8660254)-k4.zw*s;float pick=step(dot(hb,hb),dot(ha,ha));vec2 hx=mix(ha,hb,pick),cell=(q-hx)/17.;
  float on=step(uWipe,.999),edge=uWipe*1.45*max(1.,uAspect*.62),cr=length(cell)+.10*hash21(floor(cell*170.)),m=mix(1.,smoothstep(edge,edge-.11,cr),on);
  float rim=max(abs(hx.x),dot(abs(hx),vec2(.5,.8660254))),band=smoothstep(.20,.0,abs(cr-edge))*on*(1.-uWipe*.7);
  c=max(c,0.)*m+mix(ac,vec3(1.),.15)*band*(smoothstep(.43,.49,rim)*.42+.035);
  gl_FragColor=vec4(c,m);}`;
}

const AIR_VERTEX=`attribute vec4 aP;attribute float aCell;uniform float uTime,uMove,uPix,uGain,uVoice;uniform vec3 uCore;varying float vA,vCell,vSpin,vHead,vTone;${HASH}
void main(){vec3 box=vec3(26.,14.,24.);vec3 p=(aP.xyz-.5)*box;float t=uTime,s=.35+aP.w;vCell=aCell;vSpin=0.;vHead=0.;vTone=fract(aP.w*7.31+aP.x*3.);float size=(.5+aP.w*1.3);
  if(uMove<.5){p+=vec3(sin(t*.11*s+aP.x*20.),sin(t*.09*s+aP.y*20.),cos(t*.07*s+aP.z*20.))*1.1;}
  else if(uMove<1.5){p.y=mod(p.y-t*.55*s+7.,14.)-7.;p.x+=sin(t*.6*s+aP.z*30.)*.5;vSpin=t*(aP.x-.5)*3.+aP.y*6.;}
  else if(uMove<2.5){p.y=mod(p.y+t*(.35+.9*aP.w)+7.,14.)-7.;p.x+=sin(t*.8*s+p.y*.9+aP.z*30.)*.34;vSpin=t*(aP.x-.5)*2.+aP.y*6.;}
  else if(uMove<3.5){p.y=mod(p.y-t*(11.+7.*aP.w)+7.,14.)-7.;p.x-=p.y*.13;}
  else if(uMove<4.5){float col=floor(aP.x*64.);float x=(col/64.-.5)*24.,z=-3.-hash11(col*3.1)*13.;float cells=26.;float row=floor(aP.y*cells);float sp=.18+.4*hash11(col*7.7);float head=fract(t*sp*.5+hash11(col*1.3));float y=row/cells;float d=fract(1.-y-head);vHead=pow(1.-d,2.6)*1.5;p=vec3(x,(y-.5)*12.,z);vCell=16.+floor(hash11(row*3.7+col*11.3+floor(t*(d>.96?9.:.35)+hash11(row+col)*7.))*24.);size=1.5;vHead+=step(.955,1.-d)*2.2;}
  else if(uMove<5.5){float a=aP.x*6.283+t*(.02+.05*aP.w),R=4.+aP.z*11.;p=vec3(cos(a)*R,(aP.y-.5)*2.2*(R*.16)+sin(a*2.)*.4,sin(a)*R-4.);vSpin=t*.3;}
  else {p.x=mod(p.x+t*(.7+aP.w*1.4)+13.,26.)-13.;p.y=2.+(aP.y-.5)*4.5+sin(t*2.*s+aP.z*20.)*.5;p.z=-3.-aP.z*9.;vSpin=sin(t*9.*s+aP.x*40.);size*=1.6;}
  p.z=uMove>3.5&&uMove<4.5?p.z:p.z-4.;vec4 mv=viewMatrix*vec4(p,1.);gl_Position=projectionMatrix*mv;float dz=-mv.z;
  gl_PointSize=clamp(size*1.75*uPix*(7./dz)*(uMove>3.5&&uMove<4.5?15.:uMove>5.4?9.:3.2),1.,72.*uPix);
  float near=smoothstep(1.2,4.,dz);float clear=smoothstep(.55,1.9,length(p.xy-uCore.xy)+max(0.,-p.z-2.)*.35);
  vA=near*exp(-dz*.045)*clear*uGain*(.35+.65*aP.w);}`;
const AIR_FRAGMENT=`uniform sampler2D uAtlas;uniform vec3 uTone[4];uniform float uMany,uTime,uMove,uAdd;varying float vA,vCell,vSpin,vHead,vTone;
void main(){vec2 q=gl_PointCoord-.5;float c=cos(vSpin),s=sin(vSpin);if(uMove>5.4){q.y+=abs(q.x)*vSpin*.5;c=1.;s=0.;}if(uMove>2.5&&uMove<3.5){c=1.;s=0.;}q=mat2(c,-s,s,c)*q;q+=.5;if(q.x<0.||q.y<0.||q.x>1.||q.y>1.)discard;
  float x=mod(vCell,8.),y=floor(vCell/8.);vec2 uv=vec2((x+q.x)/8.,1.-(y+q.y)/8.);float a=texture2D(uAtlas,uv).a;
  vec3 tone=uTone[0];if(uMany>.5){float k=floor(vTone*4.);tone=k<1.?uTone[0]:k<2.?uTone[1]:k<3.?uTone[2]:uTone[3];}
  float g=vA;if(uMove>3.5&&uMove<4.5){g*=vHead;tone=mix(tone,vec3(.9,1.,.94),smoothstep(1.2,2.2,vHead)*.8);}
  gl_FragColor=vec4(tone*a*g,uAdd>.5?0.:a*g);}`;
const MOVES={deriva:0,cai:1,sobe:2,chuva:3,colunas:4,orbita:5,voo:6};
const SPRITE={poeira:0,neve:1,petala:2,brasa:3,bolha:4,morcego:5,folha:6,quadrado:7,estrela:8,caco:9,vagalume:0,vapor:10,chuva:11};
const SPRITE_SIZE={poeira:.62,neve:1.35,petala:2.5,brasa:.95,bolha:1.6,morcego:3.2,quadrado:.95,estrela:1.35,caco:1.7,vagalume:1.3,vapor:14,chuva:2.4,glifo:1};

function atlas(){
  const s=128,c=document.createElement('canvas');c.width=c.height=s*8;const g=c.getContext('2d');g.fillStyle=g.strokeStyle='#fff';
  const cell=(i,draw)=>{g.save();g.translate((i%8)*s+s/2,Math.floor(i/8)*s+s/2);draw();g.restore();};
  const soft=(r,k=1)=>{const f=g.createRadialGradient(0,0,0,0,0,r);f.addColorStop(0,`rgba(255,255,255,${k})`);f.addColorStop(.25,`rgba(255,255,255,${k*.45})`);f.addColorStop(1,'rgba(255,255,255,0)');g.fillStyle=f;g.beginPath();g.arc(0,0,r,0,TAU);g.fill();g.fillStyle='#fff';};
  cell(0,()=>soft(58));
  cell(1,()=>{g.lineWidth=5;g.lineCap='round';for(let i=0;i<6;i++){g.rotate(TAU/6);g.beginPath();g.moveTo(0,0);g.lineTo(0,-50);for(const [y,l] of [[-24,14],[-37,11]]){g.moveTo(0,y);g.lineTo(l,y-l*.8);g.moveTo(0,y);g.lineTo(-l,y-l*.8);}g.stroke();}});
  cell(2,()=>{g.beginPath();g.moveTo(0,50);g.bezierCurveTo(-52,18,-38,-46,-6,-50);g.lineTo(0,-38);g.lineTo(7,-50);g.bezierCurveTo(40,-44,50,18,0,50);g.globalAlpha=.85;g.fill();g.globalCompositeOperation='destination-out';g.globalAlpha=.35;g.fillRect(-1,-36,2,80);});
  cell(3,()=>{soft(46);g.beginPath();g.ellipse(0,0,9,24,0,0,TAU);g.fill();});
  cell(4,()=>{g.lineWidth=5;g.globalAlpha=.8;g.beginPath();g.arc(0,0,48,0,TAU);g.stroke();g.globalAlpha=.16;g.fill();g.globalAlpha=1;g.beginPath();g.ellipse(-18,-20,12,7,-.7,0,TAU);g.fill();});
  cell(5,()=>{g.beginPath();g.moveTo(0,-6);g.lineTo(7,-20);g.lineTo(10,-8);g.quadraticCurveTo(32,-34,58,-20);g.quadraticCurveTo(48,-8,48,10);g.quadraticCurveTo(38,-4,28,10);g.quadraticCurveTo(18,2,0,24);g.quadraticCurveTo(-18,2,-28,10);g.quadraticCurveTo(-38,-4,-48,10);g.quadraticCurveTo(-48,-8,-58,-20);g.quadraticCurveTo(-32,-34,-10,-8);g.lineTo(-7,-20);g.closePath();g.fill();});
  cell(6,()=>{g.beginPath();g.moveTo(0,52);g.quadraticCurveTo(-26,0,0,-54);g.quadraticCurveTo(26,0,0,52);g.fill();});
  cell(7,()=>{g.lineWidth=7;g.strokeRect(-36,-36,72,72);g.globalAlpha=.3;g.fillRect(-36,-36,72,72);});
  cell(8,()=>{soft(30,.7);g.beginPath();for(let i=0;i<8;i++){const a=i*TAU/8,R=i%2?6:58;g.lineTo(Math.cos(a)*R,Math.sin(a)*R);}g.fill();});
  cell(9,()=>{g.beginPath();g.moveTo(-6,-54);g.lineTo(28,8);g.lineTo(2,52);g.lineTo(-26,4);g.closePath();g.globalAlpha=.35;g.fill();g.globalAlpha=1;g.lineWidth=4;g.stroke();g.beginPath();g.moveTo(-6,-54);g.lineTo(2,52);g.stroke();});
  cell(10,()=>{for(let i=0;i<7;i++){g.save();g.translate(Math.cos(i*2.3)*22,Math.sin(i*1.9)*20);soft(36,.12);g.restore();}});
  cell(11,()=>{const f=g.createLinearGradient(0,-60,0,60);f.addColorStop(0,'rgba(255,255,255,0)');f.addColorStop(1,'rgba(255,255,255,.9)');g.fillStyle=f;g.fillRect(-1.6,-60,3.2,120);});
  g.font="600 92px 'Share Tech Mono',Consolas,monospace";g.textAlign='center';g.textBaseline='middle';[...'ᛞᛁᛖᚠ01ЖΔΞЯ7Ψ#∴Ω3Λ8Ѫ5Ҩ49X'].forEach((ch,i)=>cell(16+i,()=>g.fillText(ch,0,6)));
  const t=new THREE.CanvasTexture(c);t.generateMipmaps=true;t.minFilter=THREE.LinearMipmapLinearFilter;return t;
}

const WORK_VERTEX=`attribute vec4 aSeed;uniform float uTime,uMotion,uRise;varying vec3 vN,vV,vL;varying vec2 vUv;varying float vSeed,vDepth;
mat3 yaw(float a){float c=cos(a),s=sin(a);return mat3(c,0.,-s,0.,1.,0.,s,0.,c);}mat3 roll(float a){float c=cos(a),s=sin(a);return mat3(c,s,0.,-s,c,0.,0.,0.,1.);}
void main(){vec3 p=position,n=normal;vec3 off=vec3(0.);float t=uTime;
  if(uMotion>.5&&uMotion<1.5){mat3 r=yaw(t*(.1+aSeed.x*.25)*(aSeed.y>.5?1.:-1.)+aSeed.z*6.)*roll(sin(t*.21+aSeed.y*9.)*.4+aSeed.w*3.);p=r*p;n=r*n;off.y=sin(t*(.22+aSeed.x*.3)+aSeed.z*9.)*.45;}
  if(uMotion>1.5&&uMotion<2.5){mat3 r=roll(t*(.12+.2*aSeed.x)*(aSeed.y>.5?1.:-1.)+aSeed.z*6.);p=r*p;n=r*n;}
  if(uMotion>2.5){p.xz*=1.+.13*sin(t*1.4+aSeed.x*9.-p.y*2.);off.y=sin(t*.5+aSeed.z*9.)*.6;p.x+=sin(t*1.1+p.y*2.4+aSeed.y*9.)*.12*step(p.y,-.05);}
  vL=p;vec4 w=instanceMatrix*vec4(p,1.);w.xyz+=off;w.y-=(1.-uRise)*(3.+aSeed.x*9.);vec4 mv=viewMatrix*modelMatrix*w;vN=normalize(mat3(viewMatrix)*mat3(instanceMatrix)*n);vV=normalize(-mv.xyz);vUv=uv;vSeed=aSeed.x;vDepth=-mv.z;gl_Position=projectionMatrix*mv;}`;
const WORK_FRAGMENT=`uniform vec3 uA,uB,uC,uBg,uBg2;uniform float uTime,uStyle,uGain,uMany,uLight,uVoice;varying vec3 vN,vV,vL;varying vec2 vUv;varying float vSeed,vDepth;
float h1(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
void main(){vec3 n=normalize(vN);if(!gl_FrontFacing)n=-n;float f=pow(1.-clamp(dot(n,vV),0.,1.),2.2);vec3 tone=uA;if(uMany>.5)tone=vSeed<.34?uA:vSeed<.67?uB:uC;vec3 base=mix(uBg*.75,uBg2,.45+.4*n.y);vec3 e=vec3(0.);float al=1.;
  vec2 ed=min(vUv,1.-vUv);float edge=smoothstep(.035,.0,min(ed.x,ed.y));
  if(uStyle<.5){float slit=smoothstep(.09,.0,abs(vUv.x-.5))*(.35+.65*pow(.5+.5*sin(vUv.y*22.-uTime*1.2+vSeed*30.),6.));vec2 g=vec2(vUv.x*3.,vUv.y*26.),q=abs(fract(g)-.5);float seam=smoothstep(.45,.5,max(q.x,q.y));e=tone*(slit*.95+f*.34+seam*.05);base*=.52+.30*h1(floor(g)+vSeed*13.);}
  else if(uStyle<1.5){vec2 g=vec2(vUv.x*7.,vUv.y*(18.+vSeed*22.));vec2 i=floor(g),q=fract(g);float on=step(.66,h1(i+floor(vSeed*99.)))*step(.2,q.x)*step(q.x,.8)*step(.25,q.y)*step(q.y,.75)*step(abs(n.y),.6);float fl=step(.985,h1(i+floor(uTime*2.)));vec3 wt=mix(uC,uA,h1(i+3.));e=wt*on*(.55+.6*h1(i+7.))*(1.-fl)+uB*smoothstep(.985,.999,vUv.y)*step(abs(n.y),.6)*1.4;base*=.55;e+=tone*f*.18;}
  else if(uStyle<2.5){
    // Cristal: corpo escuro e translucido, arestas acesas, fraturas internas e luz subindo da raiz.
    float side=fract(vUv.x*6.),line=smoothstep(.075,.0,min(side,1.-side))+smoothstep(.02,.0,abs(vUv.y-.70))*.6;
    float inner=h1(vec2(floor(vUv.x*6.)+vSeed*31.,floor(vUv.y*5.+side*2.+vSeed*7.)));float crack=smoothstep(.05,.0,abs(fract(vUv.y*3.2+side*(.6+inner)+vSeed*5.)-.5))*step(.45,inner);
    float key=pow(max(0.,dot(n,normalize(vec3(-.35,.55,.75)))),3.),rise=pow(1.-vUv.y,2.4),run=pow(.5+.5*sin(vUv.y*9.-uTime*.9+vSeed*30.),12.);
    base=mix(uBg*.45,tone,.012+.045*key+.022*inner);e=tone*(line*(.26+.6*run)+f*.16+crack*.11+rise*.26)+uC*rise*rise*.22+mix(tone,vec3(1.),.7)*pow(max(0.,dot(reflect(-vV,n),normalize(vec3(-.4,.7,.6)))),36.)*.75;al=.86;}
  else if(uStyle<3.5){vec2 g=vec2(vUv.x*8.,vUv.y*14.),i=floor(g),q=abs(fract(g)-.5);float seam=smoothstep(.44,.5,max(q.x,q.y));base*=.44+.34*h1(i+vSeed*17.)-.16*seam;e=tone*(f*.50+edge*.10+seam*.035);}
  else if(uStyle<4.5){e=tone*(edge*1.5+f*.45);base=mix(uBg,tone,.10);al=.82;}
  else if(uStyle<5.5){vec3 r=reflect(-vV,n);vec3 band=.5+.5*cos(6.283*(r.y*.8+r.x*.4+vec3(0.,.33,.67))+uTime*.3);base=mix(uBg2,mix(uA,uB,r.y*.5+.5),.4)*band;e=vec3(1.)*pow(max(0.,r.y),12.)*.9+tone*f*.9;}
  else {float body=smoothstep(-.4,.5,vL.y);e=tone*(f*1.5+.16*body)*(.7+.5*uVoice);base=tone*.05;al=.55;}
  float fog=exp(-max(0.,vDepth-5.)*.062);vec3 c=mix(mix(uBg,uBg2,.6)*(1.+uLight),base+e*uGain,fog);gl_FragColor=vec4(c,al*smoothstep(.0,.25,fog));}`;
const STYLES={pilar:0,predio:1,cristal:2,rocha:3,pinheiro:3,bambu:3,torre:3,antena:3,coluna:0,placa:4,cubo:4,piramide:4,engrenagem:3,gota:5,medusa:6};

function gear(){const s=new THREE.Shape(),n=12;for(let i=0;i<n*4;i++){const a=i/(n*4)*TAU,R=i%4<2?1:.82;s[i?'lineTo':'moveTo'](Math.cos(a)*R,Math.sin(a)*R);}s.closePath();const h=new THREE.Path();h.absarc(0,0,.52,0,TAU,true);s.holes.push(h);const g=new THREE.ExtrudeGeometry(s,{depth:.16,bevelEnabled:true,bevelSize:.02,bevelThickness:.02,bevelSegments:1,curveSegments:20});g.translate(0,0,-.08);return g;}
function lathe(points,n=8){return new THREE.LatheGeometry(points.map(p=>new THREE.Vector2(...p)),n);}
function flat(g){const q=g.index?g.toNonIndexed():g;q.computeVertexNormals();return q;}
const GEOMETRY={
  pilar:()=>{const g=new THREE.BoxGeometry(1,1,1);g.translate(0,.5,0);return g;},predio:()=>GEOMETRY.pilar(),cubo:()=>new THREE.BoxGeometry(1,1,1),placa:()=>new THREE.BoxGeometry(1.5,1,.03),
  cristal:()=>flat(lathe([[.001,0],[.34,.02],[.46,.42],[.5,.70],[.001,1]],6)),rocha:()=>{const g=new THREE.IcosahedronGeometry(1,1),p=g.attributes.position;for(let i=0;i<p.count;i++){const k=.72+.34*Math.abs(Math.sin(p.getX(i)*5.1+p.getY(i)*3.3)*Math.cos(p.getZ(i)*4.7));p.setXYZ(i,p.getX(i)*k,p.getY(i)*k*.8,p.getZ(i)*k);}return flat(g);},
  pinheiro:()=>flat(lathe([[.04,0],[.05,.16],[.46,.17],[.2,.44],[.34,.45],[.14,.7],[.22,.71],[.001,1]],8)),bambu:()=>lathe([[.05,0],[.045,.19],[.06,.2],[.045,.21],[.043,.39],[.057,.4],[.043,.41],[.04,.59],[.054,.6],[.04,.61],[.035,.99],[.001,1]],7),
  torre:()=>flat(lathe([[.22,0],[.16,.4],[.21,.46],[.14,.5],[.12,.7],[.17,.74],[.001,1]],6)),antena:()=>flat(lathe([[.16,0],[.05,.5],[.14,.52],[.04,.54],[.02,.95],[.001,1]],4)),coluna:()=>lathe([[.62,0],[.62,.03],[.46,.05],[.4,.08],[.36,.5],[.38,.9],[.5,.94],[.6,.96],[.6,1]],18),
  piramide:()=>flat(lathe([[.7,0],[.001,1]],4)),engrenagem:gear,gota:()=>new THREE.SphereGeometry(1,28,20),medusa:()=>lathe([[.001,.62],[.34,.56],[.56,.34],[.62,.06],[.5,-.04],[.4,.02],[.3,-.5],[.24,-.05],[.16,-.9],[.1,-.1],[.03,-1.25],[.001,-.1]],16),
};
const MOTION={flutua:1,cinturao:1,parede:2};
function layout(spec,mesh,seeds){
  const r=seeded(spec.n*31+spec.geo.length),m=new THREE.Matrix4(),q=new THREE.Quaternion(),e=new THREE.Euler(),n=mesh.count;
  for(let i=0;i<n;i++){const u=i/n,side=i%2?1:-1;let p=[0,0,0],s=[1,1,1];e.set(0,0,0);
    if(spec.plano==='salao'){const row=Math.floor(i/2),z=-1.5-row*2.1;const w=spec.geo==='coluna'?.62:.34;p=[side*(5.7+row*.34),FLOOR_Y,z];s=[w,9+r()*3,w];}
    else if(spec.plano==='cidade'){const z=-7-Math.pow(r(),1.2)*20,near=Math.max(0,1-(-z-7)/14);p=[(r()-.5)*36+side*near*4.5,FLOOR_Y,z];const w=.9+r()*1.7;s=[w,2+Math.pow(r(),1.7)*9*(1-near*.35),w];if(Math.abs(p[0])<3.4)s[1]*=.4;}
    else if(spec.plano==='margens'){const d=Math.pow(r(),1.5);p=[side*(4.1+d*7.5),FLOOR_Y-.15,-.8-r()*10];const h=spec.geo==='bambu'?6+r()*4:1.1+r()*r()*5.4*(1-d*.3),w=spec.geo==='bambu'?1.5:h*(.15+r()*.13);s=[w,h,w];e.set((r()-.5)*(spec.geo==='bambu'?.05:.4),r()*6,side*(.05+r()*.34)*(spec.geo==='bambu'?.12:1.1));}
    else if(spec.plano==='mata'){const d=r();p=[side*(3.9+d*9),FLOOR_Y,-2-r()*11];const h=1.9+r()*3;s=[h*.95,h,h*.95];e.y=r()*6;}
    else if(spec.plano==='horizonte'){p=[(r()-.5)*38,FLOOR_Y,-9-r()*12];const h=1.6+r()*r()*6;s=[h*.75,h*(spec.geo==='piramide'?.62:1),h*.75];if(Math.abs(p[0])<4)s=s.map(v=>v*.55);e.y=r()*3;}
    else if(spec.plano==='cinturao'){const a=u*TAU*1+r()*.3,R=7+r()*5;p=[Math.cos(a)*R,(r()-.5)*1.3+Math.sin(a)*1.7+.4,Math.sin(a)*R*.8-7];const k=.1+r()*r()*.6;s=[k,k,k];}
    else if(spec.plano==='parede'){const k=.7+r()*2;p=[side*(3.4+r()*7.5),-1.6+r()*6,-5-r()*6];s=[k,k,k];}
    else {const k=spec.geo==='medusa'?.45+r()*.75:.2+r()*r()*.85;p=[side*(3+r()*7.5),-1.4+r()*5,-1.8-r()*9];s=[k,k,k];e.set(r()*3,r()*3,0);if(spec.geo==='medusa')e.set(0,0,0);}
    q.setFromEuler(e);m.compose(new THREE.Vector3(...p),q,new THREE.Vector3(...s));mesh.setMatrixAt(i,m);seeds.set([r(),r(),r(),r()],i*4);}
  mesh.instanceMatrix.needsUpdate=true;
}

// Constelacoes: estrelas e ligacoes desenhadas como linhas, nao por ponto da tela.
function constelacao(tone){
  const r=seeded(61),nodes=Array.from({length:96},()=>[(r()-.5)*44,-1+r()*13,-19-r()*4]),line=[];
  nodes.forEach((a,i)=>{const near=nodes.map((b,j)=>[Math.hypot(a[0]-b[0],a[1]-b[1]),j]).filter(x=>x[1]>i).sort((x,y)=>x[0]-y[0]);if(near[0]&&near[0][0]<5.5)line.push(...a,...nodes[near[0][1]]);});
  const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(line,3));const mesh=new THREE.LineSegments(g,new THREE.LineBasicMaterial({color:tone,transparent:true,opacity:.16,blending:THREE.AdditiveBlending,depthWrite:false}));mesh.frustumCulled=false;return mesh;
}
export class World{
  constructor(compile=null){
    this.sky=new THREE.Scene();this.skyCamera=new THREE.OrthographicCamera(-1,1,1,-1,0,1);this.scene=new THREE.Scene();this.wipe=1;this.time=0;this.theme=null;this.density=1;this.beat=1;this.compile=compile;this.serial=0;
    this.shared={...comum,uTime:{value:0},uBeat:{value:1},uVoice:{value:0},uDim:{value:1},uCore:{value:new THREE.Vector3()},uEye:{value:new THREE.Vector3()},uInverse:{value:new THREE.Matrix4()},uAspect:{value:1.7},uAlert:{value:0}};
    this.quad=new THREE.PlaneGeometry(2,2);this.atlas=atlas();this.layers=[];
  }
  colors(theme){return ['bg','bg2','accent','accent2','warm'].map(k=>new THREE.Color(theme.colors[k]));}
  // Prepara o mundo novo por fora e so comeca a onda quando a placa ja o conhece.
  set(theme,{instant=false}={}){
    if(this.wanted===theme.id)return Promise.resolve();this.wanted=theme.id;const run=++this.serial,layer=this.build(theme);
    const go=()=>{if(run!==this.serial){this.drop(layer);return;}this.layers.forEach(l=>{l.leaving=true;});layer.sky.renderOrder=run;this.sky.add(layer.sky);this.scene.add(layer.root);this.layers.push(layer);this.theme=theme;this.wipe=instant||this.layers.length<2?1:0;layer.sky.material.uniforms.uWipe.value=this.wipe;if(instant){layer.rise=1;this.clear();}};
    if(!this.compile){go();return Promise.resolve();}
    return this.compile(layer).then(go,go);
  }
  // O mundo nasce do escuro, a partir do nucleo.
  dawn(){this.layers.filter(l=>l.leaving).forEach(l=>{l.gone=true;});this.clear(true);this.wipe=0;this.layers.forEach(l=>{l.rise=0;l.sky.material.uniforms.uWipe.value=0;});}
  drop(l){l.sky.material.dispose();l.root.traverse(n=>{n.geometry?.dispose();n.material?.dispose();if(n.isInstancedMesh)n.dispose();});this.scene.remove(l.root);this.sky.remove(l.sky);}
  clear(only=false){this.layers=this.layers.filter(l=>{if(only?!l.gone:!l.leaving)return true;this.drop(l);return false;});}
  build(theme){
    const spec=cenario(theme.scene),root=new THREE.Group(),c=this.colors(theme),light=theme.tone==='light';const layer={root,leaving:false,rise:0,air:null,work:null,tone:c.map(x=>new THREE.Vector3(x.r,x.g,x.b))};
    layer.sky=new THREE.Mesh(this.quad,new THREE.ShaderMaterial({uniforms:{...this.shared,uWipe:{value:1},uC:{value:layer.tone.map(v=>v.clone())}},vertexShader:'varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position.xy,1.,1.);}',fragmentShader:ceu(spec,light),depthTest:false,depthWrite:false,transparent:true,premultipliedAlpha:true,blending:THREE.CustomBlending,blendEquation:THREE.AddEquation,blendSrc:THREE.OneFactor,blendDst:THREE.OneMinusSrcAlphaFactor}));layer.sky.frustumCulled=false;
    if(spec.ceu.constel)root.add(constelacao(c[2]));
    if(spec.ar){const n=Math.max(40,Math.round(spec.ar.n*this.density)),r=seeded(n+7),p=new Float32Array(n*4),cell=new Float32Array(n);for(let i=0;i<n;i++){p.set([r(),r(),r(),r()],i*4);cell[i]=SPRITE[spec.ar.tipo]??0;}
      const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(new Float32Array(n*3),3));g.setAttribute('aP',new THREE.BufferAttribute(p,4));g.setAttribute('aCell',new THREE.BufferAttribute(cell,1));
      const tones=[c[2],c[3],c[4],new THREE.Color(light?theme.colors.dim:'#ffffff')].map(x=>new THREE.Vector3(x.r,x.g,x.b));const pick=spec.ar.cor===4?[new THREE.Vector3(.01,.005,.02)]:spec.ar.cor===3?[tones[3]]:[tones[spec.ar.cor]||tones[0]];const many=spec.ar.tipo==='quadrado'&&spec.ar.cor===3;
      const dark=spec.ar.cor===4||light;const m=new THREE.ShaderMaterial({uniforms:{uTime:{value:0},uMove:{value:MOVES[spec.ar.move]||0},uPix:{value:1},uGain:{value:0},uVoice:{value:0},uCore:{value:new THREE.Vector3()},uAtlas:{value:this.atlas},uTone:{value:many?tones:[pick[0],pick[0],pick[0],pick[0]]},uMany:{value:many?1:0},uAdd:{value:dark?0:1}},vertexShader:AIR_VERTEX.replace('3.2),1.','3.2*'+(SPRITE_SIZE[spec.ar.tipo]||1).toFixed(2)+'),1.'),fragmentShader:AIR_FRAGMENT,transparent:true,depthWrite:false,blending:THREE.CustomBlending,blendEquation:THREE.AddEquation,blendSrc:THREE.OneFactor,blendDst:THREE.OneMinusSrcAlphaFactor});
      layer.air=new THREE.Points(g,m);layer.air.frustumCulled=false;layer.air.renderOrder=2;layer.airGain={vapor:.16,poeira:.8,brasa:1.5,glifo:1.15,chuva:.4,vagalume:1.6}[spec.ar.tipo]||.85;root.add(layer.air);}
    if(spec.obra){const n=Math.max(6,Math.round(spec.obra.n*Math.min(1,.4+this.density*.6)));const g=GEOMETRY[spec.obra.geo](),seeds=new Float32Array(n*4);const glass=['cristal','placa','medusa','gota'].includes(spec.obra.geo);
      const pick=spec.obra.cor===3?c[2]:c[2+spec.obra.cor]||c[2];const m=new THREE.ShaderMaterial({uniforms:{uTime:{value:0},uMotion:{value:spec.obra.geo==='medusa'?3:MOTION[spec.obra.plano]||0},uRise:{value:0},uA:{value:pick},uB:{value:c[3]},uC:{value:c[4]},uBg:{value:c[0]},uBg2:{value:c[1]},uStyle:{value:STYLES[spec.obra.geo]??3},uGain:{value:spec.obra.brilho},uMany:{value:spec.obra.cor===3?1:0},uLight:{value:light?0:0},uVoice:{value:0}},vertexShader:WORK_VERTEX,fragmentShader:WORK_FRAGMENT,transparent:true,depthWrite:!glass||spec.obra.geo==='cristal',side:glass?THREE.DoubleSide:THREE.FrontSide});
      const mesh=new THREE.InstancedMesh(g,m,n);layout(spec.obra,mesh,seeds);g.setAttribute('aSeed',new THREE.InstancedBufferAttribute(seeds,4));mesh.frustumCulled=false;layer.work=mesh;root.add(mesh);}
    return layer;
  }
  step(dt,{mood=null,moodK=0,voice=0,alert=0,dim=1,reduced=false,core,camera,pix=1,quiet=0}){
    if(!reduced)this.time+=dt;const u=this.shared;this.beat=Math.min(1,this.beat+dt/1.5);
    if(this.wipe<1){this.wipe=Math.min(1,this.wipe+dt/(reduced?.4:1.9));if(this.wipe>=1)this.layers.forEach(l=>{if(l.leaving&&l.rise<=0)l.gone=true;});}
    u.uTime.value=this.time;u.uVoice.value=voice;u.uDim.value=dim;u.uBeat.value=this.beat;u.uAlert.value=damp(u.uAlert.value,alert,3,dt);u.uCore.value.copy(core);u.uEye.value.copy(camera.position);u.uAspect.value=camera.aspect;u.uInverse.value.copy(camera.projectionMatrixInverse).premultiply(camera.matrixWorld);
    if(mood)this.mood=(this.mood||[0,1,2].map(()=>new THREE.Vector3())).map((v,i)=>v.set(mood[i].r,mood[i].g,mood[i].b));
    for(const l of this.layers){const s=l.sky.material.uniforms;if(!l.leaving)s.uWipe.value=this.wipe>=1?1:this.wipe*this.wipe*(3-2*this.wipe);
      s.uC.value.forEach((v,i)=>{const x=l.tone[i];v.copy(x);if(!this.mood||moodK<.001)return;if(i>1)v.lerp(this.mood[i-2],moodK*.86);else{const k=Math.max(x.x,x.y,x.z)*1.25;v.lerp(new THREE.Vector3().addScaledVector(this.mood[0],.55*k).addScaledVector(this.mood[1],.45*k),moodK*.62);}});}
    for(const l of this.layers){l.rise=l.leaving?Math.max(0,l.rise-dt/(reduced?.2:.8)):Math.min(1,l.rise+dt/(reduced?.3:2.4));const k=l.rise*l.rise*(3-2*l.rise);
      if(l.air){const a=l.air.material.uniforms;a.uTime.value=this.time;a.uPix.value=pix;a.uGain.value=k*l.airGain*(1-quiet*.6);a.uVoice.value=voice;a.uCore.value.copy(core);if(!l.airTone)l.airTone=a.uTone.value.map(v=>v.clone());if(mood&&l.airTone[0].x>.02)a.uTone.value.forEach((v,i)=>v.copy(l.airTone[i]).lerp(this.mood[i%3],moodK*.85));}
      if(l.work){const w=l.work.material.uniforms;w.uTime.value=this.time;w.uRise.value=l.leaving?1:k;w.uVoice.value=voice;if(!l.workTone)l.workTone=['uA','uB','uC'].map(k=>w[k].value.clone());if(mood)['uA','uB','uC'].forEach((k,i)=>{w[k].value=(w[k].value===l.workTone[i]?l.workTone[i].clone():w[k].value).copy(l.workTone[i]).lerp(mood[i],moodK*.85);});l.work.visible=!l.leaving||l.rise>.5;}
      if(l.leaving&&l.rise<=0&&this.wipe>=1)l.gone=true;}
    if(this.layers.some(l=>l.gone))this.clear(true);
  }
  dispose(){this.serial++;this.layers.forEach(l=>this.drop(l));this.layers=[];this.quad.dispose();this.atlas.dispose();}
}
export {clamp};
