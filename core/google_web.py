"""Google com um clique: Gmail, Agenda e Drive pela sessao que a pessoa abriu no navegador do Jarvis.

Nao precisa de projeto no Google nem de chave. Le pelos enderecos que o proprio Google
oferece a quem esta logado (lista de nao lidos, copia do calendario, arquivo para baixar) e
usa a pagina invisivel so para abrir, responder e mandar. Tudo o que muda e conferido.
"""
import io
import re
import time
import zipfile
from datetime import datetime,timedelta,timezone
from urllib.parse import quote,quote_plus,unquote
from xml.etree import ElementTree
from core import ics
from core.navegador import navegador

MAIL='https://mail.google.com/mail/u/0/';AGENDA='https://calendar.google.com/calendar/'
_cache={}


class Ligar(ValueError):
    """Falta entrar na conta."""


def ligado():
    """A pessoa ja entrou? So le o registro; quem confere de verdade e `conta`."""
    from core import conexoes
    return conexoes.ligada('google')


def _pedir(url,**extra):
    for turn in range(2):
        code,final,data=navegador().pedir(url,**extra)
        if not (code in (401,403) or 'accounts.google.com' in final and 'accounts.google.com' not in url):break
        # Antes de pedir login de novo: a copia guardada da sessao costuma resolver.
        if turn or not navegador().reviver('google'):raise Ligar('A sessão do Google terminou. Entre de novo em Conexões, Google.')
    if code>=400:raise ValueError(f'O Google respondeu {code}. Tente de novo em instantes.')
    return data


def _feed():
    data=_pedir(MAIL+'feed/atom')
    try:root=ElementTree.fromstring(data)
    except ElementTree.ParseError:raise Ligar('O Gmail não abriu com essa sessão. Entre de novo em Conexões, Google.') from None
    for node in root.iter():node.tag=node.tag.rpartition('}')[2]
    return root


def conta():
    """O endereco da conta ligada, perguntado ao Gmail agora."""
    try:title=_feed().findtext('title') or ''
    except ValueError:return _pela_pagina()[0]
    found=re.search(r'[\w.+-]+@[\w.-]+',title);return found[0] if found else 'conta Google'


def _pela_pagina():
    """(conta, mensagens nao lidas) lendo o Gmail aberto, quando a lista rapida nao responde."""
    from core.login_vivo import CONTA
    async def work(page,_):
        await page.goto('about:blank');await _pagina(page,'search/'+quote_plus('is:unread in:inbox'))   # pagina nova, nao a que ficou aberta
        try:await page.wait_for_selector('tr.zA,.ae4 .TC,td.TC,[role=main]',timeout=20000)
        except Exception:raise ValueError('O Gmail não abriu a tempo.') from None
        await page.wait_for_timeout(600);return await page.evaluate(CONTA),await page.evaluate(LISTA)
    account,rows=navegador().usar(work,60,propria='google')
    if not account and not rows:raise Ligar('O Gmail não abriu com essa sessão. Entre de novo em Conexões, Google.')
    return account,rows


def provas():
    """Numeros reais da conta, para a tela mostrar que esta ligado mesmo. Cada um por si."""
    out={}
    try:total=novas(1)['total'];out['Gmail']='nenhum e-mail novo' if not total else '1 e-mail não lido' if total==1 else f'{total} e-mails não lidos'
    except ValueError:pass
    try:
        now=datetime.now().astimezone();total=len(eventos(now.replace(hour=0,minute=0,second=0,microsecond=0),now.replace(hour=23,minute=59,second=59)));out['Agenda']='nada marcado hoje' if not total else '1 compromisso hoje' if total==1 else f'{total} compromissos hoje'
    except ValueError:pass
    return out


