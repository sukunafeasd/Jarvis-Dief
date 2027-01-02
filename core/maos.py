"""Mouse e teclado de verdade, por numero, por texto ou por posicao."""
import os
import re
import time
from core.poder import plain

WINDOWS=os.name=='nt'
KEYS={'enter':0x0D,'return':0x0D,'esc':0x1B,'escape':0x1B,'tab':0x09,'espaco':0x20,'space':0x20,'backspace':0x08,'apagar':0x08,'delete':0x2E,'del':0x2E,'insert':0x2D,'home':0x24,'end':0x23,'fim':0x23,'pageup':0x21,'pagedown':0x22,'pgup':0x21,'pgdn':0x22,
    'cima':0x26,'up':0x26,'baixo':0x28,'down':0x28,'esquerda':0x25,'left':0x25,'direita':0x27,'right':0x27,'ctrl':0x11,'control':0x11,'alt':0x12,'shift':0x10,'win':0x5B,'windows':0x5B,'capslock':0x14,'printscreen':0x2C,'print':0x2C,'menu':0x5D,'pause':0x13,
    'volumeup':0xAF,'volumedown':0xAE,'mute':0xAD,'playpause':0xB3,'next':0xB0,'previous':0xB1,**{f'f{n}':0x6F+n for n in range(1,25)}}
EXTENDED={0x21,0x22,0x23,0x24,0x25,0x26,0x27,0x28,0x2D,0x2E,0x5B,0x5D}


# -- entrada do Windows ------------------------------------------------------------
def _send(events):
    """events: ('mouse', x, y, dados, sinais) | ('tecla', vk, codigo, sinais)"""
    import ctypes
    from ctypes import wintypes
    pointer=ctypes.c_size_t
    class Mouse(ctypes.Structure):_fields_=[('dx',wintypes.LONG),('dy',wintypes.LONG),('mouseData',wintypes.DWORD),('dwFlags',wintypes.DWORD),('time',wintypes.DWORD),('extra',pointer)]
    class Key(ctypes.Structure):_fields_=[('wVk',wintypes.WORD),('wScan',wintypes.WORD),('dwFlags',wintypes.DWORD),('time',wintypes.DWORD),('extra',pointer)]
    class Union(ctypes.Union):_fields_=[('mi',Mouse),('ki',Key)]
    class Input(ctypes.Structure):_fields_=[('type',wintypes.DWORD),('u',Union)]
    rows=(Input*len(events))()
    for row,event in zip(rows,events):
        if event[0]=='mouse':row.type=0;row.u.mi=Mouse(event[1],event[2],event[3]&0xFFFFFFFF,event[4],0,0)
        else:row.type=1;row.u.ki=Key(event[1],event[2],event[3],0,0)
    user=ctypes.WinDLL('user32',use_last_error=True);sent=user.SendInput(len(events),rows,ctypes.sizeof(Input))
    if sent!=len(events):raise OSError('O Windows bloqueou o clique ou a tecla. Uma janela de administrador pode estar na frente.')


def _point(x,y):
    """Pixel real para a escala que o Windows usa no conjunto de monitores."""
    import ctypes
    metric=ctypes.windll.user32.GetSystemMetrics;left,top,width,height=(metric(n) for n in (76,77,78,79));return round((x-left)*65535/max(1,width-1)),round((y-top)*65535/max(1,height-1))


def move(x,y,steps=1):
    if steps>1:
        import ctypes
        from ctypes import wintypes
        now=wintypes.POINT();ctypes.windll.user32.GetCursorPos(ctypes.byref(now))
        for n in range(1,steps):
            k=n/steps;k=k*k*(3-2*k);_send([('mouse',*_point(now.x+(x-now.x)*k,now.y+(y-now.y)*k),0,0xC001)]);time.sleep(.011)
    _send([('mouse',*_point(x,y),0,0xC001)])


def click(x,y,button='left',times=1):
    down,up={'left':(2,4),'right':(8,16)}[button];move(x,y,9);time.sleep(.04)
    for n in range(times):
        _send([('mouse',0,0,0,down)]);time.sleep(.03);_send([('mouse',0,0,0,up)])
        if n+1<times:time.sleep(.07)


def drag(start,end):
    move(*start,9);time.sleep(.06);_send([('mouse',0,0,0,2)]);time.sleep(.12);move(end[0],end[1],26);time.sleep(.14);_send([('mouse',0,0,0,4)])


def scroll(amount,horizontal=False):
    for _ in range(abs(amount)):_send([('mouse',0,0,120 if amount>0 else -120,0x1000 if horizontal else 0x0800)]);time.sleep(.018)


