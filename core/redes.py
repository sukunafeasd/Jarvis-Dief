"""As mensagens das redes sociais, na conta em que a pessoa ja entrou pelas Conexoes.

Lista as conversas, abre uma, sobe ate o comeco se for preciso, procura uma palavra e
responde. Enviado so e dito depois que o balao apareceu na conversa.
"""
import asyncio
import re
import time
from pathlib import Path
from core.navegador import navegador
from core.poder import plain

# Falha da pagina, e nao do pedido: vale tentar de novo.
TROPECO=re.compile(r'demorou demais|não concluiu|não carregou|não carregaram|closed|Target|Execution context',re.I)
JS=Path(__file__).resolve().parent/'web'/'rede.js'
# nome, onde ficam as conversas, e as marcas de cada rede. O que faltar sai pelo desenho.
REDES={
    'instagram':{'nome':'Instagram','url':'https://www.instagram.com/direct/inbox/','item':'a[href*="/direct/t/"],[role=listitem]:has(img),[role=button]:has(img):has(span[dir=auto])','campo':'[role=textbox][contenteditable=true]','titulo':'main h2,main a[role=link] span[dir=auto]','fecha':('Agora não','Not now')},
    'facebook':{'nome':'Messenger','url':'https://www.facebook.com/messages/t/','item':'[role=navigation] a[href*="/t/"],[role=grid] a[href*="/t/"],a[href*="/messages/t/"],a[href*="/messages/e2ee/t/"]','campo':'[role=textbox][contenteditable=true]','titulo':'main h2,[role=main] h2','fecha':('Fechar','Agora não','Close')},
    'telegram_web':{'nome':'Telegram','url':'https://web.telegram.org/k/','item':'.chatlist-chat','nome_em':'.peer-title','previa':'.row-subtitle,.dialog-subtitle','conta':'.dialog-subtitle-badge-unread,.badge.unread','nova':'.unread','balao':'.bubble:not(.service):not(.is-date)','texto':'.message,.translatable-message','minha':'.is-out','autor':'.bubble .name .peer-title,.colored-name .peer-title','quadro':'.bubbles .scrollable-y','campo':'.input-message-input:not(.input-field-input-fake)','botao':'.btn-send','titulo':'.chat-info .peer-title'},
    'discord_web':{'nome':'Discord','url':'https://discord.com/channels/@me','item':'a[data-list-item-id^="private-channels-uid_"][href*="/channels/@me/"],li a[href^="/channels/@me/"]','nova':'[class*=unread]','balao':'li[id^="chat-messages-"]','texto':'[id^="message-content-"]','autor':'[id^="message-username-"] [class*=username],h3 [class*=username]','eu':'[class*=panels] [class*=nameTag] [class*=title],[class*=panels] [class*=username]','quadro':'[class*=messagesWrapper] [class*=scroller],main [class*=scroller]:has(ol)','campo':'[role=textbox][data-slate-editor=true]','titulo':'section[aria-label] h1,section[aria-label] h2'},
    'x':{'nome':'X','url':'https://x.com/messages','item':'[data-testid=conversation],[data-testid^="dm-conversation-item"]','balao':'[data-testid=messageEntry],[data-testid^="message-"]','campo':'[data-testid=dmComposerTextInput],[data-testid="dm-composer-textarea"]','botao':'[data-testid=dmComposerSendButton],[data-testid="dm-composer-send-button"]','titulo':'[data-testid=DM_Conversation_Header] a span,[data-testid=DmActivityContainer] h2'},
    'linkedin':{'nome':'LinkedIn','url':'https://www.linkedin.com/messaging/','item':'.msg-conversation-listitem,li.msg-conversations-container__convo-item','nome_em':'.msg-conversation-listitem__participant-names,.msg-conversation-card__participant-names','previa':'.msg-conversation-card__message-snippet','conta':'.msg-conversation-card__unread-count .notification-badge__count,.notification-badge__count','balao':'.msg-s-event-listitem','texto':'.msg-s-event-listitem__body','autor':'.msg-s-message-group__name','grupo':'.msg-s-message-list__event','deles':'.msg-s-event-listitem--other','quadro':'.msg-s-message-list','campo':'.msg-form__contenteditable','botao':'.msg-form__send-button','titulo':'.msg-entity-lockup__entity-title,#thread-detail-jump-target'},
    'tiktok':{'nome':'TikTok','url':'https://www.tiktok.com/messages','item':'[data-e2e=chat-list-item]','balao':'[data-e2e=chat-item]','campo':'[data-e2e=message-input-area] [contenteditable=true],[contenteditable=true]','botao':'[data-e2e=message-send]','titulo':'[data-e2e=chat-uniqueid],[data-e2e=chat-nickname]'},
}
FALAS={'instagram':('insta','ig','direct'),'facebook':('face','messenger','fb'),'telegram_web':('telegram','telegran','tele'),'discord_web':('discord','dc'),'x':('twitter','x'),'linkedin':('linkedin','linked'),'tiktok':('tiktok','tik tok','tk')}


