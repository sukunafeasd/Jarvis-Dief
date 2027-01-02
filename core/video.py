"""Video do Jarvis: ajustes antes do Qt, o que este computador aguenta e o registro.

A cena mede os proprios quadros e avisa aqui. O nivel aprendido vale na proxima
abertura, e `video.log` guarda placa, ritmo e tempos para um diagnostico.
"""
from datetime import datetime
from pathlib import Path
import json
import os
import sys

FLAGS=(
    # O palco fica atras de paineis do proprio Jarvis e nunca recebe o foco; o
    # navegador embutido nao pode concluir por isso que esta escondido.
    '--disable-backgrounding-occluded-windows','--disable-renderer-backgrounding','--disable-background-timer-throttling',
    # Se a placa reiniciar, a cena volta sozinha em vez de cair para o processador.
    '--disable-gpu-process-crash-limit',
)


def _config():
    try:
        from memory.config_manager import load_api_keys
        return load_api_keys()
    except Exception:return {}


def modo():
    """'compativel' (padrao), 'estavel' ou 'direto'.

    Por padrao o Qt troca os quadros direto com a placa (flip). Numa janela do tamanho da tela o
    Windows promove isso a um plano proprio, e ai G-Sync/FreeSync, sobreposicoes e janelas
    semitransparentes piscam preto. No modo estavel e o proprio Windows que compoe cada quadro;
    no compativel, alem disso, a composicao direta e desligada de vez, o que elimina a piscada
    preta mesmo com outra janela por cima. E o padrao porque a piscada incomoda mais que o custo.
    """
    config=_config();value=config.get('video_modo')
    if value in MODOS:return value
    return 'estavel' if config.get('video_compativel') is False else 'compativel'


MODOS=('estavel','compativel','direto')
SEM_TROCA='QT_D3D_NO_FLIP'


def prepare():
    if os.name!='nt':return
    flags=os.environ.get('QTWEBENGINE_CHROMIUM_FLAGS','');wanted=FLAGS
    if modo()!='direto':os.environ.setdefault(SEM_TROCA,'1')
    if modo()=='compativel':wanted+=('--disable-direct-composition',)
    for flag in wanted:
        if flag not in flags.split():flags=(flags+' '+flag).strip()
    os.environ['QTWEBENGINE_CHROMIUM_FLAGS']=flags
    prefer_fast_gpu()


def prefer_fast_gpu():
    """Em notebook com duas placas, pede a mais rapida para o Jarvis.

    E a mesma escolha de Configuracoes > Tela > Elementos graficos. Vale so para os
    executaveis do Jarvis, e uma escolha feita ali pela pessoa nunca e trocada.
    """
    if not os.environ.get('DIEF_MANAGED_ROOT'):return
    try:
        import ctypes,winreg
        name=ctypes.create_unicode_buffer(1024);ctypes.windll.kernel32.GetModuleFileNameW(None,name,1024)
        programs=[name.value,str(Path(sys.prefix)/'Lib/site-packages/PyQt6/Qt6/bin/QtWebEngineProcess.exe')]
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER,r'Software\Microsoft\DirectX\UserGpuPreferences') as key:
            for program in programs:
                if not program:continue
                try:winreg.QueryValueEx(key,program)
                except FileNotFoundError:winreg.SetValueEx(key,program,0,winreg.REG_SZ,'GpuPreference=2;')
    except (OSError,AttributeError,ImportError):pass


class transparente:
    """Janela de vidro precisa da troca direta: e so com ela que o Windows respeita a transparencia.
    O Qt le a escolha quando cria a janela; aqui ela muda so durante esse instante."""
    def __enter__(self):self.antes=os.environ.pop(SEM_TROCA,None);return self
    def __exit__(self,*_):
        if self.antes is not None:os.environ[SEM_TROCA]=self.antes


def steady_window(window):
    """Uma borda de um ponto impede o Windows de tratar a tela cheia como exclusiva."""
    if os.name!='nt':return False
    try:
        import ctypes
        from ctypes import wintypes
        user=ctypes.WinDLL('user32',use_last_error=True);handle=wintypes.HWND(int(window.winId()))
        user.GetWindowLongW.argtypes=(wintypes.HWND,ctypes.c_int);user.SetWindowLongW.argtypes=(wintypes.HWND,ctypes.c_int,ctypes.c_long)
        style=user.GetWindowLongW(handle,-16);border=0x00800000
        if not style or style&border:return False
        user.SetWindowLongW(handle,-16,ctypes.c_long(style|border).value);user.SetWindowPos.argtypes=(wintypes.HWND,wintypes.HWND,*(ctypes.c_int,)*4,wintypes.UINT)
        return bool(user.SetWindowPos(handle,None,0,0,0,0,0x0001|0x0002|0x0004|0x0010|0x0020))
    except (OSError,AttributeError,ValueError):return False


def _dwm(window,attribute,value):
    import ctypes
    from ctypes import wintypes
    data=ctypes.c_int(value);return ctypes.windll.dwmapi.DwmSetWindowAttribute(wintypes.HWND(int(window.winId())),attribute,ctypes.byref(data),4)==0


def _na_pintura(widget,depois):
    """Chama `depois` uma vez, na primeira pintura de `widget`."""
    from PyQt6.QtCore import QEvent,QObject
    class Vigia(QObject):
        def eventFilter(self,_,event):
            if event.type()==QEvent.Type.Paint:widget.removeEventFilter(self);self.deleteLater();depois()
            return False
    widget.installEventFilter(Vigia(widget))


