// Alvos das particulas do holograma. Cada forma devolve xyz + intensidade.
import {seeded} from './ruido.mjs';
const TAU=Math.PI*2;
const fib=(i,n)=>{const y=1-2*(i+.5)/n,r=Math.sqrt(Math.max(0,1-y*y)),a=i*2.399963229728653;return [Math.cos(a)*r,y,Math.sin(a)*r];};
const wave=(x,y,z)=>Math.sin(x*2.1+Math.sin(y*1.7)*1.3)+Math.sin(y*2.7+Math.sin(z*2.3)*1.1)+Math.sin(z*1.9+Math.sin(x*2.9)*1.2);
const unit=v=>{const l=Math.hypot(...v)||1;return v.map(c=>c/l);};

function make(count,each,seed=77){
  const out=new Float32Array(count*4),r=seeded(seed);
  for(let i=0;i<count;i++){const p=each(i,i/count,r);out.set(p,i*4);}
  return out;
}
// Fios de energia sobre uma esfera, com um miolo, um halo e um disco fino.
function core(count){
  return make(count,(i,t,r)=>{
    if(t<.50){                                     // fios
      const strand=Math.floor(r()*210),s=seeded(strand*97+13);let d=fib(Math.floor(s()*900),900);const turn=.9+s()*2.2,u=r();
      let ax=unit([s()-.5,s()-.5,s()-.5]);const a=u*turn,c=Math.cos(a),q=Math.sin(a),k=ax[0]*d[0]+ax[1]*d[1]+ax[2]*d[2];
      const x=ax[1]*d[2]-ax[2]*d[1],y=ax[2]*d[0]-ax[0]*d[2],z=ax[0]*d[1]-ax[1]*d[0];
      d=[d[0]*c+x*q+ax[0]*k*(1-c),d[1]*c+y*q+ax[1]*k*(1-c),d[2]*c+z*q+ax[2]*k*(1-c)];
      const w=wave(...d.map(v=>v*1.6)),R=1.16+w*.075+(r()-.5)*.012;return [d[0]*R,d[1]*R,d[2]*R,.55+.45*Math.sin(u*Math.PI)];
    }
    if(t<.74){                                     // casca, com ilhas densas
      let d,w,g=0;do{d=fib(Math.floor(r()*60000),60000);w=wave(...d.map(v=>v*2.4+3));}while(w<.35&&r()>.16&&g++<12);
      const R=1.34+r()*.03;return [d[0]*R,d[1]*R,d[2]*R,w>.35?.75:.28];
    }
    if(t<.86){const d=unit([r()-.5,r()-.5,r()-.5]),R=.34+Math.pow(r(),.6)*.52;return [d[0]*R,d[1]*R,d[2]*R,.9];}
    // O resto fica colado na casca: ponto solto em volta parece poeira.
    const d=unit([r()-.5,r()-.5,r()-.5]),R=1.38+Math.pow(r(),3.)*.20;return [d[0]*R,d[1]*R,d[2]*R,t<.95?.34:.2];
  });
}
// Dois hemisferios dobrados, cerebelo e tronco.
function brain(count){
  const surface=(d,side)=>{
    const fold=Math.sin(d[0]*9+Math.sin(d[1]*7+d[2]*3)*1.7)*.5+Math.sin(d[2]*11+Math.sin(d[0]*6+d[1]*8)*1.9)*.5;
    let x=Math.abs(d[0])*.98,y=d[1]*.98,z=d[2]*1.36;if(y<-.25)y=-.25+(y+.25)*.62;
    const gap=.055,R=1.13+.055*fold;return [side*(x*R*.86+gap),y*R+.16,z*R,fold];
  };
  return make(count,(i,t,r)=>{
    if(t<.8){let p,g=0;do{const d=fib(Math.floor(r()*90000),90000);p=surface(d,r()<.5?-1:1);}while(p[3]<.12&&r()>.2&&g++<9);const k=t<.66?1:.62+r()*.3;return [p[0]*k*1.04,p[1]*k*1.04,p[2]*k*1.04,t<.66?.16+.34*Math.max(0,p[3]):.12];}
    if(t<.92){const d=unit([r()-.5,r()-.5,r()-.5]);const rib=Math.sin(d[1]*34)*.02;return [d[0]*(.62+rib),-.72+d[1]*(.34+rib),-.86+d[2]*(.42+rib),.5+rib*12];}
    const a=r()*TAU,h=r(),R=.17-.05*h;return [Math.cos(a)*R,-.62-h*.95,-.36-h*.16+Math.sin(a)*R,.6];
  });
}
// Escudo curvo com malha hexagonal e aro duplo.
function shield(count){
  const half=y=>y>0?1.18+.05*Math.cos(y*3):1.18*Math.sqrt(Math.max(0,1-Math.pow(-y/1.72,2.1)));
  const lift=(x,y)=>.62-.34*x*x-.10*y*y;
  return make(count,(i,t,r)=>{
    if(t<.34){                                     // contorno
      const outer=t<.24?1:.86,u=r();let x,y;if(u<.24){x=(u/.24*2-1)*1.18;y=1.12+.13*Math.cos(x*2.66)-.1*Math.abs(x);}else{const v=(u-.24)/.76;const side=v<.5?-1:1,q=(v<.5?v*2:(v-.5)*2);y=1.05-q*2.77;x=side*half(y);}
      x=x*outer+(r()-.5)*.02;y=(y+.2)*outer-.2+(r()-.5)*.02;return [x,y+.1,lift(x,y)+(r()-.5)*.03,.95];
    }
    if(t<.8){                                      // hexagonos
      let x,y,e,g=0;do{y=1.05-r()*2.7;x=(r()*2-1)*half(y);const s=.23,qx=x/s,qy=y/(s*.866);const a=Math.abs(((qx+(Math.round(qy)&1)*.5)%1+1)%1-.5),b=Math.abs((qy%1+1)%1-.5);e=Math.max(a*1.15,b);}while(e<.42&&r()>.1&&g++<14);
      return [x*.97,y+.1,lift(x,y)-.03,.34+.3*r()];
    }
    if(t<.92){const a=r()*TAU,k=r()<.5?.36:.27;let x=Math.cos(a)*k,y=Math.sin(a)*k+.28;if(r()<.3){x=(r()-.5)*.16;y=-.02-r()*.42;}return [x,y,lift(x,y)+.1,1];}
    const a=r()*TAU,R=1.9+r()*.5;return [Math.cos(a)*R,Math.sin(a)*R*.98,(r()-.5)*.3-.3,.18];
  });
}
// Engrenagem com um cubo em construcao no centro.
function forge(count){
  const teeth=18;
  return make(count,(i,t,r)=>{
    if(t<.46){                                     // coroa dentada
      const a=r()*TAU,phase=((a/TAU*teeth)%1+1)%1,out=phase<.5?1.86:1.62,z=(r()-.5)*.34,pick=r();
      if(pick<.34)return [Math.cos(a)*out,Math.sin(a)*out,z,.85];
      if(pick<.5){const e=Math.round(a/TAU*teeth*2)/(teeth*2)*TAU,R=1.62+r()*.24;return [Math.cos(e)*R,Math.sin(e)*R,z,.9];}
      if(pick<.78){const R=1.34+(r()-.5)*.02;return [Math.cos(a)*R,Math.sin(a)*R,z,.7];}
      const R=1.36+r()*(out-1.38);return [Math.cos(a)*R,Math.sin(a)*R,(r()<.5?-1:1)*.17,.35];
    }
    if(t<.62){                                     // cubo de blocos, com arestas vivas
      const n=4,s=.31,c=[0,0,0].map(()=>Math.floor(r()*n));const shell=c.some(v=>v===0||v===n-1);
      const loose=(c[0]*7+c[1]*13+c[2]*29)%17===3?.34:0,p=c.map(v=>(v-(n-1)/2)*s);const axis=Math.floor(r()*3);
      const q=[0,1,2].map(k=>k===axis?(r()-.5)*s*.84:(r()<.5?-1:1)*s*.42);const v=p.map((m,k)=>m+q[k]+Math.sign(m)*loose);
      const a=.62,b=.5;const x=v[0]*Math.cos(a)+v[2]*Math.sin(a),z=-v[0]*Math.sin(a)+v[2]*Math.cos(a);return [x,v[1]*Math.cos(b)-z*Math.sin(b),v[1]*Math.sin(b)+z*Math.cos(b),shell?.95:.35];
    }
    const a=r()*TAU,k=r();if(k<.55){const h=-1.9+Math.pow(r(),1.5)*4.2,R=(.25+r()*.75)*(1+h*.12);return [Math.cos(a)*R,h,Math.sin(a)*R,.75];}const R=1.95+Math.pow(r(),2.5)*1.1;return [Math.cos(a)*R,Math.sin(a)*R,(r()-.5)*.8,.35];
  });
}
// Galaxia espiral em volta de uma iris.
function galaxy(count){
  return make(count,(i,t,r)=>{
    if(t<.2){const a=r()*TAU,R=.2+Math.pow(r(),.7)*.5,ray=Math.sin(a*34)*.5+.5;return [Math.cos(a)*R,(r()-.5)*.06,Math.sin(a)*R,.5+.5*ray];}
    if(t<.86){const arm=Math.floor(r()*4)/4*TAU,R=.62+Math.pow(r(),.75)*2.15,a=arm+Math.log(R+.2)*2.5+(r()-.5)*(r()-.5)*1.7;const h=(r()-.5)*(r()-.5)*.5*Math.exp(-R*.35);return [Math.cos(a)*R,h,Math.sin(a)*R,1.05-R*.31+.2*r()];}
    const d=unit([r()-.5,r()-.5,r()-.5]),R=.2+Math.pow(r(),2)*2.4;return [d[0]*R,d[1]*R*.45,d[2]*R,.24];
  });
}
// Anel de onda para musica e som.
// Astral: um orbital de outro mundo. Nucleo vivo, bandas de aneis em eixos inclinados e um halo esparso.
function astral(count){
  const bands=[[0,0],[1.15,.35],[-.72,1.05],[.42,2.1],[1.5,2.8]];
  return make(count,(i,t,r)=>{
    if(t<.18){const d=unit([r()-.5,r()-.5,r()-.5]),R=Math.pow(r(),.6)*.36;return [d[0]*R,d[1]*R,d[2]*R,.72+.28*r()];}
    if(t<.9){const b=bands[Math.floor(r()*bands.length)],R=.86+Math.floor(r()*3)*.3+(r()-.5)*.05,a=r()*TAU;
      const x=Math.cos(a)*R,y0=Math.sin(a)*R,z0=(r()-.5)*.045*R;
      const y=y0*Math.cos(b[0])-z0*Math.sin(b[0]),z=y0*Math.sin(b[0])+z0*Math.cos(b[0]);
      return [x*Math.cos(b[1])-y*Math.sin(b[1]),x*Math.sin(b[1])+y*Math.cos(b[1]),z,.92-R*.12+.28*r()];}
    const d=unit([r()-.5,r()-.5,r()-.5]),R=.4+Math.pow(r(),2)*2.3;return [d[0]*R,d[1]*R,d[2]*R,.22];
  });
}
function torus(count){
  return make(count,(i,t,r)=>{const a=r()*TAU,b=r()*TAU,k=t<.7?.4:.4*Math.sqrt(r()),R=1.32;return [(R+Math.cos(b)*k)*Math.cos(a),Math.sin(b)*k,(R+Math.cos(b)*k)*Math.sin(a),t<.7?.5+.5*Math.pow(Math.abs(Math.sin(a*12)),4):.2];});
}
// Globo com continentes aproximados por ondas; paralelos e meridianos.
function globe(count){
  return make(count,(i,t,r)=>{
    if(t<.62){let d,w,g=0;do{d=fib(Math.floor(r()*80000),80000);w=Math.sin(d[0]*3.1+1)*Math.cos(d[2]*2.7)+Math.sin(d[1]*4.2+d[0]*2)*.6;}while(w<.22&&g++<14);return [d[0]*1.42,d[1]*1.42,d[2]*1.42,.85];}
    if(t<.92){const lat=r()<.5;const k=Math.floor(r()*12)/12*Math.PI,a=r()*TAU;const d=lat?[Math.sin(k)*Math.cos(a),Math.cos(k),Math.sin(k)*Math.sin(a)]:[Math.sin(a)*Math.cos(k),Math.cos(a),Math.sin(a)*Math.sin(k)];return [d[0]*1.42,d[1]*1.42,d[2]*1.42,.3];}
    const a=r()*TAU;return [Math.cos(a)*1.95,Math.sin(a)*.42,Math.sin(a)*1.9,.6];
  });
}
// Uma palavra escrita com particulas.
function text(count,word='JARVIS',font="700 150px 'Chakra Petch','Segoe UI',sans-serif",width=5.4){
  const c=document.createElement('canvas');c.width=1024;c.height=256;const g=c.getContext('2d',{willReadFrequently:true});
  g.font=font;g.textAlign='center';g.textBaseline='middle';g.fillStyle='#fff';if('letterSpacing' in g)g.letterSpacing='26px';g.fillText(word,525,134);
  const data=g.getImageData(0,0,1024,256).data,spots=[];for(let y=0;y<256;y+=2)for(let x=0;x<1024;x+=2)if(data[(y*1024+x)*4+3]>90)spots.push(x,y);
  if(!spots.length)return core(count);
  return make(count,(i,t,r)=>{const k=Math.floor(r()*spots.length/2)*2;if(t>.93){return [(r()-.5)*width*1.3,(r()-.5)*1.6,(r()-.5)*1.4,.16];}return [(spots[k]+r()*2-512)/1024*width,(128-spots[k+1]-r()*2)/1024*width,(r()-.5)*.13,.75+r()*.25];});
}
// O rosto da conta: cada particula escolhe um ponto claro da foto, com relevo pela luz.
function portrait(count,{light,size}){
  let low=1,high=0;const sorted=[...light].sort((a,b)=>a-b);low=sorted[Math.floor(sorted.length*.04)];high=Math.max(low+.05,sorted[Math.floor(sorted.length*.97)]);
  const sum=new Float32Array(size*size);let total=0;for(let y=0;y<size;y++)for(let x=0;x<size;x++){const i=y*size+x,u=(x+.5)/size*2-1,v=(y+.5)/size*2-1,d=Math.hypot(u,v);const l=Math.min(1,Math.max(0,(light[i]-low)/(high-low)));const edge=x&&y&&x<size-1&&y<size-1?Math.min(1,(Math.abs(light[i+1]-light[i-1])+Math.abs(light[i+size]-light[i-size]))*2.2):0;total+=d>1?0:(.075+Math.pow(l,1.7)*.30+edge*1.2)*(1-Math.pow(d,9));sum[i]=total;}
  return make(count,(i,t,r)=>{
    if(t>.955){const a=r()*TAU,k=1.64+r()*r()*.05;return [Math.cos(a)*k,Math.sin(a)*k,(r()-.5)*.04,.35];}
    if(t>.93)return [(r()-.5)*4.4,(r()-.5)*3.6,(r()-.5)*1.6,.14];
    let a=0,b=size*size-1;const goal=r()*total;while(a<b){const m=(a+b)>>1;if(sum[m]<goal)a=m+1;else b=m;}
    const x=a%size,y=Math.floor(a/size),l=Math.min(1,Math.max(0,(light[a]-low)/(high-low)));return [((x+r())/size*2-1)*1.56,(1-(y+r())/size*2)*1.56,(l-.5)*.42+(r()-.5)*.03,.05+.25*l*l];
  });
}
const cache=new Map();
export const FORMS=['nucleo','cerebro','escudo','forja','galaxia','astral','onda','globo'];
export function form(name,count,options={}){
  if(name==='foto')return options.photo?portrait(count,options.photo):core(count);
  const key=name+count+(options.word||'');if(cache.has(key))return cache.get(key);
  const build={nucleo:core,cerebro:brain,escudo:shield,forja:forge,galaxia:galaxy,astral:astral,onda:torus,globo:globe}[name];
  const value=name==='texto'?text(count,options.word,options.font,options.width):(build||core)(count);
  if(cache.size>10)cache.delete(cache.keys().next().value);cache.set(key,value);return value;
}
