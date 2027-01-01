"""O Astral com corpo: olha para o mouse, voa em arco, encosta na beirada, segue uma janela
e sai da frente sozinho quando a pessoa esta digitando ou abriu algo em tela cheia.

Um relogio lento cuida de tudo. Sem novidade ele nao mexe em nada, nem na placa de video.
"""
import os
import time
from PyQt6.QtCore import QObject,QPoint,QRect,QSize,QTimer
from PyQt6.QtGui import QCursor,QGuiApplication

WINDOWS=os.name=='nt'
FORA=.46          # quanto do holograma some na beirada
MARGEM=70         # distancia do mouse que faz ele sair da beirada


def _janela_ativa():
    """(identificador, retangulo fisico, tela cheia) da janela da frente, ou None."""
    if not WINDOWS:return None
    try:
        import win32api,win32gui,win32process
        handle=win32gui.GetForegroundWindow()
        if not handle or win32gui.GetClassName(handle) in ('Progman','WorkerW','Shell_TrayWnd'):return None
        if win32process.GetWindowThreadProcessId(handle)[1]==os.getpid():return None
        rect=win32gui.GetWindowRect(handle);monitor=win32api.GetMonitorInfo(win32api.MonitorFromWindow(handle,2))['Monitor'];style=win32gui.GetWindowLong(handle,-16)
        return handle,rect,tuple(rect)==tuple(monitor) and not style&0x00C00000
    except Exception:return None


def _retangulo(handle):
    """Onde a janela esta; None se foi fechada, False se esta minimizada."""
    try:
        import win32gui
        if not win32gui.IsWindow(handle):return None
        return False if win32gui.IsIconic(handle) or not win32gui.IsWindowVisible(handle) else win32gui.GetWindowRect(handle)
    except Exception:return None


def _cursor_de_texto():
    """Retangulo fisico de onde a pessoa esta digitando, quando o programa conta."""
    if not WINDOWS:return None
    try:
        import ctypes
        from ctypes import wintypes
        class Info(ctypes.Structure):_fields_=[('size',wintypes.DWORD),('flags',wintypes.DWORD),*((name,wintypes.HWND) for name in ('active','focus','capture','menu','move','caret')),('rect',wintypes.RECT)]
        info=Info();info.size=ctypes.sizeof(info);user=ctypes.windll.user32
        if not user.GetGUIThreadInfo(0,ctypes.byref(info)) or not info.caret:return None
        spot=wintypes.POINT(info.rect.left,info.rect.top);user.ClientToScreen(wintypes.HWND(info.caret),ctypes.byref(spot));return spot.x,spot.y,spot.x+max(2,info.rect.right-info.rect.left),spot.y+max(14,info.rect.bottom-info.rect.top)
    except Exception:return None


