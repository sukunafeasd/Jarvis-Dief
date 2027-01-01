// Tela livre: o que o Jarvis poe ao lado dele. O aplicativo manda a lista inteira e aqui
// cada item nasce, muda ou sai, se acomoda sozinho e abre espaco para o holograma.
import * as THREE from 'three';
import {comum,clamp,damp} from './ruido.mjs';
import {ICON_VERTEX,ICON_FRAGMENT} from './icones.mjs';
import {figura,contorno,forma,linhas,galaxia,Hipercubo} from './solidos.mjs';
import {avisar} from './entrada.mjs';
import * as graficos from './graficos.mjs';
import {visita} from './visita.mjs';
import {cenas} from './cenas.mjs';

const el=(tag,classe,texto)=>{const n=document.createElement(tag);if(classe)n.className=classe;if(texto!==undefined)n.textContent=texto;return n;};
const ns='http://www.w3.org/2000/svg';export const svg=(tag,atributos={},...filhos)=>{const n=document.createElementNS(ns,tag);for(const [k,v] of Object.entries(atributos))n.setAttribute(k,v);n.append(...filhos);return n;};
const linhasDe=texto=>String(texto).split('\n');
const relogio=s=>{s=Math.max(0,Math.ceil(s));const h=Math.floor(s/3600),m=Math.floor(s%3600/60),r=s%60,d=n=>String(n).padStart(2,'0');return h?`${h}:${d(m)}:${d(r)}`:`${d(m)}:${d(r)}`;};

