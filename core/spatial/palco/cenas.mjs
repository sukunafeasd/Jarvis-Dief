// Cenas vivas: acompanham um trabalho de verdade e andam a cada novidade, sem recomecar.
// O aplicativo manda os dados medidos; aqui eles ganham corpo, movimento e fim.
const ns='http://www.w3.org/2000/svg';
const el=(tag,classe,texto)=>{const n=document.createElement(tag);if(classe)n.className=classe;if(texto!==undefined)n.textContent=texto;return n;};
const svg=(tag,at={},...f)=>{const n=document.createElementNS(ns,tag);for(const [k,v] of Object.entries(at))n.setAttribute(k,v);n.append(...f);return n;};
const MARCAS={instagram:'M7.0301.084c-1.2768.0602-2.1487.264-2.911.5634-.7888.3075-1.4575.72-2.1228 1.3877-.6652.6677-1.075 1.3368-1.3802 2.127-.2954.7638-.4956 1.6365-.552 2.914-.0564 1.2775-.0689 1.6882-.0626 4.947.0062 3.2586.0206 3.6671.0825 4.9473.061 1.2765.264 2.1482.5635 2.9107.308.7889.72 1.4573 1.388 2.1228.6679.6655 1.3365 1.0743 2.1285 1.38.7632.295 1.6361.4961 2.9134.552 1.2773.056 1.6884.069 4.9462.0627 3.2578-.0062 3.668-.0207 4.9478-.0814 1.28-.0607 2.147-.2652 2.9098-.5633.7889-.3086 1.4578-.72 2.1228-1.3881.665-.6682 1.0745-1.3378 1.3795-2.1284.2957-.7632.4966-1.636.552-2.9124.056-1.2809.0692-1.6898.063-4.948-.0063-3.2583-.021-3.6668-.0817-4.9465-.0607-1.2797-.264-2.1487-.5633-2.9117-.3084-.7889-.72-1.4568-1.3876-2.1228C21.2982 1.33 20.628.9208 19.8378.6165 19.074.321 18.2017.1197 16.9244.0645 15.6471.0093 15.236-.005 11.977.0014 8.718.0076 8.31.0215 7.0301.0839m.1402 21.6932c-1.17-.0509-1.8053-.2453-2.2287-.408-.5606-.216-.96-.4771-1.3819-.895-.422-.4178-.6811-.8186-.9-1.378-.1644-.4234-.3624-1.058-.4171-2.228-.0595-1.2645-.072-1.6442-.079-4.848-.007-3.2037.0053-3.583.0607-4.848.05-1.169.2456-1.805.408-2.2282.216-.5613.4762-.96.895-1.3816.4188-.4217.8184-.6814 1.3783-.9003.423-.1651 1.0575-.3614 2.227-.4171 1.2655-.06 1.6447-.072 4.848-.079 3.2033-.007 3.5835.005 4.8495.0608 1.169.0508 1.8053.2445 2.228.408.5608.216.96.4754 1.3816.895.4217.4194.6816.8176.9005 1.3787.1653.4217.3617 1.056.4169 2.2263.0602 1.2655.0739 1.645.0796 4.848.0058 3.203-.0055 3.5834-.061 4.848-.051 1.17-.245 1.8055-.408 2.2294-.216.5604-.4763.96-.8954 1.3814-.419.4215-.8181.6811-1.3783.9-.4224.1649-1.0577.3617-2.2262.4174-1.2656.0595-1.6448.072-4.8493.079-3.2045.007-3.5825-.006-4.848-.0608M16.953 5.5864A1.44 1.44 0 1 0 18.39 4.144a1.44 1.44 0 0 0-1.437 1.4424M5.8385 12.012c.0067 3.4032 2.7706 6.1557 6.173 6.1493 3.4026-.0065 6.157-2.7701 6.1506-6.1733-.0065-3.4032-2.771-6.1565-6.174-6.1498-3.403.0067-6.156 2.771-6.1496 6.1738M8 12.0077a4 4 0 1 1 4.008 3.9921A3.9996 3.9996 0 0 1 8 12.0077',facebook:'M.001 11.639C.001 4.949 5.241 0 12.001 0S24 4.95 24 11.639c0 6.689-5.24 11.638-12 11.638-1.21 0-2.38-.16-3.47-.46a.96.96 0 00-.64.05l-2.39 1.05a.96.96 0 01-1.35-.85l-.07-2.14a.97.97 0 00-.32-.68A11.39 11.389 0 01.002 11.64zm8.32-2.19l-3.52 5.6c-.35.53.32 1.139.82.75l3.79-2.87c.26-.2.6-.2.87 0l2.8 2.1c.84.63 2.04.4 2.6-.48l3.52-5.6c.35-.53-.32-1.13-.82-.75l-3.79 2.87c-.25.2-.6.2-.86 0l-2.8-2.1a1.8 1.8 0 00-2.61.48z',telegram_web:'M11.944 0A12 12 0 0 0 0 12a12 12 0 0 0 12 12 12 12 0 0 0 12-12A12 12 0 0 0 12 0a12 12 0 0 0-.056 0zm4.962 7.224c.1-.002.321.023.465.14a.506.506 0 0 1 .171.325c.016.093.036.306.02.472-.18 1.898-.962 6.502-1.36 8.627-.168.9-.499 1.201-.82 1.23-.696.065-1.225-.46-1.9-.902-1.056-.693-1.653-1.124-2.678-1.8-1.185-.78-.417-1.21.258-1.91.177-.184 3.247-2.977 3.307-3.23.007-.032.014-.15-.056-.212s-.174-.041-.249-.024c-.106.024-1.793 1.14-5.061 3.345-.48.33-.913.49-1.302.48-.428-.008-1.252-.241-1.865-.44-.752-.245-1.349-.374-1.297-.789.027-.216.325-.437.893-.663 3.498-1.524 5.83-2.529 6.998-3.014 3.332-1.386 4.025-1.627 4.476-1.635z',discord_web:'M20.317 4.3698a19.7913 19.7913 0 00-4.8851-1.5152.0741.0741 0 00-.0785.0371c-.211.3753-.4447.8648-.6083 1.2495-1.8447-.2762-3.68-.2762-5.4868 0-.1636-.3933-.4058-.8742-.6177-1.2495a.077.077 0 00-.0785-.037 19.7363 19.7363 0 00-4.8852 1.515.0699.0699 0 00-.0321.0277C.5334 9.0458-.319 13.5799.0992 18.0578a.0824.0824 0 00.0312.0561c2.0528 1.5076 4.0413 2.4228 5.9929 3.0294a.0777.0777 0 00.0842-.0276c.4616-.6304.8731-1.2952 1.226-1.9942a.076.076 0 00-.0416-.1057c-.6528-.2476-1.2743-.5495-1.8722-.8923a.077.077 0 01-.0076-.1277c.1258-.0943.2517-.1923.3718-.2914a.0743.0743 0 01.0776-.0105c3.9278 1.7933 8.18 1.7933 12.0614 0a.0739.0739 0 01.0785.0095c.1202.099.246.1981.3728.2924a.077.077 0 01-.0066.1276 12.2986 12.2986 0 01-1.873.8914.0766.0766 0 00-.0407.1067c.3604.698.7719 1.3628 1.225 1.9932a.076.076 0 00.0842.0286c1.961-.6067 3.9495-1.5219 6.0023-3.0294a.077.077 0 00.0313-.0552c.5004-5.177-.8382-9.6739-3.5485-13.6604a.061.061 0 00-.0312-.0286zM8.02 15.3312c-1.1825 0-2.1569-1.0857-2.1569-2.419 0-1.3332.9555-2.4189 2.157-2.4189 1.2108 0 2.1757 1.0952 2.1568 2.419 0 1.3332-.9555 2.4189-2.1569 2.4189zm7.9748 0c-1.1825 0-2.1569-1.0857-2.1569-2.419 0-1.3332.9554-2.4189 2.1569-2.4189 1.2108 0 2.1757 1.0952 2.1568 2.419 0 1.3332-.946 2.4189-2.1568 2.4189Z',x:'M18.901 1.153h3.68l-8.04 9.19L24 22.846h-7.406l-5.8-7.584-6.638 7.584H.474l8.6-9.83L0 1.154h7.594l5.243 6.932ZM17.61 20.644h2.039L6.486 3.24H4.298Z',linkedin:'M20.447 20.452h-3.554v-5.569c0-1.328-.027-3.037-1.852-3.037-1.853 0-2.136 1.445-2.136 2.939v5.667H9.351V9h3.414v1.561h.046c.477-.9 1.637-1.85 3.37-1.85 3.601 0 4.267 2.37 4.267 5.455v6.286zM5.337 7.433c-1.144 0-2.063-.926-2.063-2.065 0-1.138.92-2.063 2.063-2.063 1.14 0 2.064.925 2.064 2.063 0 1.139-.925 2.065-2.064 2.065zm1.782 13.019H3.555V9h3.564v11.452zM22.225 0H1.771C.792 0 0 .774 0 1.729v20.542C0 23.227.792 24 1.771 24h20.451C23.2 24 24 23.227 24 22.271V1.729C24 .774 23.2 0 22.222 0h.003z',tiktok:'M12.525.02c1.31-.02 2.61-.01 3.91-.02.08 1.53.63 3.09 1.75 4.17 1.12 1.11 2.7 1.62 4.24 1.79v4.03c-1.44-.05-2.89-.35-4.2-.97-.57-.26-1.1-.59-1.62-.93-.01 2.92.01 5.84-.02 8.75-.08 1.4-.54 2.79-1.35 3.94-1.31 1.92-3.58 3.17-5.91 3.21-1.43.08-2.86-.31-4.08-1.03-2.02-1.19-3.44-3.37-3.65-5.71-.02-.5-.03-1-.01-1.49.18-1.9 1.12-3.72 2.58-4.96 1.66-1.44 3.98-2.13 6.15-1.72.02 1.48-.04 2.96-.04 4.44-.99-.32-2.15-.23-3.02.37-.63.41-1.11 1.04-1.36 1.75-.21.51-.15 1.07-.14 1.61.24 1.64 1.82 3.02 3.5 2.87 1.12-.01 2.19-.66 2.77-1.61.19-.33.4-.67.41-1.06.1-1.79.06-3.57.07-5.36.01-4.03-.01-8.05.02-12.07z',zap:'M12 2.6a9.3 9.3 0 0 0-8 14l-1.3 4.7 4.9-1.3A9.3 9.3 0 1 0 12 2.6Zm-3.5 4.7c.3 0 .6 0 .8.5l.8 1.9c.1.3 0 .5-.1.7l-.7.9c.9 1.7 2 2.7 3.8 3.5l.8-1c.2-.3.5-.3.8-.2l1.9.9c.4.2.5.4.4.8-.2 1.3-1.3 2-2.5 1.9-3.9-.5-7.4-3.8-7.8-7.5 0-1.2.7-2.3 1.8-2.4Z',
  email:'M3 5.5h18a1 1 0 0 1 1 1v11a1 1 0 0 1-1 1H3a1 1 0 0 1-1-1v-11a1 1 0 0 1 1-1Zm1.5 2.2 7.5 5.3 7.5-5.3',painel:'M4 4h16v11H9l-5 5V4Z'};
