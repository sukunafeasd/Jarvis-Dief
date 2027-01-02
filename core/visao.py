"""Ver a tela da pessoa quando ela pede, inclusive com o Jarvis em tela cheia.

O Jarvis sai da propria captura, entao aparece o que esta atras dele. A imagem
vai inteira e tambem em recortes na resolucao original, para o texto pequeno
continuar legivel, junto dos textos que o Windows informa sobre a janela.
"""
import ctypes
import io
import os
import re
import time

SENSITIVE=re.compile(r'\b(?:senha|password|banking|banc[aá]rio|pagamento|inc[oó]gnito|incognito|inprivate|autenticador)\b',re.I)
TROUBLE=re.compile(r'erro|error|falh|fail|n[aã]o foi poss|n[aã]o respond|not respond|exce[pç]|exception|traceback|inv[aá]lid|invalid|negad|denied|aviso|warning|cr[ií]tic|sem conex|offline|parou de funcionar|stopped working|expirad|expired|ausente|missing|not found|n[aã]o encontrad',re.I)
SHELL={'Progman','WorkerW','Shell_TrayWnd','Shell_SecondaryTrayWnd','Windows.UI.Core.CoreWindow'}
EXCLUDE=0x11


def _user():
    from ctypes import wintypes
    user=ctypes.WinDLL('user32',use_last_error=True);user.SetWindowDisplayAffinity.argtypes=(wintypes.HWND,wintypes.DWORD);user.SetWindowDisplayAffinity.restype=wintypes.BOOL;user.GetWindowDisplayAffinity.argtypes=(wintypes.HWND,ctypes.POINTER(wintypes.DWORD))
    user.GetWindowThreadProcessId.argtypes=(wintypes.HWND,ctypes.POINTER(wintypes.DWORD));return user


def windows():
    """Janelas visiveis, da frente para o fundo, separando as do proprio Jarvis."""
    if os.name!='nt':return [],[]
    from ctypes import wintypes
    user=_user();dwm=ctypes.WinDLL('dwmapi');others=[];own=[];mine=os.getpid()
    prototype=ctypes.WINFUNCTYPE(wintypes.BOOL,wintypes.HWND,wintypes.LPARAM)
    def visit(handle,_):
        if not user.IsWindowVisible(handle) or user.IsIconic(handle):return True
        pid=wintypes.DWORD();user.GetWindowThreadProcessId(handle,ctypes.byref(pid))
        if pid.value==mine:own.append(handle);return True
        size=user.GetWindowTextLengthW(handle)
        if not size:return True
        cloaked=wintypes.DWORD();dwm.DwmGetWindowAttribute(wintypes.HWND(handle),14,ctypes.byref(cloaked),4)
        name=ctypes.create_unicode_buffer(256);user.GetClassNameW(handle,name,256)
        if cloaked.value or name.value in SHELL:return True
        title=ctypes.create_unicode_buffer(size+1);user.GetWindowTextW(handle,title,size+1);rect=wintypes.RECT()
        # Sobreposicao que deixa o clique passar (GeForce, medidores) cobre tudo sem ser a janela da pessoa.
        if user.GetWindowLongW(handle,-20)&0x20 or SOBREPOSTAS.search(title.value.strip()):return True
        if dwm.DwmGetWindowAttribute(wintypes.HWND(handle),9,ctypes.byref(rect),ctypes.sizeof(rect)):user.GetWindowRect(handle,ctypes.byref(rect))
        if rect.right-rect.left<80 or rect.bottom-rect.top<60:return True
        app=''
        try:
            import psutil
            app=psutil.Process(pid.value).name()
        except Exception:pass
        others.append({'handle':handle,'title':title.value[:200],'app':app,'rect':(rect.left,rect.top,rect.right,rect.bottom)});return True
    user.EnumWindows(prototype(visit),0);user.GetForegroundWindow.restype=wintypes.HWND;user.GetAncestor.restype=wintypes.HWND;user.GetAncestor.argtypes=(wintypes.HWND,wintypes.UINT)
    active=user.GetForegroundWindow();active=user.GetAncestor(active,2) or active if active else 0
    if any(item['handle']==active for item in others):_usada['janela']=active
    others.sort(key=lambda item:item['handle']!=_usada['janela']);return others,own