def novas(limit=12):
    """Nao lidos da caixa de entrada, sem abrir nada."""
    try:root=_feed()
    except ValueError:
        rows=_pela_pagina()[1];return {'total':len(rows),'mensagens':[{**row,'id':'web:'+row['id'],'ordem':'','anexos':[],'automatico':False} for row in rows[:limit]]}
    rows=[]
    for entry in root.iter('entry'):
        link=(entry.find('link').get('href') if entry.find('link') is not None else '') or '';key=re.search(r'message_id=(\w+)',link);when=entry.findtext('issued') or ''
        try:moment=datetime.fromisoformat(when.replace('Z','+00:00')).astimezone().strftime('%d/%m às %H:%M')
        except ValueError:moment=''
        address=entry.findtext('author/email') or '';rows.append({'id':'web:'+(key[1] if key else ''),'de':entry.findtext('author/name') or address,'endereco':address,'assunto':entry.findtext('title') or '(sem assunto)','previa':entry.findtext('summary') or '','quando':moment,'ordem':when,'lido':False,'anexos':[],'automatico':bool(re.search(r'no-?reply|nao-?responda|notifica|newsletter|marketing',address,re.I))})
    return {'total':int(root.findtext('fullcount') or len(rows)),'mensagens':rows[:limit]}


LER=r'''()=>{const um=(r,s)=>r.querySelector(s);const ms=[...document.querySelectorAll('.adn')].filter(m=>um(m,'.a3s'));
 return {assunto:document.querySelector('h2.hP')?.innerText||'',mensagens:ms.slice(-4).map(m=>({de:um(m,'.gD')?.getAttribute('name')||um(m,'.gD')?.innerText||'',endereco:um(m,'.gD')?.getAttribute('email')||'',quando:um(m,'.g3')?.getAttribute('title')||um(m,'.g3')?.innerText||'',texto:[...um(m,'.a3s').childNodes].map(n=>n.nodeType===3?n.textContent:n.classList?.contains('gmail_quote')||n.classList?.contains('gmail_quote_container')?'':n.innerText||'').join('\n').trim(),anexos:[...m.querySelectorAll('.aQA,.aV3')].map(a=>a.innerText.trim()).filter(Boolean)}))};}'''
LISTA=r'''()=>[...document.querySelectorAll('tr.zA')].map(l=>({id:l.querySelector('[data-legacy-thread-id]')?.getAttribute('data-legacy-thread-id')||'',de:l.querySelector('.yW span[email]')?.getAttribute('name')||l.querySelector('.yW')?.innerText||'',endereco:l.querySelector('.yW span[email]')?.getAttribute('email')||'',assunto:l.querySelector('.y6')?.innerText||'',previa:(l.querySelector('.y2')?.innerText||'').replace(/^\s*-\s*/,''),quando:l.querySelector('.xW span[title]')?.getAttribute('title')||'',lido:!l.classList.contains('zE')})).filter(l=>l.id)'''


async def _pagina(page,hash_):
    answer=await page.goto(MAIL+'#'+hash_,wait_until='domcontentloaded',timeout=30000)
    if answer and answer.status in (401,403) or 'accounts.google.com' in page.url or 'workspace.google.com' in page.url:raise Ligar('A sessão do Google terminou. Entre de novo em Conexões, Google.')


def ler(identifier):
    """A conversa inteira, com as ultimas mensagens."""
    key=str(identifier).removeprefix('web:')
    if not re.fullmatch(r'[0-9a-f]{8,20}',key):raise ValueError('Esse e-mail não tem endereço para abrir. Verifique de novo.')
    async def work(page,_):
        await _pagina(page,'all/'+key)
        try:await page.wait_for_selector('.adn .a3s',timeout=20000)
        except Exception:raise ValueError('O e-mail não abriu a tempo.') from None
        return await page.evaluate(LER)
    data=navegador().usar(work,60,propria='google')
    if not data['mensagens']:raise ValueError('O e-mail abriu, mas o texto não apareceu.')
    last=data['mensagens'][-1];return {'id':'web:'+key,'de':last['de'],'endereco':last['endereco'],'assunto':data['assunto'],'quando':last['quando'],'texto':last['texto'][:12000],'anexos':[{'nome':name.split('\n')[0]} for name in last['anexos']],**({'tem_conversa_anterior':True} if len(data['mensagens'])>1 else {})}


def procurar(said,limit=10):
    async def work(page,_):
        await _pagina(page,'search/'+quote_plus(said))
        try:await page.wait_for_selector('tr.zA,.ae4 .TC,td.TC',timeout=20000)
        except Exception:raise ValueError('A busca do Gmail não respondeu a tempo.') from None
        await page.wait_for_timeout(500);return await page.evaluate(LISTA)
    rows=navegador().usar(work,60,propria='google')[:limit];return {'total':len(rows),'mensagens':[{**row,'id':'web:'+row['id'],'ordem':'','anexos':[],'automatico':False} for row in rows]}


