"""O palco 3D do Jarvis: uma pagina para mundo, nucleo, icones, entrada e modos."""
import json
from urllib.parse import unquote
from PyQt6.QtCore import QRect,QTimer,Qt,pyqtSignal
from PyQt6.QtGui import QColor
from PyQt6.QtWebEngineCore import QWebEngineSettings
from core import themes
from core.spatial_view import SpatialCoreView


def script(value):return json.dumps(value,ensure_ascii=False)


# Qualidade escolhida em Configuracoes; sem escolha, o palco mede a placa e decide.
LEVELS={'leve':0,'media':1,'alta':2,'maxima':3}


class StageView(SpatialCoreView):
    """`solo` mostra so o nucleo sobre fundo transparente; 'tela' mostra so o que ele expoe."""
    action=pyqtSignal(str,str)
    tuned=pyqtSignal(dict)

    def __init__(self,parent,solo=False,quality=None):
        self.solo=solo;self._queue=[];self._theme=None;self._serial=0
        theme=themes.current();colors=''.join(f"&{name}={theme['colors'][key].lstrip('#')[:6]}" for name,key in (('fundo','bg'),('luz','accent'),('luz2','accent2'),('quente','warm'),('texto','text')))
        # A escolha da pessoa manda; sem ela, vale o que este computador ja mostrou aguentar.
        from core import video
        level=str(quality or '');pace=f'&q={LEVELS[level]}' if level in LEVELS else f'&ritmo={learned}' if (learned:=video.learned()) is not None else ''
        super().__init__(parent,'palco.html',query=(('so=tela&q=2' if solo=='tela' else 'so=nucleo&q=1') if solo else 'staged=1'+pace)+colors+'&tema='+theme['id'].partition('-')[0])
        self.page().setBackgroundColor(QColor('transparent') if solo else QColor(themes.current()['colors']['bg']))
        self.page().urlChanged.connect(self._message)
        # A trilha da entrada comeca sozinha, sem esperar um clique.
        self.settings().setAttribute(QWebEngineSettings.WebAttribute.PlaybackRequiresUserGesture,False)
        self.ready.connect(self._flush);self.wear(themes.current());themes.on_change(self.wear)

    def _message(self,url):
        parts=url.fragment().split('/')
        if len(parts)<4 or parts[0]!='jarvis':return
        try:serial=int(parts[-1])
        except ValueError:return
        if serial<=self._serial:return
        self._serial=serial;name,value=parts[1],unquote('/'.join(parts[2:-1]))
        if name=='pronto':
            self._loaded=True
            if self._payload:self.sync(self._payload)
            return self._became_ready()
        if name=='ritmo':
            try:data=json.loads(value)
            except ValueError:return
            return self.tuned.emit(data) if isinstance(data,dict) else None
        self.action.emit(name,value)

    def run(self,code,keep=True):
        """Executa no palco; antes de pronto, guarda na ordem."""
        if not self._alive() or self.failed:return
        if self._ready:self.page().runJavaScript(code)
        elif keep:self._queue=(self._queue+[code])[-60:]

    def _flush(self):
        for code in self._queue:self.page().runJavaScript(code)
        self._queue=[]

    def wear(self,theme,instant=False):
        if self._closing or theme is self._theme:return
        self._theme=theme;self.run(f"palco.setTheme({script(theme if '-' in theme['id'] else theme['id'])},{{instant:{'true' if instant else 'false'}}})")

    def sync(self,payload):
        """So envia o que mudou de verdade; a cena nao precisa ouvir o mesmo estado de novo."""
        merged={**self._payload,**payload}
        if merged==self._payload and getattr(self,'_synced',False):return
        self._synced=self._loaded;super().sync(merged)


class StageCore:
    """O nucleo dentro do palco, com a interface que o HUD ja usava."""
    stage=True
    def __init__(self,view,host):
        self.view=view;self.host=host;self._parent=host;self._shown=True;self._rect=QRect()

    def __getattr__(self,name):return getattr(self.view,name)

    # O palco ocupa a janela inteira; posicao e tamanho chegam pela ancora.
    def setGeometry(self,*value):self._rect=QRect(*value)
    def geometry(self):return self._rect
    def rect(self):return self.host.rect()
    def mapToGlobal(self,point):return self.host.mapToGlobal(point)
    def parentWidget(self):return self._parent
    def setParent(self,parent):self._parent=parent
    def setVisible(self,value):self._shown=bool(value)
    def show(self):self._shown=True
    def hide(self):self._shown=False
    def isVisible(self):return self._shown and self.view.isVisible() and not self.view.failed
    def raise_(self):pass

    def sync(self,payload):
        # O aviso do nucleo viaja em campo proprio: dividir `cue` com o do ambiente
        # fazia os dois se alternarem e o nucleo pulsar sem parar.
        payload={('gesto' if key=='cue' else key):value for key,value in payload.items() if key not in ('visible','color','projection')}
        self.view.sync(payload)
    def sync_environment(self,payload):pass
    def __bool__(self):return True