// Cada tipo recebe o corpo do item e devolve o que precisa ser cuidado depois.
const TIPOS={
  texto(corpo,item){const n=item.texto.length,tam=n<14?5.2:n<30?3.6:n<70?2.5:n<180?1.7:1.2;corpo.style.setProperty('--letra',tam+'em');corpo.style.maxWidth=(n<70?17:26)/tam*(n<70?1.55:1.25)+'em';corpo.dataset.curto=n<70?'sim':'';for(const l of linhasDe(item.texto))corpo.append(el('p','',l));},
  codigo(corpo,item){const pre=el('pre');linhasDe(item.texto).slice(0,60).forEach(l=>pre.append(el('span','',l||' ')));corpo.append(pre);},
  lista(corpo,item){const ol=el('ol');ol.dataset.colunas=item.linhas.length>12?'2':'1';item.linhas.forEach((l,i)=>{const li=el('li');li.style.setProperty('--i',i);li.append(el('i','',i+1));const c=el('div');c.append(el('strong','',l[0]));if(l[1])c.append(el('span','',l.slice(1).join(' · ')));li.append(c);ol.append(li);});corpo.append(ol);},
  linha_do_tempo(corpo,item){const ol=el('ol');item.linhas.forEach((l,i)=>{const li=el('li');li.style.setProperty('--i',i);li.append(el('time','',l[0]),el('i'),el('strong','',l[1]||''));if(l[2])li.append(el('span','',l[2]));ol.append(li);});corpo.append(ol);},
  cartoes(corpo,item){const n=item.cartoes.length;corpo.style.setProperty('--colunas',n<=4?Math.min(n,n===4?2:3):n<=9?3:n<=16?4:6);corpo.dataset.muitos=n>9?'sim':'';item.cartoes.forEach((c,i)=>{const f=el('figure');f.style.setProperty('--i',i);const r=el('div','retrato');
    if(c.foto){const im=el('img');im.src=c.foto;im.alt='';r.append(im);}else if(c.figura)r.append(svg('svg',{viewBox:`0 0 ${c.figura.caixa} ${c.figura.caixa}`}),);else r.append(el('b','',c.titulo.split(/\s+/).filter(p=>/^[\p{L}\d]/u.test(p)).map(p=>p[0]).filter((_,k,a)=>k===0||k===a.length-1).join('').toUpperCase()));
    if(c.figura)r.firstChild.innerHTML=c.figura.corpo;const l=el('figcaption');l.append(el('strong','',c.titulo));if(c.detalhe)l.append(el('span','',c.detalhe));f.append(r,l);corpo.append(f);});},
  tabela(corpo,item){const t=el('table'),h=el('thead'),b=el('tbody'),linha=(cells,tag)=>{const tr=el('tr');cells.forEach(c=>{const td=el(tag,'',c);if(tag==='td'&&/^[\sR$€%+\-\d.,]+$/.test(c)&&/\d/.test(c))td.className='num';tr.append(td);});return tr;};h.append(linha(item.tabela[0],'th'));item.tabela.slice(1).forEach((l,i)=>{const tr=linha(l,'td');tr.style.setProperty('--i',i);b.append(tr);});t.append(h,b);corpo.append(t);},
  grafico(corpo,item){corpo.append(graficos.desenhar(item.grafico));},
  fluxo(corpo,item){corpo.append(graficos.fluxo(item.fluxo));},
  desenho(corpo,item){corpo.append(graficos.desenho(item.pecas));},
  imagem(corpo,item){const im=el('img');im.src=item.imagem;im.alt='';const p=item.proporcao||1.4;corpo.style.setProperty('--larg',Math.min(24,Math.sqrt(230*p))+'em');corpo.style.setProperty('--prop',p);corpo.append(im);if(item.fonte)corpo.append(el('small','',item.fonte));},
  contagem(corpo,item){const n=el('b','',relogio(item.fim-Date.now()/1000)),aro=svg('svg',{viewBox:'0 0 100 100'},svg('circle',{cx:50,cy:50,r:46}),svg('circle',{cx:50,cy:50,r:46,class:'resto',pathLength:100,'stroke-dasharray':'100 100'}));corpo.append(aro,n);return {tique(){const s=item.fim-Date.now()/1000;n.textContent=relogio(s);aro.lastChild.style.strokeDashoffset=100-clamp(s/item.total)*100;if(s<=0&&!item.acabou){item.acabou=true;corpo.dataset.fim='sim';avisar('contagem',item.id);}}};},
  // Medidores: o aplicativo manda os valores; o relogio anda sozinho.
  aovivo(corpo,item){
    const nomes={cpu:'Processador',memoria:'Memória',disco:'Disco',rede:'Internet',bateria:'Bateria'},pecas={};corpo.dataset.tipo=item.medidores[0]==='relogio'?'relogio':'';
    if(item.medidores[0]==='relogio'){const h=el('b'),d=el('span');corpo.append(h,d);const tique=()=>{const n=new Date();h.textContent=n.toLocaleTimeString('pt-BR',{hour:'2-digit',minute:'2-digit',second:'2-digit'});d.textContent=n.toLocaleDateString('pt-BR',{weekday:'long',day:'numeric',month:'long'});};tique();return {tique};}
    for(const k of item.medidores){const f=el('div','medidor'),aro=svg('svg',{viewBox:'0 0 100 100'},svg('path',{d:'M18 82A45 45 0 1 1 82 82'}),svg('path',{d:'M18 82A45 45 0 1 1 82 82',class:'resto',pathLength:100,'stroke-dasharray':'100 100','stroke-dashoffset':100})),v=el('b','','…'),n=el('strong','',nomes[k]),s=el('span','','\u00a0');f.append(aro,v,n,s);corpo.append(f);pecas[k]=[aro.lastChild,v,s,f];}
    return {valores(dados){for(const [k,[t,p,d]] of Object.entries(dados)){const q=pecas[k];if(!q)continue;q[1].textContent=t;q[2].textContent=d;q[0].style.strokeDashoffset=100-clamp(p||0)*100;q[3].dataset.alto=p>.9&&k!=='bateria'?'sim':'';}}};
  },
  cena(corpo,item,palco){return (cenas[item.cena]||cenas.passos)(corpo,item,palco);},
  mascote(corpo,item,palco){return visita(corpo,item,palco);},
  icone3d(corpo){corpo.append(el('div','vao'));},forma3d(corpo){corpo.append(el('div','vao'));},
};