ENVIAR='div[role="button"].aoO,div[role="button"][data-tooltip^="Enviar"],div[role="button"][aria-label^="Enviar"],div[role="button"][aria-label^="Send"]'
CORPO='div[role="textbox"][g_editable="true"],div[role="textbox"][aria-label*="Corpo"],div[role="textbox"][aria-label*="Body"],div[contenteditable="true"][role="textbox"]'


async def _mandar(page,text):
    from core.poder import plain
    body=page.locator(CORPO).last;await body.wait_for(state='visible',timeout=15000);await body.click();await page.keyboard.insert_text(text)
    if plain(text)[:80] not in plain(await body.inner_text()):raise ValueError('O Gmail não aceitou o texto. Nada foi enviado.')
    await page.locator(ENVIAR).last.click(timeout=8000)
    try:await page.wait_for_function(r'()=>/mensagem enviada|message sent/i.test(document.body.innerText)',timeout=20000)
    except Exception:raise ValueError('Cliquei em enviar, mas o Gmail não confirmou. Confira em Enviados antes de repetir.') from None


def responder(identifier,text):
    key=str(identifier).removeprefix('web:')
    async def work(page,_):
        await _pagina(page,'all/'+key);await page.wait_for_selector('.adn .a3s',timeout=20000);who=await page.evaluate("()=>{const e=[...document.querySelectorAll('.adn .gD')].pop();return [e?.getAttribute('name')||'',e?.getAttribute('email')||''];}")
        await page.locator('span.ams.bkH,[role="button"][aria-label^="Responder"]:not([aria-label*="todos"]),[role="link"][aria-label^="Reply"]').last.click(timeout=10000);await _mandar(page,text);return who
    name,address=navegador().usar(work,80,propria='google');return {'para':address,'nome':name or address,'aceito_pelo_servidor':True,'em_enviados':True}


def enviar(to,subject,text):
    people=re.findall(r'[^\s<>,;]+@[^\s<>,;]+\.[^\s<>,;]+',str(to))
    if not people:raise ValueError('Preciso do endereço de e-mail completo de quem recebe.')
    async def work(page,_):
        await page.goto(f"{MAIL}?view=cm&fs=1&tf=1&to={quote(','.join(people))}&su={quote(subject or '')}",wait_until='domcontentloaded',timeout=30000)
        if 'accounts.google.com' in page.url:raise Ligar('A sessão do Google terminou. Entre de novo em Conexões, Google.')
        await _mandar(page,text)
    navegador().usar(work,80,propria='google');return {'para':people,'assunto':subject,'aceito_pelo_servidor':True,'em_enviados':True}


def tirar(identifier,trash=False):
    """Arquiva ou manda para a lixeira pelo botao do proprio Gmail."""
    key=str(identifier).removeprefix('web:');act,names=('10',('Excluir','Delete')) if trash else ('7',('Arquivar','Archive'))
    async def work(page,_):
        await _pagina(page,'all/'+key);await page.wait_for_selector('.adn .a3s',timeout=20000);spot=page.locator(','.join([f'div[act="{act}"]',*(f'[role="button"][aria-label="{name}"]' for name in names)])).locator('visible=true');await spot.first.click(timeout=8000)
        try:await page.wait_for_function(r'()=>/arquivad|archived|lixeira|trash/i.test(document.querySelector(".bAq,[role=alert]")?.innerText||"")',timeout=12000);return True
        except Exception:return False
    return navegador().usar(work,70,propria='google')


# -- agenda ------------------------------------------------------------------------
def calendarios(fresh=90):
    """Copia de todos os calendarios, guardada por instantes na memoria."""
    kept=_cache.get('agenda')
    if kept and time.monotonic()-kept[0]<fresh:return kept[1]
    data=_pedir(AGENDA+'exporticalzip',limite=25_000_000)
    try:bundle=zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:raise Ligar('O Google Agenda não abriu com essa sessão. Entre de novo em Conexões, Google.') from None
    out=[]
    for name in bundle.namelist():
        if name.endswith('.ics'):parsed=ics.ler(bundle.read(name).decode('utf-8','replace'));parsed['nome']=parsed['nome'] or name.rsplit('.',1)[0];out.append(parsed)
    _cache['agenda']=(time.monotonic(),out);return out


