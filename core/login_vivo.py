"""A janela de login conta, dentro dela mesma, o que esta acontecendo.

Terminado o login, a janela nao some: vira uma tela do Jarvis que abre cada servico de
verdade, marca um por um e diz qual conta ficou ligada. So depois disso ela fecha.
"""
import base64
import json
import time
from urllib.request import urlopen

CHAVES=('name','value','domain','path','expires','httpOnly','secure','sameSite')
# O que precisa abrir de verdade para o login valer: (nome, endereco, dominio que confirma)
PROVAS={'google':(('Gmail','https://mail.google.com/mail/u/0/','mail.google.com'),
                  ('Agenda','https://calendar.google.com/calendar/u/0/r','calendar.google.com'),
                  ('Drive','https://drive.google.com/drive/u/0/my-drive','drive.google.com'))}
CONTA=r'''(()=>{const m=s=>(String(s||'').match(/[\w.+-]+@[\w-]+(?:\.[\w-]+)+/)||[''])[0];
for(const e of document.querySelectorAll('a[href*="SignOutOptions"],header [aria-label*="@"],#gb [aria-label*="@"]')){const v=m(e.getAttribute('aria-label')||e.title);if(v)return v;}
return m(document.title);})()'''
ESTADO='(()=>({casa:location.hostname,lugar:location.pathname,titulo:document.title.slice(0,90),pronta:document.readyState!=="loading",cheia:(document.body?.childElementCount||0)>2,conta:'+CONTA+'}))()'


class Aba:
    """Conversa continua com uma aba do navegador de login."""
    def __init__(self,address):
        from websockets.sync.client import connect
        self.link=connect(address,open_timeout=4,close_timeout=1,max_size=30_000_000,proxy=None);self.n=0
    def pedir(self,method,params=None,seconds=6):
        self.n+=1;self.link.send(json.dumps({'id':self.n,'method':method,'params':params or {}}));until=time.monotonic()+seconds
        while True:
            reply=json.loads(self.link.recv(timeout=max(.1,until-time.monotonic())))
            if reply.get('id')==self.n:
                if 'error' in reply:raise ValueError(str(reply['error'].get('message'))[:120])
                return reply.get('result') or {}
    def valor(self,expression):return (self.pedir('Runtime.evaluate',{'expression':expression,'returnByValue':True,'awaitPromise':True}).get('result') or {}).get('value')
    def fechar(self):
        try:self.link.close()
        except Exception:pass


def _cores():
    try:
        from core import themes
        colors=themes.current()['colors'];return colors['bg'],colors['accent'],colors['text'],colors['dim']
    except Exception:return '#03110a','#3dff8f','#eefcf4','#a5c6b3'


def pagina(name,rows):
    """A tela que aparece na janela enquanto os servicos sao conferidos."""
    ground,light,text,dim=_cores();items=''.join(f'<li data-n="{index}" style="--i:{index}"><i></i><b>{row}</b><span>abrindo</span></li>' for index,row in enumerate(rows))
    return f'''<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>Jarvis</title><style>
:root{{--k:{light};--bg:{ground};--t:{text};--d:{dim}}}*{{box-sizing:border-box}}html,body{{height:100%;margin:0}}body{{background:radial-gradient(120% 70% at 50% 32%,color-mix(in srgb,var(--k) 15%,var(--bg)),var(--bg) 62%);color:var(--t);font:500 16px/1.5 "Segoe UI Variable Text","Segoe UI",system-ui,sans-serif;display:grid;place-content:center;justify-items:center;padding:28px;text-align:center}}
.a{{width:156px;height:156px;position:relative;perspective:520px}}.a i{{position:absolute;inset:0;border-radius:50%;border:2px solid color-mix(in srgb,var(--k) 60%,transparent);border-right-color:transparent;animation:g 2.6s linear infinite}}.a i:nth-child(2){{inset:15px;animation-duration:3.7s;animation-direction:reverse;opacity:.65}}.a i:nth-child(3){{inset:33px;animation-duration:1.9s;opacity:.4}}
.a svg{{position:absolute;inset:42px;fill:none;stroke:var(--k);stroke-width:7;stroke-linecap:round;stroke-linejoin:round;stroke-dasharray:110;stroke-dashoffset:110;filter:drop-shadow(0 0 9px var(--k));transition:stroke-dashoffset .7s .15s cubic-bezier(.2,.8,.2,1)}}@keyframes g{{to{{transform:rotate(1turn)}}}}
h1{{font-size:27px;line-height:1.2;font-weight:600;margin:30px 0 6px}}p{{margin:0;color:var(--d);max-width:34ch;text-wrap:balance;overflow-wrap:anywhere}}ul{{list-style:none;margin:26px 0 24px;padding:0;width:270px;display:grid;gap:12px}}
li{{display:grid;grid-template-columns:22px 1fr auto;gap:12px;align-items:center;text-align:left;animation:c .5s calc(var(--i)*90ms) both}}@keyframes c{{from{{opacity:0;transform:translateY(10px)}}}}li b{{font-weight:600}}li span{{font-size:14px;color:var(--d)}}li i{{width:12px;height:12px;border-radius:50%;justify-self:center;border:2px solid var(--k);opacity:.55;transition:.35s}}li.s i{{background:var(--k);opacity:1;box-shadow:0 0 14px var(--k)}}li.n i{{border-color:#ffb27a;background:#ffb27a;opacity:1}}
.ok .a i{{animation-play-state:paused;border-color:var(--k);opacity:1;transition:.5s}}.ok .a svg{{stroke-dashoffset:0}}@media(prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>
<div class="a"><i></i><i></i><i></i><svg viewBox="0 0 72 72"><path d="M12 38 29 55 61 19"/></svg></div><h1>Ligando seu {name}</h1><p id="c">Você entrou. Estou abrindo cada parte para ter certeza.</p><ul>{items}</ul><p id="f">Não precisa fazer mais nada aqui.</p>
<script>const q=s=>document.querySelector(s);window.parte=(n,ok,t)=>{{const e=q(`li[data-n="${{n}}"]`);if(e){{e.className=ok?'s':'n';e.querySelector('span').textContent=t;}}}};window.conta=t=>{{q('#c').textContent=t;}};window.fim=(ok,h,c)=>{{document.body.className=ok?'ok':'';q('h1').textContent=h;if(c)q('#c').textContent=c;q('#f').textContent=ok?'Pode voltar ao Jarvis. Esta janela fecha sozinha.':'O Jarvis explica o que aconteceu na tela de Conexões.';}};</script></html>'''


