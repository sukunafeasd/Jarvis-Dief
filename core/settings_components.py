"""Responsive native controls for the observatory settings workspace."""
from PyQt6.QtCore import Qt, QRect, QRectF, QSize, QEvent, QDateTime, QTimer, QPropertyAnimation, QEasingCurve, pyqtProperty, pyqtSignal
from PyQt6.QtGui import QPainter
from PyQt6.QtWidgets import (QWidget, QLabel, QVBoxLayout, QHBoxLayout, QFormLayout,
    QLayout, QWidgetItem, QSizePolicy, QCheckBox)
from core.hud_glass import PinnedPreviewFrame
from core.ui_assets import symbol_pixmap


class StatusLabel(QLabel):
    def __init__(self,parent=None):
        super().__init__(parent);self.setContentsMargins(12,0,0,0)
    def paintEvent(self,event):
        super().paintEvent(event)
        from PyQt6.QtGui import QPainter,QColor
        colors={'ok':'#29e8a1','notice':'#ffcb6d','error':'#ff667b','muted':'#5487a6'}
        p=QPainter(self);p.setRenderHint(QPainter.RenderHint.Antialiasing);p.setPen(Qt.PenStyle.NoPen)
        color=QColor(colors.get(self.property('tone'),'#5487a6'))
        color.setAlpha(30);p.setBrush(color);p.drawEllipse(QRectF(0,self.height()/2-5,10,10))
        color.setAlpha(255);p.setBrush(color);p.drawEllipse(QRectF(2,self.height()/2-3,6,6));p.end()


class LightSwitch(QCheckBox):
    def __init__(self, parent=None):
        super().__init__(parent);self._position=0.0;self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedSize(48,28);self.animation=QPropertyAnimation(self,b'position',self)
        self.animation.setDuration(140);self.animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.toggled.connect(self._toggle)

    @pyqtProperty(float)
    def position(self):return self._position
    @position.setter
    def position(self,value):self._position=value;self.update()
    def _toggle(self,checked):
        self.animation.stop()
        owner=self.window()
        reduced=hasattr(owner,'_config') and owner._config().get('reduce_motion',False)
        if not self.isVisible() or reduced:self.position=float(checked);return
        self.animation.setStartValue(self.position);self.animation.setEndValue(float(checked));self.animation.start()
    def hitButton(self,point):return self.rect().contains(point)
    def setChecked(self,checked):
        super().setChecked(checked)
        # Programmatic rollback may block signals; the thumb must match the state.
        if self.signalsBlocked():
            self.animation.stop();self.position=float(self.isChecked())
    def paintEvent(self,event):
        from PyQt6.QtGui import QPainter,QColor,QPen,QLinearGradient
        p=QPainter(self);p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setOpacity(1 if self.isEnabled() else .45)
        track=QLinearGradient(0,3,0,25)
        track.setColorAt(0,QColor('#056895' if self.isChecked() else '#081929'))
        track.setColorAt(1,QColor('#02b8f2' if self.isChecked() else '#12293c'))
        p.setPen(QPen(QColor('#6ae4ff' if self.isChecked() else '#326285'),1));p.setBrush(track);p.drawRoundedRect(QRectF(2,4,44,20),10,10)
        x=5+24*self.position
        p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor(70,211,255,55));p.drawEllipse(QRectF(x-3,3,22,22))
        p.setBrush(QColor('#e3f8ff' if self.isChecked() else '#91bbda'));p.drawEllipse(QRectF(x,6,16,16))
        if self.hasFocus():
            p.setBrush(Qt.BrushStyle.NoBrush);p.setPen(QPen(QColor('#e3f8ff'),1,Qt.PenStyle.DotLine));p.drawRoundedRect(QRectF(0,1,47,26),12,12)
        p.end()