const marca=f=>svg('svg',{viewBox:'0 0 24 24',class:'marca'},svg('path',{d:MARCAS[f]||MARCAS.painel}));
// Numero que corre ate o valor novo.
function correr(n,ate,formato){const de=Number(n.dataset.v||0);n.dataset.v=ate;if(de===ate||matchMedia('(prefers-reduced-motion: reduce)').matches){n.textContent=formato(ate);return;}const t0=performance.now(),tempo=900;const passo=t=>{if(Number(n.dataset.v)!==ate)return;const k=Math.min(1,(t-t0)/tempo),e=1-(1-k)**3;n.textContent=formato(de+(ate-de)*e);if(k<1)requestAnimationFrame(passo);};requestAnimationFrame(passo);}
export const bytes=b=>{b=Math.max(0,b);const u=['B','KB','MB','GB','TB'];let i=0;while(b>=1000&&i<4){b/=1024;i++;}return (i<2?Math.round(b):b<10?b.toFixed(1):Math.round(b)).toString().replace('.',',')+' '+u[i];};
// Lista com chave: o que continua desliza, o que chega entra, o que sai voa.
function lista(pai,dados,chave,criar,mudar,saida='sai'){
  const velhos=new Map([...pai.children].filter(n=>!n.dataset.indo).map(n=>[n.dataset.k,n])),antes=new Map([...velhos].map(([k,n])=>[k,n.getBoundingClientRect()]));
  dados.forEach((d,i)=>{const k=String(chave(d));let n=velhos.get(k);if(!n){n=criar(d,i);n.dataset.k=k;n.style.setProperty('--i',i);}velhos.delete(k);mudar(n,d,i);pai.append(n);});
  for(const n of velhos.values()){n.dataset.indo='sim';n.classList.add(saida);setTimeout(()=>n.remove(),620);}
  for(const n of pai.children){const a=antes.get(n.dataset.k);if(!a||n.dataset.indo)continue;const b=n.getBoundingClientRect(),dy=a.top-b.top,dx=a.left-b.left;if(Math.abs(dy)+Math.abs(dx)>1)n.animate([{translate:`${dx}px ${dy}px`},{translate:'0 0'}],{duration:520,easing:'cubic-bezier(.2,.85,.2,1)'});}
}

