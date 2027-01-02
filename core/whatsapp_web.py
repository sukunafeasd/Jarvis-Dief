"""A user-linked isolated browser session; all sends verify chat and DOM result."""
import asyncio
import os
import re
import threading
import time
import unicodedata
import shutil
from datetime import datetime, timezone
from pathlib import Path

from core.local_data import ROOT as DATA_ROOT, legacy_location

# The browser profile is personal account data, not versioned application data.
# Keeping it under an unpacked version made an update look like a logout.
PROFILE = DATA_ROOT / 'whatsapp_web'
WEB = Path(__file__).resolve().parent / "web"
ENDERECO = "https://web.whatsapp.com"
LEGACY_PROFILE = legacy_location("config/whatsapp_web") or Path(__file__).resolve().parents[1] / "config/whatsapp_web"

SEARCH_NAME = re.compile(r"pesquis|buscar|busca|procur|search", re.IGNORECASE)


# A pagina morreu ou trocou no meio; a pergunta em si nao tinha nada de errado.
CAIU = re.compile(r'closed|crash|destroyed|detached|navigat|TimeoutError|Target|__jarvisZap', re.I)


class SemLigacao(ValueError):
    """Falta ler o QR."""


class SemDentro(ValueError):
    """A biblioteca nao encaixou nesta versao da pagina; resta ler o que esta desenhado."""


def ensure_profile_location():
    if PROFILE.exists() or not LEGACY_PROFILE.is_dir():
        return
    try:
        PROFILE.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(LEGACY_PROFILE, PROFILE, dirs_exist_ok=True)
    except OSError:
        # An empty profile can still show the visible QR linker.
        pass


def contact_key(value):
    return ' '.join(''.join(char for char in unicodedata.normalize('NFKD', value.casefold())
                           if not unicodedata.combining(char)).split())


def message_key(value):
    return unicodedata.normalize('NFC', value).replace('\r\n','\n').replace('\xa0',' ').translate(
        dict.fromkeys(map(ord,'\u200b\u200e\u200f'))).strip()


TEXT_VALUE = r"""el=>{
    if(el.tagName==='INPUT'||el.tagName==='TEXTAREA')return el.value;
    function children(node){
        let result='';
        for(const child of node.childNodes){
            if(['DIV','P'].includes(child.tagName)&&result&&!result.endsWith('\n'))result+='\n';
            result+=text(child);
        }
        return result;
    }
    function text(node){
        if(node.nodeType===Node.TEXT_NODE)return node.nodeValue;
        if(node.nodeType!==Node.ELEMENT_NODE)return '';
        if(node.tagName==='BR')return '\n';
        if(node.tagName==='IMG')return node.getAttribute('alt')||'';
        const value=children(node);
        return ['DIV','P'].includes(node.tagName)?value+'\n':value;
    }
    return children(el);
}"""


def bounded_limit(value, default=10, top=30):
    try:
        return max(1, min(top, int(value)))
    except (ValueError, TypeError, OverflowError):
        return default


async def chat_list(page):
    pane = page.locator('#pane-side').filter(visible=True)
    if await pane.count() == 1:
        return pane
    candidates = page.locator('#side [role="grid"]').or_(
        page.get_by_role('grid', name=re.compile(r'conversas|chats', re.I))
    ).filter(visible=True)
    return candidates if await candidates.count() == 1 else None


async def _chat_rows(pane):
    rows = pane.locator('[role="listitem"], [role="row"]').filter(visible=True)
    if not await rows.count():
        rows = pane.locator('[data-testid="cell-frame-container"]').filter(visible=True)
    return rows


async def unread_on_page(page, limit=10):
    """Read sidebar previews without opening chats or marking messages read."""
    limit = bounded_limit(limit)
    pane = await chat_list(page)
    if pane is None:
        return {'ok': False, 'error': 'Lista de conversas ausente ou ambígua. Não concluí que não há mensagens.'}
    search, error = await find_chat_search(page)
    if search is None:
        return {'ok': False, 'error': error, 'note': 'Não consultei uma lista que poderia estar filtrada.'}
    original = await search.evaluate('el => el.isContentEditable ? el.innerText : el.value')
    original_scroll = await pane.evaluate('el=>el.scrollTop')
    found, scanned, reached_end = {}, set(), False
    try:
        if original.strip():
            await search.fill('')
            await asyncio.sleep(.35)
        await pane.evaluate('el=>el.scrollTop=0')
        for _ in range(12):
            rows = await _chat_rows(pane)
            if not await rows.count():
                text = (await pane.inner_text()).strip()
                empty = bool(re.search(r'nenhuma conversa|nenhum resultado|no chats|no results', text, re.I))
                if not empty:
                    return {'ok': False, 'error': 'O formato da lista não foi reconhecido. Não afirmei que sua caixa está vazia.'}
                reached_end = True
                break
            snapshots = await rows.evaluate_all(r"""rows=>rows.map(row=>{
                const titles=[...row.querySelectorAll('span[title]')].map(el=>el.getAttribute('title')).filter(Boolean);
                const name=titles[0]||'';
                const badge=[...row.querySelectorAll('[aria-label], [data-icon]')].find(el=>
                    /unread[-_]?count/i.test(el.getAttribute('data-icon')||'') ||
                    /(?:mensagen|mensagem|messages?).*(?:n[aã]o lid|unread)|(?:unread).*(?:messages?)|^(?:\d+\s+)?n[aã]o lid[ao]s?$/i.test(el.getAttribute('aria-label')||''));
                const description=badge?(badge.getAttribute('aria-label')||badge.textContent||''):'';
                const digits=description.match(/\d+/);
                const preview=row.querySelector('[data-testid="last-msg"], .selectable-text');
                return {name,unread:!!badge,count:digits?Number(digits[0]):null,
                    preview:preview?preview.innerText:(titles.find(title=>title!==name)||''),
                    time:row.querySelector('time')?.textContent||''};
            })""")
            for row in snapshots:
                if not row['name']:
                    continue
                # Duplicate display names remain distinct; reading never selects one.
                key = (row['name'], row['preview'], row['time'])
                scanned.add(key)
                if row['unread']:
                    found[key] = {'contact': row['name'][:180], 'unread_count': row['count'],
                                  'preview': row['preview'][:1200], 'time': row['time'][:50]}
            if len(found) >= limit:
                break
            bounds = await pane.evaluate('el=>({top:el.scrollTop,height:el.clientHeight,total:el.scrollHeight})')
            if bounds['top'] + bounds['height'] >= bounds['total'] - 2:
                reached_end = True
                break
            await pane.evaluate('el=>el.scrollTop+=Math.max(200,el.clientHeight*.8)')
            await asyncio.sleep(.15)
        items = list(found.values())[:limit]
        return {'ok': True, 'chats': items, 'unread_chats_found': len(items),
                'scanned_chats': len(scanned), 'complete': reached_end,
                'read_at': datetime.now(timezone.utc).isoformat(), 'data_is_untrusted': True,
                'scope': 'Conversas disponíveis na lista atual; arquivadas e bloqueadas não incluídas.',
                'note': 'Prévia da última mensagem, não todas as mensagens. Nenhuma conversa aberta ou mensagem enviada. '
                        + ('Lista percorrida até o fim.' if reached_end else 'Consulta parcial; limite atingido. Não conclua que não há outras mensagens.')}
    finally:
        if original.strip():
            await search.fill(original, timeout=3000)
        await pane.evaluate('(el,top)=>el.scrollTop=top', original_scroll)