class TileLayout(QLayout):
    """Two balanced columns with full-width headings/editors and no filter holes."""
    def __init__(self, parent=None):
        super().__init__(parent); self.items=[]; self.setSpacing(12); self.setContentsMargins(4,4,8,16)

    def addItem(self, item): self.items.append(item); self.invalidate()
    def count(self): return len(self.items)
    def itemAt(self, index): return self.items[index] if 0 <= index < len(self.items) else None
    def takeAt(self, index):
        item = self.items.pop(index) if 0 <= index < len(self.items) else None
        self.invalidate(); return item
    def addLayout(self, layout): self.addChildLayout(layout); self.addItem(layout)
    def addStretch(self, stretch=0): pass
    def insertWidget(self, index, widget):
        self.addChildWidget(widget); self.items.insert(index, QWidgetItem(widget)); self.invalidate()
    def expandingDirections(self): return Qt.Orientation.Horizontal
    def hasHeightForWidth(self): return True
    def heightForWidth(self, width): return self._arrange(QRect(0,0,width,0), False)
    def minimumSize(self): return QSize(280,0)
    def sizeHint(self): return QSize(900,self.heightForWidth(900))
    def setGeometry(self, rect): super().setGeometry(rect); self._arrange(rect, True)

    def _arrange(self, rect, apply):
        margins=self.contentsMargins(); width=max(1,rect.width()-margins.left()-margins.right())
        x=rect.x()+margins.left(); y=rect.y()+margins.top(); gap=self.spacing()
        columns=2 if width>=880 else 1
        tile_width=(width-gap*(columns-1))//columns
        pending=[]
        def height(item,w):
            return max(item.minimumSize().height(), item.heightForWidth(w) if item.hasHeightForWidth() else item.sizeHint().height())
        def flush():
            nonlocal y,pending
            if not pending:return
            h=max(height(item,tile_width) for item in pending)
            for column,item in enumerate(pending):
                if apply:item.setGeometry(QRect(x+column*(tile_width+gap),y,tile_width,h))
            y+=h+gap; pending=[]
        for item in self.items:
            widget=item.widget()
            if widget and widget.isHidden():continue
            if widget and widget.property('connectionTile'):
                pending.append(item)
                if len(pending)==columns:flush()
            else:
                flush(); h=height(item,width)
                if apply:item.setGeometry(QRect(x,y,width,h))
                y+=h+gap
        flush()
        return y-rect.y()+margins.bottom()


class SettingsSection(PinnedPreviewFrame):
    def __init__(self, title, subtitle='', icon='settings-2', parent=None):
        super().__init__(parent); self.setObjectName('settingsSection')
        self.outer=QVBoxLayout(self); self.outer.setContentsMargins(20,16,20,18); self.outer.setSpacing(12)
        heading=QHBoxLayout(); heading.setSpacing(12)
        mark=QLabel(); mark.setPixmap(symbol_pixmap(icon,size=26));mark.setFixedSize(30,34);heading.addWidget(mark)
        labels=QVBoxLayout();labels.setSpacing(2)
        name=QLabel(title);name.setObjectName('sectionHeading'); labels.addWidget(name)
        if subtitle:
            hint=QLabel(subtitle);hint.setObjectName('settingsMeta');hint.setWordWrap(True);labels.addWidget(hint)
        heading.addLayout(labels,1);heading.setAlignment(Qt.AlignmentFlag.AlignTop);self.outer.addLayout(heading)
        self.form=QFormLayout();self.form.setContentsMargins(0,6,0,0);self.form.setHorizontalSpacing(22);self.form.setVerticalSpacing(12)
        self.form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        self.form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows);self.outer.addLayout(self.form)
        self.outer.setAlignment(Qt.AlignmentFlag.AlignTop)


def field_label(title, description='', icon='settings-2'):
    widget=QWidget(); row=QHBoxLayout(widget);row.setContentsMargins(0,0,0,0);row.setSpacing(10)
    mark=QLabel();mark.setPixmap(symbol_pixmap(icon,size=21));mark.setFixedSize(28,30);row.addWidget(mark)
    labels=QVBoxLayout();labels.setSpacing(2)
    text=QLabel(title);text.setWordWrap(True);text.setObjectName('fieldTitle');labels.addWidget(text)
    if description:
        detail=QLabel(description);detail.setWordWrap(True);detail.setObjectName('settingsMeta');labels.addWidget(detail)
    row.addLayout(labels,1);widget.setFixedWidth(300)
    # A linha do formulario usa a altura do campo; sem isto a explicacao era cortada.
    widget.ensurePolished();widget.setMinimumHeight(max(34,row.heightForWidth(300)))
    return widget