const ESTADOS={lida:'Lida',enviando:'Enviando',respondida:'Respondida',falhou:'Não enviada',arquivada:'Arquivada',apagada:'Na lixeira'};
function mensagens(corpo,item){
  const caixa=el('div','caixa-msg');corpo.append(caixa);
  const criar=d=>{const n=el('article','msg'),t=el('div','quem');t.append(marca(d.fonte),el('strong','',d.de),el('time','',''),el('em'));n.append(t,el('b','assunto'),el('p'),el('blockquote'));n.dataset.fonte=d.fonte;return n;};
  const mudar=(n,d)=>{n.dataset.estado=d.estado;n.dataset.foco=d.n&&d.n===dados.foco?'sim':'';n.querySelector('time').textContent=ESTADOS[d.estado]||d.quando||'';const q=n.querySelector('em');q.textContent=d.novas>1&&d.estado==='nova'?d.novas:'';q.hidden=!q.textContent;
    const a=n.querySelector('.assunto');a.textContent=d.assunto;a.hidden=!d.assunto;const p=n.querySelector('p');if(p.textContent!==d.texto)p.textContent=d.texto;p.hidden=!d.texto;const r=n.querySelector('blockquote');if(r.textContent!==d.rascunho){r.textContent=d.rascunho;}r.hidden=!d.rascunho;};
  let dados=item.dados;const pintar=()=>{const foco=Math.max(0,dados.itens.findIndex(d=>d.n&&d.n===dados.foco)),com=dados.itens.filter(d=>d.rascunho).length,ver=com>1?5:4,de=Math.max(0,Math.min(foco-1,dados.itens.length-ver));
    lista(caixa,com>1?dados.itens.filter(d=>d.rascunho||d.estado!=='nova').slice(0,6):dados.itens.slice(de,de+ver),d=>d.id,criar,mudar);corpo.dataset.resta=Math.max(0,dados.itens.length-de-ver)||'';};
  pintar();return {atualizar(i){dados=i.dados;pintar();}};
}

