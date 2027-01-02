"""Spotify que toca: acha a musica certa e comeca sem roubar a tela.

Tres caminhos, e cada um so vale quando a musica comeca de verdade:
1. pela conta ligada: o aplicativo abre minimizado e recebe a ordem de longe, sem janela;
2. pelo botao de tocar do proprio aplicativo, apertado sem mexer no mouse;
3. no navegador invisivel do Jarvis, quando nao ha aplicativo.
"""
import asyncio
import os
from pathlib import Path
import re
import subprocess
import threading
import time
from urllib.parse import quote
from core.poder import plain

WINDOWS=os.name=='nt'
BASE='https://open.spotify.com'
VERSOES=re.compile(r'\b(?:ao vivo|live|karaoke|cover|remix|instrumental|sped up|slowed|acustic[oa]|acoustic|tribut[eo]|8d|nightcore|playback|versao|version|remaster\w*|demo|edit)\b')
TOCAR=('play','tocar','reproduzir','reproducir','ouvir','escutar');PAUSAR=('pause','pausar','pausa')
_fonte={'onde':''};_lock=threading.Lock()

# O que a pagina mostra, em dados. Os enderecos hoje vem com o idioma: /intl-pt/track/...
PAGINA=r'''(()=>{if(window.__jarvisSpot)return;
const ID=/\/(track|album|artist|playlist|show|episode)\/([A-Za-z0-9]{22})/,limpo=t=>(t||'').replace(/\s+/g,' ').trim();
const nome=e=>limpo(e?.getAttribute?.('aria-label')||e?.innerText||'');
const achaId=e=>{const m=ID.exec(e?.getAttribute('href')||'');return m&&{tipo:m[1],id:m[2]};};
const faixas=()=>[...document.querySelectorAll('[data-testid="tracklist-row"]')].map((row,n)=>{const links=[...row.querySelectorAll('a[href]')],t=links.find(a=>achaId(a)?.tipo==='track'),i=achaId(t);return i&&{n,...i,titulo:limpo(t.innerText),artista:links.filter(a=>achaId(a)?.tipo==='artist').map(a=>limpo(a.innerText)).join(', ')};}).filter(Boolean);
const cartoes=tipo=>{const seen=new Set();return [...document.querySelectorAll('main a[href]')].map(a=>({a,i:achaId(a)})).filter(({i})=>i&&i.tipo===tipo&&!seen.has(i.id)&&seen.add(i.id)).map(({a,i})=>{const box=a.closest('[data-testid*="card"],[data-encore-id="card"],[role=row],li')||a.parentElement;return {...i,titulo:limpo(box?.querySelector('[data-encore-id="cardTitle"],[data-testid*="title" i],[dir=auto]')?.innerText||a.innerText||a.title).split('\n')[0],artista:''};}).filter(x=>x.titulo);};
const minhas=()=>[...document.querySelectorAll('[id^="listrow-title-spotify:"]')].map(e=>{const m=/spotify:(playlist|album|artist|collection)[:]?([A-Za-z0-9:]*)/.exec(e.id);return m&&{tipo:m[1],id:m[2],titulo:limpo(e.innerText),artista:''};}).filter(Boolean);
const barra=()=>document.querySelector('[data-testid="now-playing-bar"],footer')||document,bt=()=>document.querySelector('[data-testid="control-button-playpause"]');
const aperta=e=>{if(!e)return false;for(const t of ['pointerover','pointerdown','mousedown','pointerup','mouseup'])e.dispatchEvent(new PointerEvent(t,{bubbles:true,cancelable:true,composed:true,pointerId:1,isPrimary:true}));e.click();return true;};
const ehPlay=n=>/^(?:play|tocar|reproduzir|reproducir|ouvir)\b/i.test(n),ehPausa=n=>/^(?:pause|pausar|pausa)\b/i.test(n);
window.__jarvisSpot={faixas,cartoes,minhas,
 dentro:()=>!document.querySelector('[data-testid="login-button"]')&&!!document.querySelector('[data-testid="user-widget-link"],[data-testid="user-widget-avatar"],[data-testid="now-playing-bar"]'),
 pronto:()=>!!document.querySelector('[data-testid="tracklist-row"],main a[href*="/playlist/"],main a[href*="/album/"],main a[href*="/artist/"],[data-testid="play-button"]'),
 quebrou:()=>/^(?:reload page|recarregar)/i.test(limpo(document.querySelector('button')?.innerText))&&document.querySelectorAll('button').length<3,
 agora:()=>{const w=document.querySelector('[data-testid="now-playing-widget"]'),b=bt(),t=w&&limpo(w.querySelector('[data-testid="context-item-link"],[data-testid="context-item-info-title"]')?.innerText),a=w&&limpo(w.querySelector('[data-testid="context-item-info-artist"],[data-testid="context-item-info-subtitles"]')?.innerText);
   return {titulo:t||'',artista:a||'',tocando:!!b&&!b.disabled&&ehPausa(nome(b)),posicao:limpo(document.querySelector('[data-testid="playback-position"]')?.innerText)};},
 tocarFaixa:id=>{const row=[...document.querySelectorAll('[data-testid="tracklist-row"]')].find(r=>[...r.querySelectorAll('a[href]')].some(a=>achaId(a)?.id===id));const b=row&&[...row.querySelectorAll('button')].find(x=>ehPlay(nome(x))||ehPausa(nome(x)));if(!b)return 'sem botao';if(ehPausa(nome(b)))return 'ja toca';aperta(b);return 'apertei';},
 tocarPagina:()=>{const all=[...document.querySelectorAll('main [data-testid="play-button"],main [data-testid="action-bar-row"] button')].filter(x=>ehPlay(nome(x))||ehPausa(nome(x)));if(!all.length)return 'sem botao';if(ehPausa(nome(all[0])))return 'ja toca';aperta(all[0]);return 'apertei';},
 comando:q=>{const e=q==='tocar'||q==='pausar'?bt():document.querySelector(`[data-testid="control-button-skip-${q==='proxima'?'forward':'back'}"]`);if(!e||e.disabled)return false;if(q==='tocar'&&ehPausa(nome(e))||q==='pausar'&&ehPlay(nome(e)))return true;return aperta(e);},
 abreAparelhos:()=>{const e=[...barra().querySelectorAll('button')].find(x=>/dispositivo|device/i.test(nome(x)));if(!e)return false;if(e.getAttribute('aria-pressed')!=='true'&&e.getAttribute('data-active')!=='true')aperta(e);return true;},
 aparelhos:()=>{const box=[...document.querySelectorAll('[role=dialog],aside,[data-testid*="device"],[aria-label*="ispositivo"],[aria-label*="evice"]')].filter(x=>x.tagName!=='BUTTON');const rows=new Map();for(const b of box)for(const e of b.querySelectorAll('button,[role=button],li')){const n=nome(e);if(n&&n.length<90&&!/^(?:fechar|close|ajuda|help)/i.test(n))rows.set(n,e);}window.__jarvisAp=rows;return [...rows.keys()];},
 usaAparelho:n=>aperta(window.__jarvisAp?.get(n)),
};})()'''