const LINHA_V='attribute float aOrder;uniform float uBuild;varying float vK;void main(){vK=uBuild;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);gl_PointSize=2.;}',LINHA_F='uniform vec3 uTone;uniform float uAlive,uBuild,uGain;void main(){gl_FragColor=vec4(uTone*uGain*uAlive*smoothstep(.35,1.,uBuild),1.);}';
// Faces planas nao podem estourar: luz suave no corpo e o brilho fica nas bordas.
const CORPO_F=ICON_FRAGMENT.slice(0,ICON_FRAGMENT.indexOf('void main'))+`void main(){float head=uBuild*1.2-vO;if(head<0.)discard;vec3 n=normalize(vN);if(!gl_FrontFacing)n=-n;float f=pow(1.-clamp(dot(n,vV),0.,1.),2.2),luz=.5+.5*dot(n,normalize(vec3(-.45,.75,.5))),spec=pow(max(0.,dot(reflect(-vV,n),normalize(vec3(.35,.7,.6)))),34.);
  float scan=.90+.10*sin(vP.y*62.-uTime*4.);float faixa=exp(-pow((vP.x+vP.y*.5-mod(uTime*.5,5.)+2.)*3.2,2.));vec3 c=uTone*(.10+.34*luz*luz+.55*f)*scan+mix(uTone,vec3(1.),.5)*(spec*.30+faixa*.10+uPulse*.45)+uHot*smoothstep(.14,0.,head)*step(uBuild,.99)*2.4;gl_FragColor=vec4(c*uAlive,1.);}`;
class Volume{
  constructor(palco,item){
    this.item=item;this.group=new THREE.Group();this.palco=palco;this.x=this.y=this.lado=0;this.build=0;this.giro=Math.random()*.6;this.mats=[];this.tomba=.3;
    this.u={...comum,uTone:{value:new THREE.Color()},uHot:{value:new THREE.Color()},uTime:{value:0},uBuild:{value:0},uAlive:{value:1},uPulse:{value:0},uFail:{value:0}};const estilo=item.estilo||'',arame=/arame|aramado|wire|linha/.test(estilo);this.parado=/parad|fix/.test(estilo);
    const linha=(g,ganho,Tipo=THREE.LineSegments)=>{const m=new THREE.ShaderMaterial({uniforms:{...this.u,uGain:{value:ganho}},vertexShader:LINHA_V,fragmentShader:LINHA_F,transparent:true,depthWrite:false,depthTest:false,blending:THREE.AdditiveBlending});this.mats.push(m);const o=new Tipo(g,m);this.group.add(o);return o;};
    const solido=g=>{const m=new THREE.ShaderMaterial({uniforms:this.u,vertexShader:ICON_VERTEX,fragmentShader:CORPO_F,transparent:true,blending:THREE.AdditiveBlending,depthWrite:true,depthTest:true,side:item.forma==='onda'?THREE.DoubleSide:THREE.FrontSide});this.mats.push(m);this.group.add(new THREE.Mesh(g,m));};
    if(item.forma==='hipercubo'){this.hiper=new Hipercubo();linha(this.hiper.geometry,1.25);}else if(item.forma==='galaxia'){linha(galaxia(),.62,THREE.Points);this.tomba=.55;}
    else if(item.forma){if(!arame)solido(forma(item.forma));const l=linhas(item.forma,arame);if(l)linha(l,arame?.8:1.1);this.tomba=['cubo','piramide','paralelepipedo','cilindro','cone','prisma','rosca','tetraedro'].includes(item.forma)?.42:.16;}
    else {const g=figura(item.figura.nome,item.figura.corpo,item.figura.caixa);solido(g);linha(contorno(item.figura.nome,g),.85);this.balanca=true;}
    palco.scene.add(this.group);
  }
  step(dt,saindo,oculto,tones,time){
    this.build=clamp(this.build+dt*(saindo||oculto?-2.4:.95));const u=this.u;u.uTime.value=time;u.uBuild.value=this.build;u.uPulse.value=damp(u.uPulse.value,0,2.4,dt);u.uTone.value.copy(this.cor||tones.a);if(this.cor)u.uTone.value.lerp(tones.a,.08);u.uHot.value.copy(tones.c);
    const {camera}=this.palco,z=.55,alt=2*Math.tan(camera.fov*Math.PI/360)*(camera.position.z-z),k=alt/innerHeight;this.group.visible=this.build>.001;
    this.group.position.set((this.x-innerWidth/2)*k+camera.position.x*.5,(innerHeight/2-this.y)*k+camera.position.y*.5+Math.sin(time*.8+this.giro*9)*.02,z);this.group.scale.setScalar(this.lado*k*.40*(.8+.2*Math.min(1,this.build*1.4)));
    if(!this.parado)this.giro+=dt*(this.balanca?.9:.42);if(this.balanca)this.group.rotation.set(Math.sin(this.giro*.7)*.08,this.parado?-.35:Math.sin(this.giro)*.75,0);else this.group.rotation.set(this.tomba,this.giro,0);this.hiper?.step(time);
  }
  dispose(){this.palco.scene.remove(this.group);for(const m of this.mats)m.dispose();this.hiper?.geometry.dispose();}
}

