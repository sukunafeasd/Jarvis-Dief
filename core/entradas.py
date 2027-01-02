"""Entrada animada de telas do Qt sem travar.

A tela ja chega montada. O que se move e uma foto dela, cortada em blocos que sobem com
profundidade e em ordem; os controles de verdade so aparecem parados, no fim. Nenhum
controle e redesenhado durante o movimento.
"""
import time
from PyQt6.QtCore import QEasingCurve,QPoint,QPointF,QRect,QRectF,Qt,QTimer
from PyQt6.QtGui import QPainter,QPixmap
from PyQt6.QtWidgets import QAbstractScrollArea,QScrollArea,QWidget

CURVA=QEasingCurve(QEasingCurve.Type.OutQuint)


class Bloco:
    __slots__=('foto','lugar','desvio','escala','atraso')
    def __init__(self,foto,lugar,desvio=(0,34),escala=.96,atraso=0.):self.foto=foto;self.lugar=QRectF(lugar);self.desvio=desvio;self.escala=escala;self.atraso=atraso


class Entrada(QWidget):
    """Camada por cima da tela enquanto os blocos chegam. Some sozinha."""
    def __init__(self,host):
        super().__init__(host);self.blocos=[];self.fundo=None;self.antes=None;self.saida=False;self.duracao=.46;self._at=0.;self.ao_fim=None
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents);self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent)
        self.relogio=QTimer(self);self.relogio.setTimerType(Qt.TimerType.PreciseTimer);self.relogio.setInterval(15);self.relogio.timeout.connect(self._passo);self.hide()

    def cobrir(self,area,antes):
        """Ja na frente, com a imagem do que estava na tela: a janela nova surge sem nenhum salto."""
        self.acabar();self.antes=antes;self.setGeometry(area);self._at=time.perf_counter();self.show();self.raise_()

    def sair(self,antes,ao_fim,duracao=.16):
        """O caminho de volta: o que esta atras reaparece por cima da tela."""
        self.acabar();self.antes=antes;self.saida=True;self.duracao=duracao;self.ao_fim=ao_fim;self.fundo=self.parentWidget().grab();self.setGeometry(self.parentWidget().rect());self._at=time.perf_counter();self.show();self.raise_();self.relogio.start()

    def tocar(self,area,fundo,blocos,duracao=.46,ao_fim=None,antes=None):
        self.acabar();self.antes=antes;self.blocos=blocos;self.fundo=fundo;self.duracao=duracao;self.ao_fim=ao_fim;self.setGeometry(area);self._at=time.perf_counter();self.show();self.raise_();self.relogio.start()

    def agora(self):return time.perf_counter()-self._at
    def _passo(self):
        if self.agora()>=self.duracao+max((item.atraso for item in self.blocos),default=0):self.acabar()
        else:self.update()

    def acabar(self):
        if not self.relogio.isActive():
            if self.antes is not None:self.hide();self.antes=None
            return
        # Na saida a imagem fica ate a janela fechar: soltar antes mostraria a tela de novo por um quadro.
        leaving,self.saida=self.saida,False;self.relogio.stop();self.blocos=[]
        if not leaving:self.hide();self.fundo=None;self.antes=None
        work,self.ao_fim=self.ao_fim,None
        if work:work()

    def paintEvent(self,_):
        painter=QPainter(self);now=self.agora();box=QRectF(self.rect())
        if self.antes is not None:
            # A imagem de antes embaixo; a tela nova clareia por cima (ou o contrario, na saida).
            part=min(1.,now/(self.duracao if self.saida else .19)) if self.relogio.isActive() else 0. if not self.saida else 1.
            below,above=(self.fundo,self.antes) if self.saida else (self.antes,self.fundo)
            if below is not None:painter.drawPixmap(box,below,QRectF(below.rect()))
            if above is not None and part>0:painter.setOpacity(part);painter.drawPixmap(box if self.saida else QRectF(QPointF(0,0),above.deviceIndependentSize()),above,QRectF(above.rect()));painter.setOpacity(1.)
        elif self.fundo is not None:painter.drawPixmap(QPointF(0,0),self.fundo)
        for item in self.blocos:
            part=max(0.,min(1.,(now-item.atraso)/self.duracao))
            if not part:continue
            ease=CURVA.valueForProgress(part);painter.setOpacity(min(1.,part*2.4));scale=item.escala+(1-item.escala)*ease;box=item.lugar.translated(-self.x()+item.desvio[0]*(1-ease),-self.y()+item.desvio[1]*(1-ease))
            if scale<.9995:w,h=box.width()*scale,box.height()*scale;box=QRectF(box.center().x()-w/2,box.center().y()-h/2,w,h);painter.drawPixmap(box,item.foto,QRectF(item.foto.rect()))
            else:painter.drawPixmap(box.topLeft(),item.foto)
        painter.end()


