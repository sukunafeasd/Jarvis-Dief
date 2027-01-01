"""Preparacao neutra, sem substituir o nucleo verdadeiro por outro desenho."""
import time
from PyQt6.QtCore import Qt,QPointF,QRectF,QPropertyAnimation,QEasingCurve,QTimer,pyqtProperty
from PyQt6.QtGui import QPainter,QColor,QFont,QRadialGradient
from PyQt6.QtWidgets import QWidget


class OpeningVeil(QWidget):
    def __init__(self,parent):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.alpha=1.;self.started=time.monotonic();self.released=False
        self.hub_visible=True
        self.error=None
        self.timer=QTimer(self);self.timer.timeout.connect(self.update);self.timer.start(66)
        self.fade=QPropertyAnimation(self,b'opacity',self);self.fade.setDuration(220)
        self.fade.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.fade.finished.connect(self.hide)

    @pyqtProperty(float)
    def opacity(self):return self.alpha

    @opacity.setter
    def opacity(self,value):self.alpha=value;self.update()

    def release(self):
        if self.released or self.error:return
        self.released=True;self.fade.setStartValue(1.);self.fade.setEndValue(0.);self.fade.start()

    def fail(self):
        self.error='Nao foi possivel preparar a cena 3D. Reabra o Jarvis.'
        self.fade.stop();self.alpha=1.;self.released=False;self.show();self.raise_()
        self.timer.stop();self.update()

    def hideEvent(self,event):self.timer.stop();super().hideEvent(event)

    def showEvent(self,event):
        if not self.released:self.timer.start(50)
        super().showEvent(event)

    def _light(self):
        from core.graphics_mode import light
        from core import themes
        return themes.installed() and light()

    def paintEvent(self,event):
        """Escuro com uma semente de luz: e dela que o nucleo nasce em seguida."""
        from core.themes import current,display_family
        import math
        c=current()['colors'];painter=QPainter(self);painter.setOpacity(self.alpha);painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(),QColor(c['bg']))
        x,y=self.width()/2,self.height()/2;elapsed=time.monotonic()-self.started
        if self._light() and not self.error:
            # Sem 3D, o holograma gravado ja aparece atras da tela inicial.
            from core import light_stage
            side=0 if self.hub_visible or self.width()<960 else self.width()*.17
            if light_stage.paint(painter,QRectF(self.rect()).translated(-side,0),elapsed,scale=1.36 if side else 1.):painter.end();return
        if self.error:
            painter.setPen(QColor(c['text']));font=QFont(display_family() or 'Segoe UI');font.setPixelSize(18);painter.setFont(font)
            painter.drawText(QRectF(24,y-60,self.width()-48,120),Qt.AlignmentFlag.AlignCenter|Qt.TextFlag.TextWordWrap,self.error);painter.end();return
        beat=.5+.5*math.sin(elapsed*2.6)
        for reach,alpha,name in ((150,34,'accent2'),(64,70,'accent'),(17,200,'accent'),(6,255,'text')):
            glow=QRadialGradient(x,y,reach*(.8+.35*beat));color=QColor(c[name]);color.setAlpha(round(alpha*(.55+.45*beat)));glow.setColorAt(0,color);color=QColor(c[name]);color.setAlpha(0);glow.setColorAt(1,color)
            painter.setPen(Qt.PenStyle.NoPen);painter.setBrush(glow);painter.drawEllipse(QPointF(x,y),reach*1.2,reach*1.2)
        painter.end()