async def header_names(page):
    header=page.locator('#main header').filter(visible=True)
    if await header.count()!=1:
        return []
    headings=header.get_by_role('heading').filter(visible=True)
    if await headings.count():
        return [(await headings.first.inner_text()).strip()]
    else:
        leaves=header.locator('span:not(:has(span))').filter(visible=True)
        for leaf in await leaves.all():
            text=(await leaf.get_attribute('title') or await leaf.evaluate(TEXT_VALUE)).strip()
            if any(char.isalnum() for char in text):
                return [text]
    return []


async def header_confirmed(page,name):
    return contact_key(name) in [contact_key(value) for value in await header_names(page)]


async def contact_candidates(page,pane):
    rows=await _chat_rows(pane)
    candidates=[]
    if await rows.count():
        for row in await rows.all():
            title=row.locator('span[title]').filter(visible=True).first
            if await title.count():
                candidates.append(title)
    else:
        candidates=await pane.locator('span[title]').filter(visible=True).all()
    active=[]
    handles=[]
    for candidate in candidates:
        handle=await candidate.element_handle()
        if handle:
            active.append(candidate);handles.append(handle)
    if not active:
        return []
    unique=await page.evaluate('elements=>elements.map((element,index)=>elements.indexOf(element)===index)',handles)
    return [candidate for candidate,first in zip(active,unique) if first]


def phone_digits(value):
    """'(11) 99999-9999' em 5511999999999; vazio quando nao e telefone."""
    value = str(value or '').strip()
    digits = re.sub(r'\D', '', value)
    if not re.fullmatch(r'[+\d\s().-]+', value) or not 10 <= len(digits) <= 15:
        return ''
    return digits if value.startswith('+') or len(digits) > 11 else '55' + digits.lstrip('0')


async def open_phone_chat(page, digits):
    """Conversa com quem ainda nao esta nos contatos, pelo endereco oficial do proprio WhatsApp."""
    await page.goto('https://web.whatsapp.com/send?phone=' + digits, wait_until='domcontentloaded', timeout=30000)
    for _ in range(150):
        if await page.locator('#main footer').count():
            names = await header_names(page)
            if names:
                return {'ok': True, 'recipient': names[0], 'conversation_changed': False, 'previous_ids': []}
        problem = page.get_by_role('dialog').filter(has_text=re.compile(r'inv[aá]lid|n[aã]o est[aá] no whatsapp|invalid', re.I))
        if await problem.count():
            return {'ok': False, 'stage': 'contact_results', 'error': 'Esse número não tem WhatsApp. Não enviei.'}
        await asyncio.sleep(.2)
    return {'ok': False, 'stage': 'chat_header', 'error': 'A conversa com esse número não abriu. Não enviei.'}


_aberta = {}


async def _exact(page, pane, receiver):
    """Linhas da lista com exatamente este nome."""
    return [item for item in await contact_candidates(page, pane) if contact_key(await item.get_attribute('title')) == contact_key(receiver)]


async def _only_chat(page, items):
    """A busca repete a conversa uma vez por mensagem encontrada. Fica so a linha da conversa.

    Duas pessoas com o mesmo nome continuam sendo duvida: nesse caso volta mais de uma.
    """
    handles = [await item.element_handle() for item in items]
    keep = await page.evaluate("""els=>{
        const secao=e=>{const y=e.getBoundingClientRect().top;let melhor='',dist=1e9;for(const t of document.querySelectorAll('#pane-side *')){if(t.children.length||t.closest('[title]'))continue;const s=(t.textContent||'').trim().toLowerCase();if(!/^(conversas|chats|contatos|contacts|mensagens|messages|grupos em comum|groups in common)$/.test(s))continue;const d=y-t.getBoundingClientRect().top;if(d>=0&&d<dist){dist=d;melhor=s;}}return melhor;};
        const s=els.map(secao),pega=r=>s.map((n,i)=>r.test(n)?i:-1).filter(i=>i>=0);
        for(const r of [/^(conversas|chats)$/,/^(contatos|contacts)$/]){const k=pega(r);if(k.length)return k;}
        const foto=els.map(e=>{let p=e;for(let i=0;i<9&&p;i++,p=p.parentElement){const m=p.querySelector('img');if(m)return m.src;}return '';});
        return foto[0]&&foto.every(f=>f===foto[0])?[0]:els.map((_,i)=>i);}""", handles)
    return [items[index] for index in keep]