// Limpeza: cada grupo esvazia conforme os arquivos saem de verdade.
function limpeza(corpo,item){
  const topo=el('div','total'),valor=el('b'),texto=el('span'),grade=el('div','potes');topo.append(valor,texto);corpo.append(topo,grade);
  const criar=d=>{const n=el('div','pote'),nivel=el('i');const graos=el('div','graos');for(let i=0;i<14;i++){const g=el('u');g.style.cssText=`--x:${(i*37%100)}%;--a:${(i*.19%1.7).toFixed(2)}s`;graos.append(g);}n.append(el('strong','',d.nome),el('div','tubo'),el('span'));n.children[1].append(nivel,graos);return n;};
  const mudar=(n,d)=>{n.dataset.estado=d.estado;const cheio=d.total?Math.max(.03,Math.min(1,Math.sqrt(d.resta/Math.max(1,maior)))):0;n.querySelector('i').style.height=(d.resta?cheio*100:0)+'%';n.querySelector('span').textContent=d.estado==='pronto'?(d.resta?bytes(d.resta)+' em uso':'Limpo'):bytes(d.resta);};
  let maior=1;const pintar=i=>{const d=i.dados;maior=Math.max(1,...d.grupos.map(g=>g.total));correr(valor,d.fase==='analise'?d.total:d.liberado,bytes);texto.textContent=d.fase==='analise'?'para liberar':d.fase==='limpando'?'liberados até agora':'liberados';corpo.dataset.fase=d.fase;grade.style.setProperty('--n',Math.min(4,d.grupos.length)||1);lista(grade,d.grupos,g=>g.nome,criar,mudar);};
  pintar(item);return {atualizar:pintar};
}