def codes(combination):
    """'ctrl+shift+esc' para codigos do Windows."""
    out=[]
    for part in re.split(r'\s*\+\s*',str(combination).strip().lower()):
        name=plain(part).replace(' ','') or part
        if name in KEYS:out.append(KEYS[name])
        elif len(part)==1:
            if WINDOWS:
                import ctypes
                code=ctypes.windll.user32.VkKeyScanW(ord(part))&0xFF
                if code==0xFF:raise ValueError(f'Tecla desconhecida: {part}')
                out.append(code)
            else:out.append(ord(part.upper()))
        else:raise ValueError(f'Tecla desconhecida: {part}. Exemplos: enter, ctrl+c, alt+tab, win+d, f5.')
    return out


def press(combination):
    keys=codes(combination);flag=lambda code:1 if code in EXTENDED else 0
    _send([('tecla',code,0,flag(code)) for code in keys]);time.sleep(.03);_send([('tecla',code,0,flag(code)|2) for code in reversed(keys)])


def write(text):
    """Digita qualquer caractere, com acento e emoji, sem depender do teclado."""
    for line_number,line in enumerate(str(text).replace('\r\n','\n').split('\n')):
        if line_number:press('enter');time.sleep(.02)
        data=line.encode('utf-16-le');units=[int.from_bytes(data[n:n+2],'little') for n in range(0,len(data),2)]
        for start in range(0,len(units),40):
            _send([event for unit in units[start:start+40] for event in (('tecla',0,unit,4),('tecla',0,unit,6))]);time.sleep(.012)


def front(handle):
    """Traz a janela para a frente, mesmo quando outro programa esta com o foco."""
    import ctypes
    from ctypes import wintypes
    user=ctypes.windll.user32;kernel=ctypes.windll.kernel32;user.GetForegroundWindow.restype=wintypes.HWND;target=wintypes.HWND(handle)
    if user.IsIconic(target):user.ShowWindow(target,9)
    if user.GetForegroundWindow()==handle:return True
    mine=kernel.GetCurrentThreadId();other=user.GetWindowThreadProcessId(wintypes.HWND(user.GetForegroundWindow() or 0),None);user.AttachThreadInput(mine,other,True)
    try:user.BringWindowToTop(target);user.SetForegroundWindow(target)
    finally:user.AttachThreadInput(mine,other,False)
    time.sleep(.12);return user.GetForegroundWindow()==handle


# -- alvo ------------------------------------------------------------------------------
def spot(text,monitor):
    """'0.5,0.3' ou '50%,30%' dentro do monitor; None se nao for posicao."""
    found=re.fullmatch(r'\s*(\d+(?:\.\d+)?)\s*(%?)\s*[,;x]\s*(\d+(?:\.\d+)?)\s*(%?)\s*',str(text))
    if not found:return None
    x,y=float(found[1]),float(found[3]);width,height=monitor[2]-monitor[0],monitor[3]-monitor[1]
    if found[2] or found[4] or x>1 and x<=100 and y<=100:x,y=x/100,y/100
    if x>1 or y>1:return round(monitor[0]+min(width-1,x)),round(monitor[1]+min(height-1,y))
    return round(monitor[0]+x*(width-1)),round(monitor[1]+y*(height-1))


def mirar(text,seen=None,para='',dito='',mexe=True):
    """(x, y, tiro, cena). Usa o ultimo olhar se ainda vale; senao olha de novo."""
    from core import mira,olhos
    scene=olhos.last();fresh=scene and time.monotonic()-scene.at<240 and not scene.own
    if not str(text or '').strip():raise ValueError('Diga o alvo: o número do olhar ou o texto do botão.')
    position=spot(text,scene.monitor if fresh else (0,0,1,1))
    if position:
        if not fresh:scene=olhos.observe();position=spot(text,scene.monitor)
        return (*position,None,scene)
    number=str(text).strip().lstrip('#').isdigit()
    if number and not fresh:raise ValueError('Esse número é de um olhar antigo. Use olhar de novo.')
    if number:
        item,_=olhos.find(text,scene)
        if item is None:raise ValueError(f'Não há item {text} no último olhar.')
        item=still_there(item,scene);return (*item.center,mira.Tiro(item,porque='foi o número escolhido',como='numero'),scene)
    # Por texto a tela e lida na hora: pode ter mudado desde o ultimo olhar. A janela da
    # frente acabou de ser lida; se ela resolve, nao precisa olhar o resto.
    if seen is not None and seen.elements:
        intent,rest=mira.intencao(text,para,dito)
        if intent in ('','abrir'):
            item,_=olhos.find(text,seen)
            if item is not None and olhos.sure(text,item):return (*item.center,mira.Tiro(item,porque='tem exatamente esse nome',intencao=intent),seen)
        elif shot:=mira.pelos_controles(intent,rest,seen):return (*shot.item.center,shot,seen)
    scene=seen if seen is not None and seen.image is not None and time.monotonic()-seen.at<2.5 else olhos.observe();shot,similar,instead=mira.resolver(text,scene,para,dito,mexe)
    if shot is None:raise ValueError(f'Não achei "{text}" na tela.'+(' Parecidos: '+', '.join(similar)+'.' if similar else f' Vejo: {instead}.' if instead else ' Use olhar para ver o que há.'))
    return (*shot.item.center,shot,scene)