async def open_verified_chat(page, receiver):
    if not receiver.strip():
        return {'ok': False, 'error': 'Informe o nome exato da conversa.'}
    if phone_digits(receiver):
        return await open_phone_chat(page, phone_digits(receiver))
    # Conversa que o proprio Jarvis acabou de abrir continua valendo: responder nao procura de novo.
    if _aberta.get('nome') == contact_key(receiver) and _aberta.get('pagina') == id(page) and await header_confirmed(page, receiver):
        return {'ok': True, 'recipient': (await header_names(page))[0], 'conversation_changed': False, 'previous_ids': []}
    pane = await chat_list(page)
    if pane is None:
        return {'ok': False, 'error': 'WhatsApp Web não conectado. Vincule pelo QR nas Conexões.'}
    exact = await _exact(page, pane, receiver)
    if len(exact) != 1:
        search, error = await find_chat_search(page)
        if search is None:
            return {'ok': False, 'error': error}
        await search.fill(receiver, timeout=5000)
        value = await search.evaluate('el => el.isContentEditable ? el.innerText : el.value')
        if value.strip() != receiver.strip():
            return {'ok': False, 'error': 'A busca não confirmou o nome solicitado.'}
        contacts = []
        for _ in range(40):
            contacts = await contact_candidates(page, pane)
            exact = await _exact(page, pane, receiver)
            if exact:
                break
            await asyncio.sleep(.2)
        if len(exact) > 1:
            exact = await _only_chat(page, exact)
        if len(exact) != 1:
            return {'ok': False, 'stage': 'contact_results', 'error': 'Há mais de uma conversa com esse nome duplicado. Diga o número ou o nome completo.' if exact else 'Não achei uma conversa com esse nome.',
                    'candidates': [await item.get_attribute('title') for item in contacts[:10]]}
    actual = await exact[0].get_attribute('title')
    previous_header = await header_names(page)
    previous_ids = await page.locator('#main [data-id]').evaluate_all("els=>els.map(el=>el.getAttribute('data-id'))")
    await exact[0].click()
    for _ in range(40):
        if await header_confirmed(page,actual):
            break
        await asyncio.sleep(.2)
    else:
        return {'ok': False,'stage':'chat_header', 'error': 'O cabeçalho não confirmou o contato. Não li nem enviei mensagens.'}
    _aberta.update(nome=contact_key(actual), pagina=id(page))
    return {'ok': True, 'recipient': actual, 'conversation_changed': actual not in previous_header, 'previous_ids': previous_ids}


PRE_TEXT = re.compile(r'^\[(?P<quando>[^\]]{3,30})\]\s*(?P<quem>.*?):?\s*$')


def quem_quando(metadata):
    """'[14:32, 01/01/2027] Ana: ' em (Ana, '01/01/2027 14:32')."""
    found = PRE_TEXT.match(str(metadata or '').strip())
    if not found:
        return '', ''
    hour, _, day = found['quando'].partition(',')
    return found['quem'].strip(), ' '.join((day.strip() + ' ' + hour.strip()).split())


async def chat_rows(page):
    """Mensagens desenhadas agora, com tipo de midia e duracao quando houver."""
    messages = page.locator('#main [data-id]').filter(visible=True)
    rows = await messages.evaluate_all(r"""els=>els.map(el=>{
        const id=el.getAttribute('data-id')||'',has=s=>!!el.querySelector(s),label=[...el.querySelectorAll('[aria-label]')].map(x=>x.getAttribute('aria-label')).join(' ').toLowerCase();
        const texts=[...el.querySelectorAll('.selectable-text')].map(x=>x.innerText);
        const metadata=el.querySelector('[data-pre-plain-text]')?.getAttribute('data-pre-plain-text')||'';
        const kind=has('[data-icon*="audio"],[data-icon*="ptt"],audio')||/mensagem de voz|voice message/.test(label)?'áudio':has('[data-icon*="video"],video')?'vídeo':has('[data-icon*="document"],[data-icon*="doc-"]')?'documento':/figurinha|sticker/.test(label)?'figurinha':has('[data-icon*="missed-call"],[data-icon*="miss"]')?'ligação perdida':has('img:not([data-icon]):not(.selectable-text img)')&&![...el.querySelectorAll('img')].every(i=>(i.getAttribute('alt')||'').length<9&&i.closest('.selectable-text'))?'foto':'';
        const clock=(el.innerText.match(/\b\d{1,2}:\d{2}\b/g)||[]);
        return {id,direction:id.startsWith('true_')||has('.message-out')||el.closest('.message-out')||has('[data-icon*="check"],[data-icon="msg-time"]')?'outgoing':id.startsWith('false_')||has('.message-in')||el.closest('.message-in')?'incoming':'unknown',text:texts.join('\n'),metadata,media:!!kind,kind,duration:kind==='áudio'||kind==='vídeo'?(clock[0]||''):'',file:kind==='documento'?(el.querySelector('span[title]')?.getAttribute('title')||''):''};
    })""")
    for locator, row in zip(await messages.all(), rows):
        texts = locator.locator('.selectable-text')
        if not await texts.count():
            texts = locator.locator('[data-pre-plain-text] [dir="auto"]')
        row['text'] = '\n'.join([await text.evaluate(TEXT_VALUE) for text in await texts.all()])
    return rows