# -- o que a pessoa pediu ---------------------------------------------------------------
def pedido(said):
    """'minha playlist de treino', 'algo do Djavan', 'o album Clube da Esquina' -> (tipo, nome, minha)."""
    text=' '.join(str(said).split());low=plain(text)
    low=re.sub(r'\b(?:n[oa] spotify|pelo spotify|do spotify|spotify)\b','',low).strip();mine=bool(re.search(r'\b(?:minhas?|meus?)\b',low))
    if re.search(r'\b(?:curtidas?|favoritas?|que (?:eu )?curti)\b',low):return 'curtidas','Músicas Curtidas',True
    # 'Musica de dormir' e um clima; 'musica de Djavan' e uma pessoa.
    if mood:=re.match(r'(?i)^(?:(?:toca|p[oõ]e|bota|coloca)\s+)?(?:(?:uma?s?|as?|algo|alguma)\s+)?(?:m[uú]sicas?|algo)\s+(?:de|para|pra)\s+([a-zà-ú].*)$',re.sub(r'(?i)\s*\b(?:n[oa] )?spotify\b','',text)):return 'playlist',mood[1],mine
    kind='playlist' if re.search(r'\bplaylists?\b',low) else 'album' if re.search(r'\b(?:album|disco)\b',low) else 'artist' if re.search(r'^(?:algo|alguma coisa|uma|umas|qualquer(?: uma)?|as? musicas?|musicas?|o artista|a banda|a cantora|o cantor)(?: musicas?)? (?:d[aeo]s? )?(?=\w)',low) and not re.search(r'^(?:a|uma) musica (?!d[aeo]s? )',low) or re.search(r'^(?:artista|banda|cantora?)\b',low) else 'track'
    name=re.sub(r'(?i)\b(?:n[oa]|pelo|do) spotify\b|\bspotify\b','',text)
    name=re.sub(r'(?i)^\s*(?:(?:toca|tocar|toque|p[oõ]e|bota|coloca)\s+)?(?:(?:a|o|as|os|uma|umas|um|minha|meu|minhas|meus|algo|alguma coisa|qualquer uma|qualquer)\s+)*(?:(?:playlist|[aá]lbum|disco|artista|banda|cantora?|m[uú]sicas?|faixa)\b\s*)?(?:(?:que se chama|chamad[ao])\s+)?'+(r'(?:d[aeo]s?\s+)?' if kind!='track' else ''),'',name).strip(' "“”\'')
    return kind,name or text,mine