def locate(text,seen=None,para='',dito=''):
    """(x, y, elemento, cena), para quem so precisa do lugar."""
    x,y,shot,scene=mirar(text,seen,para,dito);return x,y,shot.item if shot is not None else None,scene


def still_there(item,scene):
    """A janela pode ter mudado de lugar depois do olhar; acha o mesmo item de novo."""
    from core import olhos,visao
    if not item.window or not scene.front or item.window!=scene.front['handle']:return item
    now=next((window for window in visao.windows()[0] if window['handle']==item.window),None)
    if now is None:raise ValueError('A janela desse item foi fechada. Use olhar de novo.')
    if now['rect']==scene.front['rect']:return item
    dx,dy=now['rect'][0]-scene.front['rect'][0],now['rect'][1]-scene.front['rect'][1];options=[other for other in olhos.read_window(item.window) if other.name==item.name and other.kind==item.kind]
    if not options:raise ValueError('A janela mudou. Use olhar de novo.')
    return min(options,key=lambda other:abs(other.center[0]-item.center[0]-dx)+abs(other.center[1]-item.center[1]-dy))


def changes(before,seconds=1.6):
    """O que apareceu e o que sumiu depois da acao, para nao precisar olhar de novo."""
    from core import olhos
    time.sleep(.3);until=time.monotonic()+seconds;after=None
    while True:
        after=olhos.observe(quick=True);new=[item.name for item in after.elements if item.name and plain(item.name) not in before['names']]
        title=after.front['title'] if after.front else '';changed=title!=before['title'] or new
        if changed or time.monotonic()>until:break
        time.sleep(.25)
    gone=[name for name in before['shown'] if plain(name) not in after.names()];out={}
    if title!=before['title']:out['janela_agora']=title
    if new:out['apareceu']=new[:14]
    if gone and (new or title!=before['title']):out['sumiu']=gone[:6]
    if not out:out['nota']='Nada visível mudou. Se esperava mudança, use olhar para conferir.'
    _depois['cena']=after;return out


_depois={'cena':None}


def _insistir(shot,scene,player,before,seen,picture,point):
    """O clique pegou? Se o que se queria nao aconteceu, tenta o segundo jeito, uma vez so."""
    from core import mira
    intent=shot.intencao;rest=mira.intencao(shot.ancora.name if shot.ancora else '','','')[1] if shot.ancora else ''
    diff=mira.mudou(picture,mira.retrato(point));still='nota' in seen and (diff is None or diff<.0015)
    if 'nota' in seen and not still:seen.pop('nota');seen['mudou']='a imagem da tela mudou'
    if intent in mira.SEM_VOLTA or not intent:return seen
    after=_depois['cena'];again=None
    if intent=='tocar' and not still and after is not None and mira.cumpriu('tocar',rest,after) is None and ('janela_agora' in seen or len(seen.get('apareceu') or ())>5):
        # Abriu a pagina da musica em vez de tocar: o play esta nela.
        again=mira.pelos_controles('tocar','',after)
    elif still and shot.gesto=='clicar' and intent=='tocar' and shot.ancora is not None:again=mira.Tiro(shot.ancora,'duplo_clique','o botão não respondeu',intencao=intent)
    elif still and scene.image is not None:
        again,_=mira.olhando(f'{intent} {shot.item.name}. Clicar em "{shot.item.name}" não fez nada: o lugar certo é outro.',scene)
        if again and abs(again.item.center[0]-point[0])+abs(again.item.center[1]-point[1])<14:again=None
    if again is None:return seen
    _show(player,again.item,again.item.center);click(*again.item.center,times=2 if again.gesto=='duplo_clique' else 1);more=changes(before,1.4);return {**more,'segunda_tentativa':(again.item.name or 'outro ponto')+': '+again.porque}