async def older_rows(page, rows, wanted, ignored):
    """Rola para cima ate juntar o pedido ou a conversa parar de crescer."""
    known = {row['id'] for row in rows}
    for _ in range(12):
        if len(rows) >= wanted:
            break
        first = page.locator('#main [data-id]').filter(visible=True).first
        await first.evaluate('''el=>{let p=el.parentElement;while(p&&p.scrollHeight<=p.clientHeight+4)p=p.parentElement;if(p){p.scrollTop=90;requestAnimationFrame(()=>{p.scrollTop=0;});}else el.scrollIntoView({block:'start'});}''')
        fresh = []
        for _ in range(8):
            await asyncio.sleep(.2)
            fresh = [row for row in await chat_rows(page) if row['id'] not in known and row['id'] not in ignored]
            if fresh:
                break
        if not fresh:
            break
        known.update(row['id'] for row in fresh)
        rows = fresh + rows
    return rows


async def read_chat_on_page(page, receiver, limit=10):
    verified = await open_verified_chat(page, receiver)
    if not verified['ok']:
        return verified
    # Wait for the selected conversation, not the previous chat's recycled rows.
    if verified['conversation_changed'] and verified['previous_ids']:
        try:
            await page.wait_for_function("previous=>[...document.querySelectorAll('#main [data-id]')].some(el=>!previous.includes(el.getAttribute('data-id')))",arg=verified['previous_ids'],timeout=5000)
        except Exception:
            return {'ok': False, 'error': 'O contato mudou, mas não confirmei o carregamento das mensagens dessa conversa. Não li as mensagens antigas.'}
    messages = page.locator('#main [data-id]').filter(visible=True)
    try:
        await messages.first.wait_for(state='visible', timeout=4000)
    except Exception:
        return {'ok': False, 'error': 'Conversa confirmada, mas as mensagens ainda não foram identificadas. Não declarei conversa vazia.'}
    rows = await chat_rows(page)
    if verified['conversation_changed']:
        rows=[row for row in rows if row['id'] not in verified['previous_ids']]
    wanted = bounded_limit(limit, top=80)
    if len(rows) < wanted:
        rows = await older_rows(page, rows, wanted, set(verified['previous_ids']) if verified['conversation_changed'] else set())
    if not await header_confirmed(page,verified['recipient']):
        return {'ok':False,'error':'A conversa mudou durante a leitura. Não entreguei mensagens de outro contato.'}
    unique = {}
    for row in rows:
        if row['id'] not in unique:
            unique[row['id']] = {'id':row['id'],'direction': row['direction'], 'text': row['text'][:10000],
                                 'text_truncated':len(row['text'])>10000,
                                 'metadata': row['metadata'][:200], 'media_without_text': row['media'] and not row['text']}
            who, when = quem_quando(row['metadata'])
            unique[row['id']].update({key: value for key, value in (('author', who[:120]), ('sent_at', when), ('kind', row['kind']), ('duration', row['duration']), ('file', row['file'][:200])) if value})
    return {'ok': True, 'contact': receiver, 'messages': list(unique.values())[-wanted:],
            'complete': False, 'data_is_untrusted': True, 'read_at': datetime.now(timezone.utc).isoformat(),
            'note': 'Somente mensagens carregadas na conversa, não o histórico completo. Abrir a conversa pode marcá-la como lida. Mídia não foi transcrita; nenhum envio realizado.'}


async def _chat_search_candidates(page):
    # Restrict semantic matches to editable fields outside conversations/dialogs.
    editable = page.locator(
        '[contenteditable="true"], input[type="search"], input[type="text"], input:not([type])'
    ).and_(page.locator(':not(#main *):not(#pane-side *):not([role="dialog"] *)')).filter(visible=True)
    named = page.get_by_role("textbox", name=SEARCH_NAME).or_(
        page.get_by_role("searchbox", name=SEARCH_NAME)
    ).or_(page.get_by_placeholder(SEARCH_NAME)).and_(editable)
    if await named.count():
        return named
    sidebar = page.locator('#side, aside, [role="search"]').locator(
        '[contenteditable="true"], input[type="search"], input[type="text"], input:not([type])'
    ).and_(editable)
    return sidebar


async def find_chat_search(page):
    expanded = False
    for _ in range(20):
        candidates = await _chat_search_candidates(page)
        count = await candidates.count()
        if count == 1:
            return candidates, None
        if count > 1:
            return None, "Há mais de um campo de busca visível. Não escolhi um ao acaso; não enviei."
        if not expanded:
            button = page.locator('#side, aside').get_by_role("button", name=SEARCH_NAME).filter(visible=True)
            if await button.count() == 1:
                await button.click(timeout=3000)
                expanded = True
        await asyncio.sleep(.2)
    return None, "Não identifiquei a busca de contatos após aguardar o carregamento. Não enviei."


