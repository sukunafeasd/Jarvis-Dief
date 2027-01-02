"""O navegador do Jarvis: a pessoa entra uma vez em cada site, ele usa em segundo plano.

Um perfil so dele, separado do navegador do dia a dia e guardado por conta. Para entrar, abre
uma janela comum do Edge ou do Chrome, sem automacao, e percebe sozinho quando o login
terminou. Depois trabalha invisivel, no mesmo perfil, sem tocar no mouse. Senhas sao
digitadas no proprio site; aqui nao passam.
"""
import asyncio
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path
from urllib.parse import quote_plus,urlsplit
from core.local_data import ROOT
from core.poder import Confirm,plain

PERFIL=ROOT/'navegador'
WINDOWS=os.name=='nt'
AGENTE='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/{v}.0.0.0 Safari/537.36'


def _agente(exe):
    """O mesmo nome que a janela de login usou: sessao que muda de navegador e sessao suspeita."""
    return AGENTE.format(v=_versao(exe))+(f' Edg/{_versao(exe)}.0.0.0' if 'msedge' in str(exe).casefold() else '')


# site: (nome, endereco para entrar, dominio dos cookies, cookies que so existem com login)
SITES={
    'google':('Google','https://accounts.google.com/ServiceLogin?continue=https%3A%2F%2Fmyaccount.google.com%2F&hl=pt-BR','google.com',('SAPISID','SID')),
    'instagram':('Instagram','https://www.instagram.com/accounts/login/','instagram.com',('sessionid',)),
    'facebook':('Facebook e Messenger','https://www.facebook.com/login','facebook.com',('c_user','xs')),
    'x':('X (Twitter)','https://x.com/i/flow/login','x.com',('auth_token',)),
    'linkedin':('LinkedIn','https://www.linkedin.com/login/pt','linkedin.com',('li_at',)),
    'tiktok':('TikTok','https://www.tiktok.com/login','tiktok.com',('sessionid',)),
    'reddit':('Reddit','https://www.reddit.com/login','reddit.com',('reddit_session',)),
    'pinterest':('Pinterest','https://br.pinterest.com/login/','pinterest.com',('_auth',)),
    'discord_web':('Discord','https://discord.com/login','discord.com',()),
    'telegram_web':('Telegram','https://web.telegram.org/k/','telegram.org',()),
    'spotify_web':('Spotify','https://accounts.spotify.com/pt-BR/login?continue=https%3A%2F%2Fopen.spotify.com%2F','spotify.com',('sp_dc',)),
    'netflix':('Netflix','https://www.netflix.com/br/login','netflix.com',('SecureNetflixId',)),
    'twitch':('Twitch','https://www.twitch.tv/login','twitch.tv',('auth-token',)),
    'amazon':('Amazon','https://www.amazon.com.br/gp/sign-in.html','amazon.com.br',('at-acbbr','sess-at-acbbr')),
    'mercadolivre':('Mercado Livre','https://www.mercadolivre.com.br/login','mercadolivre.com.br',('ssid','orguserid')),
    'ifood':('iFood','https://www.ifood.com.br/entrar','ifood.com.br',()),
    'outlook_web':('Outlook e Hotmail','https://outlook.live.com/mail/0/?prompt=select_account','live.com',('RPSSecAuth','MSPAuth')),
    'notion_web':('Notion','https://www.notion.so/login','notion.so',('token_v2',)),
    'trello':('Trello','https://trello.com/login','trello.com',('cloud.session.token','token')),
    'canva':('Canva','https://www.canva.com/pt_br/login/','canva.com',('CAZ',)),
    'chatgpt':('ChatGPT','https://chatgpt.com/auth/login','chatgpt.com',('__Secure-next-auth.session-token','__Secure-next-auth.session-token.0')),
    'github_web':('GitHub','https://github.com/login','github.com',('user_session',)),
}
# Como as pessoas chamam -> endereco para ir direto.
ATALHOS={'gmail':'https://mail.google.com/mail/u/0/','agenda google':'https://calendar.google.com/calendar/u/0/r','google agenda':'https://calendar.google.com/calendar/u/0/r','drive':'https://drive.google.com/drive/u/0/my-drive','google drive':'https://drive.google.com/drive/u/0/my-drive','google fotos':'https://photos.google.com/','keep':'https://keep.google.com/','google keep':'https://keep.google.com/','google tarefas':'https://tasks.google.com/','google maps':'https://www.google.com.br/maps','youtube':'https://www.youtube.com/','direct do instagram':'https://www.instagram.com/direct/inbox/','messenger':'https://www.messenger.com/','meus pedidos do mercado livre':'https://myaccount.mercadolivre.com.br/my_purchases/list','meus pedidos da amazon':'https://www.amazon.com.br/gp/css/order-history','pedidos da amazon':'https://www.amazon.com.br/gp/css/order-history',
    'mensagens do instagram':'https://www.instagram.com/direct/inbox/','direct':'https://www.instagram.com/direct/inbox/','notificacoes do instagram':'https://www.instagram.com/accounts/activity/','notificacoes do x':'https://x.com/notifications','mensagens do x':'https://x.com/messages','mensagens do linkedin':'https://www.linkedin.com/messaging/','vagas do linkedin':'https://www.linkedin.com/jobs/','notificacoes do linkedin':'https://www.linkedin.com/notifications/',
    'mensagens do facebook':'https://www.messenger.com/','marketplace':'https://www.facebook.com/marketplace/','pedidos do mercado livre':'https://myaccount.mercadolivre.com.br/my_purchases/list','compras do mercado livre':'https://myaccount.mercadolivre.com.br/my_purchases/list','pedidos do ifood':'https://www.ifood.com.br/pedidos','pedidos ifood':'https://www.ifood.com.br/pedidos','canais seguidos da twitch':'https://www.twitch.tv/directory/following','twitch ao vivo':'https://www.twitch.tv/directory/following/live','quadros do trello':'https://trello.com/','meus designs do canva':'https://www.canva.com/projects','minha lista da netflix':'https://www.netflix.com/browse/my-list','mensagens do reddit':'https://www.reddit.com/message/inbox/'}