def _foto(widget):
    """O widget sem o fundo da janela, na densidade da tela."""
    ratio=widget.devicePixelRatioF();picture=QPixmap(max(1,round(widget.width()*ratio)),max(1,round(widget.height()*ratio)));picture.setDevicePixelRatio(ratio);picture.fill(Qt.GlobalColor.transparent)
    widget.render(picture,QPoint(0,0),flags=QWidget.RenderFlag.DrawChildren);return picture


def _recorte(picture,box):
    ratio=picture.devicePixelRatio();part=picture.copy(QRect(round(box.x()*ratio),round(box.y()*ratio),max(1,round(box.width()*ratio)),max(1,round(box.height()*ratio))));part.setDevicePixelRatio(ratio);return part


def _pecas(page,limit=14):
    """Os cartoes visiveis de uma pagina, em coordenadas dela."""
    root=page.widget() if isinstance(page,QScrollArea) and page.widget() else page;full=page.rect();out=[]
    def walk(widget,depth):
        for child in widget.findChildren(QWidget,options=Qt.FindChildOption.FindDirectChildrenOnly):
            if not child.isVisibleTo(page) or child.isWindow():continue
            box=QRect(child.mapTo(page,QPoint(0,0)),child.size()).intersected(full)
            if box.width()<24 or box.height()<16:continue
            # Um conteiner do tamanho da pagina nao e cartao: entra nele.
            if depth<4 and not isinstance(child,QAbstractScrollArea) and box.height()>full.height()*.8 and box.width()>full.width()*.6:walk(child,depth+1)
            elif depth<4 and isinstance(child,QScrollArea) and child.widget() and child.viewport():walk(child.widget(),depth+1)
            else:out.append(box)
    walk(root,0);kept=[]
    for box in sorted(out,key=lambda item:(item.y()//24,item.x())):
        if not any(other.contains(box) for other in kept):kept.append(box)
    # Blocos que se cruzam ou sobram viram um so, para nada aparecer duas vezes.
    return kept if kept and len(kept)<=limit and not any(a.intersects(b) for i,a in enumerate(kept) for b in kept[i+1:]) else _faixas(kept,full,limit)


def _faixas(boxes,full,limit):
    """Muitos cartoes: junta por linha."""
    rows=[]
    for box in boxes:
        if rows and box.y()<rows[-1].bottom():rows[-1]=rows[-1].united(box)
        else:rows.append(QRect(box))
    return rows[:limit] if rows and len(rows)<=limit else [full]


def blocos(page,host,atraso=0.,passo=.035,desvio=(0,34)):
    """Foto da pagina cortada em cartoes, prontos para voar ate o lugar."""
    picture=_foto(page);at=page.mapTo(host,QPoint(0,0));parts=_pecas(page);covered=parts!=[page.rect()];out=[]
    if covered:
        # O que nao e cartao (textos soltos, linhas) entra junto, por baixo.
        rest=QPixmap(picture);painter=QPainter(rest);painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Clear)
        for box in parts:painter.fillRect(box,Qt.GlobalColor.transparent)
        painter.end();out.append(Bloco(rest,QRect(at,page.size()),(0,0),1.,atraso))
    for index,box in enumerate(parts):out.append(Bloco(_recorte(picture,box),box.translated(at),desvio,.95,atraso+index*passo))
    return out