class VidaAstral(QObject):
    def __init__(self,controller):
        super().__init__(controller.owner);self.control=controller;self.modo='livre';self.lado='';self.alvo=None;self.dentro=True;self.guardado=None;self._olhou=QPoint(-9999,-9999);self._saiu=0.;self._fugiu=0.;self._janela=None;self._some=0;self.altura=0
        self.timer=QTimer(self);self.timer.setInterval(130);self.timer.timeout.connect(self.tick);self._passo=0

    @property
    def window(self):return self.control.window

    def start(self):self.timer.start()

    def stop(self):self.timer.stop();self.modo='livre';self.alvo=None;self.guardado=None

    # -- onde ele fica ------------------------------------------------------------
    def _area(self):
        rect=self.window.destination_rect();screen=QGuiApplication.screenAt(rect.center()) or self.window.screen();return screen,screen.availableGeometry()

    def _livre(self,screen,side):
        """A beirada so vale onde nao ha outro monitor encostado."""
        area=screen.geometry();x=area.right()+40 if side=='direita' else area.left()-40;return QGuiApplication.screenAt(QPoint(x,area.center().y())) is None

    def beirada(self,side=''):
        screen,area=self._area();rect=self.window.destination_rect();side=side or ('direita' if rect.center().x()>area.center().x() else 'esquerda')
        if not self._livre(screen,side):side='esquerda' if side=='direita' else 'direita'
        if not self._livre(screen,side):return False
        self.modo='beirada';self.lado=side;self.alvo=None;self.altura=rect.center().y();strip=self.control.strip
        if strip and strip.isVisible():strip.hide()
        self._encostar(False);return True

    def _encostar(self,show):
        """show: inteiro para fora da beirada; senao, so uma parte espiando."""
        screen,area=self._area();rect=self.window.destination_rect();size=min(rect.width(),240);y=max(area.top()+8,min(self.altura-size//2,area.bottom()-size-8));full=screen.geometry()
        if self.lado=='direita':x=area.right()-size-10 if show else full.right()-round(size*(1-FORA))
        else:x=area.left()+10 if show else full.left()-round(size*FORA)
        self.dentro=show;self.window.animate_rect(QRect(QPoint(x,y),QSize(size,size)));self.window.animate_opacity(.86 if show else .5)

    def seguir(self,handle):
        """Senta no alto da janela e vai com ela."""
        rect=_retangulo(handle)
        if not rect:return False
        self.modo='janela';self.alvo=handle;self._janela=None;self._sentar(rect);return True

    def _sentar(self,rect):
        from core.marcas import _screen
        box,screen=_screen(rect);area=screen.availableGeometry();size=min(self.window.destination_rect().width(),200);x=box.right()-size-18;y=box.top()-round(size*.62)
        if y<area.top():y=box.top()+34
        target=QRect(max(area.left(),min(x,area.right()-size)),max(area.top(),min(y,area.bottom()-size)),size,size)
        if self._janela is None:self.window.animate_rect(target)
        else:self.window._animation.stop();self.window.setGeometry(target)
        self._janela=rect

    def soltar(self):
        """Volta a flutuar livre, inteiro dentro da tela."""
        if self.modo=='livre':return False
        was=self.modo;self.modo='livre';self.alvo=None
        if was=='beirada' and not self.dentro:self._encostar(True)
        self.dentro=True;return True

    def arrastado(self):
        """A pessoa soltou o holograma: perto da beirada ele encosta; longe, fica livre."""
        point=QCursor.pos();screen=QGuiApplication.screenAt(point) or self.window.screen();full=screen.geometry()
        side='direita' if point.x()>=full.right()-26 else 'esquerda' if point.x()<=full.left()+26 else ''
        if side and self.beirada(side):return
        self.modo='livre';self.alvo=None;self.dentro=True

    # -- o relogio ------------------------------------------------------------------
    def tick(self):
        window=self.window
        if window is None or not self.control.active or not self.control.ready:return
        self._passo+=1
        if window._drag is not None:return
        now=time.monotonic();point=QCursor.pos();self._olhar(window,point)
        if self._passo%4==0:self._tela_cheia(now)
        if self.guardado is not None:return
        if self.modo=='beirada':self._espiar(window,point,now)
        elif self.modo=='janela':self._acompanhar()
        elif self._passo%3==0:self._dar_licenca(window,now)

    def _olhar(self,window,point):
        if (point-self._olhou).manhattanLength()<46:return
        self._olhou=QPoint(point);center=window.geometry().center();dx,dy=point.x()-center.x(),point.y()-center.y();far=max(1.,(dx*dx+dy*dy)**.5);k=min(1.,far/420)
        if hasattr(window.view,'run'):window.view.run(f'palco.olhar({dx/far*k:.2f},{-dy/far*k:.2f})')

    def _ocupado(self):
        hud=self.control.owner.hud;return bool(hud.speaking or hud.state in ('LISTENING','THINKING','PROCESSING') or hud._amp_disp>.06)

    def _espiar(self,window,point,now):
        near=window.geometry().adjusted(-MARGEM,-MARGEM,MARGEM,MARGEM).contains(point)
        if near or self._ocupado():
            self._saiu=now
            if not self.dentro:self._encostar(True)
        elif self.dentro and now-self._saiu>1.6:self._encostar(False)

    def _acompanhar(self):
        rect=_retangulo(self.alvo)
        if rect is None:self.soltar();return
        if rect is False:
            if self.window.destination_opacity()>.1:self.window.animate_opacity(.05)
            self._janela=None;return
        if self._janela is None:self.window.animate_opacity(.86)
        if rect!=self._janela:self._sentar(rect)

    def _tela_cheia(self,now):
        """Jogo ou video em tela cheia: ele se recolhe e volta quando acabar."""
        front=_janela_ativa();full=bool(front and front[2]);self._some=self._some+1 if full else 0
        if full and self._some>=3 and self.guardado is None and self._em_jogo()!='fica':
            window=self.window;self.guardado=(self.modo,self.lado,window.destination_rect(),window.destination_opacity(),self.alvo)
            how=self._em_jogo()
            if how=='canto':
                area=self._area()[1];size=min(window.destination_rect().width(),150);window.animate_rect(QRect(area.right()-size-14,area.top()+14,size,size))
            if not self._ocupado():window.animate_opacity(.42 if how=='canto' else .02)
        elif self.guardado is not None and not full:
            self.modo,self.lado,rect,opacity,self.alvo=self.guardado;self.guardado=None;self.window.animate_opacity(opacity)
            if self._em_jogo()=='canto':self.window.animate_rect(rect)
        elif self.guardado is not None:
            how=self._em_jogo();wanted=.72 if self._ocupado() and how=='canto' else .42 if how=='canto' else .02
            if abs(self.window.destination_opacity()-wanted)>.05:self.window.animate_opacity(wanted)

    def _em_jogo(self):
        from core import ajustes
        return ajustes.valor('jogo')

    def _dar_licenca(self,window,now):
        """Em cima de onde a pessoa digita, muda de lado sozinho."""
        if now-self._fugiu<6:return
        caret=_cursor_de_texto()
        if not caret:return
        from core.marcas import _screen
        box,screen=_screen(caret);rect=window.destination_rect()
        if not rect.adjusted(-18,-18,18,18).intersects(box):return
        area=screen.availableGeometry();gap=24;spots=[QPoint(x,y) for x in (area.right()-rect.width()-gap,area.left()+gap) for y in (area.bottom()-rect.height()-gap,area.top()+gap)];spots=[spot for spot in spots if not QRect(spot,rect.size()).adjusted(-30,-30,30,30).intersects(box)]
        if not spots:return
        self._fugiu=now;window.animate_rect(QRect(min(spots,key=lambda spot:(spot-rect.topLeft()).manhattanLength()),rect.size()))

    def estado(self):return {'livre':'flutuando','beirada':'encostado na beirada '+self.lado,'janela':'preso a uma janela'}[self.modo]
