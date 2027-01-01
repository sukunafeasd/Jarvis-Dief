"""Nucleo desenhado por Qt, com a mesma interface da cena 3D."""
import time
from PyQt6.QtCore import QPointF,QTimer,pyqtSignal
from PyQt6.QtGui import QPainter
from PyQt6.QtWidgets import QWidget
from core.fui_paint import paint_entry_core


class LightCoreView(QWidget):
    unavailable=pyqtSignal();ready=pyqtSignal();ultron_unavailable=pyqtSignal();neural_finished=pyqtSignal(str)

    def __init__(self,parent=None,document='index.html'):
        super().__init__(parent)
        self.failed=False;self._ready=False;self._payload={};self._started=time.monotonic()
        self._timer=QTimer(self);self._timer.setInterval(50);self._timer.timeout.connect(self.update)
        QTimer.singleShot(0,self._announce)

    def _announce(self):
        if not self._ready:self._ready=True;self.ready.emit()

    def sync(self,payload):
        self._payload={**self._payload,**(payload or {})};self._run()
        self.update()

    def _run(self):
        moving=self.isVisible() and self._payload.get('visible',True) and self._payload.get('motion')!='reduced'
        if moving and not self._timer.isActive():self._timer.start()
        elif not moving:self._timer.stop()

    def sync_environment(self,payload):pass
    def showEvent(self,event):super().showEvent(event);self._run()
    def hideEvent(self,event):self._timer.stop();super().hideEvent(event)
    def stop(self):self._timer.stop()

    def paintEvent(self,event):
        p=QPainter(self);p.setRenderHint(QPainter.RenderHint.Antialiasing)
        speaking=self._payload.get('phase')=='speaking';level=float(self._payload.get('level') or 0)
        radius=min(self.width(),self.height())*.36*(1+(.05*level if speaking else 0))
        seconds=0 if self._payload.get('motion')=='reduced' else (time.monotonic()-self._started)*(1.8 if self._payload.get('phase') in ('thinking','executing') else 1)
        paint_entry_core(p,QPointF(self.width()/2,self.height()/2),radius,seconds);p.end()