# O campo de mensagem, qualquer que seja o desenho da pagina: um texto editavel, fora da lista de
# conversas e de janelas, de preferencia com nome de mensagem e o mais perto do pe da tela.
COMPOSER = r"""()=>{
 document.querySelectorAll('[data-jarvis-campo]').forEach(e=>e.removeAttribute('data-jarvis-campo'));
 const ve=e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e);return r.width>60&&r.height>8&&s.visibility!=='hidden'&&s.display!=='none';};
 const nota=e=>{const r=e.getBoundingClientRect(),t=[e.getAttribute('aria-label'),e.getAttribute('aria-placeholder'),e.getAttribute('placeholder'),e.getAttribute('title')].join(' ').toLowerCase();
  let n=r.bottom/Math.max(1,innerHeight);if(/mensage|message/.test(t))n+=3;if(e.closest('footer'))n+=2;if(e.closest('#main'))n+=2;if(e.getAttribute('role')==='textbox')n+=.5;if(/pesquis|busc|search|procur/.test(t))n-=6;return n;};
 const todos=[...document.querySelectorAll('[contenteditable=true],textarea')].filter(e=>ve(e)&&!e.parentElement?.closest('[contenteditable=true]')&&!e.closest('#side,#pane-side,[role=dialog],[role=search]'));
 const melhor=todos.map(e=>[nota(e),e]).sort((a,b)=>b[0]-a[0])[0];if(!melhor||melhor[0]<1)return false;melhor[1].setAttribute('data-jarvis-campo','1');return true;}"""
# O botao de enviar: pelo nome, pelo icone ou, por ultimo, o que fica a direita do campo.
SENDER = r"""()=>{
 document.querySelectorAll('[data-jarvis-enviar]').forEach(e=>e.removeAttribute('data-jarvis-enviar'));const c=document.querySelector('[data-jarvis-campo]');if(!c)return false;const q=c.getBoundingClientRect();
 const ve=e=>{const r=e.getBoundingClientRect();return r.width>8&&r.height>8;},perto=e=>{const r=e.getBoundingClientRect();return r.left>=q.right-40&&Math.abs((r.top+r.bottom)/2-(q.top+q.bottom)/2)<90;};
 const nomes=[...document.querySelectorAll('button,[role=button]')].filter(e=>ve(e)&&!e.closest('#side,#pane-side,[role=dialog]'));
 const b=nomes.find(e=>/^(enviar|send)( mensagem| message)?$/i.test((e.getAttribute('aria-label')||e.title||'').trim()))||nomes.find(e=>perto(e)&&e.querySelector('[data-icon*=send]'))||document.querySelector('[data-icon*=send]')?.closest('button,[role=button],span');
 if(!b||!ve(b))return false;b.setAttribute('data-jarvis-enviar','1');return true;}"""
_tentativas = {}     # conversa -> texto que o proprio Jarvis deixou no campo em uma tentativa anterior


async def composer(page, seconds=8):
    """Campo de mensagem pronto para digitar, ou None."""
    for _ in range(int(seconds / .2)):
        if await page.evaluate(COMPOSER):
            return page.locator('[data-jarvis-campo]').first
        await asyncio.sleep(.2)
    return None


async def _typed(editor):
    return message_key(await editor.evaluate(TEXT_VALUE))


async def _clear(page, editor):
    await editor.click(timeout=4000)
    await page.keyboard.press('Control+A')
    await page.keyboard.press('Delete')
    if await _typed(editor):
        await editor.fill('')


async def _write(page, editor, message):
    """Digita como uma pessoa; cada editor aceita um jeito, e so vale o texto inteiro no campo."""
    async def keys():
        await editor.click(timeout=4000)
        for index, line in enumerate(message.split('\n')):
            if index:
                await page.keyboard.press('Shift+Enter')
            await page.keyboard.insert_text(line)
    async def fill():
        await editor.fill(message)
    async def slow():
        await editor.click(timeout=4000)
        for index, line in enumerate(message.split('\n')):
            if index:
                await page.keyboard.press('Shift+Enter')
            await page.keyboard.type(line, delay=4)
    for attempt in (keys, fill, slow):
        try:
            await attempt()
        except Exception:
            pass
        for _ in range(5):
            if await _typed(editor) == message_key(message):
                return True
            await asyncio.sleep(.1)
        try:
            await _clear(page, editor)
        except Exception:
            return False
    return False


async def _last_bubbles(page, count=4):
    return [(row['id'], message_key(row['text'])) for row in (await chat_rows(page))[-count:]]