class SemNavegador(ValueError):pass


# So o Spotify pode fazer som: as outras paginas do navegador invisivel ficam mudas.
CALADO=r'''(()=>{if(/(^|\.)spotify\.com$/.test(location.hostname))return;const p=HTMLMediaElement.prototype.play;HTMLMediaElement.prototype.play=function(){this.muted=true;return p.apply(this,arguments);};document.addEventListener('play',e=>{if(e.target instanceof HTMLMediaElement)e.target.muted=true;},true);const C=window.AudioContext;if(C){const r=C.prototype.resume;window.AudioContext=class extends C{constructor(...a){super(...a);this.suspend();}};C.prototype.resume=function(){return Promise.resolve();};}})()'''


def executavel():
    """Edge vem com o Windows; Chrome e Brave tambem servem."""
    if other:=os.environ.get('DIEF_NAVEGADOR'):return other
    if WINDOWS:
        roots=[os.environ.get(name) for name in ('ProgramFiles(x86)','ProgramFiles','LOCALAPPDATA')]
        for part in (r'Microsoft\Edge\Application\msedge.exe',r'Google\Chrome\Application\chrome.exe',r'BraveSoftware\Brave-Browser\Application\brave.exe'):
            for root in roots:
                if root and (path:=Path(root)/part).is_file():return str(path)
    else:
        for name in ('microsoft-edge','google-chrome','chromium','chromium-browser'):
            if found:=shutil.which(name):return found
    raise SemNavegador('Não achei o Edge nem o Chrome neste computador.')


def _versao(path):
    """Numero principal, pela pasta da versao ao lado do executavel."""
    try:return max(int(item.name.split('.')[0]) for item in Path(path).parent.iterdir() if re.fullmatch(r'\d+\.\d+\.\d+\.\d+',item.name))
    except (ValueError,OSError):return 140


def endereco(said):
    """'instagram', 'globo.com', 'gmail' ou um link completo."""
    text=str(said or '').strip();key=plain(text)
    if re.match(r'https?://',text,re.I):return text
    if key in ATALHOS:return ATALHOS[key]
    for name,(title,url,domain,_) in SITES.items():
        if key in (name.replace('_web',''),plain(title),*plain(title).split(' e ')):return 'https://'+('www.' if domain.count('.')==1 and name not in ('x','telegram_web','discord_web') else '')+('web.telegram.org/k/' if name=='telegram_web' else 'discord.com/channels/@me' if name=='discord_web' else 'outlook.live.com/mail/0/' if name=='outlook_web' else domain+'/')
    if re.fullmatch(r'[\w.-]+\.[a-z]{2,}(?:[/:?#]\S*)?',text,re.I):return 'https://'+text
    return 'https://www.google.com/search?hl=pt-BR&q='+quote_plus(text)


