// Antes de qualquer abertura: quatro segundos em que o Jarvis confere a si mesmo. Cada arco do
// anel e uma verificacao de verdade, feita pelo aplicativo, e so acende quando a resposta chega.
import {ICONES} from './dados.mjs';
import {som} from './som.mjs';
const safe=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'})[c]),svg=n=>`<svg viewBox="0 0 24 24" aria-hidden="true">${ICONES[n]?.corpo||''}</svg>`;
const R=112,VOLTA=2*Math.PI*R,graus=a=>[150+R*Math.cos(a*Math.PI/180),150+R*Math.sin(a*Math.PI/180)].map(v=>v.toFixed(2)).join(' ');
export class Preludio{
  constructor(palco,host){
    this.palco=palco;this.itens=new Map();const r=this.root=document.createElement('div');r.className='preludio';r.setAttribute('role','status');r.setAttribute('aria-live','polite');
    r.innerHTML='<canvas class="poeira"></canvas><div class="anel"><div class="marcas"></div><div class="marcas fina"></div><svg class="arcos" viewBox="0 0 300 300" aria-hidden="true"></svg><div class="onda"></div><div class="luz"></div></div><div class="texto"><b></b><ul></ul></div>';
    host.append(r);this.q=s=>r.querySelector(s);this.grao=null;palco.hooks.push(dt=>this.passar(dt));
  }
  get aberto(){return this.root.dataset.on==='sim';}
  // itens: [{id,nome,icone}] na ordem em que acendem.
  abrir({titulo='Verificando o Jarvis',itens=[]}={}){
    const {rig,holo}=this.palco,n=Math.max(1,itens.length),parte=360/n,vao=9;this.itens.clear();this.q('.texto b').textContent=titulo;this.q('.texto ul').innerHTML=itens.map((x,i)=>`<li data-id="${safe(x.id)}" style="--i:${i}">${svg(x.icone)}<span>${safe(x.nome)}<small></small></span></li>`).join('');
    this.q('.arcos').innerHTML=itens.map((x,i)=>{const a=-90+i*parte+vao/2,b=a+parte-vao,d=`M${graus(a)}A${R} ${R} 0 ${parte-vao>180?1:0} 1 ${graus(b)}`,c=(VOLTA*(parte-vao)/360).toFixed(1);return `<path class="trilho" d="${d}"/><path class="cheio" data-id="${safe(x.id)}" d="${d}" style="--c:${c}"/>`;}).join('');
    for(const x of itens)this.itens.set(x.id,{li:this.q(`li[data-id="${x.id}"]`),arco:this.q(`.cheio[data-id="${x.id}"]`),fim:false});
    this.root.dataset.on='sim';this.root.dataset.fase='';document.body.dataset.preludio='sim';
    // O mundo so insinua a sua luz e o holograma ainda nao existe: so poeira, puxada para o centro.
    rig.reveal=1;rig.worldGain=0;rig.worldTarget=this.palco.theme?.tone==='light'?.9:.30;if(holo){holo.assembly=holo.assemblyTarget=0;holo.alive=0;holo.root.visible=false;}
    this.grao=Array.from({length:260},()=>({r:.25+Math.random()*1.9,a:Math.random()*6.283,v:.10+Math.random()*.22,s:.6+Math.random()*1.7,z:.55+Math.random()*.6}));this.puxa=1;this.t=0;
    if(som.agora?.nome!=='espera')som.tocar('espera',{ganho:.55,entrada:2.2}).catch(()=>{});
    // Estes segundos tambem servem para a placa deixar prontas as pecas da abertura.
    setTimeout(()=>this.palco.espetaculo?.preparar().catch(()=>{}),260);
  }
  // estado: 'agora' (conferindo), 'ok', 'aviso'.
  passo(id,estado,texto=''){
    const x=this.itens.get(id);if(!x||x.fim)return;x.li.dataset.estado=estado;if(texto)x.li.querySelector('small').textContent=texto;if(estado==='agora')return;
    x.fim=true;x.arco.dataset.on=estado==='aviso'?'aviso':'sim';const onda=this.q('.onda');onda.getAnimations?.().forEach(a=>a.cancel());onda.animate?.([{opacity:.75,transform:'scale(.35)'},{opacity:0,transform:'scale(1.5)'}],{duration:900,easing:'cubic-bezier(.1,.7,.2,1)'});
    this.puxa=Math.min(5,this.puxa+1.5);
  }
  // O anel fecha no centro e devolve a cena para quem vem depois (login ou abertura).
  fim(){
    if(!this.aberto)return;this.root.dataset.fase='fim';this.puxa=14;const {rig,holo}=this.palco;rig.worldTarget=1;if(holo){holo.alive=0;holo.root.visible=true;}this.palco.pulse(1.8);delete document.body.dataset.preludio;
    clearTimeout(this.apaga);this.apaga=setTimeout(()=>{delete this.root.dataset.on;this.grao=null;},900);
  }
  // Cada grao cai em espiral para a luz; a cada resposta a queda acelera um pouco.
  passar(dt){
    if(!this.grao)return;this.t+=dt;this.puxa+=(1-this.puxa)*Math.min(1,dt*1.1)*(this.root.dataset.fase==='fim'?0:1);const c=this.q('.poeira'),k=Math.min(1.5,devicePixelRatio||1),L=innerWidth,A=innerHeight,R=Math.min(A*.2,200);
    if(c.width!==Math.round(L*k)||c.height!==Math.round(A*k)){c.width=Math.round(L*k);c.height=Math.round(A*k);}const g=c.getContext('2d');g.setTransform(k,0,0,k,0,0);g.clearRect(0,0,L,A);g.translate(L/2,A*.481);
    this.cor??=getComputedStyle(document.documentElement).getPropertyValue('--accent').trim()||'#4cf';g.strokeStyle=this.cor;g.lineCap='round';const entra=Math.min(1,this.t/.9);
    for(const p of this.grao){p.r-=dt*p.v*this.puxa*(.35+.5/Math.max(.25,p.r));const gira=dt*(.55+.5/Math.max(.2,p.r))*Math.min(2.5,this.puxa);p.a+=gira;if(p.r<.07){if(this.root.dataset.fase==='fim'){p.r=-1;continue;}p.r=1.5+Math.random()*.7;p.a=Math.random()*6.283;}if(p.r<0)continue;
      // O rastro acompanha a curva: curto quando cai devagar, um pouco maior quando acelera.
      const d=p.r*R*1.35,cauda=Math.min(.34,.05+.05*this.puxa)*Math.min(1,.5/p.r+.25),achata=.84+.16*p.z;g.lineWidth=p.s;for(let i=0;i<4;i++){const a0=p.a-cauda*i/4,a1=p.a-cauda*(i+1)/4,q0=d*(1+.05*i),q1=d*(1+.05*(i+1));g.globalAlpha=entra*Math.min(1,(2.2-p.r)*1.6)*(.30+.7*(1-Math.min(1,p.r/2)))*p.z*(1-i/4);g.beginPath();g.moveTo(Math.cos(a0)*q0,Math.sin(a0)*q0*achata);g.lineTo(Math.cos(a1)*q1,Math.sin(a1)*q1*achata);g.stroke();}}
    g.globalAlpha=1;
  }
}
