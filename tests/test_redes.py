"""Mensagens das redes sociais: lista, conversa inteira, busca e resposta, em paginas com a forma de cada rede."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlsplit
from core import mensagens as m,navegador as nav,poder,redes
from tests.test_navegador import chromium

# Um site de conversa com lista que rola, baloes que carregam ao subir e envio de verdade.
SITE=r'''<!doctype html><meta charset=utf-8><title>Chat</title><style>*{box-sizing:border-box;margin:0;font:14px sans-serif}body{display:flex;height:100vh}#lado{width:320px;height:100vh;overflow-y:auto}#lado .l{display:block;height:64px;padding:8px;color:#111;text-decoration:none}main{flex:1;display:flex;flex-direction:column;height:100vh}#q{flex:1;overflow-y:auto;padding:12px}.m{display:flex;margin:4px 0}.m.eu{justify-content:flex-end}.b{padding:6px 10px;background:#ddd;max-width:60%}.n b{font-weight:700}#f{display:flex;height:60px}#f [contenteditable]{flex:1;min-height:30px;border:1px solid}</style>
<div id=lado role=navigation></div><main><h2 id=t></h2><div id=q></div><div id=f></div></main><script>
const R='__REDE__',K={instagram:{},facebook:{},telegram_web:{},discord_web:{},x:{},linkedin:{},tiktok:{}}[R];const P=[];for(let i=0;i<40;i++)P.push({nome:i===0?'Ana Souza':i===1?'Caio Lima':i===25?'Zeca Distante':'Pessoa '+i,novas:i===0?3:i===1?1:0});
P.forEach((p,i)=>{p.m=[];for(let k=0;k<(i?4:90);k++)p.m.push({eu:k%3===0,t:i===0&&k===5?'a festa da praia foi linda':'texto '+k+' de '+p.nome});if(i===0)p.m.push({eu:false,t:'oi'},{eu:false,t:'tá aí?'},{eu:false,t:'me responde'});});
const e=(h)=>{const d=document.createElement('div');d.innerHTML=h;return d.firstElementChild;};
const LINHA={instagram:p=>`<div class=l role=button><img src="data:," width=40 height=40 alt=""><span dir=auto ${p.novas?'style="font-weight:700"':''}>${p.nome}</span><div><span dir=auto ${p.novas?'style="font-weight:700"':''}>${p.m.at(-1).t}</span> <span>· 2 h</span></div></div>`,
 facebook:p=>`<a class=l href="#/t/${p.nome.length}" role=link aria-label="${p.novas?'Não lida ':''}"><span>${p.nome}</span><div><span>${p.m.at(-1).t}</span><span> · 3 min</span></div></a>`,
 telegram_web:p=>`<a class="l chatlist-chat"><span class=peer-title>${p.nome}</span><div class=row-subtitle><span>${p.m.at(-1).t}</span></div>${p.novas?`<div class="dialog-subtitle-badge-unread unread">${p.novas}</div>`:''}</a>`,
 discord_web:p=>`<li class="${p.novas?'wrapperUnread_x unread_a':''}"><a class=l data-list-item-id="private-channels-uid_1___${p.nome.length}" href="/channels/@me/1"><div>${p.nome}</div></a></li>`,
 x:p=>`<div class=l data-testid=conversation role=tab><span>${p.nome}</span><span>·</span><time>2h</time><div><span ${p.novas?'style="font-weight:700"':''}>${p.m.at(-1).t}</span></div></div>`,
 linkedin:p=>`<li class="l msg-conversation-listitem"><h3 class=msg-conversation-listitem__participant-names>${p.nome}</h3><p class=msg-conversation-card__message-snippet>${p.m.at(-1).t}</p>${p.novas?`<span class="notification-badge__count">${p.novas}</span>`:''}</li>`,
 tiktok:p=>`<div class=l data-e2e=chat-list-item><p>${p.nome}</p><p><span ${p.novas?'style="font-weight:700"':''}>${p.m.at(-1).t}</span></p></div>`}[R];
const h=s=>s.replace(/</g,'&lt;').replace(/\n/g,'<br>');
const BALAO={telegram_web:(m,p)=>`<div class="m bubble ${m.eu?'is-out eu':'is-in'}"><div class=b><div class=message>${h(m.t)}</div></div></div>`,
 discord_web:(m,p)=>`<li id="chat-messages-${m.i}" class=m style="justify-content:flex-start"><div><h3><span id="message-username-${m.i}"><span class=username_a>${m.eu?'Dono':p.nome}</span></span> <time>Hoje às 10:0${m.i%10}</time></h3><div id="message-content-${m.i}">${h(m.t)}</div></div></li>`,
 x:(m,p)=>`<div class="m ${m.eu?'eu':''}" data-testid=messageEntry><div class=b><span>${h(m.t)}</span></div></div>`,
 linkedin:(m,p)=>`<div class=msg-s-message-list__event><div class="msg-s-event-listitem ${m.eu?'':'msg-s-event-listitem--other'}"><span class=msg-s-message-group__name>${m.eu?'Dono':p.nome}</span><p class=msg-s-event-listitem__body>${h(m.t)}</p></div></div>`,
 tiktok:(m,p)=>`<div class="m ${m.eu?'eu':''}" data-e2e=chat-item><div class=b><p>${h(m.t)}</p></div></div>`}[R]||((m,p)=>`<div class="m ${m.eu?'eu':''}" role=row><div class=b><div dir=auto>${h(m.t)}</div></div></div>`);
const lado=document.querySelector('#lado'),q=document.querySelector('#q'),f=document.querySelector('#f');let atual,de;
// Lista que so desenha um pedaco, como as redes fazem.
let feitas=0;const mais=()=>{for(const fim=Math.min(P.length,feitas+20);feitas<fim;feitas++){const p=P[feitas],n=e(R==='discord_web'||R==='linkedin'?`<ul>${LINHA(p)}</ul>`:LINHA(p));lado.append(n);n.addEventListener('click',v=>{v.preventDefault();setTimeout(()=>abre(p),120);});}};mais();lado.onscroll=()=>{if(lado.scrollTop+lado.clientHeight>lado.scrollHeight-80)setTimeout(mais,60);};
function abre(p){atual=p;p.novas=0;document.querySelector('#t').textContent=p.nome;p.m.forEach((m,i)=>m.i=i);de=Math.max(0,p.m.length-25);desenha();q.scrollTop=q.scrollHeight;
 f.innerHTML=`<div contenteditable=true role=textbox data-slate-editor=true data-testid=dmComposerTextInput class="input-message-input msg-form__contenteditable"></div>${R==='discord_web'?'':`<button class="btn-send msg-form__send-button" data-testid=dmComposerSendButton data-e2e=message-send aria-label=Enviar>></button>`}`;
 const c=f.firstElementChild,vai=()=>{const t=c.innerText.trim();if(!t||window.__trava)return;c.textContent='';setTimeout(()=>{if(window.__some)return;p.m.push({eu:true,t,i:p.m.length});desenha();q.scrollTop=q.scrollHeight;},200);};c.onkeydown=v=>{if(v.key==='Enter'&&!v.shiftKey){v.preventDefault();vai();}};if(f.children[1])f.children[1].onclick=vai;}
function desenha(){q.className=R==='telegram_web'?'scrollable-y':R==='linkedin'?'msg-s-message-list':'';q.parentElement.classList.toggle('bubbles',R==='telegram_web');q.innerHTML='';for(const m of atual.m.slice(de))q.insertAdjacentHTML('beforeend',BALAO(m,atual));}
q.onscroll=()=>{if(q.scrollTop<30&&de>0&&!q.c){q.c=1;setTimeout(()=>{const a=q.scrollHeight;de=Math.max(0,de-25);desenha();q.scrollTop=q.scrollHeight-a;q.c=0;},150);}};
if(R==='discord_web')document.body.insertAdjacentHTML('beforeend','<section class=panels_a style="position:fixed;left:0;bottom:0;background:#fff"><div class=nameTag_a><div class=title_a>Dono</div></div></section>');
</script>'''


@unittest.skipUnless(chromium(),'precisa de um navegador')
class Redes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory();cls.env=patch.dict('os.environ',{'DIEF_NAVEGADOR':chromium()});cls.env.start();cls.nav=nav.Navegador(Path(cls.temp.name)/'p');cls.ready=False
        real=cls.nav._abre
        async def abre():
            context=await real()
            if not cls.ready:
                async def serve(route):
                    key=next((key for key,net in redes.REDES.items() if urlsplit(route.request.url).netloc==urlsplit(net['url']).netloc),None);await route.fulfill(body=SITE.replace('__REDE__',key),content_type='text/html') if key and route.request.resource_type=='document' else await route.abort()
                await context.route('**/*',serve);cls.ready=True
            return context
        cls.patches=[patch.object(cls.nav,'_abre',abre),patch.object(nav,'_shared',cls.nav),patch.object(redes,'ligadas',return_value=list(redes.REDES)),patch('core.conexoes.ligada',return_value=True)]
        for item in cls.patches:item.start()
    @classmethod
    def tearDownClass(cls):
        cls.nav.fechar();cls.env.stop()
        for item in cls.patches:item.stop()
        cls.temp.cleanup()
    def setUp(self):m._estado.update(fila=[],atual=None,rascunhos=[],enviados=[],faltam={},chave='');poder._state.update(asked=None,external='',remote=False)
    def say(self,text,**call):poder.heard(text);return m.comando(call)

    def one(self,key):
        name=redes.REDES[key]['nome'];new=redes.conversas(key,20,True);self.assertEqual([row['nome'] for row in new],['Ana Souza','Caio Lima'],new);self.assertEqual(new[0]['previa'] or 'me responde','me responde')
        read=self.say(f'lê o {name} da Ana',acao='ler',fonte=name,qual='Ana',quantidade=10)['mensagens'];self.assertEqual([row['texto'] for row in read][-3:],['oi','tá aí?','me responde']);self.assertEqual({row['de'] for row in read},{'você','Ana Souza'});self.assertEqual(read[-1]['de'],'Ana Souza');self.assertEqual([row['de'] for row in read[:7]].count('você'),sum(1 for row in read[:7] if int(row['texto'].split()[1])%3==0))
        whole=redes.ler(key,'Ana',93);self.assertEqual(len(whole['mensagens']),93,[row['texto'] for row in whole['mensagens']][:5]);self.assertEqual(whole['mensagens'][5]['texto'],'a festa da praia foi linda')
        far=redes.ler(key,'Zeca',4);self.assertEqual(far['nome'],'Zeca Distante')
        sent=self.say(f'responde o Caio no {name} que eu vou sim',acao='responder',fonte=name,qual='Caio',texto='Eu vou sim!');self.assertTrue(sent['ok'],sent);self.assertEqual(redes.ler(key,'Caio',3)['mensagens'][-1],{'de':'você' if key!='x' else 'você','texto':'Eu vou sim!','hora':redes.ler(key,'Caio',3)['mensagens'][-1]['hora']})
    def test_instagram(self):self.one('instagram')
    def test_messenger(self):self.one('facebook')
    def test_telegram(self):self.one('telegram_web')
    def test_discord(self):self.one('discord_web')
    def test_x(self):self.one('x')
    def test_linkedin(self):self.one('linkedin')
    def test_tiktok(self):self.one('tiktok')

    def js(self,key,code):self.nav.usar(lambda page,_:page.evaluate(code),30,propria=key)

    def test_never_claims_what_did_not_appear(self):
        redes.conversas('x',5)
        with patch.object(redes,'_esta_la',return_value=None):self.js('x','()=>{window.__some=1}');out=redes.enviar('x','Caio','sumiu')
        self.assertFalse(out['ok']);self.assertTrue(out['incerto']);self.nav.soltar('x')

    def test_doubt_is_solved_by_looking_again(self):
        """O campo esvaziou e nada apareceu: abre de novo, ve que nao saiu e manda uma vez."""
        redes.conversas('tiktok',5);self.js('tiktok','()=>{window.__some=1}');out=redes.enviar('tiktok','Caio','agora vai');self.assertTrue(out['ok'],out);self.assertEqual([row['texto'] for row in redes.ler('tiktok','Caio',4)['mensagens']].count('agora vai'),1);self.nav.soltar('tiktok')

    def test_lost_answer_is_not_sent_twice(self):
        real=redes._usar;count=[]
        def lost(key,work,seconds=90,repete=True):
            out=real(key,work,seconds,repete)
            if not repete:count.append(1);raise ValueError('A página demorou demais para responder.')
            return out
        with patch.object(redes,'_usar',lost),patch.object(redes,'_esta_la',return_value=True):out=redes.enviar('linkedin','Caio','cheguei bem')
        self.assertTrue(out['ok']);self.assertEqual(len(count),1);self.nav.soltar('linkedin')

    def test_networks_do_not_step_on_each_other(self):
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(3) as pool:rows=list(pool.map(lambda key:redes.ler(key,'Ana',5)['mensagens'][-1]['texto'],('instagram','x','telegram_web')))
        self.assertEqual(rows,['me responde']*3);self.assertLessEqual(len(self.nav._proprias),4)   # as tres paradas mais recentes, e a que estiver em uso

    def test_finds_an_old_word(self):
        out=self.say('procura praia no telegram da Ana',acao='procurar',fonte='telegram',texto='praia',qual='Ana');self.assertEqual(out['mensagens'][0]['texto'],'a festa da praia foi linda')
        with self.assertRaisesRegex(ValueError,'Parecidas: Caio Lima'):redes.ler('x','Caio Limma')


if __name__=='__main__':unittest.main()
