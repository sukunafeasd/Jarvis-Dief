// Entrada do Jarvis: a moldura do login do Painel Dief e a sequencia de
// despertar do holograma. Nenhuma senha passa por aqui.
import {ICONES} from './dados.mjs';
const svg=n=>`<svg viewBox="0 0 24 24" aria-hidden="true">${ICONES[n]?.corpo||''}</svg>`;
const safe=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'})[c]);
let serial=0;
export function avisar(acao,valor=''){location.hash=`jarvis/${acao}/${encodeURIComponent(valor)}/${++serial}`;dispatchEvent(new CustomEvent('jarvis',{detail:{acao,valor}}));}
// O cartao de login e a pagina oficial do site, que o aplicativo pousa sobre este espaco.
const espera='<div class="espera" role="progressbar" aria-label="Aguarde"></div>',rosto=p=>`<div class="pessoa">${p?.foto?`<img src="${safe(p.foto)}" alt="">`:`<i>${safe(p?.nome||'').slice(0,1).toUpperCase()}</i>`}<span>${safe(p?.nome||'')}<small>${safe(p?.cargo||'Conta do Painel Dief')}</small></span></div>`;
const tentar=(rotulo,icone='refresh-cw')=>`<button class="botao" type="button" data-acao="entrar">${svg(icone)}${rotulo}${svg('chevron-right')}</button>`;
const TELAS={
  abrindo:()=>({estado:'Abrindo o login do Painel',icone:'key-round',texto:'Use a mesma conta do site. A senha é digitada na página do Painel.',corpo:espera}),
  site:()=>null,
  reconhecendo:d=>({estado:'Reconhecendo sua conta',icone:'fingerprint',texto:'Carregando seu perfil e o seu tema.',corpo:(d.pessoa?rosto(d.pessoa):'')+espera}),
  trocando:d=>({estado:'Trocando de conta',icone:'users',texto:'O Jarvis vai reabrir com os dados desta conta.',corpo:rosto(d.pessoa)+espera}),
  erro:d=>({estado:'O login não abriu',icone:'wifi-off',texto:d.mensagem||'O site do Painel não respondeu. Confira a internet e tente de novo.',corpo:tentar('Tentar de novo')}),
  bloqueada:d=>({estado:'Esta conta não pode entrar',icone:'shield-alert',texto:d.mensagem||'Fale com a administração do Painel.',corpo:tentar('Entrar com outra conta','users')}),
};
export class Entry{
  constructor(palco,host){
    this.palco=palco;this.root=document.createElement('div');this.root.className='entrada';this.root.innerHTML=`<h2>Entra no teu <b>universo</b></h2><div class="cartao" role="dialog" aria-labelledby="entrada-titulo"><header><img src="./palco/img/painel-dief.png" alt=""><div><h1 id="entrada-titulo">Jarvis</h1><p>Conta do Painel Dief</p></div></header><section></section></div>`;
    this.hello=document.createElement('div');this.hello.className='saudacao';this.hello.setAttribute('role','status');host.append(this.root,this.hello);this.title=this.root.querySelector('h2');this.card=this.root.querySelector('.cartao');this.section=this.root.querySelector('section');this.open=false;this.data={};this.queue=[];
    this.root.addEventListener('click',e=>{const b=e.target.closest('[data-acao]');if(b)avisar(b.dataset.acao,b.dataset.valor||'');});
    palco.hooks.push(dt=>this.step(dt));
  }
  show(tela='sair',data={}){
    if(!this.seen){this.seen=true;const {rig,holo}=this.palco;if(rig.reveal<1&&this.palco.state.motion!=='reduced'){rig.worldGain=0;rig.worldTarget=1;holo.assembly=0;holo.assemblySpeed=1.1;this.palco.pulse(1);}rig.reveal=1;}
    this.data={...this.data,...data};const view=(TELAS[tela]||TELAS.abrindo)(this.data);this.tela=tela;this.open=true;this.root.dataset.aberta='sim';this.root.dataset.tela=tela;this.title.innerHTML=(tela==='reconhecendo'||tela==='trocando')&&this.data.pessoa?.nome?`Oi, <b>${safe(this.data.pessoa.nome.split(' ')[0])}</b>`:this.data.motivo?`${safe(this.data.motivo)}<small>Entre de novo para continuar de onde parou.</small>`:'Entra no teu <b>universo</b>';
    if(view){this.section.replaceWith(this.section=document.createElement('section'));this.section.innerHTML=`<div class="estado"><span>${view.estado}</span>${svg(view.icone)}</div><p class="texto">${safe(view.texto)}</p>${view.corpo}`;}
    const {rig,holo}=this.palco;rig.targetX=innerWidth>980?-1.75:0;rig.targetY=innerWidth>980?.28:.9;rig.targetScale=innerWidth>980?.86:.6;holo.assemblyTarget=1;rig.reveal=1;
    this.palco.state.phase=tela==='reconhecendo'||tela==='trocando'?'thinking':'idle';this.palco.state.resting=false;if(tela==='reconhecendo')this.palco.pulse(3);
    if((tela==='reconhecendo'||tela==='trocando')&&this.data.pessoa?.foto)this.portrait(this.data.pessoa.foto);else if(holo.form==='foto')holo.become('nucleo',{seconds:1.1});
  }
  // O holograma vira o retrato de quem entrou.
  async portrait(source){
    const image=new Image(),size=168;image.src=source;try{await image.decode();}catch{return;}if(!this.open||this.palco.state.motion==='reduced')return;
    const c=document.createElement('canvas');c.width=c.height=size;const g=c.getContext('2d',{willReadFrequently:true});g.drawImage(image,0,0,size,size);const data=g.getImageData(0,0,size,size).data,light=new Float32Array(size*size);
    for(let i=0;i<light.length;i++)light[i]=(data[i*4]*.3+data[i*4+1]*.59+data[i*4+2]*.11)/255;this.palco.holo.become('foto',{seconds:1.15,photo:{light,size},burst:false});
  }
  hide(){this.open=this.side=false;delete this.root.dataset.aberta;const {rig}=this.palco;rig.targetX=rig.targetY=0;rig.targetScale=1;this.palco.state.resting=false;if(this.palco.state.phase==='thinking')this.palco.state.phase='idle';}
  // Abre espaco para um painel do aplicativo ao lado do nucleo.
  aside(on){const {rig,holo}=this.palco;if(!on){this.hide();return;}this.open=false;delete this.root.dataset.aberta;if(holo.form!=='nucleo')holo.become('nucleo',{seconds:1.3});this.palco.state.phase='idle';rig.reveal=1;holo.assemblyTarget=1;rig.targetX=innerWidth>980?-1.85:0;rig.targetY=.1;rig.targetScale=innerWidth>980?.9:.55;this.side=true;}
  say(text,seconds=2.6){this.hello.innerHTML=[...String(text)].map((c,i)=>`<span style="--i:${i}">${c===' '?'&nbsp;':safe(c)}</span>`).join('');this.hello.dataset.on='';void this.hello.offsetWidth;this.hello.dataset.on='sim';this.after(seconds,()=>{this.hello.dataset.on='fim';});}
  after(seconds,run){this.queue.push({at:seconds,run});}
  // Despertar: o nome se escreve em particulas, implode e nasce o nucleo com o mundo.
  // Quem volta no mesmo dia ve so o nascimento: pouco mais de um segundo.
  awaken({name='',reduced=false,word='JARVIS',greeting,rapido=false}={}){
    const {rig,holo,world}=this.palco,palco=this.palco;this.hide();this.queue=[];const hello=greeting??(name?`Bem-vindo, ${name}`:'À sua disposição');
    if(reduced||palco.state.motion==='reduced'){rig.reveal=1;rig.worldGain=1;holo.assembly=holo.assemblyTarget=1;this.say(hello,2);this.after(.3,()=>avisar('desperto'));return;}
    this.playing=true;this.seen=true;
    const nascer=at=>{
      this.after(at,()=>{holo.become('nucleo',{seconds:1.3});holo.assembly=.12;holo.assemblyTarget=1;holo.assemblySpeed=1.9;palco.pulse(2.2);rig.flash=.16;rig.worldTarget=1;rig.dollyTarget=1.5;rig.dollySpeed=3.4;world?.dawn();});
      this.after(at+.75,()=>{rig.dollyTarget=0;rig.dollySpeed=1.8;this.say(hello,2.1);});this.after(at+1.5,()=>{this.playing=false;holo.assemblySpeed=2;avisar('desperto');});};
    // Quem acabou de entrar ve o proprio retrato se recolher na semente de luz.
    if(holo.form==='foto'){rig.reveal=1;rig.worldTarget=.15;rig.targetX=rig.targetY=0;rig.dollyTarget=-1.6;rig.dollySpeed=3.4;holo.become('ponto',{seconds:.6,burst:false});holo.assemblyTarget=.2;nascer(.62);return;}
    rig.reveal=1;rig.worldTarget=0;if(rig.worldGain>.9&&!holo.assembly)rig.worldGain=0;rig.dolly=1.1;holo.become('ponto',{seconds:.05,burst:false});holo.morph=1;holo.assembly=0;holo.step(0,palco.state);rig.targetX=rig.coreX=0;rig.targetY=rig.coreY=0;
    if(rapido){nascer(.05);return;}
    this.after(.05,()=>{rig.dollyTarget=.1;holo.assemblyTarget=.34;holo.assemblySpeed=4;holo.become('texto',{word,seconds:.95,burst:false,width:5.2});});
    this.after(1.75,()=>{holo.become('ponto',{seconds:.45,burst:false});rig.dollyTarget=-2.4;rig.dollySpeed=5;});nascer(2.15);
  }
  // Pula para o fim sem corte brusco.
  settle(){if(!this.playing)return;this.queue=[];this.playing=false;const {rig,holo}=this.palco;holo.become('nucleo',{seconds:.8});holo.assemblyTarget=1;holo.assemblySpeed=3;rig.worldTarget=1;rig.dollyTarget=0;this.hello.dataset.on='fim';avisar('desperto');}
  step(dt){
    // As falas da abertura seguem o relogio; em maquina lenta nao se arrastam.
    const now=performance.now(),real=document.hidden?dt:Math.max(dt,Math.min(.3,(now-(this.last||now))/1000));this.last=now;const {rig}=this.palco;for(const q of this.queue)q.at-=new URLSearchParams(location.search).has('manual')?dt:real;const due=this.queue.filter(q=>q.at<=0);this.queue=this.queue.filter(q=>q.at>0);due.forEach(q=>q.run());
    if(rig.dollyTarget!==undefined)rig.dolly+=(rig.dollyTarget-rig.dolly)*(1-Math.exp(-(rig.dollySpeed||1.6)*dt));if(rig.worldTarget!==undefined)rig.worldGain+=(rig.worldTarget-rig.worldGain)*(1-Math.exp(-2.6*dt));
    if(this.open){this.card.style.setProperty('--mx',rig.px.toFixed(3));this.card.style.setProperty('--my',rig.py.toFixed(3));}
  }
}