def escolher(wanted,rows):
    """A certa, e nao a primeira: confere titulo e artista e foge de cover e ao vivo nao pedidos."""
    from core.parecido import perto
    words=[word for word in plain(wanted).split() if word not in ('de','do','da','dos','das','a','o','com','e','the')];asked=set(VERSOES.findall(plain(wanted)));best=None
    for order,row in enumerate(rows[:12]):
        title,all_=plain(row['titulo']),plain(row['titulo']+' '+row.get('artista',''));have=all_.split();hit=sum(1 if word in have else .8 if any(perto(word,item)>.84 for item in have) else 0 for word in words)/max(1,len(words))
        base=re.split(r'\s[-(\[]|\s(?:feat|ft)\b',row['titulo'])[0];score=hit+(.25 if plain(base) and plain(base) in plain(wanted) else 0)-(.3 if set(VERSOES.findall(title))-asked-{'remaster','remastered','remasterizado'} else 0)-order*.02
        if best is None or score>best[0]:best=(score,hit,row)
    return best[2] if best and (best[1]>=.5 or not words) else None


# -- a conta, no navegador invisivel --------------------------------------------------------
def _usar(work,seconds=45):
    from core.navegador import navegador
    return navegador().usar(work,seconds,propria='spotify')


def conectada():
    from core import conexoes
    return conexoes.ligada('spotify_web')


async def _ir(page,path):
    """Abre e espera a lista aparecer; pagina que quebrou ao carregar ganha uma segunda chance."""
    for turn in range(2):
        try:await page.goto(BASE+path,wait_until='domcontentloaded',timeout=20000)
        except Exception as error:
            if turn:raise ValueError('O Spotify não abriu. Confira a internet.') from None
            print('[Spotify] abrir:',type(error).__name__);continue
        await page.evaluate(PAGINA);until=time.monotonic()+(11 if turn else 9)
        while time.monotonic()<until:
            if await page.evaluate('()=>__jarvisSpot.pronto()'):await asyncio.sleep(.25);return True
            if await page.evaluate('()=>__jarvisSpot.quebrou()'):break
            await asyncio.sleep(.2)
    return False


async def _achar(page,kind,name,mine):
    if kind=='curtidas':await _ir(page,'/collection/tracks');return {'tipo':'collection','id':'tracks','titulo':'Músicas Curtidas','artista':''}
    if mine and kind in ('playlist','album'):
        if not page.url.startswith(BASE):await _ir(page,'/')
        await page.evaluate(PAGINA);found=escolher(name,[row for row in await page.evaluate('()=>__jarvisSpot.minhas()') if row['tipo']==kind])
        if found:return found
    await _ir(page,'/search/'+quote(name,safe='')+({'track':'/tracks','playlist':'/playlists','album':'/albums','artist':'/artists'}[kind]))
    rows=await page.evaluate('()=>__jarvisSpot.faixas()' if kind=='track' else 'k=>__jarvisSpot.cartoes(k)',*([] if kind=='track' else [kind]));found=escolher(name,rows)
    if not found and kind=='track':
        # Pode ser o nome de um artista, ou a pessoa juntou palavras que a aba de musicas nao acha.
        await _ir(page,'/search/'+quote(name,safe=''));found=escolher(name,await page.evaluate('()=>__jarvisSpot.faixas()')) or escolher(name,await page.evaluate("()=>__jarvisSpot.cartoes('artist')"))
    return found or (rows[0] if rows and kind!='track' else None)


