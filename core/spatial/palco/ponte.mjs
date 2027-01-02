// Ponte com o aplicativo: responde aos mesmos comandos das cenas anteriores e
// acrescenta tema, conta, entrada, ferramentas e fala.
import {palco,setTheme} from './main.mjs';
import {Plates} from './placas.mjs';
import {Explora} from './explora.mjs';
import {Forja} from './forja.mjs';
import {NeuralLifecycle} from '../neural/lifecycle.mjs';
import {focusForNarration} from '../neural/evidence-motion.mjs';
import {clamp} from './ruido.mjs';
import {mostrar,focar,limpar} from './cartoes.mjs';
const FASE={booting:'thinking',awaiting_response:'listening',offline:'idle'};
const host=document.getElementById('palco');let wake=()=>{};
const app={mode:'base',environment:{},news:null,ultron:{state:{phase:'idle'}},forge:'normal'};
const plates=new Plates(palco,host),shelf=new Plates(palco,host),explora=new Explora(palco,host),forja=new Forja(palco,host),neural=new NeuralLifecycle();let neuralFocus=-1,cue=0,base='';
Object.assign(palco,{plates,shelf,explora,forja,app,guardados:limpar,card:mostrar,cardFocus:focar});
const pose=()=>neural.active&&neural.target===1?'cerebro':app.ultron.state?.phase&&app.ultron.state.phase!=='idle'?'escudo':app.astral?'astral':'nucleo';
function settle(options){const next=pose();if(palco.holo&&!palco.entry?.playing&&app.forge==='normal'&&next!==palco.holo.form){palco.holo.become(next,options);if(next!=='nucleo'||base)palco.pulse(2);base=next;}}