export class Quadro{
  constructor(palco,host,{solto=false}={}){this.palco=palco;this.solto=solto;this.root=el('section','quadro');if(solto)this.root.dataset.solto='sim';host.append(this.root);this.itens=new Map();this.volumes=new Map();this.time=0;this.evitar=null;this.lugar=null;palco.hooks.push(dt=>this.step(dt));addEventListener('resize',()=>this.arrumar());addEventListener('tema',()=>this.arrumar());setInterval(()=>this.tique(),250);}
  get vazio(){return ![...this.itens.values()].some(i=>!i.saindo);}
  set(lista){
    const vivos=new Set(lista.map(i=>i.id));for(const [id,i] of this.itens)if(!vivos.has(id))this.sair(id);
    lista.forEach((item,ordem)=>{const chave=JSON.stringify({...item,lugar:0,escala:0});let i=this.itens.get(item.id);if(i?.saindo){this.limpar(item.id);i=null;}
      if(i&&i.chave!==chave&&item.tipo==='mascote'&&i.item.mascote?.forma===item.mascote?.forma&&JSON.stringify(i.item.mascote.loadout)===JSON.stringify(item.mascote.loadout)){i.chave=chave;i.extra.gesto?.(item.mascote.gesto);}
      else if(i&&i.chave!==chave&&item.tipo==='cena'&&i.item.cena===item.cena&&i.extra.atualizar){i.chave=chave;i.extra.atualizar(item);}
      else if(i&&i.chave!==chave){i.extra.fim?.();const n=this.criar(item,chave,true);i.node.replaceWith(n.node);this.volumes.get(item.id)?.dispose();this.volumes.delete(item.id);n.x=i.x;n.y=i.y;i=n;this.itens.set(item.id,i);this.volume(item);}
      else if(!i){i=this.criar(item,chave,false);this.itens.delete(item.id);this.itens.set(item.id,i);this.root.append(i.node);this.volume(item);}
      i.item=item;i.ordem=ordem;});if(this.solto)this.palco.state.visible=this.volumes.size>0||this.palco.fixos?.itens.size>0;
    this.arrumar();for(const i of this.itens.values())for(const im of i.node.querySelectorAll('img'))if(!im.complete)im.addEventListener('load',()=>this.arrumar(),{once:true});
    document.fonts?.ready.then(()=>this.arrumar());this.palco.acordar?.();if(!this.solto&&lista.length)this.palco.holo?.pulse(1.4,.2,.6);
  }
  criar(item,chave,muda){const node=el('article','q');node.dataset.tipo=item.tipo;node.dataset.id=item.id;if(muda)node.dataset.muda='sim';if(item.cor)node.style.setProperty('--k',item.cor);const topo=item.titulo&&!['icone3d','forma3d','mascote'].includes(item.tipo)?el('header','',item.titulo):null;if(topo)node.append(topo);const corpo=el('div','corpo');node.append(corpo);const extra=(TIPOS[item.tipo]||TIPOS.texto)(corpo,item,this.palco)||{};if(!topo&&item.titulo&&item.tipo!=='mascote')node.append(el('footer','',item.titulo));return {node,item,chave,extra,x:0,y:0};}
  volume(item){if(!item.figura&&!item.forma)return;const v=new Volume(this.palco,item);if(item.cor)v.cor=new THREE.Color(item.cor);else if(item.figura)v.cor=null;if(this.solto)v.u.uAlive.value=1.9;this.volumes.set(item.id,v);}
  sair(id){const i=this.itens.get(id);if(!i||i.saindo)return;i.saindo=true;i.node.dataset.sai='sim';setTimeout(()=>{if(this.itens.get(id)===i)this.limpar(id);},620);}
  limpar(id){const i=this.itens.get(id);i?.extra.fim?.();i?.node.remove();this.volumes.get(id)?.dispose();this.volumes.delete(id);this.itens.delete(id);}
  // Area livre em pixels: ao lado do holograma no painel, longe dele no Astral.
  area(){
    const W=innerWidth,H=innerHeight,m=Math.min(W,H)*.05;if(this.solto){const e=this.evitar;return e&&W>700?(e[0]+e[2]/2>W/2?[m,m,Math.min(W*.62,e[0]-m)-m,H-2*m]:[Math.max(W*.38,e[0]+e[2]+m),m,0,H-2*m]).map((v,i,a)=>i===2&&!v?W-m-a[0]:v):[m,m,W-2*m,H-2*m];}
    const p=this.preso;if(W/H<1.05)return [m,H*.40,W-2*m,H*.52];if(p&&p.x>.55)return [m,H*.07,W*(p.x-.21)-m,H*.83];if(p&&p.x>.36)return [W*.70,H*.07,W*.30-m,H*.83];return [W*.42,H*.07,W*.58-m,H*.83];
  }
  arrumar(){
    const on=[...this.itens.values()].filter(i=>!i.saindo).sort((a,b)=>a.ordem-b.ordem),W=innerWidth,H=innerHeight;if(!on.length){this.lugar=null;this.contar(on);this.palco.reposicionar?.();return;}
    const base=clamp(H/50,13,25),soltos=on.filter(i=>!i.item.lugar),presos=on.filter(i=>i.item.lugar),medir=(i,s)=>{i.node.style.fontSize=(base*(i.item.escala||1)*s).toFixed(2)+'px';i.w=i.node.offsetWidth;i.h=i.node.offsetHeight;};
    if(soltos.length){
      const [ax,ay,aw,ah]=this.area(),vao=base*1.7,maior=soltos.length===1?1.5:soltos.length===2?1.2:1;let plano=null;
      for(let s=maior;s>.3;s*=.92){soltos.forEach(i=>medir(i,s));plano=this.colunas(soltos,aw,ah,vao*Math.min(1,s));if(plano)break;}
      if(!plano)plano={cols:[soltos],total:0};const {cols}=plano,larg=cols.map(c=>Math.max(...c.map(i=>i.w))),total=larg.reduce((a,b)=>a+b,0)+vao*(cols.length-1);let x=ax+Math.max(0,(aw-total)/2);
      cols.forEach((c,n)=>{const alto=c.reduce((a,i)=>a+i.h,0),v=Math.min(vao,(ah-alto)/Math.max(1,c.length-1));let y=ay+Math.max(0,(ah-alto-v*(c.length-1))/2);for(const i of c){i.px=x+(larg[n]-i.w)/2;i.py=y;y+=i.h+Math.max(4,v);}x+=larg[n]+vao;});
    }
    for(const i of presos){let s=1.12;do{medir(i,s);s*=.9;}while((i.w>W*.96||i.h>H*.94)&&s>.25);i.px=clamp(i.item.lugar[0]*W-i.w/2,8,W-i.w-8);i.py=clamp(i.item.lugar[1]*H-i.h/2,8,H-i.h-8);}
    on.forEach((i,n)=>{i.node.style.setProperty('--n',n);i.node.style.transform=`translate(${Math.round(i.px)}px,${Math.round(i.py)}px)`;const vao=i.node.querySelector('.vao'),v=this.volumes.get(i.item.id);if(v&&vao){v.lado=vao.offsetWidth;v.ax=i.px+vao.offsetLeft+vao.offsetWidth/2;v.ay=i.py+vao.offsetTop+vao.offsetHeight/2;if(!v.build&&!v.x){v.x=v.ax;v.y=v.ay;}}});
    this.lugar=this.solto?null:this.abrir(on,soltos.length);this.contar(on);this.palco.reposicionar?.();
  }
  // Menos colunas possiveis; depois equilibra a altura entre elas.
  colunas(itens,aw,ah,vao){
    const partir=limite=>{const cols=[[]];let y=0;for(const i of itens){if(i.h>limite)return null;if(y&&y+vao+i.h>limite){cols.push([]);y=0;}y+=(y?vao:0)+i.h;cols.at(-1).push(i);}return cols;},cabe=cols=>cols&&cols.reduce((a,c)=>a+Math.max(...c.map(i=>i.w)),0)+vao*(cols.length-1)<=aw;
    let cols=partir(ah);if(!cabe(cols))return null;let baixo=Math.max(...itens.map(i=>i.h)),alto=ah;const n=cols.length;for(let k=0;k<9;k++){const meio=(baixo+alto)/2,p=partir(meio);if(p&&p.length<=n&&cabe(p)){cols=p;alto=meio;}else baixo=meio;}return {cols};
  }
  // Onde o holograma fica: [x, y, tamanho], sem tampar nada do que esta exposto.
  abrir(on,automaticos){
    const W=innerWidth,H=innerHeight;if(W/H<1.05)return {x:.5,y:.2,s:.46};if(automaticos)return {x:.22,y:.5,s:.80};
    const livre=(x,y,s)=>{const r=.27*H*s,cx=x*W,cy=y*H;return !on.some(i=>{const dx=Math.max(i.px-cx,0,cx-i.px-i.w),dy=Math.max(i.py-cy,0,cy-i.py-i.h);return dx*dx+dy*dy<r*r;});};
    for(const [x,y,s] of [[.5,.5,1],[.5,.5,.8],[.24,.5,.8],[.76,.5,.8],[.5,.5,.6],[.14,.5,.5],[.86,.5,.5],[.13,.78,.42],[.87,.78,.42],[.13,.22,.42],[.87,.22,.42],[.09,.86,.28],[.91,.86,.28]])if(livre(x,y,s))return {x,y,s};return {x:.08,y:.88,s:.24};
  }
  contar(on){clearTimeout(this.aviso);this.aviso=setTimeout(()=>avisar('quadro',JSON.stringify(Object.fromEntries(on.map(i=>[i.item.id,[i.px/innerWidth,i.py/innerHeight,i.w/innerWidth,i.h/innerHeight].map(v=>Math.round(v*1000)/1000)])))),180);}
  // Arrastado pela pessoa: acompanha o mouse sem esperar o aplicativo.
  puxar(id,x,y){const i=this.itens.get(id);if(!i)return;i.px=x*innerWidth;i.py=y*innerHeight;i.node.dataset.puxa='sim';i.node.style.transform=`translate(${Math.round(i.px)}px,${Math.round(i.py)}px)`;const v=this.volumes.get(id),vao=i.node.querySelector('.vao');if(v&&vao){v.ax=i.px+vao.offsetLeft+vao.offsetWidth/2;v.ay=i.py+vao.offsetTop+vao.offsetHeight/2;}}
  soltar(id){const i=this.itens.get(id);if(i)delete i.node.dataset.puxa;}
  destacar(id){for(const [k,i] of this.itens)i.node.dataset.foco=id?(k===id?'sim':'nao'):'';const v=this.volumes.get(id);if(v)v.u.uPulse.value=1;}
  valores(id,dados){const i=this.itens.get(id);if(!i?.extra.valores)return;i.extra.valores(dados);if(!i.medido){i.medido=true;this.arrumar();}}
  tique(){for(const i of this.itens.values())if(!i.saindo)i.extra.tique?.();}
  step(dt){
    this.time+=dt;const tones=this.palco.toned||this.palco.tint,oculto=this.oculto=!this.solto&&this.palco.ocupado?.();if(this.root.dataset.oculto!==(oculto?'sim':''))this.root.dataset.oculto=oculto?'sim':'';if(!tones)return;
    for(const [id,v] of this.volumes){const i=this.itens.get(id);if(v.ax!==undefined){v.x=damp(v.x,v.ax,7,dt);v.y=damp(v.y,v.ay,7,dt);}v.step(dt,i?.saindo,oculto,tones,this.time);}
  }
}