def achar(said):
    """{'tipo','id','titulo','artista'} do que a pessoa pediu. Nao precisa de conta."""
    kind,name,mine=pedido(said)
    async def work(page,_):return await _achar(page,kind,name,mine)
    found=_usar(work)
    if not found:raise ValueError(f'Não achei "{name}" no Spotify. Diga o nome da música e o artista.')
    return found


async def _esperar_som(page,before,wanted,seconds=7.):
    """Tocando de verdade: o botao virou pausa e o tempo anda."""
    until=time.monotonic()+seconds;first=None
    while time.monotonic()<until:
        now=await page.evaluate('()=>__jarvisSpot.agora()')
        if now['tocando'] and now['titulo'] and (now['titulo']!=before.get('titulo') or plain(wanted) in plain(now['titulo']) or not before.get('tocando')):
            if first is None:first=now['posicao']
            elif now['posicao']!=first:return now
        await asyncio.sleep(.3)
    return None


async def _aparelho(page,name,seconds):
    """Escolhe este computador na lista de aparelhos da conta."""
    until=time.monotonic()+seconds;mine=plain(name);opened=False
    while time.monotonic()<until:
        if not opened:opened=await page.evaluate('()=>__jarvisSpot.abreAparelhos()')
        if not opened:return False
        rows=await page.evaluate('()=>__jarvisSpot.aparelhos()');hit=next((row for row in rows if mine and mine in plain(row)),None) or next((row for row in rows if re.search(r'este computador|this computer|aplicativo para computador|desktop app',plain(row))),None)
        if hit:await page.evaluate('n=>__jarvisSpot.usaAparelho(n)',hit);await asyncio.sleep(.5);return True
        await asyncio.sleep(.6)
    return False


def _pela_conta(found,app):
    """Manda pela conta ligada. Com aplicativo, ele toca; sem, toca no navegador invisivel."""
    import platform
    async def work(page,_):
        await page.evaluate(PAGINA)
        if not await page.evaluate('()=>__jarvisSpot.dentro()'):return {'fora':True}
        before=await page.evaluate('()=>__jarvisSpot.agora()');there=bool(app) and await _aparelho(page,platform.node(),20. if app=='abrindo' else 5.)
        if app and not there:return {'sem_aparelho':True}
        done=await page.evaluate('id=>__jarvisSpot.tocarFaixa(id)',found['id']) if found['tipo']=='track' else 'sem botao'
        if done=='sem botao':
            await _ir(page,'/collection/tracks' if found['tipo']=='collection' else f"/{found['tipo']}/{found['id']}");done=await page.evaluate('()=>__jarvisSpot.tocarPagina()')
        if done=='sem botao':return None
        now=await _esperar_som(page,before,found['titulo'] if found['tipo']=='track' else '');return now and {**now,'no_app':there}
    return _usar(work,60)


# -- o aplicativo ------------------------------------------------------------------------------
def executavel():
    """O Spotify instalado, do site ou da loja."""
    if not WINDOWS:return ''
    for path in (Path(os.environ.get('APPDATA',''))/'Spotify/Spotify.exe',Path(os.environ.get('LOCALAPPDATA',''))/'Microsoft/WindowsApps/Spotify.exe'):
        try:
            if path.is_file() or os.path.lexists(path):return str(path)
        except OSError:continue
    return ''


def aberto():
    from core.pc import processes
    return bool(processes('spotify'))


def abrir_escondido():
    """Abre minimizado, como ele mesmo faz quando liga com o Windows."""
    path=executavel()
    if not path:return False
    from core.sem_admin import lancar
    lancar([path,'--minimized'],close_fds=True);return True


