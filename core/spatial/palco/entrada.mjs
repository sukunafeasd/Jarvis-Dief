// Entrada do Jarvis: a moldura do login do Painel Dief e a sequencia de
// despertar do holograma. Nenhuma senha passa por aqui.
import {ICONES} from './dados.mjs';
import {Despertar} from './despertar.mjs';
import {som} from './som.mjs';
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
    this.cena=new Despertar(palco,host,this);palco.hooks.push(dt=>this.step(dt));palco.som=som;
  }
  show(tela='sair',data={}){
    if(!this.seen){this.seen=true;const {rig,holo}=this.palco;if(rig.reveal<1&&this.palco.state.motion!=='reduced'){rig.worldGain=0;rig.worldTarget=1;holo.assembly=0;holo.assemblySpeed=1.1;this.palco.pulse(1);}rig.reveal=1;}
    if(tela==='abrindo'||tela==='site'||tela==='erro'||tela==='bloqueada'){if(som.agora?.nome!=='espera')som.tocar('espera',{ganho:.55,entrada:2.4}).catch(()=>{});}else if(som.agora?.nome==='espera')som.parar(1.4);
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
  // Despertar: a cena inteira mora em despertar.mjs. Com `rapido`, so o nome e o nascimento.
  awaken({name='',reduced=false,word='JARVIS',greeting,rapido=false,pessoa=null}={}){
    const {rig,holo}=this.palco,palco=this.palco;this.hide();this.queue=[];const hello=greeting??(name?`Bem-vindo, ${name}`:'À sua disposição');
    if(reduced||palco.state.motion==='reduced'){som.parar(.6);rig.reveal=1;rig.worldGain=1;holo.assembly=holo.assemblyTarget=1;this.say(hello,2);this.after(.3,()=>avisar('desperto'));return;}
    this.playing=true;this.seen=true;this.cena.tocar({pessoa:pessoa||{nome:name},frase:hello,palavra:word,curta:rapido},()=>{this.playing=false;holo.assemblySpeed=2;avisar('desperto');});
  }
  // Reentrada numa sessao que ja estava aberta: a foto de perfil vira particulas e o nucleo renasce.
  reawaken({name='',greeting,pessoa=null}={}){
    this.hide();this.seen=true;const hello=greeting??(name?`Bem-vindo de volta, ${name}`:'Que bom te ver de novo');
    this.playing=true;this.cena.renascer(pessoa||{nome:name},()=>{this.playing=false;this.say(hello,2.4);});
  }
  // A sessao do Painel terminou: o holograma se recolhe enquanto o login sobe.
  farewell(){this.hide();this.seen=true;this.cena.despedir();}
  // Pula para o fim sem corte brusco: o mundo ja esta na tela e so clareia. Renascer o apagava por um segundo.
  settle(){if(!this.playing)return;this.queue=[];this.playing=false;this.cena.pular();const {rig,holo}=this.palco;rig.targetScale=1;holo.become('nucleo',{seconds:.8});holo.assemblyTarget=1;holo.assemblySpeed=3;rig.worldTarget=1;rig.dollyTarget=0;this.hello.dataset.on='fim';avisar('desperto');}
  step(dt){
    // As falas da abertura seguem o relogio; em maquina lenta nao se arrastam.
    const now=performance.now(),real=document.hidden?dt:Math.max(dt,Math.min(.3,(now-(this.last||now))/1000));this.last=now;const {rig}=this.palco;for(const q of this.queue)q.at-=new URLSearchParams(location.search).has('manual')?dt:real;const due=this.queue.filter(q=>q.at<=0);this.queue=this.queue.filter(q=>q.at>0);due.forEach(q=>q.run());
    if(rig.dollyTarget!==undefined)rig.dolly+=(rig.dollyTarget-rig.dolly)*(1-Math.exp(-(rig.dollySpeed||1.6)*dt));if(rig.worldTarget!==undefined)rig.worldGain+=(rig.worldTarget-rig.worldGain)*(1-Math.exp(-2.6*dt));
    if(this.open){this.card.style.setProperty('--mx',rig.px.toFixed(3));this.card.style.setProperty('--my',rig.py.toFixed(3));}
  }
}