def comando(p,player=None):
    from core import olhos,presenca
    action=p.get('acao','clicar');text=str(p.get('texto') or '');moved=''
    try:
        if not WINDOWS:raise ValueError('Mouse e teclado funcionam só no Windows.')
        last=olhos.last();scene=last if last is not None and not last.own and time.monotonic()-last.at<2.5 else olhos.observe(quick=True);before={'title':scene.front['title'] if scene.front else '','names':scene.names(),'shown':[item.name for item in scene.elements if item.name and item.active][:80]}
        if action=='esperar':return _wait(text)
        if action=='tecla':
            if player is not None and not presenca.astral(player) and getattr(player,'_win',None) is not None and player.on_gui(lambda:player._win.isActiveWindow()):moved='' if not scene.front else presenca.clear(player,((scene.front['rect'][0]+scene.front['rect'][2])//2,(scene.front['rect'][1]+scene.front['rect'][3])//2))
            if scene.front and moved:front(scene.front['handle'])
            for combination in re.split(r'\s*(?:,|;| depois | e depois )\s*',text):
                if combination:press(combination);time.sleep(.08)
            return {'ok':True,'feito':'apertei '+text,**({'aviso':moved} if moved else {}),**changes(before)}
        if action=='rolar':
            if p.get('alvo'):x,y,_,_=locate(p['alvo'],scene)
            elif scene.front:x,y=(scene.front['rect'][0]+scene.front['rect'][2])//2,(scene.front['rect'][1]+scene.front['rect'][3])//2
            else:raise ValueError('Não há janela para rolar.')
            moved=presenca.clear(player,(x,y));move(x,y);amount=int((re.search(r'\d+',text) or [5])[0]);where=plain(text)
            scroll(min(60,amount)*(1 if 'cima' in where or 'topo' in where else -1) if 'direita' not in where and 'esquerda' not in where else min(60,amount)*(1 if 'direita' in where else -1),'direita' in where or 'esquerda' in where)
            return {'ok':True,'feito':'rolei',**({'aviso':moved} if moved else {}),**changes(before,.6)}
        shot=None;picture=None
        if action=='escrever' and not p.get('alvo'):item=None;x=y=None
        else:
            from core import poder
            x,y,shot,scene=mirar(p.get('alvo'),scene,str(p.get('para') or ''),poder.texto());item=shot.item if shot is not None else None;moved=presenca.clear(player,(x,y))
            if item is not None and item.window and scene.front and item.window==scene.front['handle']:front(item.window)
            _show(player,item,(x,y))
        name=item.name if item is not None and item.name else 'o ponto indicado'
        if action=='clicar' and shot is not None:
            from core import mira
            action=shot.gesto;picture=mira.retrato((x,y))
        if action in ('clicar','duplo_clique','clique_direito'):click(x,y,'right' if action=='clique_direito' else 'left',2 if action=='duplo_clique' else 1);done='cliquei em '+name
        elif action=='passar_mouse':move(x,y,12);done='parei o mouse em '+name
        elif action=='arrastar':
            if not p.get('destino'):raise ValueError('Diga onde soltar.')
            ex,ey,_,_=locate(p['destino'],scene);drag((x,y),(ex,ey));done='arrastei '+name
        elif action=='escrever':
            if x is not None:
                click(x,y);time.sleep(.12)
                if item is not None and item.kind in ('campo','caixa de texto'):press('ctrl+a');time.sleep(.04)
            write(text)
            if p.get('enter'):time.sleep(.06);press('enter')
            done='digitei'+(' em '+name if x is not None else '')
        else:raise ValueError('Ação desconhecida.')
        seen=changes(before,.5 if action in ('escrever','passar_mouse') and not p.get('enter') else 1.6)
        if action in ('escrever','passar_mouse') and not p.get('enter'):seen.pop('nota',None)
        if shot is not None and action in ('clicar','duplo_clique') and p.get('acao','clicar')=='clicar':seen=_insistir(shot,scene,player,before,seen,picture,(x,y))
        return {'ok':True,'feito':done,**({'porque':shot.porque} if shot is not None and shot.porque and shot.como!='numero' else {}),**({'aviso':moved} if moved else {}),**seen}
    except (ValueError,OSError) as error:return {'ok':False,'error':str(error)}
    except Exception as error:
        from core import erros
        erros.anotar('Mouse e teclado',type(error).__name__+': '+str(error)[:160]);return {'ok':False,'error':'Não consegui agora ('+type(error).__name__+'). Use olhar e tente pelo número.'}


def _wait(text):
    from core import olhos
    if re.fullmatch(r'\s*\d+(?:[.,]\d+)?\s*(?:s|segundos?)?\s*',text or '1'):
        seconds=min(30.,float(re.search(r'\d+(?:[.,]\d+)?',text or '1')[0].replace(',','.')));time.sleep(seconds);scene=olhos.observe(quick=True);return {'ok':True,'esperei':seconds,'janela_agora':scene.front['title'] if scene.front else ''}
    until=time.monotonic()+25
    while time.monotonic()<until:
        scene=olhos.observe(quick=True);item,_=olhos.find(text,scene)
        if item is not None:return {'ok':True,'apareceu':item.name}
        time.sleep(.5)
    return {'ok':False,'error':f'"{text}" não apareceu em 25 segundos.'}


def _show(player,item,point):
    """A pessoa ve onde ele vai mexer, um instante antes."""
    try:
        from core import marcas
        marcas.touch(player,item.rect if item is not None else (point[0]-16,point[1]-16,point[0]+16,point[1]+16))
    except Exception:pass