def _versao(port):return json.loads(urlopen(f'http://127.0.0.1:{port}/json/version',timeout=3).read())['webSocketDebuggerUrl']
def _paginas(port):return [item for item in json.loads(urlopen(f'http://127.0.0.1:{port}/json/list',timeout=3).read()) if item.get('type')=='page']


def provar(port,site,name,domain,avisar=lambda state,text:None,segundos=26,pausa=2.6):
    """Abre as partes da conta, mostra o andamento na propria janela e traz a sessao.

    Devolve {'conta','partes':{nome:bool},'cookies':[...],'passos':[...]}. Nada aqui derruba o
    login: o que nao abrir fica registrado e a sessao vem do mesmo jeito.
    """
    out={'conta':'','partes':{},'cookies':[],'passos':[]};rows=PROVAS.get(site,());root=tela=None;tabs={}
    def note(text):out['passos'].append(text[:160])
    try:
        pages=_paginas(port);tela=Aba(pages[0]['webSocketDebuggerUrl'])
        try:out['conta']=tela.valor(CONTA) or '' if rows else ''
        except Exception:pass
        tela.pedir('Page.navigate',{'url':'data:text/html;charset=utf-8;base64,'+base64.b64encode(pagina(name,[row[0] for row in rows]).encode()).decode()});root=Aba(_versao(port))
        for title,url,_ in rows:
            try:tabs[title]=Aba(f"ws://127.0.0.1:{port}/devtools/page/{root.pedir('Target.createTarget',{'url':url,'background':True})['targetId']}")
            except Exception as error:note(f'{title}: aba {type(error).__name__}');out['partes'][title]=False
        until=time.monotonic()+segundos
        while tabs and time.monotonic()<until:
            time.sleep(.4)
            for index,(title,_,home) in enumerate(rows):
                tab=tabs.get(title)
                if tab is None:continue
                try:now=tab.valor(ESTADO) or {}
                except Exception:continue   # trocando de pagina
                if not (now.get('casa')==home and now.get('pronta') and now.get('cheia')):
                    tab.ultimo=now.get('casa','');continue
                out['conta']=out['conta'] or now.get('conta') or '';out['partes'][title]=True;note(f'{title}: abriu');tab.fechar();tabs.pop(title);_dizer(tela,f'parte({index},true,"ligado")')
                if out['conta']:_dizer(tela,f'conta({json.dumps(out["conta"])})')
                left=[row[0] for row in rows if row[0] in tabs];avisar('provando',title+' abriu.'+(' Falta '+' e '.join(left)+'.' if left else ''))
        for index,(title,_,_) in enumerate(rows):
            if title in tabs:out['partes'][title]=False;note(f"{title}: parou em {getattr(tabs[title],'ultimo','') or 'página em branco'}");_dizer(tela,f'parte({index},false,"não abriu")');tabs[title].fechar()
        try:out['cookies']=[{key:item[key] for key in CHAVES if key in item} for item in root.pedir('Storage.getCookies')['cookies'] if item['domain'].lstrip('.').endswith(domain)]
        except Exception as error:note('sessão: '+type(error).__name__)
        good=not rows or any(out['partes'].values());_dizer(tela,f"fim({json.dumps(good)},{json.dumps(name+' ligado' if good else 'Quase lá')},{json.dumps(out['conta'])})");avisar('provado',(name+' ligado'+(': '+out['conta'] if out['conta'] else '')+'.') if good else 'Entrei, mas nada abriu.');time.sleep(pausa if good else 1.)
    except Exception as error:note(f'{type(error).__name__}: {str(error)[:90]}')
    finally:
        for item in (*tabs.values(),tela,root):
            if item is not None:item.fechar()
    return out


def _dizer(tela,script):
    try:tela.valor(script)
    except Exception:pass