def qual(said):
    """O nome da rede no que a pessoa falou, ou vazio."""
    text=plain(said);words=text.split()
    for key,names in FALAS.items():
        if any(name in words if len(name)<4 else name in text for name in names):return key
    return ''


def ligadas():
    from core import conexoes
    return [key for key in REDES if conexoes.ligada(key)]


def _marcas(key):
    out={name:value for name,value in REDES[key].items() if name not in ('url','fecha','nome','nome_em')};out['nome']=REDES[key].get('nome_em','');return out


async def _entrar(page,key):
    """A lista de conversas desta rede, pronta para ler."""
    net=REDES[key];base=net['url'].split('://')[1].split('/')[0].replace('www.','')
    if base not in page.url or 'messag' not in page.url and 'direct' not in page.url and key not in ('telegram_web','discord_web'):await page.goto(net['url'],wait_until='domcontentloaded',timeout=30000)
    until=time.monotonic()+25;state={};marks=_marcas(key)
    while time.monotonic()<until:
        try:
            await page.evaluate(JS.read_text(encoding='utf-8'));state=await page.evaluate('c=>__jarvisRede.pronta(c)',marks)
        except Exception:state={}
        if state.get('lista'):break
        if state.get('login'):raise ValueError(f"O {net['nome']} pediu para entrar de novo. Abra Conexões, {net['nome']}, e toque em Entrar.")
        for name in net.get('fecha',()):
            try:await page.get_by_role('button',name=name,exact=True).first.click(timeout=250)
            except Exception:pass
        if state.get('vazia') and time.monotonic()>until-15:break
        await asyncio.sleep(.5)
    if not state.get('lista') and not state.get('vazia'):raise ValueError(f"O {net['nome']} abriu, mas a lista de conversas não carregou.")
    return marks


async def _abrir(page,key,who):
    marks=await _entrar(page,key);net=REDES[key];found=await page.evaluate('([c,n])=>__jarvisRede.marcar(c,n)',[marks,who])
    if not found.get('nome'):
        import difflib
        names={plain(name):name for name in found.get('nomes') or []};near=difflib.get_close_matches(plain(who),list(names),3,.6);raise ValueError(f'Não achei conversa com "{who}" no {net["nome"]}.'+(' Parecidas: '+', '.join(names[key] for key in near)+'.' if near else ' As que estão lá: '+', '.join(list(names.values())[:8])+'.' if names else ''))
    spot=page.locator('[data-jr="1"]').first;await spot.scroll_into_view_if_needed(timeout=4000)
    try:await spot.click(timeout=5000)
    except Exception:await spot.evaluate('e=>e.click()')
    until=time.monotonic()+14;last=-1;steady=0
    while time.monotonic()<until:
        await asyncio.sleep(.35);state=await page.evaluate('c=>({campo:__jarvisRede.campo(c),n:__jarvisRede.mensagens?document.body.innerText.length:0})',marks)
        steady=steady+1 if state['campo'] and state['n']==last else 0;last=state['n']
        if steady>=2:break
    return marks,found


def _usar(key,work,seconds=90,repete=True):
    """Cada rede tem a propria pagina. Leitura que falha comeca de novo em uma pagina limpa."""
    try:return navegador().usar(work,seconds,propria=key)
    except ValueError as error:
        if not repete or not TROPECO.search(str(error)):raise
        print('[Redes]',key,'de novo:',str(error)[:90]);navegador().soltar(key);return navegador().usar(work,seconds,propria=key)


def conversas(key,limite=20,novas=False):
    async def work(page,_):
        marks=await _entrar(page,key);return await page.evaluate('([c,n])=>__jarvisRede.conversas(c,n)',[marks,limite])
    rows=_usar(key,work);return [row for row in rows if row['novas'] or not novas]


def ler(key,who,limite=20):
    async def work(page,_):
        marks,found=await _abrir(page,key,who);data=await page.evaluate('([c,n])=>__jarvisRede.mensagens(c,n)',[marks,limite]);return {**data,**found}
    data=_usar(key,work,150)
    if not data['mensagens']:raise ValueError(f"Abri a conversa com {data['nome']} no {REDES[key]['nome']}, mas as mensagens não carregaram.")
    return {'nome':data['nome'],'mensagens':[{'de':'você' if row['minha'] else row['autor'] or data['nome'],'texto':row['texto'],'hora':row['quando']} for row in data['mensagens']],'chegou_no_comeco':data['comeco'],**({'outros_com_nome_parecido':data['outros'][:4]} if data.get('outros') else {})}