ELEMENTOS=r'''()=>{
 const vis=e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e);return r.width>3&&r.height>3&&s.visibility!=='hidden'&&s.display!=='none'&&s.opacity!=='0';};
 const nome=e=>{const ids=(e.getAttribute('aria-labelledby')||'').split(/\s+/).map(i=>document.getElementById(i)?.innerText||'').join(' ');const rot=e.labels?.[0]?.innerText||'';return (e.getAttribute('aria-label')||ids.trim()||rot||e.getAttribute('placeholder')||e.innerText||e.getAttribute('title')||e.querySelector('img[alt]')?.alt||e.getAttribute('alt')||e.value&&e.type!=='password'&&e.type==='submit'&&e.value||e.name||'').replace(/\s+/g,' ').trim().slice(0,90);};
 document.querySelectorAll('[data-jv]').forEach(e=>e.removeAttribute('data-jv'));const out=[];let n=0;const vistos=new Set();
 const todos=[...document.querySelectorAll('a[href],button,input:not([type=hidden]),textarea,select,[role=button],[role=link],[role=tab],[role=menuitem],[role=option],[role=checkbox],[role=textbox],[role=searchbox],[role=combobox],[contenteditable=true],summary')];
 const dialogo=[...document.querySelectorAll('[role=dialog],dialog[open]')].filter(vis).pop();
 for(const e of todos){if(!vis(e)||e.disabled||e.closest('[aria-hidden=true]')&&!e.closest('[role=dialog]'))continue;const t=e.tagName.toLowerCase(),papel=e.getAttribute('role')||'';const campo=t==='input'&&!['submit','button','checkbox','radio','image','reset','file'].includes(e.type)||t==='textarea'||e.isContentEditable||papel==='textbox'||papel==='searchbox';const r=e.getBoundingClientRect();const nm=nome(e);if(!nm&&!campo)continue;const tipo=campo?'campo':t==='select'||papel==='combobox'?'lista':e.type==='checkbox'||papel==='checkbox'||e.type==='radio'?'marcar':t==='a'||papel==='link'?'link':'botão';const k=tipo+nm+(t==='a'?e.href:'');if(tipo==='link'&&vistos.has(k))continue;vistos.add(k);
  n++;e.setAttribute('data-jv',n);out.push({n,tipo,nome:nm,...(campo&&e.type==='password'?{senha:true}:{}),...(campo&&e.value&&e.type!=='password'?{valor:String(e.value).slice(0,80)}:{}),...(tipo==='marcar'?{ligado:e.checked??e.getAttribute('aria-checked')==='true'}:{}),visivel:r.top<innerHeight&&r.bottom>0,frente:!!dialogo&&dialogo.contains(e)});}
 return out;}'''
TEXTO=r'''()=>{const alvo=[...document.querySelectorAll('[role=dialog],dialog[open]')].pop()||document.querySelector('main,[role=main],article')||document.body;const sel=alvo&&alvo.innerText&&alvo.innerText.trim().length>200?alvo:document.body;return (sel?.innerText||'').replace(/[ \t\u00a0]+/g,' ').replace(/\n\s*\n+/g,'\n').trim();}'''


