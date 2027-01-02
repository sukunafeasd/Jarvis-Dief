// O que o Jarvis faz dentro do WhatsApp Web, por dados e nao por desenho de tela.
// Roda por cima do WA-JS (Apache-2.0), que expoe os modulos da propria pagina.
(()=>{
const W=()=>window.WPP,S=()=>window.WPP.whatsapp,F=()=>window.WPP.whatsapp.functions;
const ser=k=>!k?'':typeof k==='string'?k:k._serialized||String(k);
const limpo=t=>String(t||'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/[^\p{L}\p{N}+]+/gu,' ').trim();
const tenta=(f,d)=>{try{const v=f();return v===undefined||v===null?d:v;}catch{return d;}};
const espera=ms=>new Promise(r=>setTimeout(r,ms)),prazo=(p,ms,d)=>Promise.race([Promise.resolve(p).catch(e=>{if(d===undefined)throw e;return d;}),new Promise((ok,no)=>setTimeout(()=>d===undefined?no(new Error('demorou')):ok(d),ms))]);
const telefone=id=>{const s=ser(id);return /@(c\.us|s\.whatsapp\.net)$/.test(s)?'+'+s.split('@')[0].split(':')[0]:'';};
function nomeContato(id){const s=ser(id);if(!s)return '';const c=tenta(()=>S().ContactStore.get(s),null);if(c){const n=tenta(()=>c.name,'')||tenta(()=>c.verifiedName,'')||tenta(()=>c.pushname,'')||tenta(()=>c.formattedName,'');if(n)return String(n);}const pn=tenta(()=>S().ApiContact?.getPhoneNumber?.(id),null);return telefone(pn||id)||s.split('@')[0];}
const nomeConversa=c=>String(tenta(()=>c.name,'')||tenta(()=>c.formattedTitle,'')||tenta(()=>c.groupMetadata?.subject,'')||tenta(()=>c.contact?.name,'')||tenta(()=>c.contact?.formattedName,'')||nomeContato(c.id));
const TIPOS={image:'foto',video:'vídeo',ptv:'vídeo',gif:'gif',ptt:'áudio',audio:'áudio',document:'documento',sticker:'figurinha',location:'localização',vcard:'contato',multi_vcard:'contatos',poll_creation:'enquete',call_log:'ligação',revoked:'apagada',event_creation:'evento',product:'produto',order:'pedido',list:'lista',interactive:'',buttons_response:'',list_response:'',album:'álbum',groups_v4_invite:'convite'};
const SISTEMA=new Set(['gp2','notification','notification_template','e2e_notification','ciphertext','protocol','broadcast_notification','newsletter_notification','debug','pinned_message','biz-cover-photo','reaction','poll_update','keep_in_chat','album_child','unknown_system']);
const real=m=>m&&m.id&&!SISTEMA.has(tenta(()=>m.type,''));
// O corpo de uma foto e a miniatura em codigo: so entra texto que alguem escreveu.
function textoDe(m){const t=tenta(()=>m.type,'');if(['image','video','ptv','gif','document','album'].includes(t))return String(tenta(()=>m.caption,'')||'');if(t==='poll_creation')return [tenta(()=>m.pollName,''),...(tenta(()=>m.pollOptions,[])||[]).map(o=>o.name)].filter(Boolean).join(' | ');if(t==='location')return String(tenta(()=>m.loc,'')||tenta(()=>m.comment,'')||'');if(t==='vcard')return String(tenta(()=>m.vcardFormattedName,'')||'');if(['ptt','audio','sticker','revoked','call_log','multi_vcard'].includes(t))return '';return String(tenta(()=>m.body,'')||tenta(()=>m.title,'')||'');}
function forma(m){
  const id=m.id,minha=!!tenta(()=>id.fromMe,false),t=tenta(()=>m.type,'chat'),de=tenta(()=>m.author,null)||tenta(()=>id.participant,null)||tenta(()=>m.from,null),o={id:ser(id),conversa:ser(tenta(()=>id.remote,'')),minha,autor:minha?'você':nomeContato(de)||String(tenta(()=>m.notifyName,'')||''),quando:Number(tenta(()=>m.t,0))||0,tipo:t in TIPOS?TIPOS[t]:t==='chat'?'':t,texto:textoDe(m)};
  const d=Number(tenta(()=>m.duration,0))||0,q=tenta(()=>m.quotedMsg,null);if(d)o.segundos=d;const a=tenta(()=>m.filename,'');if(a)o.arquivo=String(a);if(q)o.responde_a={autor:nomeContato(tenta(()=>m.quotedParticipant,'')),texto:String(textoDe(q)||TIPOS[q.type]||'').slice(0,160)};if(tenta(()=>m.isForwarded,false))o.encaminhada=true;if(minha)o.visto=Number(tenta(()=>m.ack,0))>=3;return o;
}
const modelos=c=>tenta(()=>c.msgs.getModelsArray(),null)||tenta(()=>[...c.msgs._models],[])||[];
async function abre(id){return tenta(()=>W().chat.get(id),null)||await W().chat.find(id);}
async function ultima(c){const perto=modelos(c).filter(real).sort((a,b)=>a.t-b.t).pop();if(perto)return perto;const p=tenta(()=>c.previewMessage,null);if(real(p))return p;const r=await prazo(W().chat.getMessages(c.id,{count:3}),4000,[]);return r.filter(real).sort((a,b)=>a.t-b.t).pop()||null;}
const naoLidas=c=>{const n=Number(tenta(()=>c.unreadCount,0))||0;return n<0?1:n;};
window.__jarvisZap={
  estado(){return {biblioteca:!!window.WPP,pronta:!!tenta(()=>W().isReady,false),autenticado:!!tenta(()=>W().conn.isAuthenticated(),false),principal:!!tenta(()=>W().conn.isMainReady(),false),sincronizando:tenta(()=>W().conn.getHistorySyncProgress?.()?.inProgress,false)||false,versao:tenta(()=>window.Debug.VERSION,'')};},
  async qr(){const q=await W().conn.getAuthCode();return q?.fullCode||'';},
  // Toda conversa que existe, das mais recentes para as antigas.
  async conversas({limite=30,soNovas=false,arquivadas=true,pessoas=true,grupos=true,nome=''}={}){
    let l=await W().chat.list({ignoreGroupMetadata:true});const quer=limpo(nome);l=l.filter(c=>{const s=ser(c.id);if(s==='status@broadcast'||tenta(()=>c.isNewsletter,false)||/@(newsletter|broadcast)$/.test(s))return false;const g=/@g\.us$/.test(s);if(g?!grupos:!pessoas)return false;if(!arquivadas&&tenta(()=>c.archive,false))return false;if(soNovas&&!naoLidas(c))return false;return !quer||limpo(nomeConversa(c)).includes(quer);});
    l.sort((a,b)=>(Number(b.t)||0)-(Number(a.t)||0));const total=l.length,novas=l.reduce((n,c)=>n+naoLidas(c),0),sai=[];
    for(const c of l.slice(0,limite)){const u=await ultima(c).catch(()=>null),f=u&&forma(u);sai.push({id:ser(c.id),nome:nomeConversa(c),grupo:/@g\.us$/.test(ser(c.id)),novas:naoLidas(c),quando:Number(c.t)||0,previa:f?(f.minha?'você: ':/@g\.us$/.test(ser(c.id))&&f.autor?f.autor+': ':'')+(f.texto||(f.tipo?'['+f.tipo+']':'')).slice(0,200):'',...(tenta(()=>c.archive,false)?{arquivada:true}:{}),...(tenta(()=>c.mute?.isMuted,false)?{silenciada:true}:{})});}
    return {total,novas,conversas:sai};
  },
  // Quem e "Ana"? Conversas primeiro, depois a agenda; numero vale tambem.
  async achar(nome){
    const q=limpo(nome),num=String(nome).replace(/\D/g,''),sai=new Map(),nota=(n)=>{const a=limpo(n);if(!a)return 0;if(a===q)return 4;if((' '+a+' ').includes(' '+q+' '))return 3;const p=q.split(' ');if(p.every(x=>(' '+a).includes(' '+x)))return 2;return p.length&&p.every(x=>x.length>2&&a.includes(x))?1:0;};
    const por=(id,n,tipo,t,nt)=>{const s=ser(id);if(!s||/@(newsletter|broadcast)$/.test(s))return;const v=sai.get(s);if(!v||v.nota<nt)sai.set(s,{id:s,nome:n,tipo,grupo:/@g\.us$/.test(s),nota:nt,quando:t||v?.quando||0});};
    for(const c of await W().chat.list({ignoreGroupMetadata:true})){const n=nomeConversa(c),k=Math.max(nota(n),nota(tenta(()=>c.contact?.pushname,'')));if(k)por(c.id,n,'conversa',Number(c.t)||0,k+.5);else if(num.length>=8&&ser(c.id).includes(num.slice(-8)))por(c.id,n,'conversa',Number(c.t)||0,4);}
    for(const c of tenta(()=>S().ContactStore.getModelsArray(),[])||[]){if(!tenta(()=>c.name,'')||/@g\.us$/.test(ser(c.id)))continue;const k=Math.max(nota(c.name),nota(tenta(()=>c.pushname,'')));if(k)por(c.id,String(c.name),'contato',0,k);}
    if(!sai.size&&num.length>=8){const alvo=num.length<=11?'55'+num:num,r=await prazo(W().contact.queryExists(alvo+'@c.us'),12000,null);if(r?.wid)por(r.wid,nomeContato(r.wid)||'+'+alvo,'numero',0,4);}
    const l=[...sai.values()].sort((a,b)=>b.nota-a.nota||b.quando-a.quando);
    // A mesma pessoa pode aparecer pelo numero e pelo codigo interno: fica a conversa.
    const vistos=new Map();for(const i of l){const k=limpo(i.nome)+(i.grupo?'g':'p');if(!vistos.has(k)||vistos.get(k).tipo!=='conversa'&&i.tipo==='conversa')vistos.set(k,i);}return [...vistos.values()].slice(0,12);
  },
  // Quantas quiser, inclusive antigas: pega o que esta na memoria, no banco e, faltando, pede mais ao servidor.
  async mensagens(id,{limite=20,antes='',novas=false}={}){
    const c=await abre(id);if(!c)throw new Error('conversa nao encontrada');const junta=new Map(),por=l=>{for(const m of l||[])if(real(m))junta.set(ser(m.id),m);},nn=naoLidas(c);if(novas)limite=Math.max(1,nn);
    const corte=antes?tenta(()=>S().MsgStore.get(antes)?.t,0)||junta.get(antes)?.t||0:0,vale=()=>[...junta.values()].filter(m=>!antes||(corte?m.t<=corte:true)&&ser(m.id)!==antes).sort((a,b)=>a.t-b.t);
    por(modelos(c));const pede=Math.min(2000,limite+12);por(await prazo(W().chat.getMessages(c.id,{count:pede,...(antes?{id:antes,direction:'before'}:{})}),15000,[]));
    let fim=false;if(vale().length<limite){const L=tenta(()=>window.require('WAWebChatLoadMessages'),null)||tenta(()=>S().ChatLoadMessages,null);for(let i=0,igual=0;L?.loadEarlierMsgs&&i<60&&vale().length<limite&&igual<3;i++){const n=junta.size;const r=await prazo(L.loadEarlierMsgs(c,tenta(()=>c.msgs,undefined)),9000,null);por(Array.isArray(r)?r:[]);por(modelos(c));igual=junta.size===n?igual+1:0;if(igual)await espera(250);}fim=vale().length<limite;}
    const l=vale();return {id:ser(c.id),nome:nomeConversa(c),grupo:/@g\.us$/.test(ser(c.id)),novas:nn,mensagens:l.slice(-limite).map(forma),comeco:fim};
  },
  async procurar(texto,{id='',limite=20}={}){
    const sai=new Map(),por=l=>{for(const m of l||[])if(real(m))sai.set(ser(m.id),m);};let como='indice';
    try{const remote=id?(await abre(id)).id:undefined;for(let page=1;page<=6&&sai.size<limite;page++){const r=await prazo(F().msgFindSearch({searchTerm:texto,page,count:Math.max(20,limite),...(remote?{remote}:{})}),15000);const a=sai.size;por(r?.messages);if(r?.eof||sai.size===a)break;}}catch(e){como='varredura';}
    // Sem o indice, le as conversas e procura nelas.
    if(!sai.size){como='varredura';const q=limpo(texto),l=id?[await abre(id)]:(await W().chat.list({ignoreGroupMetadata:true})).sort((a,b)=>(b.t||0)-(a.t||0)).slice(0,40),ate=Date.now()+20000;for(const c of l){if(Date.now()>ate||sai.size>=limite)break;const r=[...modelos(c),...await prazo(W().chat.getMessages(c.id,{count:id?1500:150}),8000,[])];por(r.filter(m=>limpo(textoDe(m)).includes(q)));}}
    const l=[...sai.values()].sort((a,b)=>(b.t||0)-(a.t||0)).slice(0,limite).map(m=>{const f=forma(m),c=tenta(()=>W().chat.get(f.conversa),null);return {...f,nome:c?nomeConversa(c):nomeContato(f.conversa)};});return {como,achados:l};
  },
  async enviar(id,texto,{responder=''}={}){
    const c=await abre(id),antes=new Set(modelos(c).map(m=>ser(m.id)));let r=null,erro='';
    try{r=await prazo(W().chat.sendTextMessage(c.id,texto,{waitForAck:true,linkPreview:false,detectMentioned:false,markIsRead:true,...(responder?{quotedMsg:responder}:{})}),25000);}catch(e){erro=String(e?.message||e).slice(0,160);}
    // A conversa diz a verdade: a mensagem esta la? O servidor ja recebeu?
    for(let i=0;i<24;i++){const m=r?.id?tenta(()=>S().MsgStore.get(ser(r.id)),null):modelos(c).filter(x=>tenta(()=>x.id.fromMe,false)&&!antes.has(ser(x.id))&&textoDe(x)===texto).pop(),ack=m?Number(tenta(()=>m.ack,0)):r?.ack??-9;if(m&&ack>=1)return {ok:true,id:ser(m.id),nome:nomeConversa(c),ack};if(m&&ack<0)return {ok:false,nome:nomeConversa(c),erro:'o WhatsApp recusou a mensagem'};if(!r&&!m&&i>7)break;await espera(500);}
    const m=modelos(c).filter(x=>tenta(()=>x.id.fromMe,false)&&!antes.has(ser(x.id))).pop();return {ok:false,nome:nomeConversa(c),incerto:!!(m||r),erro:erro||(m||r?'a mensagem ficou com o reloginho, sem confirmacao do servidor':'a mensagem nao saiu')};
  },
  // Depois de uma duvida: a mensagem esta mesmo na conversa? 'antes' sao as iguais que ja
  // estavam la; horario nao serve, porque o relogio do computador pode estar errado.
  async conferir(id,texto,antes=[]){
    const c=await abre(id),quer=limpo(texto),todas=new Map();for(const m of [...modelos(c),...await prazo(W().chat.getMessages(c.id,{count:15}),8000,[])])if(real(m)&&tenta(()=>m.id.fromMe,false)&&limpo(textoDe(m))===quer)todas.set(ser(m.id),m);
    const ids=[...todas.keys()],m=todas.get(ids.filter(i=>!antes.includes(i)).pop());return {ids,achei:!!m,recebeu:m?Number(tenta(()=>m.ack,0))>=1:false,recusou:m?Number(tenta(()=>m.ack,0))<0:false,nome:nomeConversa(c)};
  },
  // Aberto em outro lugar com o mesmo perfil: retoma aqui.
  retomar(){const s=tenta(()=>S().Socket,null);if(s&&/CONFLICT|UNLAUNCHED/i.test(String(tenta(()=>s.state,'')))){tenta(()=>s.takeover(),0);return true;}return false;},
  async arquivo(id,dados,nome,legenda){const c=await abre(id),r=await prazo(W().chat.sendFileMessage(c.id,dados,{type:'auto-detect',filename:nome,caption:legenda||undefined,waitForAck:true}),90000);return {ok:Number(r?.ack??0)>=0,id:ser(r?.id),nome:nomeConversa(c)};},
  async lida(id){await prazo(W().chat.markIsRead(id),8000,null);return true;},
  async midia(idMsg){const b=await prazo(W().chat.downloadMedia(idMsg),40000);if(b.size>18e6)throw new Error('arquivo grande demais');const d=await new Promise((ok,no)=>{const r=new FileReader();r.onload=()=>ok(r.result);r.onerror=no;r.readAsDataURL(b);});return {dados:d,tipo:b.type,tamanho:b.size};},
  // Mensagem nova avisa na hora, sem ficar perguntando.
  ouvir(){if(window.__jarvisNovas)return true;window.__jarvisNovas=[];W().on('chat.new_message',m=>{try{if(!real(m)||m.id.fromMe||ser(m.id.remote)==='status@broadcast')return;const f=forma(m),c=tenta(()=>W().chat.get(f.conversa),null);window.__jarvisNovas.push({...f,nome:c?nomeConversa(c):f.autor,silenciada:!!tenta(()=>c.mute?.isMuted,false)});window.__jarvisNovas.splice(0,window.__jarvisNovas.length-60);}catch{}});return true;},
  novidades(){const l=window.__jarvisNovas||[];window.__jarvisNovas=[];return l;},
};
return true;})()