def procurar(key,text,who='',limite=20):
    """Le as conversas (ou uma) e devolve as mensagens com a palavra."""
    wanted=plain(text);found=[];names=[who] if who else [row['nome'] for row in conversas(key,12)];until=time.monotonic()+70
    for name in names:
        if time.monotonic()>until or len(found)>=limite:break
        try:data=ler(key,name,300 if who else 60)
        except ValueError:
            if who:raise
            continue
        found+=[{'conversa':data['nome'],**row} for row in reversed(data['mensagens']) if wanted in plain(row['texto'])]
    return {'achados':found[:limite],'em':who or f"{len(names)} conversas do {REDES[key]['nome']}"}


def _quantas_minhas(rows,text):return sum(1 for row in rows if row.get('minha') and plain(row['texto'])==plain(text))


def enviar(key,who,text):
    """Digita, confere o campo, manda e so confirma quando o balao aparece."""
    went={'mandei':False,'antes':0}
    async def work(page,_):
        marks,found=await _abrir(page,key,who)
        if found.get('outros') and plain(found['nome'])!=plain(who):raise ValueError('Qual delas? '+', '.join([found['nome'],*found['outros'][:4]])+'.')
        if not await page.evaluate('c=>__jarvisRede.campo(c)',marks):raise ValueError(f"Abri {found['nome']}, mas não há campo para escrever nessa conversa.")
        went['antes']=_quantas_minhas((await page.evaluate('([c,n])=>__jarvisRede.mensagens(c,n)',[marks,6]))['mensagens'],text)
        before=await page.evaluate('([c,t])=>__jarvisRede.quantas(c,t)',[marks,text]);spot=page.locator('[data-jc="1"]').first;await spot.click(timeout=5000);await page.keyboard.press('Control+A');await page.keyboard.press('Backspace')
        for n,part in enumerate(str(text).split('\n')):
            if n:await page.keyboard.press('Shift+Enter')
            await page.keyboard.insert_text(part)
        await asyncio.sleep(.25);wrote=await page.evaluate('()=>__jarvisRede.escrito()')
        if plain(wrote)!=plain(text):
            await page.keyboard.press('Control+A');await page.keyboard.press('Backspace');await page.keyboard.type(str(text).replace('\n',' '),delay=8);wrote=await page.evaluate('()=>__jarvisRede.escrito()')
            if plain(wrote)!=plain(text):raise ValueError('O campo da conversa não aceitou o texto inteiro. Nada foi enviado.')
        button=await page.evaluate('c=>__jarvisRede.botao(c)',marks);went['mandei']=True
        if button:
            try:await page.locator('[data-jb="1"]').first.click(timeout=4000)
            except Exception:await page.evaluate("()=>document.querySelector('[data-jb=\"1\"]')?.click()")
        else:await page.keyboard.press('Enter')
        for turn in range(24):
            await asyncio.sleep(.4)
            if await page.evaluate('([c,t,n])=>__jarvisRede.saiu(c,t,n)',[marks,text,before]):return {'ok':True,'nome':found['nome']}
            # O botao pode nao ter pego: com o texto ainda no campo, nada saiu, e Enter e seguro.
            if turn==6 and plain(await page.evaluate('()=>__jarvisRede.escrito()'))==plain(text):await spot.click();await page.keyboard.press('Enter')
        left=plain(await page.evaluate('()=>__jarvisRede.escrito()'))==plain(text);return {'ok':False,'nome':found['nome'],'incerto':not left,'erro':'o texto ficou no campo e não saiu' if left else 'o campo esvaziou, mas não vi a mensagem aparecer na conversa'}
    for turn in range(2):
        went.update(mandei=False)
        try:result=_usar(key,work,100,repete=False)
        except ValueError as error:
            if not went['mandei']:
                # Nada tinha saido ainda: uma pagina limpa resolve a maioria dos tropecos.
                if turn or not TROPECO.search(str(error)):raise
                navegador().soltar(key);continue
            result={'ok':False,'nome':who,'incerto':True,'erro':str(error)}
        if result['ok'] or not result.get('incerto'):return result
        # Duvida: abre a conversa de novo, do zero, e ve se a mensagem esta la.
        there=_esta_la(key,result['nome'],text,went['antes'])
        if there:return {'ok':True,'nome':result['nome']}
        if there is None or turn:return result
    return result


def _esta_la(key,who,text,before):
    """True: a mensagem esta na conversa. False: nao esta. None: nao deu para saber."""
    async def work(page,_):
        marks,_found=await _abrir(page,key,who);return (await page.evaluate('([c,n])=>__jarvisRede.mensagens(c,n)',[marks,7]))['mensagens']
    try:navegador().soltar(key);rows=_usar(key,work,80)
    except ValueError as error:print('[Redes] conferir:',str(error)[:90]);return None
    return _quantas_minhas(rows,text)>before if rows else None