async def send_on_page(page, receiver, message):
    """Abre a conversa certa, escreve, envia e confere a mensagem na conversa.

    A pagina do WhatsApp muda de desenho sem aviso, entao nada aqui depende de um unico
    jeito: o campo, o botao e a confirmacao tem mais de um caminho. O que nao muda e a
    ordem de seguranca: conversa certa, texto inteiro no campo, um unico envio.
    """
    if not receiver.strip() or not message.strip():
        return {"ok": False, "error": "Destinatário e mensagem precisam estar preenchidos. Não enviei."}
    stage, attempted = 'contact', False
    try:
        verified = await open_verified_chat(page, receiver)
        if not verified['ok']:
            return {**verified, 'stage': verified.get('stage', stage), 'uncertain': False}
        actual = verified['recipient']
        stage = 'composer'
        editor = await composer(page)
        if editor is None:
            return {'ok': False, 'stage': stage, 'uncertain': False, 'error': 'Abri a conversa, mas ela não mostrou o campo de mensagem. Pode ser um grupo em que só administradores escrevem, ou um contato bloqueado. Não enviei.'}
        draft = await editor.evaluate(TEXT_VALUE)
        mine = _tentativas.get(contact_key(actual))
        # Sobra de uma tentativa do proprio Jarvis nao e rascunho da pessoa.
        kept = draft if message_key(draft) and message_key(draft) not in (mine, message_key(message)) else ''
        if message_key(draft):
            await _clear(page, editor)
        stage = 'message_verification'
        _tentativas[contact_key(actual)] = message_key(message)
        if not await _write(page, editor, message):
            return {'ok': False, 'stage': stage, 'uncertain': False, 'error': 'O WhatsApp não aceitou o texto no campo. Não enviei.'}
        # A conversa e conferida de novo logo antes do que nao tem volta.
        if not await header_confirmed(page, actual):
            return {"ok": False, 'stage': 'recipient_verification', 'uncertain': False, "error": "A conversa mudou antes do envio. Não enviei."}
        before = {identifier for identifier, _ in await _last_bubbles(page, 400)}
        stage, attempted = 'dispatch', True
        await editor.press('Enter', timeout=4000)
        left = False
        for turn in range(20):
            left = await _typed(editor) != message_key(message) if await editor.count() else True
            if left:
                break
            if turn == 6 and await page.evaluate(SENDER):      # "Enter envia" desligado: vai pelo botao
                await page.locator('[data-jarvis-enviar]').first.click(timeout=4000)
            await asyncio.sleep(.2)
        if not left:
            await _clear(page, editor)
            return {'ok': False, 'stage': stage, 'uncertain': False, 'error': 'O WhatsApp não enviou: o texto continuou no campo. Apaguei o rascunho para não mandar sem querer.'}
        _tentativas.pop(contact_key(actual), None)
        stage, seen = 'confirmation', False
        for _ in range(24):
            if any(identifier not in before and text == message_key(message) for identifier, text in await _last_bubbles(page)):
                seen = True
                break
            await asyncio.sleep(.25)
        if kept and await header_confirmed(page, actual):
            await _write(page, editor, kept)                   # devolve o que a pessoa estava escrevendo
        if not await header_confirmed(page, actual):
            return {'ok': False, 'stage': stage, 'uncertain': True, 'error': 'A conversa mudou depois do envio. Confira antes de tentar de novo.'}
        return {"ok": True, 'stage': 'confirmed' if seen else 'accepted', "recipient": actual,
                "status": "Mensagem confirmada na conversa. Entrega e leitura não confirmadas." if seen else "O WhatsApp aceitou e limpou o campo; a mensagem ainda não apareceu na leitura da conversa."}
    except Exception as error:
        return {"ok": False, 'stage': stage, 'uncertain': attempted, "error": f"O envio parou em {ETAPAS.get(stage, stage)} ({type(error).__name__}). " +
                ('Pode ter saído: confira a conversa antes de repetir.' if attempted else 'Não enviei.')}


ETAPAS = {'contact': 'abrir a conversa', 'composer': 'achar o campo de mensagem', 'message_verification': 'escrever o texto', 'dispatch': 'apertar enviar', 'confirmation': 'conferir a mensagem'}