// Exame: um corpo com pecas que acendem quando sao medidas.
function exame(corpo,item){
  const grade=el('div','pecas');corpo.append(grade);
  const criar=d=>{const n=el('div','peca-pc'),aro=svg('svg',{viewBox:'0 0 100 100'},svg('circle',{cx:50,cy:50,r:44}),svg('circle',{cx:50,cy:50,r:44,class:'resto',pathLength:100,'stroke-dasharray':'100 100','stroke-dashoffset':100}));n.append(aro,el('b'),el('strong','',d.nome),el('span'));return n;};
  const mudar=(n,d)=>{n.dataset.estado=d.estado||'bom';n.querySelector('b').textContent=d.valor||'';n.querySelector('span').textContent=d.detalhe||'';n.querySelector('.resto').style.strokeDashoffset=100-100*Math.max(0,Math.min(1,d.parte??1));};
  const pintar=i=>{corpo.dataset.fase=i.dados.fase||'';lista(grade,i.dados.pecas,p=>p.nome,criar,mudar);};pintar(item);return {atualizar:pintar};
}

// Mapa do espaco: areas proporcionais ao tamanho real de cada pasta ou arquivo.
function espaco(corpo,item){
  const mapa=el('div','mapa');corpo.append(mapa);
  const partir=(itens,x,y,w,h,saida)=>{if(!itens.length)return;if(itens.length===1){saida.push({...itens[0],x,y,w,h});return;}const soma=itens.reduce((a,i)=>a+i.bytes,0)||1;let a=0,k=0;while(k<itens.length-1&&(a<soma/2||k===0)){a+=itens[k].bytes;k++;}const p=Math.min(.94,Math.max(.06,a/soma));if(w*1.5>=h){partir(itens.slice(0,k),x,y,w*p,h,saida);partir(itens.slice(k),x+w*p,y,w*(1-p),h,saida);}else{partir(itens.slice(0,k),x,y,w,h*p,saida);partir(itens.slice(k),x,y+h*p,w,h*(1-p),saida);}};
  const criar=d=>{const n=el('div','bloco');n.append(el('strong','',d.nome),el('span','',bytes(d.bytes)));return n;};
  const pintar=i=>{const fora=[];partir([...i.dados.itens].sort((a,b)=>b.bytes-a.bytes).slice(0,14),0,0,100,100,fora);const max=Math.max(1,...fora.map(b=>b.bytes));lista(mapa,fora,b=>b.nome+b.bytes,criar,(n,d)=>{n.style.left=d.x+'%';n.style.top=d.y+'%';n.style.width=d.w+'%';n.style.height=d.h+'%';n.style.setProperty('--f',(.10+.34*d.bytes/max).toFixed(2));n.dataset.mini=d.w<13||d.h<12?'sim':'';});};
  pintar(item);return {atualizar:pintar};
}