def janela():
    """A janela principal dele: (alca, titulo). Vale tambem minimizada."""
    if not WINDOWS:return None
    import ctypes
    import psutil
    from ctypes import wintypes
    pids={item.pid for item in psutil.process_iter(['name']) if (item.info['name'] or '').lower()=='spotify.exe'};found=[]
    if not pids:return None
    user=ctypes.windll.user32;prototype=ctypes.WINFUNCTYPE(wintypes.BOOL,wintypes.HWND,wintypes.LPARAM)
    def visit(handle,_):
        pid=wintypes.DWORD();target=wintypes.HWND(handle);user.GetWindowThreadProcessId(target,ctypes.byref(pid));size=user.GetWindowTextLengthW(target)
        if pid.value in pids and size and user.IsWindowVisible(target) and not user.GetWindow(target,4):text=ctypes.create_unicode_buffer(size+1);user.GetWindowTextW(target,text,size+1);found.append((handle,text.value))
        return True
    user.EnumWindows(prototype(visit),0);return next((row for row in found if ' - ' in row[1]),found[0] if found else None)


def pronto(seconds=20.):
    """Acabou de ser aberto: espera a janela dele existir antes de mandar tocar."""
    until=time.monotonic()+seconds
    while time.monotonic()<until:
        if janela():return True
        time.sleep(.3)
    return False


def impedimento():
    """O que a propria janela dele diz que esta atrapalhando."""
    row=janela()
    if not row:return 'O Spotify não chegou a abrir. Ele pode estar se atualizando.'
    try:
        from core import olhos
        words=' | '.join(plain(item.name) for item in olhos.read_window(row[0]) if item.name)
    except Exception as error:print('[Spotify] janela:',type(error).__name__);return ''
    if re.search(r'\b(?:log in|entrar|iniciar sessao|inscrever se|inscreva se|sign up)\b',words) and not re.search(r'\b(?:sua biblioteca|your library)\b',words):return 'O Spotify abriu pedindo para entrar na conta.'
    if re.search(r'\b(?:sem conexao|offline|no internet)\b',words):return 'O Spotify abriu, mas está sem internet.'
    if re.search(r'\b(?:atualizando|updating|instalando)\b',words):return 'O Spotify está se atualizando.'
    return ''


def continuar():
    """'Poe a musica', sem nome, com ele fechado: abre por tras e segue de onde parou."""
    if aberto() and janela():return None
    if not abrir_escondido() or not pronto():return None
    until=time.monotonic()+9
    while time.monotonic()<until:
        if now:=titulo():return _tocou(now,'app')
        comando_app('tocar');time.sleep(1.6)
    return None


def titulo():
    """'Artista - Musica' quando toca; None parado ou fechado."""
    row=janela();return row[1] if row and ' - ' in row[1] else None


def comando_app(action):
    """Ordem so para ele, sem foco e sem mexer em outro tocador."""
    row=janela()
    if not row:return False
    import ctypes
    from ctypes import wintypes
    code={'tocar':14,'pausar':14,'proxima':11,'anterior':12}[action];ctypes.windll.user32.PostMessageW(wintypes.HWND(row[0]),0x0319,wintypes.WPARAM(row[0]),wintypes.LPARAM(code<<16));return True


def _nota_botao(found):
    """Qual botao da janela comeca esta musica. A barra de baixo so retoma a anterior."""
    name=plain(found['titulo'])
    def score(item,window):
        text=plain(item.name);verb=next((word for word in TOCAR if text==word or text.startswith(word+' ')),None)
        if item.kind!='botão' or not verb or item.rect[1]>window[3]-120:return 0
        size=min(1.,item.area/3000);return 3+size if name and name in text else 2+size if text==verb else 0
    return score


def _pelo_app(found,seconds=14.):
    """Abre a pagina da musica nele e aperta o play da pagina, sem mouse. Depois ele volta para onde estava."""
    if not WINDOWS:return None
    import ctypes
    from ctypes import wintypes
    from core import maos,olhos
    user=ctypes.windll.user32;user.GetForegroundWindow.restype=wintypes.HWND;was=user.GetForegroundWindow();row=janela();hidden=row is None or bool(user.IsIconic(wintypes.HWND(row[0])));before=titulo();address='spotify:collection' if found['tipo']=='collection' else f"spotify:{found['tipo']}:{found['id']}"
    os.startfile(address);until=time.monotonic()+seconds;pressed=False;now=None
    while time.monotonic()<until:
        time.sleep(.35);now=titulo()
        if now and now!=before:break
        row=janela()
        if row and not pressed:pressed=olhos.acionar(row[0],_nota_botao(found))
    if hidden and (row:=janela()):user.ShowWindow(wintypes.HWND(row[0]),7)
    if was and was!=(row[0] if row else None):
        try:maos.front(was)
        except Exception:pass
    return now if now and (now!=before or plain(found['titulo']) in plain(now)) else None


