// Conversas de qualquer rede social, pela pagina em que a pessoa ja esta logada.
// Cada rede tem suas marcas; quando elas mudam, o desenho da conversa (lista de um lado,
// baloes do outro, campo embaixo) ainda diz o que e o que.
(()=>{
const vis=e=>{if(!e)return false;const r=e.getBoundingClientRect(),s=getComputedStyle(e);return r.width>2&&r.height>2&&s.visibility!=='hidden'&&s.display!=='none';};
const txt=e=>String(e?.innerText||'').replace(/[ \t\u00a0]+/g,' ').replace(/\s*\n\s*/g,'\n').trim();
const limpo=t=>String(t||'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/[^\p{L}\p{N}]+/gu,' ').trim();
const todos=(s,r=document)=>{if(!s)return [];try{return [...r.querySelectorAll(s)];}catch{return [];}};
const um=(s,r=document)=>todos(s,r).find(vis)||null;
const espera=ms=>new Promise(r=>setTimeout(r,ms));
const HORA=/^(?:(?:\d{1,2}:\d{2}(?:\s?[ap]m)?)|agora|ontem|hoje|now|yesterday|(?:há )?\d+\s?(?:s|m|min|h|d|sem|w|a|y|semanas?|dias?|horas?|minutos?)\.?|(?:seg|ter|qua|qui|sex|s[áa]b|dom)[a-zç-]*\.?|(?:mon|tue|wed|thu|fri|sat|sun)[a-z]*|\d{1,2}[\/ ](?:de )?[a-zç0-9]{2,10}\.?(?:[\/ ](?:de )?\d{2,4})?)$/i;
const RUIDO=/^(?:·|•|\.|ativ[oa](?: .*)?|online|visto(?: .*)?|enviad[oa](?: .*)?|entregue|lida|seen(?: .*)?|active(?: .*)?|sent(?: .*)?|delivered|abrir conversa|mais op[çc][õo]es|nova mensagem|não lida|unread|digitando.*)$/i;
const campo=c=>um(c.campo)||todos('[contenteditable=true],[role=textbox],textarea').filter(vis).filter(e=>{const r=e.getBoundingClientRect();return r.top>innerHeight*.45&&r.width>120;}).sort((a,b)=>b.getBoundingClientRect().top-a.getBoundingClientRect().top)[0]||null;
// O quadro das mensagens: o que rola, logo acima do campo de escrever.
function quadro(c){
  const q=um(c.quadro);if(q)return q;const f=campo(c);if(!f)return null;const fr=f.getBoundingClientRect(),cx=fr.left+fr.width/2;
  return todos('div,main,section,ul,ol').filter(e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e);return e.scrollHeight>=e.clientHeight&&/auto|scroll|overlay/.test(s.overflowY)&&r.height>120&&r.left<=cx&&r.right>=cx&&r.top<fr.top;}).sort((a,b)=>b.getBoundingClientRect().height-a.getBoundingClientRect().height)[0]||null;
}
function linhas(c){const l=todos(c.item).filter(vis);return l.filter(e=>!l.some(o=>o!==e&&e.contains(o)));}
// Cada pedacinho de texto em separado: muita rede cola "nome · 2 h" na mesma linha.
const folhas=e=>{const w=document.createTreeWalker(e,NodeFilter.SHOW_TEXT),l=[];for(let n;n=w.nextNode();){const t=n.textContent.replace(/\s+/g,' ').trim();if(t&&vis(n.parentElement))l.push(t.replace(/^·\s*|\s*·$/g,'').trim());}return l;};
function linha(c,e){
  const marca=c.nome&&txt(um(c.nome,e)||e.querySelector(c.nome)),partes=folhas(e).filter(t=>t&&!RUIDO.test(t)),nome=(marca||partes.find(t=>!HORA.test(t)&&!/^\d{1,3}$/.test(t))||'').split('\n')[0],resto=partes.filter(t=>t!==nome);
  const conta=c.conta&&parseInt(txt(e.querySelector(c.conta)),10)||Number(resto.find(t=>/^\d{1,3}$/.test(t)))||0;const previa=(c.previa&&txt(e.querySelector(c.previa)))||resto.filter(t=>!HORA.test(t)&&!/^\d{1,3}$/.test(t)).join(' ').replace(/\s·.*$/,'');
  // Nao lida: numero, marca propria da rede, ou a previa em negrito.
  const rot=(e.getAttribute('aria-label')||'')+' '+[...e.querySelectorAll('[aria-label]')].map(x=>x.getAttribute('aria-label')).join(' '),forte=[...e.querySelectorAll('span,div')].some(x=>x.children.length===0&&limpo(x.innerText)&&previa.includes(x.innerText.trim())&&Number(getComputedStyle(x).fontWeight)>=600);
  const nova=conta||(c.nova&&(e.matches(c.nova)||!!e.querySelector(c.nova)||!!e.closest('li')?.matches(c.nova)))||/n[ãa]o lid|unread/i.test(rot)||(!c.nova&&forte);
  return {nome:nome.slice(0,90),previa:previa.replace(/\n/g,' ').slice(0,200),quando:resto.find(t=>HORA.test(t))||'',novas:nova?Math.max(1,conta):0};
}
// Cada balao, de cima para baixo. A minha mensagem fica do lado direito em toda rede, menos no Discord.
function baloes(c){
  const q=quadro(c);if(!q)return [];const r=q.getBoundingClientRect(),meio=r.left+r.width/2;let l=todos(c.balao,q).concat(c.balao&&!q.contains(um(c.balao))?todos(c.balao):[]);l=[...new Set(l)];l=l.filter(e=>!l.some(o=>o!==e&&e.contains(o)));
  if(!l.length)l=todos('div,li,p,span',q).filter(e=>{const t=[...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim());return t&&vis(e);}).filter((e,i,a)=>!a.some(o=>o!==e&&o.contains(e)));
  let autor='';const sai=[];
  for(const e of l){const b=c.texto?e.querySelector(c.texto):null;if(c.autor){const a=txt(e.querySelector(c.autor))||txt(e.closest(c.grupo||':not(*)')?.querySelector(c.autor));if(a)autor=a.split('\n')[0];}
    let t=txt(c.texto?b:e);const midia=e.querySelector('audio,[aria-label*="udio" i],[aria-label*="voice" i]')?'áudio':e.querySelector('video')?'vídeo':[...e.querySelectorAll('img')].some(i=>i.naturalWidth>90||i.width>90)?'foto':'';
    if(!c.texto){const p=t.split('\n').filter(x=>!RUIDO.test(x)&&!HORA.test(x));t=p.join('\n');}
    if(!t&&!midia)continue;if(!midia&&HORA.test(t))continue;const alvo=b||[...e.querySelectorAll('div,span')].filter(x=>vis(x)&&txt(x)&&txt(x)===txt(e)).pop()||e,a=alvo.getBoundingClientRect(),esq=a.left-r.left,dir=r.right-a.right;
    const minha=c.deles?!e.matches(c.deles)&&!e.closest(c.deles):c.minha?!!(e.matches(c.minha)||e.closest(c.minha)||e.querySelector(c.minha)):c.eu?limpo(autor)===limpo(txt(um(c.eu))):esq>dir+24;const rot=limpo(e.getAttribute('aria-label')||e.querySelector('[aria-label]')?.getAttribute('aria-label')||'');
    sai.push({minha:c.deles||c.minha||c.eu?minha:/^(voce|you) /.test(rot)||minha,autor:c.autor?autor:'',texto:(midia?'['+midia+'] ':'')+t,quando:txt(e.querySelector('time,[class*=time i],[class*=timestamp i]')).split('\n')[0].slice(0,30)});}
  // Repeticao colada no desenho (texto para leitor de tela) nao vira mensagem dobrada.
  return sai.filter((m,i)=>!i||m.texto!==sai[i-1].texto||m.minha!==sai[i-1].minha||m.quando!==sai[i-1].quando||c.balao);
}
window.__jarvisRede={
  pronta(c){return {lista:linhas(c).length,campo:!!campo(c),login:!!um('input[type=password]')||/\/(login|signin|accounts\/login|i\/flow\/login)/.test(location.pathname),vazia:/nenhuma mensagem|sem mensagens|no messages|envie mensagens|suas mensagens/i.test(document.body.innerText.slice(0,4000))};},
  async conversas(c,limite){const v=new Map(),q=linhas(c)[0];let rola=q;while(rola&&rola!==document.body&&!(rola.scrollHeight>rola.clientHeight+40&&/auto|scroll|overlay/.test(getComputedStyle(rola).overflowY)))rola=rola.parentElement;
    for(let i=0,igual=0;i<14&&igual<2;i++){const n=v.size;for(const e of linhas(c)){const l=linha(c,e);if(l.nome&&!v.has(l.nome))v.set(l.nome,l);}if(v.size>=limite||!rola||rola===document.body)break;igual=v.size===n?igual+1:0;rola.scrollTop+=rola.clientHeight*.85;await espera(450);}
    if(rola&&rola!==document.body)rola.scrollTop=0;return [...v.values()].slice(0,limite);},
  // Devolve o elemento da conversa pedida, para um clique de verdade.
  async marcar(c,nome){const q=limpo(nome);document.querySelectorAll('[data-jr]').forEach(e=>e.removeAttribute('data-jr'));let rola=linhas(c)[0];while(rola&&rola!==document.body&&!(rola.scrollHeight>rola.clientHeight+40&&/auto|scroll|overlay/.test(getComputedStyle(rola).overflowY)))rola=rola.parentElement;const nomes=new Map();
    for(let i=0,igual=0;i<20&&igual<2;i++){const l=linhas(c).map(e=>[e,linha(c,e).nome]).filter(x=>x[1]),n=nomes.size;l.forEach(x=>nomes.set(x[1],1));const k=l.filter(x=>limpo(x[1])===q),p=k.length?k:l.filter(x=>(' '+limpo(x[1])).includes(' '+q));if(p.length){p[0][0].setAttribute('data-jr','1');return {nome:p[0][1],outros:[...new Set(p.slice(1).map(x=>x[1]))].filter(x=>x!==p[0][1])};}if(!rola||rola===document.body)break;igual=nomes.size===n?igual+1:0;rola.scrollTop+=rola.clientHeight*.85;await espera(450);}
    if(rola&&rola!==document.body)rola.scrollTop=0;return {nomes:[...nomes.keys()].slice(0,40)};},
  titulo(c){return txt(um(c.titulo)).split('\n')[0].slice(0,90);},
  async mensagens(c,limite){const q=quadro(c);if(!q)return {mensagens:[],comeco:false};let l=baloes(c);const chave=m=>(m.minha?'1':'0')+m.autor+m.quando+m.texto;
    // Sobe a conversa ate ter o bastante ou ate nao carregar mais nada.
    for(let i=0,igual=0;i<60&&l.length<limite&&igual<3;i++){q.scrollTop=q.scrollHeight>q.clientHeight&&getComputedStyle(q).flexDirection==='column-reverse'?-q.scrollHeight:0;q.dispatchEvent(new Event('scroll',{bubbles:true}));await espera(igual?900:600);const n=baloes(c);if(!n.length)break;const v=new Set(n.map(chave)),antes=l.length;
      if(n.length<=l.length&&n.every((m,k)=>l[k]&&chave(m)===chave(l[k])))igual++;else{const fim=l.findIndex(m=>v.has(chave(m)));l=fim<0?[...n,...l]:[...n,...l.slice(l.length-[...l].reverse().findIndex(m=>v.has(chave(m))))];igual=l.length>antes?0:igual+1;}}
    return {mensagens:l.slice(-limite),comeco:l.length<limite};},
  campo(c){const f=campo(c);if(!f)return false;document.querySelectorAll('[data-jc]').forEach(e=>e.removeAttribute('data-jc'));(f.matches('[contenteditable=true],textarea,input')?f:f.querySelector('[contenteditable=true],textarea,input')||f).setAttribute('data-jc','1');return true;},
  escrito(){const f=document.querySelector('[data-jc]');return f?String(f.isContentEditable?f.innerText:f.value||'').trim():'';},
  botao(c){document.querySelectorAll('[data-jb]').forEach(e=>e.removeAttribute('data-jb'));const f=document.querySelector('[data-jc]')?.getBoundingClientRect(),b=um(c.botao)||todos('button,[role=button]').filter(vis).find(e=>/^(enviar|send|press enter to send)/i.test((e.getAttribute('aria-label')||e.innerText||e.title||'').trim())&&f&&Math.abs(e.getBoundingClientRect().top-f.top)<160);if(!b||b.disabled||b.getAttribute('aria-disabled')==='true')return false;b.setAttribute('data-jb','1');return true;},
  saiu(c,texto,antes){const q=limpo(texto).slice(0,120),l=baloes(c).filter(m=>m.minha&&limpo(m.texto).includes(q));return l.length>antes;},
  quantas(c,texto){const q=limpo(texto).slice(0,120);return baloes(c).filter(m=>m.minha&&limpo(m.texto).includes(q)).length;},
  falhou(){return /n[ãa]o (?:foi )?(?:enviad|entregue)|couldn.t send|failed to send|falha ao enviar/i.test(txt(document.querySelector('main')||document.body).slice(-900));},
};return true;})()