// Arquivos: a folha se dobra, anda ou cai na lixeira, conforme o que aconteceu de fato.
const FOLHA='M6 2h9l5 5v15H6Z M15 2v5h5',PASTA='M2 6a2 2 0 0 1 2-2h5l2.5 3H20a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2Z';
function arquivos(corpo,item){
  const grade=el('div','fichas');corpo.append(grade);
  const criar=d=>{const n=el('div','ficha'),f=el('div','folha');f.append(svg('svg',{viewBox:'0 0 24 24'},svg('path',{d:d.tipo==='pasta'?PASTA:FOLHA,pathLength:100})),el('em','',d.ext));n.dataset.tipo=d.tipo;n.append(f,el('strong','',d.nome),el('span','',d.detalhe));return n;};
  const pintar=i=>{const q=i.dados.itens;grade.style.setProperty('--colunas',q.length<4?q.length:q.length<9?4:6);lista(grade,q,d=>d.id,criar,(n,d)=>{n.dataset.estado=d.estado;});corpo.dataset.resta=i.dados.mais||'';};pintar(item);return {atualizar:pintar};
}

// Passos de uma tarefa: qualquer trabalho com etapas.
function passos(corpo,item){
  const ol=el('ol','passos');corpo.append(ol);const criar=d=>{const n=el('li');n.append(el('i'),el('span','',d.texto));return n;};
  const pintar=i=>lista(ol,(i.dados.passos||[]).slice(-7),p=>p.id??p.texto,criar,(n,d)=>{n.dataset.estado=d.estado||'feito';n.lastChild.textContent=d.texto;});pintar(item);return {atualizar:pintar};
}