# -- o que a conversa usa -------------------------------------------------------------------------
def tocar(said):
    """Toca e prova. Devolve {'tocando','conferido','onde'} ou conta ate onde chegou."""
    with _lock:
        here=executavel();running=bool(here) and aberto();fechado=bool(here) and not running
        if fechado:
            try:abrir_escondido()
            except OSError as error:print('[Spotify] abrir:',type(error).__name__);here=''
        found=achar(said);label=found['titulo']+(' - '+found['artista'] if found.get('artista') else '');current=titulo()
        if found['tipo']=='track' and current and plain(found['titulo']) in plain(current) and plain(found['artista'].split(',')[0]) in plain(current):_fonte['onde']='app';return {'tocando':current,'conferido':True,'ja_estava':True}
        outside=False;extra={'resolvi':'o Spotify estava fechado; abri por trás, sem tirar você do que está fazendo'} if fechado else {}
        if fechado and here:pronto()
        if conectada():
            try:
                out=_pela_conta(found,'aberto' if running else 'abrindo' if here else '')
                if out and out.get('fora'):
                    from core import conexoes
                    outside=True;conexoes.expirou('spotify_web',ValueError('O Spotify pediu para entrar de novo.'))
                elif out and out.get('titulo'):return {**_tocou(out['titulo']+(' - '+out['artista'] if out['artista'] else ''),'app' if out['no_app'] else 'navegador'),**extra}
            except ValueError as error:print('[Spotify] conta:',str(error)[:120])
        if here:
            now=_pelo_app(found,30. if fechado else 14.)
            if now:return {**_tocou(now,'app'),**extra}
            # Sem jeito no aplicativo: o navegador invisivel ainda pode tocar.
        if conectada() and not outside:
            try:
                out=_pela_conta(found,'')
                if out and out.get('titulo'):return _tocou(out['titulo']+(' - '+out['artista'] if out['artista'] else ''),'navegador')
            except ValueError as error:print('[Spotify] navegador:',str(error)[:120])
        from core import erros
        erros.anotar('Spotify',f"não começou: app={'sim' if here else 'não'} conta={'sim' if conectada() else 'não'}")
        if outside:raise ValueError('A sessão do Spotify terminou. Abra Conexões, Spotify, e toque em Entrar; depois peça de novo.')
        if not here and not conectada():raise ValueError('Para eu tocar, ligue o Spotify em Conexões: é um clique. Sem o aplicativo, toco escondido por aqui mesmo.')
        why=impedimento() if here else ''
        return {'ok':False,'achei':label,'error':f'Achei "{label}", mas ela não começou.','motivo':why or 'O Spotify está aberto e não aceitou a ordem de tocar.','ja_tentei':['pela conta ligada' if conectada() else 'pelo botão do aplicativo','pelo navegador do Jarvis'] if here else ['pelo navegador do Jarvis'],
            'proximo_passo':'Abra o Spotify na frente com programas e peça para a pessoa entrar na conta; depois toque de novo sozinho.' if 'conta' in why else 'Use olhar na janela do Spotify para ver o que está escrito e resolva; se não der, ofereça tocar pelo YouTube.'}


def _tocou(text,where):
    from core.navegador import navegador
    _fonte['onde']=where;navegador().segurar('spotify',where=='navegador');return {'tocando':text,'conferido':True,'onde':'no aplicativo, em segundo plano' if where=='app' else 'em segundo plano, aqui no Jarvis'}


def no_navegador():
    """A musica sai do navegador invisivel?"""
    return _fonte['onde']=='navegador'


def comando_navegador(action):
    async def work(page,_):
        await page.evaluate(PAGINA)
        if not await page.evaluate('q=>__jarvisSpot.comando(q)',action):return None
        await asyncio.sleep(.7);return await page.evaluate('()=>__jarvisSpot.agora()')
    return _usar(work,15)


def agora_navegador():
    async def work(page,_):await page.evaluate(PAGINA);return await page.evaluate('()=>__jarvisSpot.agora()')
    try:now=_usar(work,8)
    except ValueError:return None
    return now if now and now['tocando'] else None