addEventListener('jarvis',e=>{if(e.detail.acao==='desperto')settle({seconds:1.4});});
window.updateCore=value=>{
  if(!value||typeof value!=='object')return;const s=palco.state,was=s.visible;
  if('phase'in value)s.phase=palco.entry?.open?s.phase:FASE[value.phase]||value.phase;if('level'in value)s.level=clamp(Number(value.level)||0);
  for(const k of ['visible','resting','motion','away'])if(k in value)s[k]=value[k];
  if('pointer'in value){palco.rig.tx=value.pointer?.[0]||0;palco.rig.ty=value.pointer?.[1]||0;}
  if(value.gesto&&value.gesto.serial>cue){cue=value.gesto.serial;if(value.gesto.kind)palco.holo?.pulse(value.gesto.kind==='projection'?1.6:0,-.4,.8);}
  if('anchor'in value||'mode'in value)window.updateEnvironment(value);if(s.visible&&!was)palco.frame(performance.now(),true);
};
// Quem manda no lugar do holograma: a pessoa, depois o que esta exposto, depois a janela.
palco.place=onde=>{app.lugar=onde;if(palco.quadro){palco.quadro.preso=onde&&onde.x!==undefined?onde:null;palco.quadro.arrumar();}posicionar();};palco.reposicionar=()=>posicionar();
palco.ocupado=()=>Boolean(app.cartao||palco.dia?.ativo||app.workshop||app.news||app.forge!=='normal'||neural.active||app.ultron.state?.phase&&app.ultron.state.phase!=='idle'||palco.entry?.open||palco.entry?.side||palco.entry?.playing||mode==='exploration');
let ocupadoAntes=false;palco.hooks.push(()=>{const o=palco.ocupado();if(o!==ocupadoAntes){ocupadoAntes=o;posicionar();}});
function posicionar(){
  const {rig}=palco,e=app.environment;if(app.workshop||app.forge!=='normal')return;if(palco.entry?.open||palco.entry?.side||palco.entry?.playing)return;const half=Math.tan(rig.fov*Math.PI/360)*rig.z,a=innerWidth/innerHeight,anchor=e.anchor||{x:.5,y:.5};rig.worldTarget=app.cartao?.6:palco.quadro?.vazio===false&&!palco.ocupado()?.46:1;
  // Na exploracao ele vira o guia: pequeno, no canto, ainda falando e olhando.
  if(mode==='exploration'){rig.worldTarget=0;rig.targetX=-half*a*.87;rig.targetY=-half*.73;rig.targetScale=.235;return;}
  // Abertura do dia: ele no centro enquanto junta tudo, e de lado para mostrar cada assunto.
  if(palco.dia?.ativo){const largo=a>1.15,lado=palco.dia.etapa!=='fontes'&&palco.dia.etapa!=='absorve'&&palco.dia.etapa!=='fim';rig.worldTarget=.62;rig.targetX=lado&&largo?-half*a*.40:0;rig.targetY=lado?largo?.04:half*.36:.10;rig.targetScale=lado?largo?.78:.56:.70;return;}
  const livre=!palco.ocupado(),q=livre?palco.quadro?.lugar:null,p=livre?app.lugar:null,x=p?.x??q?.x??anchor.x,y=p?.y??q?.y??anchor.y;
  rig.targetX=(x-.5)*2*half*a;rig.targetY=(.5-y)*2*half*(p?.y!==undefined||q?1:.8);if(app.cartao){rig.targetX=-1.95*Math.min(1,a/1.6);rig.targetY=0;}
  const base=q?q.s:clamp((e.span||1)*1.02,.42,1);rig.targetScale=app.cartao?.84:p?.s?clamp(p.s*(q?Math.min(1,q.s/.8):1),.16,1.7):base;
}
let mode='',planet='',envCue=0;
window.updateEnvironment=value=>{
  if(!value)return;const e=app.environment={...app.environment,...value},{rig}=palco;if('resting'in value)palco.state.resting=value.resting;if('motion'in value)palco.state.motion=value.motion;
  if(value.cue&&value.cue.serial>envCue){envCue=value.cue.serial;const k=value.cue.kind;if(k==='resolved')palco.pulse(2);else if(k==='warning'&&palco.holo)palco.holo.glitch=1;}
  if((e.mode||'')!==mode||(e.planet||'')!==planet){mode=e.mode||'';planet=e.planet||'';if(mode==='exploration'){plates.clear();palco.icons?.clear();}explora.show(mode==='exploration'?planet||true:null);}
  posicionar();
};
// Noticias: a manchete em foco vem para a frente, as outras orbitam.
window.updateNewsCore=value=>{
  if(!value?.items?.length){app.news=null;plates.clear('noticia');return;}window.cancelNeuralMemory();app.news=value;
  const n=value.items.length,f=clamp(Number(value.focus)||0,0,n-1),order=[f,(f+1)%n,(f+n-1)%n,(f+2)%n,(f+n-2)%n].filter((x,i,a)=>a.indexOf(x)===i),slots=[[0,-1.38,1.7],[3.2,.55,.55],[-3.2,.55,.55],[2.8,-1.15,.9],[-2.8,-1.15,.9]];
  plates.set('noticia',order.map(i=>{const x=value.items[i];return {id:x.id||x.title||i,title:x.title||x.headline||String(x.text||''),detail:i===f?x.detail||x.summary||'':'',meta:x.source||x.publisher||''};}),{layout:slots,focus:0});
};
window.newsCoreDiagnostics=()=>({phase:app.news?.mode||'inactive',rows:app.news?.items?.length||0,images:0});
// Lembrancas: o nucleo vira cerebro e so mostra evidencias que existem.
function memories(){
  const out=neural.outcome,list=neural.awaitingTopic?[{title:'Sobre qual assunto?',detail:'Aguardando o assunto da consulta'}]:out?[{title:out==='empty'?'Nenhuma lembrança relevante':'Lembranças indisponíveis',detail:out==='empty'?'Nada encontrado sobre isso':'Não foi possível consultar agora'}]
    :neural.items.map(i=>({id:i.id,icon:'brain',title:i.title,detail:i.detail.slice(0,180),meta:[i.source,i.at,i.role==='assistant'?'Resposta anterior, não comprovação':''].filter(Boolean).join(' / ')}));
  if(neural.active&&neural.progress>.35&&list.length)plates.set('memoria',list,{layout:list.length===1?'foco':[[-3.1,.8,.7],[3.1,.35,.8],[-2.6,-1.25,1.1]],focus:neuralFocus});else plates.clear('memoria');
}
let neuralKey='';
palco.hooks.push(dt=>{if(!neural.active&&!neuralKey)return;neural.step(dt,{speaking:palco.state.phase==='speaking',reduced:palco.state.motion==='reduced'});const key=[neural.active,neural.target,neural.progress>.35,neural.lastRequestId,neuralFocus,neural.items.length].join();if(key!==neuralKey){neuralKey=neural.active?key:'';memories();settle({seconds:1.7});}});
window.updateNeuralMemory=payload=>{if(payload?.pending)neuralFocus=-1;neural.update(payload);neuralKey='novo';};
window.cancelNeuralMemory=()=>{if(neural.active){neural.cancel();neuralKey='novo';}};
window.narrateNeuralMemory=text=>{neuralFocus=focusForNarration(neural.items,text);neuralKey='novo';};
window.neuralMemoryDiagnostics=()=>({active:neural.active,requestId:neural.lastRequestId||null,progress:neural.progress,items:neural.items.length,awaitingTopic:neural.awaitingTopic,outcome:neural.outcome||null,focus:neuralFocus});
// Protocolo de seguranca: escudo erguido, mundo em alerta, dados conforme ele fala.
const CAMPOS=[['cpu_percent','Processador',/cpu|processador/i,'%','cpu'],['memory_percent','Memória',/mem[oó]ria|ram/i,'%','memory-stick'],['disk_percent','Disco',/disco|armazenamento/i,'%','hard-drive'],['process_count','Processos',/processos/i,'','layers'],['connection_count','Conexões',/conex[oõ]es|rede/i,'','wifi']];
const ETAPAS={telemetry:'Recursos do computador',defender:'Microsoft Defender',threats:'Detecções ativas',firewall:'Firewall',services:'Serviços',startup:'Inicialização',events:'Eventos críticos',complete:'Consultas concluídas'};
const vistos=[];let narrado={};
function shield(){
  const s=app.ultron.state||{},on=s.phase&&s.phase!=='idle';if(!on){plates.clear('escudo');return;}
  if(s.scan?.running){plates.set('escudo',[{title:`${s.scan.progress||0}%`,detail:ETAPAS[s.scan.stage]||'Analisando',value:true}],{layout:'foco',focus:0});return;}
  const cards=vistos.slice(-4).map(k=>{const f=CAMPOS.find(x=>x[0]===k);if(f){const v=narrado.telemetry?.[k];return {id:k,icon:f[4],title:typeof v==='number'?Math.round(v)+f[3]:'Indisponível',detail:f[1],value:true};}const x=(narrado.findings||[]).find(y=>y.id===k),d=x?.detail;return x&&{id:k,icon:'shield-check',title:x.title,detail:k==='defender'?(d?.enabled&&d?.realtime?'Proteção em tempo real ativa':'Proteção indisponível'):k==='firewall'&&d?`${d.enabled} de ${d.count} perfis ativos`:k==='threats'&&d?`${d.active} detecções ativas`:'Consulta indisponível',tone:x.severity==='info'?'':'alerta'};}).filter(Boolean);
  if(cards.length)plates.set('escudo',cards,{layout:[[3.1,.9,.7],[-3.1,.9,.7],[3.1,-.8,1],[-3.1,-.8,1]]});else plates.clear('escudo');
}
window.updateUltron=value=>{if(!value?.state)return;const was=app.ultron.state?.phase||'idle';app.ultron=value;window.ultronActive=value.state.phase!=='idle';if(value.result){vistos.length=0;narrado=value.state;}if(was!==value.state.phase)settle({seconds:1.6});shield();};
window.advanceUltron=beat=>{if(beat?.cancelled){vistos.length=0;shield();return;}for(const text of beat?.cues||[]){for(const [k,,p] of CAMPOS)if(p.test(text)&&!vistos.includes(k))vistos.push(k);if(/defender|prote[cç][aã]o|seguran[cç]a|amea[cç]a/i.test(text))for(const k of ['defender','threats'])if(!vistos.includes(k))vistos.push(k);if(/firewall/i.test(text)&&!vistos.includes('firewall'))vistos.push('firewall');}shield();};
window.ultronDiagnostics=()=>({frames:palco.holo?.clock||0,active:Boolean(window.ultronActive),revealed:[...vistos]});
// Forja: o holograma sobrecarrega e explode; a cena toda mora em forja.mjs.
let trip=0;
const phase=value=>{app.forge=value;window.forgeTransitionPhase=value;document.body.dataset.forgeTransition=value;};phase('normal');
window.enterForgeTransition=({reduced=false}={})=>{
  if(app.forge!=='normal')return;const run=++trip;reduced=reduced||palco.state.motion==='reduced';phase('entering_core');plates.clear();palco.icons.clear();limpar();
  forja.entrar(()=>{if(run===trip)phase('blackout');},{reduzido:reduced});
};
window.exitForgeTransition=({reduced=false}={})=>{
  if(app.forge==='normal'||app.forge==='exiting')return;const run=++trip;reduced=reduced||palco.state.motion==='reduced';phase('exiting');app.workshop=false;
  forja.sair(()=>{if(run!==trip)return;phase('normal');base='';settle({seconds:.01});posicionar();},{reduzido:reduced});
};
// Oficina: enquanto ela esta aberta, a cena inteira e da forja.
palco.workshop=on=>{app.workshop=Boolean(on);};
window.forgeTransitionDiagnostics=()=>({phase:app.forge,active:app.forge!=='normal',role:'palco'});
// Fala curta na tela, so quando nao ha voz ou quando a pessoa pede legendas.
const line=document.createElement('div');line.className='legenda';line.setAttribute('role','status');host.append(line);let lineTimer=0;
palco.caption=(text,{who='jarvis',seconds}={})=>{clearTimeout(lineTimer);if(!text){line.dataset.on='';return;}line.dataset.quem=who;line.textContent=String(text).slice(0,420);line.dataset.on='sim';lineTimer=setTimeout(()=>{line.dataset.on='';},(seconds||clamp(String(text).length*.062+2.2,3,16))*1000);};
// No Astral: o olho acompanha o mouse, o corpo sente o voo e um numero avisa do que chegou.
palco.olhar=(x,y)=>{palco.rig.tx=x;palco.rig.ty=-y;};
palco.voar=(x,y,d=.5)=>{palco.rig.voo={x,y,d,t:0};palco.acordar?.();};
palco.emblema=n=>{let e=document.querySelector('.emblema');if(!n){if(e){e.dataset.sai='sim';setTimeout(()=>e.remove(),400);}return;}if(!e){e=document.createElement('div');e.className='emblema';document.body.append(e);}e.textContent=n>99?'99+':n;e.animate?.([{scale:1.5},{scale:1}],{duration:420,easing:'cubic-bezier(.2,.9,.2,1)'});};
palco.astral=on=>{const mudou=app.astral!==Boolean(on);app.astral=Boolean(on);settle({seconds:on?1.9:1.4});if(mudou&&palco.holo){palco.pulse(on?3.4:2.4);palco.rig.flash=on?.3:.18;if(on){palco.holo.assembly=.2;palco.holo.assemblyTarget=1;palco.holo.assemblySpeed=1.6;}}};
// Efeitos por acao no Astral: um pulso com a cor e a forma do momento, sem travar a cena.
palco.marcou=(x=0,y=0)=>{if(!palco.holo)return;palco.pulse(2.2);palco.rig.flash=.2;palco.holo.pulse((x-.5)*1.6,-(y-.5)*1.6,.6);};
palco.tocou=(x=0,y=0)=>{if(!palco.holo)return;palco.pulse(1.8);palco.holo.pulse((x-.5)*1.6,-(y-.5)*1.6,.6);};
palco.sample=palco.sample||{};palco.wear=id=>setTheme(id);
window.hologramDiagnostics=window.spaceDiagnostics=()=>({...window.stageDiagnostics(),mode:mode||'assistant',planet:planet||null,visible:palco.state.visible,plates:plates.items.size,icons:palco.icons?.items.size||0,anchor:[palco.rig.targetX,palco.rig.targetY,palco.rig.targetScale]});