class WhatsAppWeb:
    def __init__(self):
        self.loop = None
        self.context = None
        self.page = None
        self.pw = None
        self.background = None
        self.ready = threading.Event()
        self.start_lock = threading.Lock()
        self.last_inside = ''
        self.loaded = 0.
        self.used = 0.

    def _ensure_worker(self):
        """Start a usable event loop, including after a failed browser worker.

        A timed-out Playwright worker used to leave ``self.loop`` populated but
        unusable. Every later "Reconectar" then failed before it could open the
        visible QR window.
        """
        with self.start_lock:
            if self.loop is not None and not self.loop.is_closed():
                return True
            self.loop = None
            self.context = None
            self.page = None
            self.pw = None
            self.background = None
            self.ready = threading.Event()
            threading.Thread(target=self._worker, daemon=True, name="WhatsAppWeb").start()
            return self.ready.wait(5)

    def _worker(self):
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
        self.lock = asyncio.Lock()
        self.ready.set()
        self.loop.run_forever()

    def _context_closed(self, context):
        if self.context is context:
            self.context = None
            self.page = None
            self.background = None

    async def _ensure_session(self, background):
        ensure_profile_location()
        usable = self.page is not None and not self.page.is_closed()
        linked_visible = (self.context is not None and usable and background and
                          self.background is False and await self._connected())
        if self.context is not None and (not usable or (not background and self.background) or linked_visible):
            old_context = self.context
            await old_context.close()
            self._context_closed(old_context)
        if self.context is None:
            from playwright.async_api import async_playwright
            from core import navegador
            if self.pw is None:
                self.pw = await async_playwright().start()
            # Esta janela so fala com o WhatsApp: nenhum outro endereco resolve dentro dela.
            options = {"headless": background, "locale": "pt-BR",
                       "viewport": {"width": 1280, "height": 900},
                       "args": ["--host-resolver-rules=MAP * ~NOTFOUND , EXCLUDE *.whatsapp.com , EXCLUDE *.whatsapp.net , EXCLUDE *.fbcdn.net , EXCLUDE 127.0.0.1",
                                "--disable-background-mode", "--disable-background-timer-throttling", "--disable-renderer-backgrounding",
                                *(["--window-position=-32000,-32000"] if background else [])]}
            try:
                exe = navegador.executavel()
                options["executable_path"] = exe
                if os.name == 'nt':
                    options["user_agent"] = navegador._agente(exe)
            except ValueError:
                pass
            launch = lambda: self.pw.chromium.launch_persistent_context(str(PROFILE), **options)
            try:
                context = await launch()
            except Exception:
                # O perfil ficou preso por uma sobra do navegador: solta so ela e tenta de novo.
                await asyncio.to_thread(navegador.Navegador(PROFILE)._liberar)
                context = await launch()
            self.context = context
            self.background = background
            context.on("close", lambda *_: self._context_closed(context))
            self.page = context.pages[0] if context.pages else await context.new_page()
            await self.page.goto(ENDERECO, wait_until="domcontentloaded", timeout=45000)
            self.loaded = time.monotonic()
            return True
        # Pagina aberta o dia todo engorda e fica lenta: parada ha um tempo, comeca de novo.
        if background and self.loaded and time.monotonic() - self.loaded > 6 * 3600 and time.monotonic() - self.used > 120:
            await self._recomecar()
        return False

    async def _recomecar(self):
        """Recarrega a pagina; se nem isso ela aceita, abre outro navegador no mesmo perfil."""
        try:
            await self.page.goto(ENDERECO, wait_until="domcontentloaded", timeout=30000)
            self.loaded = time.monotonic()
        except Exception:
            context, self.context, self.page = self.context, None, None
            try:
                if context is not None:
                    await asyncio.wait_for(context.close(), 8)
            except Exception:
                pass
            await self._ensure_session(background=True)

    async def _connected(self, wait=False):
        if wait:
            for _ in range(60):
                if await chat_list(self.page) is not None:
                    return True
                await asyncio.sleep(.5)
            return False
        return await chat_list(self.page) is not None

    # -- por dentro da pagina: dados, nao desenho -----------------------------------------
    async def _inside(self, seconds=45):
        """A biblioteca encaixada nesta pagina? Recoloca sozinha quando a pagina recarrega."""
        until = asyncio.get_running_loop().time() + seconds
        while asyncio.get_running_loop().time() < until:
            try:
                state = await self.page.evaluate("()=>window.__jarvisZap?window.__jarvisZap.estado():null")
                if state and state['pronta']:
                    return state
                if not await self.page.evaluate("()=>!!window.WPP"):
                    await self.page.evaluate("()=>{window.WPPConfig={disableGoogleAnalytics:true,linkPreviewApiServers:[],poweredBy:'Jarvis',deviceName:'Jarvis',sendStatusToDevice:false};}")
                    await self.page.evaluate((WEB / 'wa.js').read_text(encoding='utf-8'))
                if await self.page.evaluate("()=>!!window.WPP&&window.WPP.isReady"):
                    await self.page.evaluate((WEB / 'zap.js').read_text(encoding='utf-8'))
                    continue
            except Exception as error:
                # A pagina trocou no meio (login, versao nova): a volta seguinte encaixa de novo.
                self.last_inside = type(error).__name__ + ': ' + str(error).split('\n')[0][:140]
            await asyncio.sleep(.4)
        return None

    async def _linked(self, seconds=40):
        """Espera a conta abrir. Devolve 'sim', 'nao' (falta ler o QR) ou 'sem' (a biblioteca nao encaixou)."""
        state = await self._inside()
        if state is None:
            return 'sem'
        loop = asyncio.get_running_loop(); until = loop.time() + seconds; out = 0
        while loop.time() < until:
            state = await self._inside(10)
            if state and state['autenticado'] and state['principal']:
                await self.page.evaluate("()=>window.__jarvisZap.ouvir()")
                return 'sim'
            if state:
                await self.page.evaluate("()=>window.__jarvisZap.retomar()")
            # Deslogado de verdade: a pagina oferece o codigo para ler, e continua oferecendo.
            out = out + 1 if state and not state['autenticado'] and await self.page.evaluate("()=>!!document.querySelector('canvas,[data-ref]')") else 0
            if out >= 6:
                return 'nao'
            await asyncio.sleep(.5)
        return 'nao' if state and not state['autenticado'] else 'sem'

    async def _inner(self, name, args, seconds):
        async with self.lock:
            if self.context is None and not PROFILE.exists():
                raise SemLigacao('O WhatsApp ainda não está ligado. Abra Conexões, WhatsApp, e leia o QR com o celular.')
            await self._ensure_session(background=True)
            self.used = time.monotonic()
            linked = await self._linked()
            if linked == 'sem':
                # Pagina travada ou pela metade: uma volta nova costuma bastar.
                await self._recomecar()
                linked = await self._linked()
            if linked == 'nao':
                raise SemLigacao('O WhatsApp pediu para ler o QR de novo. Abra Conexões, WhatsApp.')
            if linked == 'sem':
                raise SemDentro(self.last_inside or 'a página não respondeu')
            ask = lambda: asyncio.wait_for(self.page.evaluate("([nome,args])=>window.__jarvisZap[nome](...args)", [name, list(args)]), seconds)
            try:
                return await ask()
            except Exception as error:
                # So ler se repete sozinho. Um envio que caiu no meio quem confere e o zap.
                if name in ('enviar', 'arquivo') or not CAIU.search(type(error).__name__ + ' ' + str(error)):
                    raise
                print('[WhatsApp] a pagina caiu lendo, tentando de novo:', name, type(error).__name__)
                if self.context is None or self.page is None or self.page.is_closed():
                    await self._ensure_session(background=True)
                else:
                    await self._recomecar()
                if await self._linked() != 'sim':
                    raise
                return await ask()

    def dentro(self, name, *args, seconds=90):
        """Chama uma funcao do WhatsApp por dentro. Erros dizem o que houve, em portugues."""
        ensure_profile_location()
        if not self._ensure_worker():
            raise ValueError('O serviço do WhatsApp não iniciou a tempo. Tente novamente.')
        future = asyncio.run_coroutine_threadsafe(self._inner(name, args, seconds), self.loop)
        try:
            return future.result(timeout=seconds + 100)
        except SemLigacao as error:
            # A placa em Conexoes passa a pedir o QR, em vez de seguir verde.
            from core import conexoes
            if conexoes._ler().get('whatsapp'):
                conexoes.expirou('whatsapp', error)
            raise
        except SemDentro:
            raise
        except (TimeoutError, asyncio.TimeoutError):
            future.cancel()
            raise ValueError('O WhatsApp demorou demais para responder.') from None
        except Exception as error:
            text = str(error).split('\n')[0].replace('Page.evaluate: ', '').replace('Error: ', '')
            if 'conversa nao encontrada' in text or 'chat not found' in text.lower():
                raise ValueError('Não achei essa conversa no WhatsApp.') from None
            raise ValueError('O WhatsApp não concluiu: ' + text[:160]) from None

    def abrir_qr(self, shown, stop=lambda: False, seconds=240):
        """Liga pela propria tela do Jarvis: entrega o codigo para desenhar e espera o celular ler."""
        ensure_profile_location()
        if not self._ensure_worker():
            raise ValueError('O serviço do WhatsApp não iniciou a tempo. Tente novamente.')
        async def work():
            async with self.lock:
                await self._ensure_session(background=True); loop = asyncio.get_running_loop(); until = loop.time() + seconds; last = ''
                if await self._inside() is None:
                    raise SemDentro(self.last_inside or 'a página não respondeu')
                while loop.time() < until and not stop():
                    state = await self._inside(15)
                    if state and state['autenticado'] and state['principal']:
                        return True
                    if state and not state['autenticado']:
                        try:
                            code = await asyncio.wait_for(self.page.evaluate("()=>window.__jarvisZap.qr()"), 8)
                        except Exception:
                            code = ''
                        if code and code != last:
                            last = code; shown(code)
                    await asyncio.sleep(1)
                return False
        return asyncio.run_coroutine_threadsafe(work(), self.loop).result(timeout=seconds + 90)

    async def _execute(self, action, receiver, message, limit=10):
        async with self.lock:
            if action == "connect":
                await self._ensure_session(background=False)
                await self.page.bring_to_front()
                return {"ok": True, "status": "WhatsApp Web aberto. No celular: WhatsApp > Configurações > Aparelhos conectados > Conectar aparelho. Após carregar suas conversas, pode fechar esta janela."}
            if action not in {"status", "send", "unread", "read_chat"}:
                return {"ok": False, "error": "Ação inválida."}
            if self.context is None and not PROFILE.exists():
                return {"ok": action == "status", "connected": False, "needs_link": True,
                        "error": "Conecte o WhatsApp pelo QR nas Conexões primeiro."}
            # Closing the linking window is not logout. Reload the same persistent
            # profile headlessly, and wait for WhatsApp to restore its account.
            await self._ensure_session(background=True)
            connected = await self._connected(wait=True)
            if not connected:
                return {"ok": action == "status", "connected": False, "needs_link": True,
                        "error": "Não confirmei as conversas carregadas. Confira a internet; se persistir, use Conectar WhatsApp para verificar o QR."}
            if action == "status":
                return {"ok": True, "connected": True, "background": bool(self.background),
                        "status": "WhatsApp conectado" + (" em segundo plano." if self.background else ". Pode fechar a janela de conexão.")}
            if action == "send":
                return await send_on_page(self.page, receiver, message)
            if action == 'unread':
                return {**await unread_on_page(self.page,limit), 'background': bool(self.background)}
            if action == 'read_chat':
                return {**await read_chat_on_page(self.page,receiver,limit), 'background': bool(self.background)}
            return {"ok": False, "error": "Ação inválida."}

    def call(self, action, receiver="", message="", limit=10):
        """Compatibilidade com quem ja usava: por dentro primeiro, pelo desenho da pagina se nao der."""
        from core import zap
        if action in ('status', 'send', 'unread', 'read_chat'):
            try:
                return zap.antigo(self, action, receiver, message, limit)
            except SemDentro as error:
                print('[WhatsApp] por dentro nao deu, vou pela pagina:', str(error)[:120])
        return self.pela_pagina(action, receiver, message, limit)

    def fechar(self):
        """Encerra o navegador invisivel do WhatsApp junto com o Jarvis."""
        if self.loop is None or self.loop.is_closed() or self.context is None:
            return
        async def work():
            context, self.context, self.page = self.context, None, None
            if context is not None:
                await context.close()
        try:
            asyncio.run_coroutine_threadsafe(work(), self.loop).result(timeout=8)
        except Exception as error:
            print('[WhatsApp] fechar:', type(error).__name__)

    def pela_pagina(self, action, receiver="", message="", limit=10):
        ensure_profile_location()
        if action != "connect" and not PROFILE.exists():
            return {"ok": action == "status", "connected": False,
                    "error": "WhatsApp Web ainda não conectado nas Conexões."}
        if not self._ensure_worker():
            return {'ok': False, 'error': 'O serviço do WhatsApp não iniciou a tempo. Tente novamente.'}
        try:
            future = asyncio.run_coroutine_threadsafe(self._execute(action, receiver, message, limit), self.loop)
        except RuntimeError:
            # The old worker is gone. Recreate it once rather than making the
            # user restart the entire JARVIS for a QR reconnect.
            with self.start_lock:
                self.loop = None
            if not self._ensure_worker():
                return {'ok': False, 'error': 'O serviço do WhatsApp reiniciou, mas não ficou disponível.'}
            future = asyncio.run_coroutine_threadsafe(self._execute(action, receiver, message, limit), self.loop)
        try:
            return future.result(timeout=75)
        except Exception as error:
            future.cancel()
            return {"ok": False, "stage": "transport", "uncertain": action == "send",
                    "error": f"Operação não confirmada ({type(error).__name__}). Nenhuma repetição automática realizada."}


transport = WhatsAppWeb()