class Navegador:
    """Uma linha propria com o navegador invisivel; fecha sozinha quando ninguem usa."""
    def __init__(self,perfil=None):
        self.perfil=Path(perfil or PERFIL);self.loop=None;self.context=None;self.page=None;self.pw=None;self.used=0.;self._start=threading.Lock();self._login=None;self._dialogs=[];self._vistas={};self._recem={};self.ultima='';self.passos=[];self._proprias={};self._travas={};self._criando=False;self._presas=set()

    # -- linha propria ------------------------------------------------------------
    def _run(self,work,timeout=60,linha=''):
        with self._start:
            if self.loop is None or self.loop.is_closed():
                ready=threading.Event()
                def spin():
                    self.loop=asyncio.new_event_loop();asyncio.set_event_loop(self.loop);self._travas={};self._abrindo=asyncio.Lock();self.loop.call_soon(ready.set);self.loop.run_forever()
                threading.Thread(target=spin,daemon=True,name='NavegadorJarvis').start()
                if not ready.wait(5):raise ValueError('O navegador do Jarvis não iniciou.')
        async def guarded():
            # Cada pagina propria tem a sua fila: ler uma rede nao espera a outra.
            async with self._travas.setdefault(linha,asyncio.Lock()):
                self.used=time.monotonic()
                try:return await work()
                finally:self.used=time.monotonic()
        future=asyncio.run_coroutine_threadsafe(guarded(),self.loop)
        try:return future.result(timeout)
        except (ValueError,Confirm):raise
        except (TimeoutError,asyncio.TimeoutError):future.cancel();raise ValueError('A página demorou demais para responder.') from None
        except Exception as error:
            text=str(error).split('\n')[0]
            if 'Executable doesn' in text or 'ENOENT' in text:raise SemNavegador('O navegador não abriu neste computador.') from None
            if 'net::' in text:raise ValueError('Não consegui abrir esse endereço ('+(re.search(r'net::(\w+)',text) or ['',''])[1].replace('ERR_','').replace('_',' ').lower()+').') from None
            raise ValueError('O navegador não concluiu: '+text[:160]) from None

    async def _open(self):
        async with self._abrindo:return await self._abre()

    async def _abre(self):
        """Invisivel, no mesmo perfil do login."""
        if self.context is not None:
            try:
                if self.page is None or self.page.is_closed():self.page=await self.context.new_page()
                return self.context
            except Exception:await self._close()
        if self._login is not None:raise ValueError('A janela de login está aberta. Termine de entrar primeiro.')
        from playwright.async_api import async_playwright
        exe=executavel();self.perfil.mkdir(parents=True,exist_ok=True);self.pw=self.pw or await async_playwright().start()
        launch=lambda:self.pw.chromium.launch_persistent_context(str(self.perfil),executable_path=exe,headless=True,locale='pt-BR',viewport={'width':1280,'height':900},user_agent=_agente(exe) if WINDOWS else None,ignore_default_args=['--enable-automation','--mute-audio'],args=['--headless=new','--do-not-de-elevate','--disable-blink-features=AutomationControlled','--window-position=-32000,-32000',*(['--no-sandbox'] if not WINDOWS else [])],accept_downloads=True)
        try:self.context=await launch()
        except Exception:
            # Perfil preso por uma sobra do navegador: solta e tenta uma vez.
            await asyncio.to_thread(self._liberar);self.context=await launch()
        self.context.on('close',lambda *_:self._forget());self.context.set_default_timeout(12000);self.page=self.context.pages[0] if self.context.pages else await self.context.new_page();self.context.on('page',self._adopt);self._watch(self.page);await self.context.add_init_script(CALADO)
        await self._trazer()
        self.loop.call_later(60,self._rest);return self.context

    def _watch(self,page):
        async def answer(dialog):
            self._dialogs.append(dialog.message[:300])
            try:await dialog.dismiss()
            except Exception:pass
        page.on('dialog',lambda dialog:asyncio.ensure_future(answer(dialog)))

    def _adopt(self,page):
        if not self._criando:self.page=page
        self._watch(page)
    def _forget(self):self.context=None;self.page=None;self._proprias.clear();self._presas.clear()

    async def _propria(self,name):
        """Uma pagina so deste servico: ninguem navega por cima dela."""
        await self._open();kept=self._proprias.get(name)
        if kept is None or kept.is_closed():
            # Pagina parada pesa: das que ninguem usa agora, ficam as tres mais recentes.
            for old in list(self._proprias)[:-2]:
                if old in self._presas or (lock:=self._travas.get(old)) and lock.locked():continue
                page=self._proprias.pop(old)
                try:await page.close()
                except Exception:pass
            self._criando=True
            try:kept=await self.context.new_page()
            finally:self._criando=False
        self._proprias.pop(name,None);self._proprias[name]=kept;return kept

    def soltar(self,name):
        """Joga fora a pagina deste servico; a proxima vez comeca limpa."""
        async def work():
            page=self._proprias.pop(name,None)
            if page is not None:
                try:await page.close()
                except Exception:pass
        if self.loop and self.context is not None:self._run(work,15,name)

    def livre(self):
        """Ninguem usando agora?"""
        return not self._presas and not any(lock.locked() for lock in self._travas.values())

    def segurar(self,name,on=True):
        """Quem esta tocando musica nao pode ser fechado por falta de uso."""
        (self._presas.add if on else self._presas.discard)(name)

    def _rest(self):
        if self.context is None:return
        from core import ajustes
        if not self._presas and time.monotonic()-self.used>int(ajustes.valor('descanso'))*60:asyncio.ensure_future(self._close())
        else:self.loop.call_later(60,self._rest)

    async def _close(self):
        context,self.context,self.page=self.context,None,None
        if context is not None:
            try:await context.close()
            except Exception:pass

    def fechar(self):
        if self.loop and self.context is not None:self._run(self._close,15)

    # -- entrar em um site ------------------------------------------------------------
    def entrar(self,site,avisar=lambda state,text:None,url='',segundos=600,trocar=False):
        """Abre a janela de login, espera a pessoa e prova que a conta abriu.

        Devolve um resumo ({'conta','partes','passos'}) quando entrou, ou None. `trocar`
        esquece a conta atual deste site so dentro da janela; se a pessoa desistir, ela volta.
        """
        from core import login_vivo
        name,address,domain,_=SITES.get(site,(site,url,'',()));address=url or address
        if self._login is not None:raise ValueError('Já há uma janela de login aberta. Termine ou feche aquela.')
        try:self.fechar()
        except ValueError:pass
        exe=executavel();self.perfil.mkdir(parents=True,exist_ok=True);self._liberar();process,port=self._janela(exe,address);old=[]
        avisar('esperando','Entre na sua conta na janela que abriu. Eu percebo sozinho quando terminar.')
        try:
            until=time.monotonic()+segundos;entered=False;seen=0;again=False;silent=0
            while time.monotonic()<until:
                time.sleep(.8 if seen else .4)
                if trocar and not seen and _porta(port):old=self._esquecer_na_janela(port,domain,address);trocar=False;seen=1;continue
                state=self._olhar_login(port,site)
                if state is None:
                    closed=process.poll() is not None
                    if closed and not seen and not again:
                        # Uma sobra do navegador segurava o perfil: o pedido foi para ela e a janela nova saiu.
                        again=True;self._liberar();process,port=self._janela(exe,address);continue
                    # Computador ocupado demora a responder; so tres silencios seguidos valem como janela fechada.
                    silent=silent+1 if seen and not _porta(port) else 0
                    if closed or silent>=3:break
                    continue
                seen+=1;silent=0
                if state:entered=True;avisar('entrou','Entrei. Abrindo sua conta para conferir…' if site in login_vivo.PROVAS else 'Entrei. Fechando a janela…');break
            if entered:
                found=login_vivo.provar(port,site,name,domain,avisar);rows=found.pop('cookies')
                if rows:self._recem[site]=rows
                self.passos=found['passos'];return found
            if old and _porta(port):self._devolver(port,old)
            self._encerrar(process,port);self._login=None
            if old:self._recem[site]=old
            return {'conta':'','partes':{},'passos':['fechada pela pessoa, sessão já existia']} if not old and self.conectado(site) else None
        finally:
            if self._login is not None:self._encerrar(process,port);self._login=None

    def _janela(self,exe,address):
        with socket.socket() as probe:probe.bind(('127.0.0.1',0));port=probe.getsockname()[1]
        # Janela comum, sem marcas de automacao: e o que o Google aceita para login.
        # Sem modo de segundo plano: o Edge ficava vivo depois de fechar, segurando o perfil.
        self._login=subprocess.Popen([exe,f'--user-data-dir={self.perfil}',f'--remote-debugging-port={port}','--no-first-run','--do-not-de-elevate','--no-default-browser-check','--no-service-autorun','--disable-background-mode','--disable-sync','--disable-features=msImplicitSignin,msEdgeWelcomePage','--lang=pt-BR','--window-size=520,760','--hide-crash-restore-bubble',*([] if WINDOWS else ['--no-sandbox',*(['--headless=new'] if os.environ.get('DIEF_NAVEGADOR_INVISIVEL') else [])]),'--app='+address],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        return self._login,port

    def _liberar(self):
        """Encerra sobras de navegador presas a este perfil, e so a ele."""
        try:import psutil
        except ImportError:return
        flag=f'--user-data-dir={self.perfil}'.casefold();mine=[]
        for item in psutil.process_iter(['cmdline']):
            try:
                if any(str(part).strip('"').casefold()==flag for part in item.info['cmdline'] or ()):item.terminate();mine.append(item)
            except (psutil.Error,OSError):continue
        if mine:
            _,alive=psutil.wait_procs(mine,4)
            for item in alive:
                try:item.kill()
                except (psutil.Error,OSError):pass

    def _esquecer_na_janela(self,port,domain,address):
        """Para trocar de conta: guarda a sessao atual na memoria e tira da janela."""
        from core import login_vivo
        tab=None
        try:
            tab=login_vivo.Aba(login_vivo._paginas(port)[0]['webSocketDebuggerUrl']);rows=[item for item in tab.pedir('Storage.getCookies')['cookies'] if item['domain'].lstrip('.').endswith(domain)]
            for item in rows:tab.pedir('Network.deleteCookies',{'name':item['name'],'domain':item['domain'],'path':item['path']})
            tab.pedir('Page.navigate',{'url':address});return [{key:item[key] for key in login_vivo.CHAVES if key in item} for item in rows]
        except Exception as error:print('[Navegador] troca de conta:',type(error).__name__);return []
        finally:
            if tab:tab.fechar()

    def _devolver(self,port,rows):
        from core import login_vivo
        try:tab=login_vivo.Aba(login_vivo._versao(port));tab.pedir('Storage.setCookies',{'cookies':rows});tab.fechar()
        except Exception as error:print('[Navegador] devolver sessao:',type(error).__name__)

    def _olhar_login(self,port,site):
        """True: entrou. False: ainda nao. None: a janela nao respondeu."""
        from urllib.request import urlopen
        try:pages=[item for item in json.loads(urlopen(f'http://127.0.0.1:{port}/json/list',timeout=2).read()) if item.get('type')=='page']
        except (OSError,ValueError):return None
        if not pages:return None
        if site not in SITES:return False   # site fora do catalogo: quem diz que terminou e a pessoa, fechando a janela
        _,_,domain,names=SITES.get(site,('','','',()))
        try:cookies=_cdp(pages[0]['webSocketDebuggerUrl'],'Storage.getCookies')['cookies']
        except Exception:return None
        return _dentro(site,domain,names,cookies,[item.get('url','') for item in pages])

    def _encerrar(self,process,port):
        """Fecha pela propria porta, para o navegador gravar a sessao antes de sair."""
        from urllib.request import urlopen
        try:_cdp(json.loads(urlopen(f'http://127.0.0.1:{port}/json/version',timeout=2).read())['webSocketDebuggerUrl'],'Browser.close')
        except Exception:pass
        for _ in range(40):
            if not _porta(port) and process.poll() is not None:return
            time.sleep(.15)
        try:process.terminate()
        except OSError:pass

    def cancelar(self):
        if self._login is not None:
            try:self._login.terminate()
            except OSError:pass

    def cookies(self,domain=''):
        async def work():
            await self._open();return [item for item in await self.context.cookies() if not domain or item['domain'].lstrip('.').endswith(domain)]
        return self._run(work)

    def conectado(self,site,process=None,port=None):
        """A sessao guardada ainda existe? Le so os nomes dos cookies."""
        if process is not None:self._encerrar(process,port);self._login=None
        if not self.perfil.is_dir():return False
        _,_,domain,names=SITES.get(site,('','',site,()))
        return bool(_dentro(site,domain,names,self.cookies(domain),[]))

    def sair(self,site):
        """Esquece so este site."""
        _,_,domain,_=SITES.get(site,('','',site,()))
        async def work():
            await self._open()
            for item in await self.context.cookies():
                if item['domain'].lstrip('.').endswith(domain):await self.context.clear_cookies(domain=item['domain'])
        self._run(work)
        path=self._sessao(site)
        if path.is_file():
            from core import cofre
            cofre.write(path,b'{}');self._vistas[site]=path.stat().st_mtime_ns

    # -- levar a sessao para outro computador --------------------------------------------
    def _sessao(self,site):return self.perfil.parent/'secrets'/f'sessao_{site}.bin'

    def guardar(self,site,cada=72000):
        """Copia cifrada da sessao deste site, para a conta levar. No maximo uma vez por dia."""
        from core import cofre
        path=self._sessao(site)
        if path.is_file() and time.time()-path.stat().st_mtime<cada and cofre.read(path)!=b'{}':return False
        rows=self.cookies(SITES[site][2])
        if rows:cofre.write(path,json.dumps(rows).encode())
        return bool(rows)

    async def _trazer(self):
        """Sessoes que vieram da conta entram so onde este computador ainda nao tem login."""
        from core import cofre
        # O que a pessoa acabou de entrar vale mais que tudo: entra direto, mesmo se o disco falhou.
        for site,rows in self._recem.items():await self._por(rows)
        self._recem.clear();have=await self.context.cookies()
        for path in sorted((self.perfil.parent/'secrets').glob('sessao_*.bin')):
            site=path.stem[7:];stamp=path.stat().st_mtime_ns
            if site not in SITES or self._vistas.get(site)==stamp:continue
            self._vistas[site]=stamp;_,_,domain,names=SITES[site]
            if _dentro(site,domain,names,have,[]):continue
            try:rows=json.loads(cofre.read(path) or b'[]')
            except (OSError,ValueError):continue
            await self._por(rows)

    async def _por(self,rows):
        for item in rows if isinstance(rows,list) else ():
            try:await self.context.add_cookies([{key:item[key] for key in ('name','value','domain','path','expires','httpOnly','secure','sameSite') if key in item}])
            except Exception:continue

    def reviver(self,site):
        """A sessao caiu aqui, mas a copia guardada pode estar boa: tenta com ela uma vez."""
        from core import cofre
        path=self._sessao(site)
        if not path.is_file():return False
        try:rows=json.loads(cofre.read(path) or b'[]')
        except (OSError,ValueError):return False
        async def work():await self._open();await self._por(rows)
        if rows:self._run(work)
        return bool(rows)

    # -- usar -----------------------------------------------------------------------
    async def _esperar(self,page,extra=.35):
        try:await page.wait_for_load_state('domcontentloaded',timeout=12000)
        except Exception:pass
        try:await page.wait_for_load_state('networkidle',timeout=2500)
        except Exception:pass
        await asyncio.sleep(extra)

    async def _ver(self,limite=60,texto=2600):
        page=self.page;items=await page.evaluate(ELEMENTOS);body=await page.evaluate(TEXTO);front=[item for item in items if item['frente']];chosen=front or sorted(items,key=lambda item:(not item['visivel'],item['n']));shown=[]
        for item in chosen[:limite]:item.pop('frente',None);visible=item.pop('visivel',True);shown.append({**item,**({} if visible else {'abaixo':True})})
        self.ultima=page.url if page.url.startswith('http') else self.ultima;out={'ok':True,'pagina':(await page.title())[:140],'endereco':page.url[:300],'texto':body[:texto],'itens':[f"{item['n']} {item['tipo']}: {item['nome']}"+(f" = {item['valor']}" if item.get('valor') else '')+(' (senha)' if item.get('senha') else '')+(' [ligado]' if item.get('ligado') else '') for item in shown]}
        if len(body)>texto:out['tem_mais_texto']=True
        if len(chosen)>limite:out['mais_itens']=len(chosen)-limite
        if self._dialogs:out['aviso_da_pagina']=self._dialogs[:];self._dialogs.clear()
        if re.search(r'accounts\.google\.com|/login|/signin|/entrar',page.url):out['precisa_entrar']='Esta página pede login. Peça para a pessoa conectar esse site em Conexões.'
        return out

    def abrir(self,said):
        async def work():
            await self._open();await self.page.goto(endereco(said),wait_until='domcontentloaded',timeout=25000);await self._esperar(self.page);return await self._ver()
        return self._run(work,75)

    def ler(self,inteiro=False):
        async def work():
            if self.page is None:raise ValueError('Nenhuma página aberta. Use abrir primeiro.')
            return await self._ver(texto=14000 if inteiro else 2600)
        return self._run(work)

    async def _alvo(self,said):
        """Pelo numero da ultima leitura ou pelo texto do item."""
        page=self.page;text=str(said or '').strip()
        if page is None:raise ValueError('Nenhuma página aberta. Use abrir primeiro.')
        if text.isdigit():
            spot=page.locator(f'[data-jv="{text}"]')
            if await spot.count():return spot.first
            raise ValueError('Esse número não está mais na página. Leia de novo.')
        wanted=plain(text);items=await page.evaluate(ELEMENTOS);best=next((item for item in items if plain(item['nome'])==wanted),None) or next((item for item in items if wanted and wanted in plain(item['nome'])),None)
        if not best:raise ValueError(f'Não achei "{text}" na página. Tenho: '+', '.join(item['nome'][:30] for item in items[:12] if item['nome'])+'.')
        return page.locator(f'[data-jv="{best["n"]}"]').first

    async def _depois(self,before,act):
        """Faz e conta o que mudou: endereco, titulo ou texto."""
        page=self.page;count=len(self.context.pages);await act();await self._esperar(page,.5)
        if len(self.context.pages)>count:self.page=self.context.pages[-1];await self._esperar(self.page)
        out=await self._ver(40,1800);now=(out['endereco'],out['pagina'],out['texto'][:1500]);out['mudou']=now!=before
        if not out['mudou'] and not out.get('aviso_da_pagina'):out['nota']='A página não mudou. Confira antes de repetir.'
        return out

    async def _antes(self):return self.page.url[:300],(await self.page.title())[:140],(await self.page.evaluate(TEXTO))[:1500]

    async def _nome(self,spot):return ' '.join(str(await spot.evaluate("e=>e.getAttribute('aria-label')||e.innerText||e.value||e.title||''")).split())[:120]

    def onde(self):
        async def work():
            if self.page is None:raise ValueError('Nenhuma página aberta.')
            return self.page.url
        return self._run(work)

    def clicar(self,said,antes=None):
        """`antes` recebe o nome do item e pode parar tudo pedindo um sim."""
        async def work():
            spot=await self._alvo(said)
            if antes:antes(await self._nome(spot) or str(said))
            before=await self._antes()
            async def act():
                try:await spot.click(timeout=6000)
                except Exception:await spot.evaluate('e=>e.click()')
            return await self._depois(before,act)
        return self._run(work)

    def escrever(self,said,text,enter=False,antes=None):
        async def work():
            spot=await self._alvo(said)
            if await spot.get_attribute('type')=='password':raise ValueError('Senha quem digita é a pessoa: conecte esse site em Conexões.')
            before=await self._antes();await spot.click(timeout=6000)
            try:await spot.fill(str(text),timeout=6000)
            except Exception:await self.page.keyboard.press('Control+A');await self.page.keyboard.type(str(text))
            wrote=await spot.evaluate('e=>e.isContentEditable?e.innerText:e.value??e.innerText')
            if plain(text)[:60] not in plain(wrote):raise ValueError('O campo não aceitou o texto.')
            async def act():
                if not enter:return
                # Em conversa, Enter manda a mensagem; em busca, so procura.
                search=await spot.evaluate("e=>!!(e.type==='search'||e.getAttribute('role')==='searchbox'||/busc|pesquis|search|procur/i.test((e.placeholder||'')+(e.getAttribute('aria-label')||'')+(e.name||''))||e.form?.getAttribute('role')==='search')")
                if antes and not search and await spot.evaluate("e=>e.isContentEditable||e.tagName==='TEXTAREA'"):antes('Enviar: '+str(text)[:80])
                await self.page.keyboard.press('Enter')
            out=await self._depois(before,act);out['escrito']=True;return out
        return self._run(work)

    def tecla(self,key):
        async def work():
            if self.page is None:raise ValueError('Nenhuma página aberta.')
            before=await self._antes();return await self._depois(before,lambda:self.page.keyboard.press({'enter':'Enter','esc':'Escape','tab':'Tab','baixo':'PageDown','cima':'PageUp','fim':'End','voltar':'Alt+ArrowLeft'}.get(plain(key),key)))
        return self._run(work)

    def rolar(self,down=True):
        async def work():
            if self.page is None:raise ValueError('Nenhuma página aberta.')
            await self.page.evaluate('d=>window.scrollBy(0,innerHeight*.85*d)',1 if down else -1);await asyncio.sleep(.7);return await self._ver()
        return self._run(work)

    def foto(self):
        async def work():
            if self.page is None:raise ValueError('Nenhuma página aberta.')
            return await self.page.screenshot(type='jpeg',quality=72)
        return self._run(work)

    def pedir(self,url,limite=6_000_000,metodo='GET',**extra):
        """Busca um endereco com a sessao guardada, sem abrir pagina. (codigo, endereco final, bytes)."""
        async def work():
            await self._open();response=await self.context.request.fetch(url,method=metodo,timeout=25000,**extra);data=await response.body()
            if len(data)>limite:raise ValueError('O conteúdo é grande demais.')
            return response.status,response.url,data
        return self._run(work)

    def usar(self,work,timeout=90,propria=''):
        """Trabalho de um servico: recebe a pagina. Com `propria`, uma so dele, em fila separada."""
        async def run():
            if propria:page=await self._propria(propria)
            else:await self._open();page=self.page
            return await work(page,self.context)
        return self._run(run,timeout,propria)


def _porta(port):
    with socket.socket() as probe:probe.settimeout(.3);return probe.connect_ex(('127.0.0.1',port))==0


def _cdp(address,method,params=None):
    """Uma pergunta ao navegador, sem biblioteca de automacao no meio do login."""
    from websockets.sync.client import connect
    with connect(address,open_timeout=3,close_timeout=1,max_size=30_000_000,proxy=None) as link:
        link.send(json.dumps({'id':1,'method':method,'params':params or {}}))
        while True:
            reply=json.loads(link.recv(timeout=5))
            if reply.get('id')==1:return reply.get('result') or {}


def _dentro(site,domain,names,cookies,urls):
    """O login terminou? Cookies proprios de cada site; sem eles, a pagina de dentro."""
    have={item['name'] for item in cookies if item.get('domain','').lstrip('.').endswith(domain) and item.get('value')}
    if names:return (set(names)<=have if site in ('google','facebook') else bool(set(names)&have)) and not any(re.search(r'/challenge|/twofactor|two_step|checkpoint',url) for url in urls)
    path=' '.join(urls)
    if site=='discord_web':return 'discord.com/channels/' in path or not urls and bool(have)
    if site=='telegram_web':return bool(re.search(r'web\.telegram\.org/\w/#',path)) or not urls and bool(have)
    return bool(urls) and not re.search(r'/login|/signin|/entrar|/auth|accounts\.',path) and len(have)>1 or not urls and len(have)>1


_shared=None


def navegador():
    global _shared
    if _shared is None:_shared=Navegador()
    return _shared
