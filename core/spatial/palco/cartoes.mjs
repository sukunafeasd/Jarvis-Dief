// Informacao no palco: icone 3D grande, numero principal e itens em perspectiva.
import {palco} from './main.mjs';
import {CORES} from './assuntos.mjs';
const num=(v,unit='')=>v===null||v===undefined||v===''||!Number.isFinite(Number(v))?'--':String(Math.round(Number(v)*10)/10).replace('.',',')+unit;
const ceu=(code,day)=>{code=Number(code);if(code>=95)return 'cloud-lightning';if([71,73,75,77,85,86].includes(code))return 'snowflake';if(code>=51)return 'cloud-rain';if(code===45||code===48||code===3)return 'cloud';if(code===2)return day===0?'moon':'cloud-sun';return code>=0?(day===0?'moon':'sun'):'cloud';};
const texto=i=>({title:i.title||i.name||i.subject||i.sender||i.contact||String(i.text||''),detail:i.detail||i.summary||i.preview||i.snippet||i.message||(i.title?i.text:'')||'',meta:i.source||i.when||i.time||i.date||i.from||''});
const TIPOS={tasks:['list-todo','Tarefas'],calendar:['googlecalendar','Agenda'],gmail:['gmail','Gmail'],whatsapp:['whatsapp','WhatsApp'],files:['folder-open','Arquivos'],search:['search','Pesquisa'],data:['sparkles','Informações'],memory:['brain','Lembranças']};
const coluna=(n,x=2.5,topo=.98,passo=.70)=>Array.from({length:n},(_,i)=>[x-.05*Math.abs(i-(n-1)/2),topo-i*passo,.85+.05*i]);
let atual=null,foco=0,resumo=null;
// Prateleira: o que ja foi dito fica pequeno embaixo enquanto a conversa continua.
const prateleira=[];let descanso=0;
function arrumar(){const n=prateleira.length,step=Math.min(1.36,7.2/Math.max(1,n));palco.shelf.set('prateleira',prateleira.map(x=>({...x,small:true})),{layout:prateleira.map((_,i)=>[(i-(n-1)/2)*step,-1.98,1.1])});}
function guardar(){if(!resumo)return;const at=prateleira.findIndex(x=>x.id===resumo.id);if(at>=0)prateleira.splice(at,1);prateleira.push(resumo);if(prateleira.length>5)prateleira.shift();resumo=null;arrumar();}
palco.hooks.push(dt=>{if(!prateleira.length)return;if(atual||palco.state.phase==='speaking')descanso=0;else if((descanso+=dt)>7){prateleira.length=0;palco.shelf.clear();}});
export const limpar=()=>{prateleira.length=0;resumo=null;palco.shelf?.clear();};
export function mostrar(model,indice=0){
  const {plates,icons,app}=palco;
  if(!model){if(atual){guardar();atual=null;app.cartao=false;plates.clear('cartao');icons.hide('cartao');}return;}
  const kind=model.kind,novo=!atual||atual.kind!==kind||atual.presentationId!==model.presentationId;if(novo&&atual)guardar();const visto=prateleira.findIndex(x=>x.id===kind);if(visto>=0){prateleira.splice(visto,1);arrumar();}descanso=0;atual=model;foco=indice;app.cartao=true;
  let icon,hero,list=[],pos=[];
  if(kind==='weather'){
    icon=ceu(model.code,model.is_day);hero={id:'topo',title:num(model.temperature,'°'),detail:[model.condition,model.city].filter(Boolean).join(' · ')||model.error||'Sem dados',value:true};
    const days=(model.forecast||[]).slice(0,3),facts=[['umbrella',num(model.rain,'%'),'Chance de chuva'],['wind',num(model.wind,' km/h'),'Vento'],['thermometer',num(model.humidity,'%'),'Umidade']].filter(f=>f[1]!=='--%'&&f[1]!=='-- km/h');
    list=facts.map(f=>({id:f[2],icon:f[0],title:f[1],detail:f[2],small:true}));pos=facts.map((_,i)=>[1.45+i*1.22,-.35,1]);
    days.forEach((d,i)=>{list.push({id:'dia'+i,icon:ceu(d.code,1),title:d.day||d.date||'',detail:`${num(d.min??d.low,'°')} a ${num(d.max??d.high,'°')}${d.rain!==undefined?' · chuva '+num(d.rain,'%'):''}`,small:true});pos.push([1.45+i*1.22,-1.28,1.1]);});
  }else if(kind==='system'){
    icon='cpu';hero={id:'topo',title:model.title&&model.title!=='Computador'?model.title:'Seu computador',detail:[model.uptime&&`${model.uptime} ligado`,model.process_count&&`${model.process_count} processos`].filter(Boolean).join(' · ')};
    list=[['CPU',model.cpu_percent,'%'],['Memória',model.ram_percent,'%'],['Vídeo',model.gpu_percent,'%'],['Temperatura',model.cpu_temp_c,'°']].filter(x=>num(x[1])!=='--').map(([label,v,u])=>({id:label,title:num(v,u),detail:label==='Memória'&&model.ram_total_gb?`${num(model.ram_used_gb)} de ${num(model.ram_total_gb)} GB`:label,gauge:Math.max(0,Math.min(100,Number(v)))}));
    pos=[[1.62,-.05,1],[3.05,-.05,.95],[1.62,-1.32,1.1],[3.05,-1.32,1.05]];
  }else{
    const [name,label]=TIPOS[kind]||TIPOS.data,items=model.items||[],total=Number.isFinite(model.count)?model.count:items.length,first=Math.max(0,Math.min(items.length-4,indice-1));icon=name;
    hero={id:'topo',title:kind==='tasks'?`${total} ${total===1?'pendente':'pendentes'}`:model.title||label,detail:kind==='tasks'?'Tarefas':items.length?`${items.length} ${items.length===1?'item':'itens'}`:model.error||model.text?.slice(0,260)||'Nada por aqui agora'};
    list=items.slice(first,first+4).map((x,i)=>({id:'i'+(first+i),...texto(x),row:true}));pos=coluna(list.length,2.45,.42,.66);foco=indice-first;
  }
  // O cartao ja mostra o assunto: o icone da consulta que o trouxe sai de cena.
  for(const id of icons.items.keys())if(id==='fala'||id.startsWith('acao-'))icons.hide(id);
  resumo={id:kind,icon,title:hero.title,detail:hero.detail?.split(' · ')[0]};
  icons.show({id:'cartao',icon,at:[.95,1.38,.9],size:.62,tone:model.tone||CORES[icon]});
  plates.set('cartao',[hero,...list],{layout:[[2.45,1.42,.8],...pos],focus:!['weather','system'].includes(kind)&&list.length>1?foco+1:-1});
  if(novo)palco.holo.pulse(1.6,.4,.6);
}
export const focar=indice=>{if(atual)mostrar(atual,indice);};