_usada={'janela':0}      # a ultima janela em que a pessoa mexeu: continua sendo a dela quando o Jarvis pega o foco
SOBREPOSTAS=re.compile(r'^(?:nvidia geforce overlay|geforce overlay|amd.* overlay|xbox game bar|windows input experience|experi[eê]ncia de entrada do windows|microsoft text input application|program manager|discord overlay|overwolf.*overlay|rivatuner.*|msi afterburner)$',re.I)


class hidden_from_capture:
    """Tira as janelas do Jarvis da captura sem escondê-las da pessoa."""
    def __init__(self,handles):self.handles=handles;self.changed=[]
    def __enter__(self):
        if os.name!='nt':return False
        user=_user()
        from ctypes import wintypes
        def already(handle):value=wintypes.DWORD();return bool(user.GetWindowDisplayAffinity(handle,ctypes.byref(value))) and value.value==EXCLUDE
        # Quem ja vive fora da captura (o Astral) fica como esta: nem muda agora, nem volta depois.
        away=[handle for handle in self.handles if already(handle)];self.changed=[handle for handle in self.handles if handle not in away and user.SetWindowDisplayAffinity(handle,EXCLUDE)]
        if self.changed:
            from core import cacador
            cacador.marcar('foto da tela')
            dwm=ctypes.WinDLL('dwmapi')
            for _ in range(3):dwm.DwmFlush()
        return len(self.changed)+len(away)==len(self.handles)
    def __exit__(self,*_):
        if self.changed:
            user=_user()
            for handle in self.changed:user.SetWindowDisplayAffinity(handle,0)


def encode(image,limit,quality=86):
    from PIL import Image
    image=image.copy();image.thumbnail(limit,Image.Resampling.LANCZOS);out=io.BytesIO();image.save(out,'JPEG',quality=quality);return out.getvalue()


def pieces(image,box,most=4,side=1280):
    """Recortes da janela em tamanho real, com sobra entre eles para nao cortar linhas."""
    left,top,right,bottom=box;width,height=right-left,bottom-top
    if width<=0 or height<=0:return []
    columns=1 if width<=side*1.15 else 2;rows=1 if height<=side*.62 else 2
    while columns*rows>most:rows-=1
    out=[];spare=48
    for row in range(rows):
        for column in range(columns):
            a=left+width*column//columns-(spare if column else 0);b=top+height*row//rows-(spare if row else 0);c=left+width*(column+1)//columns+(spare if column<columns-1 else 0);d=top+height*(row+1)//rows+(spare if row<rows-1 else 0)
            out.append(image.crop((max(0,a),max(0,b),min(image.width,c),min(image.height,d))))
    return out


def monitor(point=None):
    """(x, y, largura, altura) do monitor onde esta o ponto, em pixels reais."""
    import mss
    with mss.mss() as screen:
        monitors=screen.monitors[1:] or screen.monitors;x,y=point or (monitors[0]['left']+1,monitors[0]['top']+1)
        found=next((m for m in monitors if m['left']<=x<m['left']+m['width'] and m['top']<=y<m['top']+m['height']),monitors[0]);return found['left'],found['top'],found['width'],found['height']


def _vazia(image):
    """Uma cor so, de ponta a ponta: a captura nao trouxe nada."""
    return max(high-low for low,high in image.getextrema())<3


def _por_mss(box):
    import mss
    from PIL import Image
    with mss.mss() as screen:shot=screen.grab({'left':box[0],'top':box[1],'width':box[2],'height':box[3]});return Image.frombytes('RGB',shot.size,shot.rgb)


def _por_pillow(box):
    from PIL import ImageGrab
    return ImageGrab.grab((box[0],box[1],box[0]+box[2],box[1]+box[3]),include_layered_windows=True,all_screens=True).convert('RGB')