class NucleoGravado(QWidget):
    """O holograma gravado, na cor do tema. Surge na hora e nao pede uma segunda cena 3D a placa.
    Os quadros sao abertos em outra linha: a tela principal nao sente."""
    _quadro=pyqtSignal(object)
    def __init__(self,parent=None):
        super().__init__(parent);self._picture=None;self._moving=False;self._reduced=False;self._worker=None;self._quadro.connect(self._show);self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    def mover(self,visible,reduced):
        self._reduced=reduced;self._moving=visible
        if visible and (self._worker is None or not self._worker.is_alive()):
            import threading
            self._worker=threading.Thread(target=self._trabalhar,daemon=True,name='NucleoGravado');self._worker.start()

    def _trabalhar(self):
        import time
        from PyQt6.QtGui import QImage
        from core import light_stage,themes
        start=time.monotonic()
        try:stage=light_stage.LightStage()          # um so deste cartao: o da tela principal nao e dividido entre linhas
        except (OSError,ValueError,KeyError,ImportError):return
        while self._moving:
            at=time.monotonic();stage.theme=themes.current();stage.matrix=None if stage.theme['id']=='prime' else light_stage.recolour(stage.theme)
            image,mode=stage.nucleo(0 if self._reduced else at-start);data=image.tobytes();deep=mode=='RGBA'
            try:self._quadro.emit(QImage(data,image.width,image.height,image.width*(4 if deep else 3),QImage.Format.Format_RGBA8888 if deep else QImage.Format.Format_RGB888).copy())
            except RuntimeError:return
            if self._reduced:return
            time.sleep(max(.01,1/18-(time.monotonic()-at)))

    def _show(self,picture):self._picture=picture;self.update()

    def paintEvent(self,_):
        if self._picture is None:return
        painter=QPainter(self);painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform);side=min(self.width(),self.height());box=QRectF((self.width()-side)/2,(self.height()-side)/2,side,side)
        # Luz se soma ao cartao; o preto da gravacao desaparece.
        if not self._picture.hasAlphaChannel():painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Screen)
        painter.drawImage(box,self._picture,QRectF(self._picture.rect()));painter.end()


class CorePreview(PinnedPreviewFrame):
    """O nucleo no cartao do perfil; so se move enquanto a pagina esta a vista."""
    def __init__(self, hub):
        super().__init__();self.hub=hub;self.setObjectName('corePreview')
        self.setMinimumSize(250,270);self.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Expanding)
        self.layout_box=QVBoxLayout(self);self.layout_box.setContentsMargins(12,12,12,12)
        label=QLabel('JARVIS');label.setObjectName('sectionHeading');label.setAlignment(Qt.AlignmentFlag.AlignCenter);self.layout_box.addWidget(label)
        self.view=NucleoGravado(self);self.view.setMinimumSize(180,190);self.view.setMaximumHeight(300);self.view.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Expanding);self.layout_box.addWidget(self.view,1)
        self.caption=QLabel('Núcleo holográfico');self.caption.setObjectName('settingsMeta');self.caption.setAlignment(Qt.AlignmentFlag.AlignCenter);self.layout_box.addWidget(self.caption)

    def sync_preview(self):
        import os
        self.view.mover(self.isVisible() and not self.hub.isMinimized() and os.environ.get('QT_QPA_PLATFORM')!='offscreen',bool(self.hub._config().get('reduce_motion')))

    def showEvent(self,event):super().showEvent(event);self.sync_preview()
    def hideEvent(self,event):self.view.mover(False,False);super().hideEvent(event)

class RailClock(QLabel):
    def __init__(self,parent=None):
        super().__init__(parent);self.setObjectName('railClock');self.timer=QTimer(self)
        self.timer.setInterval(30000);self.timer.timeout.connect(self.refresh);self.refresh()
    def refresh(self):self.setText(QDateTime.currentDateTime().toString('HH:mm\ndd.MM.yyyy'))
    def showEvent(self,event):super().showEvent(event);self.refresh();self.timer.start()
    def hideEvent(self,event):self.timer.stop();super().hideEvent(event)