def eventos(begin,end):
    return sorted(({**row,'calendario':data['nome'],'fonte':'Google'} for data in calendarios() for row in ics.entre(data,begin,end)),key=lambda row:row['inicio'])


def criar_evento(titulo,inicio,fim,dia=False,local='',notas=''):
    """Cria pela tela do Google e confere se apareceu na copia do calendario."""
    shape=lambda moment:f'{moment:%Y%m%d}' if dia else moment.astimezone(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    async def work(page,_):
        await page.goto(f"{AGENDA}u/0/r/eventedit?text={quote(titulo)}&dates={shape(inicio)}/{shape(fim)}&location={quote(local)}&details={quote(notas)}",wait_until='domcontentloaded',timeout=30000)
        if 'accounts.google.com' in page.url:raise Ligar('A sessão do Google terminou. Entre de novo em Conexões, Google.')
        save=page.locator('#xSaveBu,[role="button"][aria-label="Salvar"],button[aria-label="Salvar"],button[aria-label="Save"]').locator('visible=true').first;await save.click(timeout=20000);await page.wait_for_url(re.compile(r'/r(?:/(?!eventedit)|$|\?)'),timeout=15000)
    navegador().usar(work,80,propria='google')
    for wait in (1.5,3,5):
        time.sleep(wait);_cache.pop('agenda',None)
        if any(row['titulo'].strip()==titulo.strip() and abs((row['inicio']-inicio).total_seconds())<61 for row in eventos(inicio-timedelta(hours=1),fim+timedelta(hours=1))):return True
    return False


# -- drive -------------------------------------------------------------------------
DRIVE=r'''()=>{const v=new Map();for(const e of document.querySelectorAll('[data-id]')){const id=e.getAttribute('data-id');if(!/^[\w-]{20,}$/.test(id)||v.has(id))continue;const t=(e.querySelector('[data-tooltip]')?.getAttribute('data-tooltip')||e.getAttribute('aria-label')||e.querySelector('[aria-label]')?.getAttribute('aria-label')||e.innerText||'').split('\n')[0].trim();if(t)v.set(id,t);}return [...v].map(([id,nome])=>({id,nome}));}'''
NATIVOS=((r'documentos? google|google docs','document','docx'),(r'planilhas? google|google sheets','spreadsheets','xlsx'),(r'apresenta\w+ google|google slides','presentation','pptx'))


def _tipo(name):return next(((kind,ext) for sign,kind,ext in NATIVOS if re.search(sign,name,re.I)),None)


def drive(said,limit=12):
    async def work(page,_):
        await page.goto('https://drive.google.com/drive/u/0/search?q='+quote_plus(said),wait_until='domcontentloaded',timeout=30000)
        if 'accounts.google.com' in page.url:raise Ligar('A sessão do Google terminou. Entre de novo em Conexões, Google.')
        try:await page.wait_for_selector('[data-id]',timeout=15000)
        except Exception:return []
        await page.wait_for_timeout(600);return await page.evaluate(DRIVE)
    return [{**row,'tipo':(_tipo(row['nome']) or ('arquivo','')) [0]} for row in navegador().usar(work,60,propria='google')][:limit]


def baixar(identifier,name,folder):
    """Traz o arquivo para o computador; documento do Google vira Word, Excel ou PowerPoint."""
    from pathlib import Path
    from core.pc import _free
    if not re.fullmatch(r'[\w-]{20,120}',str(identifier)):raise ValueError('Identificador do Drive inválido.')
    native=_tipo(name);url=f"https://docs.google.com/{native[0]}/d/{identifier}/export{'/' if native[0]=='presentation' else '?format='}{native[1]}" if native else f'https://drive.usercontent.google.com/download?id={identifier}&export=download&confirm=t';data=_pedir(url,limite=200_000_000)
    if data[:200].lstrip().lower().startswith((b'<!doctype html',b'<html')):raise ValueError('O Google não entregou o arquivo. Ele pode ser grande demais ou exigir permissão.')
    clean=re.sub(r'\s*(?:-\s*)?(?:documentos?|planilhas?|apresenta\w+) google|google (?:docs|sheets|slides)','',name,flags=re.I).strip(' -');clean=re.sub(r'[<>:"/\\|?*\x00-\x1f]','_',clean)[:120] or 'arquivo'
    if native and not clean.lower().endswith('.'+native[1]):clean+='.'+native[1]
    target=_free(Path(folder)/clean);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data);return target