def _por_gdi(box):
    """Copia direta da area de trabalho, com as janelas em camadas."""
    import win32con,win32gui,win32ui
    from PIL import Image
    desk=win32gui.GetDesktopWindow();source=win32gui.GetWindowDC(desk);base=win32ui.CreateDCFromHandle(source);memory=base.CreateCompatibleDC();bitmap=win32ui.CreateBitmap()
    try:
        bitmap.CreateCompatibleBitmap(base,box[2],box[3]);memory.SelectObject(bitmap);memory.BitBlt((0,0),(box[2],box[3]),base,(box[0],box[1]),win32con.SRCCOPY|0x40000000)
        info=bitmap.GetInfo();return Image.frombuffer('RGB',(info['bmWidth'],info['bmHeight']),bitmap.GetBitmapBits(True),'raw','BGRX',0,1).copy()
    finally:
        win32gui.DeleteObject(bitmap.GetHandle());memory.DeleteDC();base.DeleteDC();win32gui.ReleaseDC(desk,source)


ultima={'por':'','tentativas':[]}


def grab(point=None):
    """Captura o monitor onde esta o ponto; devolve a imagem e a origem dele.

    Tres caminhos: o primeiro que trouxer imagem de verdade vale. Placa de video, driver e
    aplicativo em tela cheia recusam um ou outro; os tres juntos quase nunca.
    """
    box=monitor(point);tried=[];empty=None
    for name,work in (('mss',_por_mss),('pillow',_por_pillow),('gdi',_por_gdi)) if os.name=='nt' else (('mss',_por_mss),):
        try:image=work(box)
        except Exception as error:tried.append(f'{name}: {type(error).__name__}');continue
        if not _vazia(image):ultima.update(por=name,tentativas=tried);return image,(box[0],box[1])
        empty=image;tried.append(f'{name}: vazia')
    ultima.update(por='',tentativas=tried)
    if empty is not None:return empty,(box[0],box[1])
    raise ValueError('O Windows não deixou capturar a tela ('+'; '.join(tried)+').')


def _uma_janela(handle):
    """(imagem, x, y) de uma janela, mesmo coberta por outra. A moldura invisivel do Windows vem junto,
    por isso a origem tambem volta: sem ela tudo sairia uns pixels fora do lugar."""
    import win32gui,win32ui
    from PIL import Image
    left,top,right,bottom=win32gui.GetWindowRect(handle);width,height=right-left,bottom-top
    user=_user();user.PrintWindow.argtypes=(ctypes.c_void_p,ctypes.c_void_p,ctypes.c_uint);source=win32gui.GetWindowDC(handle);base=win32ui.CreateDCFromHandle(source);memory=base.CreateCompatibleDC();bitmap=win32ui.CreateBitmap()
    try:
        bitmap.CreateCompatibleBitmap(base,width,height);memory.SelectObject(bitmap)
        if not user.PrintWindow(handle,memory.GetSafeHdc(),2):return None
        info=bitmap.GetInfo();return Image.frombuffer('RGB',(info['bmWidth'],info['bmHeight']),bitmap.GetBitmapBits(True),'raw','BGRX',0,1).copy(),left,top
    finally:
        win32gui.DeleteObject(bitmap.GetHandle());memory.DeleteDC();base.DeleteDC();win32gui.ReleaseDC(handle,source)


def _fundo():
    """O papel de parede com os icones, quando o Windows deixa; senao None."""
    try:
        import win32gui
        desk=win32gui.FindWindow('Progman',None);return _uma_janela(desk) if desk else None
    except Exception:return None


def por_janelas(box,others,uma=None,fundo=None):
    """A tela como ela esta atras do Jarvis, montada janela por janela, da frente para o fundo.

    Nao mexe na janela do Jarvis: tira-lo da captura e devolver fazia a tela piscar a cada olhada.
    Sem nenhuma janela da pessoa neste monitor devolve None, e segue o outro caminho.
    """
    from PIL import Image
    uma=uma or _uma_janela;left,top,width,height=box;stack=[];covered=0
    for item in others:
        x0,y0,x1,y1=item['rect'];a,b,c,d=max(x0,left),max(y0,top),min(x1,left+width),min(y1,top+height)
        if c-a<80 or d-b<60:continue
        stack.append(item);covered=max(covered,(c-a)*(d-b)/(width*height))
        if covered>.9 or len(stack)>=5:break
    if not stack:return None
    out=Image.new('RGB',(width,height),(24,26,31))
    if covered<.9:
        back=(fundo or _fundo)()
        if back is not None and not _vazia(back[0]):out.paste(back[0],(back[1]-left,back[2]-top))
    for item in reversed(stack):
        shot=uma(item['handle'])
        if shot is None or _vazia(shot[0]):return None
        x0,y0,x1,y1=item['rect'];picture,x,y=shot;out.paste(picture.crop((x0-x,y0-y,x1-x,y1-y)),(x0-left,y0-top))
    return out