// Agenda: o dia como uma linha de luz; cada compromisso ocupa o tempo que dura.
const minutos=h=>{const m=/(\d\d):(\d\d)/.exec(h||'');return m?m[1]*60+ +m[2]:null;};
function agenda(corpo,item){
  const caixa=el('div','dias');corpo.append(caixa);
  const pintar=i=>{const dias=new Map();for(const c of i.dados.itens){if(!dias.has(c.dia))dias.set(c.dia,[]);dias.get(c.dia).push(c);}
    lista(caixa,[...dias].slice(0,5).map(([dia,itens])=>({dia,itens})),d=>d.dia,d=>{const n=el('section','dia');n.append(el('h4','',d.dia),el('ol'));return n;},(n,d)=>lista(n.lastChild,d.itens.slice(0,7),c=>c.titulo+c.hora,c=>{const l=el('li'),t=el('div');t.append(el('strong','',c.titulo),el('span','',[c.onde,c.agenda].filter(Boolean).join(' · ')));l.append(el('time','',c.hora==='dia todo'?'dia todo':c.hora.replace(' às ','\n')),el('i'),t);return l;},(l,c)=>{const [a,b]=c.hora.split(' às '),de=minutos(a),ate=minutos(b);l.style.setProperty('--h',de===null||ate===null?1:Math.max(.9,Math.min(2.4,(ate-de)/60)));}));};
  pintar(item);return {atualizar:pintar};
}
// Casa: cada aparelho e um objeto; ligado ilumina o cartao em volta.
const APARELHO={luz:'M9 18h6M10 21h4M12 3a6 6 0 0 0-3.8 10.6c.8.7 1.3 1.5 1.3 2.4h5c0-.9.5-1.7 1.3-2.4A6 6 0 0 0 12 3Z',tomada:'M9 3v5M15 3v5M6 8h12v3a6 6 0 0 1-12 0ZM12 17v4',ar:'M3 7h13a3 3 0 1 0-3-3M3 12h16a3 3 0 1 1-3 3M3 17h9a2.5 2.5 0 1 1-2.5 2.5',fechadura:'M6 11h12v9H6ZM8.5 11V8a3.5 3.5 0 0 1 7 0v3',cortina:'M3 4h18M5 4v15c3 0 4-3 4-7V4M19 4v15c-3 0-4-3-4-7V4'};
function casa(corpo,item){
  const grade=el('div','comodos');corpo.append(grade);
  const criar=d=>{const n=el('div','aparelho'),f=el('div','figura');f.append(svg('svg',{viewBox:'0 0 24 24'},svg('path',{d:APARELHO[d.tipo]||APARELHO.tomada})));n.append(f,el('strong','',d.nome),el('span'));return n;};
  const pintar=i=>{const q=i.dados.itens;grade.style.setProperty('--colunas',Math.min(4,Math.max(2,Math.ceil(Math.sqrt(q.length)))));lista(grade,q,d=>d.nome,criar,(n,d)=>{n.dataset.ligado=d.ligado?'sim':'';n.style.setProperty('--forca',d.ligado?(d.brilho?.3+.7*d.brilho/100:1):0);n.lastChild.textContent=d.brilho&&d.ligado?d.brilho+'%':({on:'ligado',off:'desligado',locked:'trancada',unlocked:'destrancada'})[d.estado]||d.estado;});};pintar(item);return {atualizar:pintar};
}
// Placar: dois nomes, dois numeros; ao vivo pulsa.
function placar(corpo,item){
  const caixa=el('div','jogos');corpo.append(caixa);
  const pintar=i=>{const d=i.dados;if(d.tabela){caixa.className='tabela-liga';lista(caixa,d.tabela.slice(0,10),t=>t.replace(/^\d+º /,''),t=>el('p'),(n,t)=>{const [nome,pontos]=t.split(/, /);n.replaceChildren(el('b','',nome.split('º')[0]),el('strong','',nome.split('º ')[1]||nome),el('span','',(pontos||'').replace(' pontos','')));});return;}
    lista(caixa,(Array.isArray(d.jogos)?d.jogos:[]).slice(0,6),j=>j.jogo.replace(/\d+ x \d+/,'x'),()=>{const n=el('div','jogo');n.append(el('strong'),el('b'),el('strong'),el('span'));return n;},(n,j)=>{const m=/^(.*?) (\d+) x (\d+) (.*)$/.exec(j.jogo),[a,b]=m?[m[1],m[4]]:j.jogo.split(' x ');n.children[0].textContent=a;n.children[1].textContent=m?m[2]+' : '+m[3]:'×';n.children[2].textContent=b||'';n.children[3].textContent=j.situacao;n.dataset.vivo=/^ao vivo/.test(j.situacao)?'sim':'';});};
  pintar(item);return {atualizar:pintar};
}
// Cotacao: o valor grande corre ate o numero; a seta conta para onde foi.
function cotacao(corpo,item){
  const n=el('div','cotacao'),nome=el('span','moeda'),valor=el('b'),muda=el('em'),conta=el('p');n.append(nome,valor,muda,conta);corpo.append(n);
  const pintar=i=>{const d=i.dados,v=Number(String(d.vale||'0').replace(/[^\d,]/g,'').replace(',','.'));nome.textContent=d.moeda||'';correr(valor,v,x=>'R$ '+x.toLocaleString('pt-BR',{minimumFractionDigits:2,maximumFractionDigits:2}));const m=d.mudou_hoje||d.mudou_em_24h||'';muda.textContent=(m.startsWith('-')?'▼ ':'▲ ')+m.replace(/^[+-]/,'');muda.dataset.desce=m.startsWith('-')?'sim':'';conta.textContent=d.conta||(d.quantia?d.quantia+' = '+d.da:d.maxima?`máxima ${d.maxima}, mínima ${d.minima}`:'');};
  pintar(item);return {atualizar:pintar};
}
// Loteria: as bolas rolam uma a uma.
function loteria(corpo,item){
  const bolas=el('div','bolas'),texto=el('p','sorteio');corpo.append(bolas,texto);
  const pintar=i=>{lista(bolas,(i.dados.numeros||[]).slice(0,20).map((n,k)=>({n,k})),d=>d.n+'-'+d.k,d=>el('b','',String(+d.n).padStart(2,'0')),()=>{});texto.textContent=`Concurso ${i.dados.concurso}, ${i.dados.data}. `+(i.dados.acumulou?'Acumulou: ':'Próximo: ')+(i.dados.premio_previsto||'')+(i.dados.proximo_em?' em '+i.dados.proximo_em:'');};pintar(item);return {atualizar:pintar};
}
export const cenas={mensagens,limpeza,exame,espaco,arquivos,passos,agenda,casa,placar,cotacao,loteria};