def sem_piscar(window,mostrar,espera=150,pintura=None):
    """Mostra a janela ja pintada. Sem isto o Windows exibe um quadro preto antes do primeiro
    desenho da cena: aqui ele compoe a janela escondida (DWMWA_CLOAK) e so depois a revela.
    Com `pintura`, quem manda revelar e a primeira pintura dele, demore o que demorar."""
    from PyQt6.QtCore import QTimer
    hidden=False
    from core import cacador
    cacador.marcar('mostrar '+(window.windowTitle() or type(window).__name__))
    if os.name=='nt':
        try:_dwm(window,3,1);hidden=_dwm(window,13,1)       # 3: sem a animacao de abrir do proprio Windows
        except (OSError,AttributeError,ValueError,RuntimeError):hidden=False
    from PyQt6.QtCore import Qt
    from contextlib import nullcontext
    glass=window.testAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
    try:
        with transparente() if glass else nullcontext():mostrar()
        # Pinta ja, antes dos outros trabalhos que esperam na fila.
        try:window.repaint()
        except (AttributeError,RuntimeError):pass
    finally:
        if hidden:
            def reveal():
                try:_dwm(window,13,0)
                except (OSError,AttributeError,ValueError,RuntimeError):pass
            # O segundo aviso e so garantia: uma janela escondida para sempre seria pior que uma piscada.
            if pintura is not None:_na_pintura(pintura,lambda:QTimer.singleShot(60,reveal))
            else:QTimer.singleShot(espera,reveal)
            QTimer.singleShot(1500,reveal)
    return hidden


# -- o que a cena mediu ------------------------------------------------------
def _folder():
    from core.local_data import BASE
    return Path(BASE)


def _read():
    try:data=json.loads((_folder()/'video.json').read_text(encoding='utf-8'))
    except (OSError,ValueError):return {}
    return data if isinstance(data,dict) else {}


def learned():
    """Degrau de qualidade que funcionou da ultima vez, ou None."""
    value=_read().get('i')
    return value if type(value) is int and 0<=value<=6 else None


def anotar(text):
    """Uma linha no registro de video."""
    try:
        path=_folder()/'video.log';path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('a',encoding='utf-8') as stream:stream.write(datetime.now().isoformat(timespec='seconds')+' '+str(text)[:300]+'\n')
    except OSError:pass


def record(data):
    """Guarda a medicao. Devolve uma linha para Atividade quando ha algo a dizer."""
    reason=str(data.get('motivo') or '')[:20];card=str(data.get('placa') or '')[:160];marks=data.get('marcas') if isinstance(data.get('marcas'),dict) else {}
    line=f"{datetime.now().isoformat(timespec='seconds')} {reason} nivel={data.get('nivel')}({data.get('i')}) fps={data.get('fps')} placa_ms={data.get('gpu')} pior_ms={data.get('pior')} quedas={data.get('quedas')} tela={data.get('tela')} marcas={json.dumps(marks)} {card}"
    from core import cacador
    cacador.marcar('qualidade '+reason+' '+str(data.get('i')))
    try:
        path=_folder()/'video.log';path.parent.mkdir(parents=True,exist_ok=True)
        if path.exists() and path.stat().st_size>256*1024:path.replace(path.with_suffix('.1.log'))
        with path.open('a',encoding='utf-8') as stream:stream.write(line+'\n')
        if type(data.get('i')) is int and not data.get('fixo') and reason in ('desceu','subiu','ronda','aquecido','placa'):
            level=data['i']-(1 if reason=='subiu' else 0);target=_folder()/'video.json';part=target.with_suffix('.tmp');part.write_text(json.dumps({'i':max(0,level),'placa':card,'fps':data.get('fps')}),encoding='utf-8');part.replace(target)
    except (OSError,TypeError,ValueError):pass
    if reason=='placa':return 'SYS: A placa de vídeo reiniciou a cena. Ela volta sozinha, um pouco mais leve.'
    if reason=='aberto' and software(card):return 'SYS: O Windows não está usando a placa de vídeo. Atualize o driver dela ou use Configurações > Aparência > Modo leve.'
    return ''


def report(lines=30):
    """Ultimas medicoes, para a pessoa colar em uma mensagem."""
    from core.release_identity import VERSION
    import platform
    try:recent=(_folder()/'video.log').read_text(encoding='utf-8').splitlines()[-lines:]
    except OSError:recent=['Sem medições ainda.']
    return '\n'.join([f'Jarvis {VERSION} | {platform.platform()} | vídeo {modo()}',summary(),*recent])


def first_today():
    """A abertura completa acontece uma vez por dia; as outras vao direto ao nucleo."""
    path=_folder()/'video-dia.txt';today=datetime.now().date().isoformat()
    try:
        if path.read_text(encoding='utf-8')==today:return False
    except OSError:pass
    try:path.write_text(today,encoding='utf-8')
    except OSError:pass
    return True


def software(card):
    return any(word in str(card).lower() for word in ('swiftshader','basic render','warp','llvmpipe'))


def summary():
    """Uma frase sobre o video deste computador, para o proprio Jarvis contar."""
    data=_read()
    if not data:return ''
    card=str(data.get('placa') or '').replace('ANGLE (','').split(' Direct3D')[0].split(' (0x')[0].rstrip(' ,');level=('leve','leve','média','média','alta','alta','máxima')[max(0,min(6,int(data.get('i') or 0)))]
    return f"Placa de vídeo {card}; cena em qualidade {level}"+(f", {round(data['fps'])} quadros por segundo" if data.get('fps') else '')