def shoot(point,mine):
    """Captura sem o Jarvis na frente; se escondê-lo estragar a imagem, captura com ele mesmo."""
    if mine and os.name=='nt':
        try:
            box=monitor(point);whole=por_janelas(box,windows()[0])
            if whole is not None:ultima.update(por='janelas',tentativas=[]);shoot.limpa=True;return whole,(box[0],box[1])
        except Exception as error:print('[Visao] por janelas: '+type(error).__name__)
    with hidden_from_capture(mine) as clean:image,origin=grab(point)
    shoot.limpa=bool(mine) and clean is not False
    if _vazia(image) and mine:image,origin=grab(point);shoot.limpa=False
    return image,origin


def texts(window,seconds=1.2,limit=90):
    """O que a janela informa ao Windows: botoes, avisos e campos, sem senhas."""
    if os.name!='nt' or not window:return []
    from core.windows_accessibility import desktop
    found=[];until=time.monotonic()+seconds
    try:
        with desktop() as root:
            for control in root.window(handle=window['handle']).wrapper_object().iter_descendants(depth=12):
                if time.monotonic()>until or len(found)>=limit:break
                try:
                    if not control.is_visible() or control.element_info.element.CurrentIsPassword:continue
                    text=' '.join(str(control.element_info.name or '').split())
                except Exception:continue
                if len(text)>1 and text not in found:found.append(text[:220])
    except Exception as error:print('[Visao] textos indisponiveis: '+type(error).__name__)
    return found


def look(own=False):
    """{'images':[(bytes, tipo, rotulo)], 'notes':{...}}; `own` mostra o proprio Jarvis."""
    others,mine=windows();front=None if own else next(iter(others),None)
    from core import poder
    if front and not poder.total() and SENSITIVE.search(front['title']):raise ValueError('A janela da frente parece ter senha ou pagamento, então não olhei. Traga outra janela para a frente e peça de novo.')
    center=((front['rect'][0]+front['rect'][2])//2,(front['rect'][1]+front['rect'][3])//2) if front else None
    image,(x,y)=grab(center) if own else shoot(center,mine)
    if _vazia(image):raise ValueError('A captura veio vazia. O aplicativo pode proteger a própria tela.')
    images=[(encode(image,(1600,900)),'image/jpeg','Tela inteira')]
    if front:
        box=[max(0,front['rect'][0]-x),max(0,front['rect'][1]-y),min(image.width,front['rect'][2]-x),min(image.height,front['rect'][3]-y)];cuts=pieces(image,box)
        images+=[(encode(cut,(1400,1000)),'image/jpeg',f'Detalhe {index} de {len(cuts)} da janela da frente') for index,cut in enumerate(cuts,1)]
    else:
        cuts=pieces(image,(0,0,image.width,image.height));images+=[(encode(cut,(1400,1000)),'image/jpeg',f'Detalhe {index} de {len(cuts)}') for index,cut in enumerate(cuts,1)]
    lines=[] if own else texts(front)
    notes={'janela_da_frente':{key:front[key] for key in ('title','app')} if front else None,'outras_janelas':[item['title'] for item in others if item is not front][:10],'textos_informados_pela_janela':lines[:70],
        'trechos_que_podem_ser_problema':[line for line in lines if TROUBLE.search(line)][:12],'o_jarvis_foi_retirado_da_imagem':bool(mine and not own and shoot.limpa)}
    return {'images':images,'notes':notes}
