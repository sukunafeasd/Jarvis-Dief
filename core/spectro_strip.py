"""Controles visiveis do modo Astral, junto do holograma e fora do painel."""
from PyQt6.QtCore import QEvent,QPoint,QSize,Qt,QTimer
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtWidgets import QHBoxLayout,QLabel,QLineEdit,QPushButton,QVBoxLayout

from core.accentuation import accent
from core.command_dock import STYLE
from core.hud_glass import PinnedPreviewFrame
from core.ui_assets import glyph


class SpectroStrip(PinnedPreviewFrame):
    def __init__(self,controller):
        super().__init__();self.controller=controller;self._pinned_open=False;self.input=None
        self.setWindowFlags(Qt.WindowType.Tool|Qt.WindowType.FramelessWindowHint|Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground);self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setWindowTitle('Controles do modo Astral');self.setAccessibleName('Controles do modo Astral');self.setStyleSheet(STYLE);self.set_accent('#8f9bff')
        self.set_motion_reduced(controller.owner.hud.motion_reduced)
        layout=QVBoxLayout(self);layout.setContentsMargins(16,12,16,12);layout.setSpacing(8)
        head=QHBoxLayout();self.state=QLabel();self.state.setObjectName('dockState');self.state.setTextFormat(Qt.TextFormat.PlainText);head.addWidget(self.state,1)
        self.buttons={}
        for key,icon,label,action in (('watch','eye-off','Pausar observação',self._watch),('undo','rotate-ccw','Desfazer o último ajuste do holograma',lambda:self._do('undo_presence')),
                ('clear','trash-2','Limpar marcas e notas',lambda:self._do('clear')),('exit','log-out','Voltar ao painel (Ctrl+Alt+Shift+F12)',lambda:QTimer.singleShot(0,controller._emergency))):
            button=QPushButton();button.setObjectName('round');button.setIcon(glyph(icon));button.setIconSize(QSize(16,16));button.setToolTip(label);button.setAccessibleName(label)
            button.setCursor(Qt.CursorShape.PointingHandCursor);button.clicked.connect(lambda _=False,run=action:run());self.buttons[key]=button;head.addWidget(button)
        layout.addLayout(head)
        row=QHBoxLayout();row.setSpacing(8);self.input=QLineEdit();self.input.setMaxLength(2000);self.input.setPlaceholderText('Peça algo sobre esta janela');self.input.setAccessibleName('Mensagem para o Jarvis')
        self.input.returnPressed.connect(self._send);row.addWidget(self.input,1)
        self.pin=QPushButton();self.pin.setObjectName('round');self.pin.setIcon(glyph('pencil'));self.pin.setToolTip('Mostrar o texto como nota na tela');self.pin.setAccessibleName('Mostrar como nota');self.pin.clicked.connect(self._note);row.addWidget(self.pin)
        self.go=QPushButton();self.go.setObjectName('go');self.go.setIcon(glyph('send-horizontal','#ffffff'));self.go.setToolTip('Enviar');self.go.setAccessibleName('Enviar mensagem');self.go.clicked.connect(self._send);row.addWidget(self.go)
        layout.addLayout(row)
        self.reply=QLabel();self.reply.setObjectName('dockHint');self.reply.setWordWrap(True);self.reply.setTextFormat(Qt.TextFormat.PlainText);self.reply.hide();layout.addWidget(self.reply)
        self.setFixedWidth(400);self.input.installEventFilter(self)
        self._fade=QTimer(self);self._fade.setSingleShot(True);self._fade.setInterval(9000);self._fade.timeout.connect(self._rest)
        self._watching=None

    def open(self,hold=False):
        self._pinned_open=self._pinned_open or hold;self.refresh();self.place();self.show();self.raise_()
        from core.spectro_annotations import exclude_capture
        if not getattr(self,'_excluded',None):self._excluded=exclude_capture(self)
        self._fade.start()

    def toggle(self):
        if self.isVisible():self._pinned_open=False;self.hide()
        else:self.open()

    def _rest(self):
        if self.underMouse() or self.input.hasFocus() or self.input.text() or self._pinned_open:self._fade.start();self._pinned_open=False;return
        self.hide()

    def place(self):
        window=self.controller.window
        if window is None:return
        self.adjustSize();rect=window.destination_rect();screen=QGuiApplication.screenAt(rect.center()) or window.screen();area=screen.availableGeometry()
        x=max(area.left()+8,min(rect.center().x()-self.width()//2,area.right()-self.width()-8))
        above=rect.top()-self.height()-6;below=rect.bottom()+6
        self.move(x,above if above>=area.top()+8 else below if below+self.height()<=area.bottom()-8 else area.top()+8)

    def refresh(self):
        observer=self.controller.observer;watching=bool(observer and observer.enabled)
        app=str(observer.current.get('app') or '') if watching else ''
        text='Observando '+app if app else 'Clique na janela a observar' if watching else 'Observação pausada'
        if self.state.text()!=text:self.state.setText(text);self.state.setStyleSheet('color:#29e8a1;' if app else 'color:#87b1cb;' if watching else 'color:#ffcb6d;')
        if watching!=self._watching:
            self._watching=watching;button=self.buttons['watch'];label='Pausar observação' if watching else 'Voltar a observar'
            button.setIcon(glyph('eye-off' if watching else 'scan-eye'));button.setToolTip(label);button.setAccessibleName(label)
        self.buttons['undo'].setEnabled(bool(self.controller._presence_history))
        annotations=self.controller.annotations
        self.buttons['clear'].setEnabled(bool(annotations and annotations.snapshot().get('count',0) or observer and observer.target))

    def say(self,text):
        """Resposta do Jarvis: o painel esta escondido e a pessoa pode estar sem som."""
        text=accent(' '.join(str(text).split()));self.reply.setText(text[:320]+('…' if len(text)>320 else ''));self.reply.setVisible(bool(text));self.open(hold=True)

    def _do(self,operation,settings=None):
        try:self.controller.apply(operation,settings or {});self.reply.hide()
        except (ValueError,OSError) as error:self.say(error)
        self.open();self._give_back()

    def _give_back(self):
        """Devolve o foco a janela em que a pessoa estava, para a observacao continuar nela."""
        handle=self.controller._last_handle
        if not handle:return
        try:
            import win32gui
            if win32gui.IsWindow(handle):win32gui.SetForegroundWindow(handle)
        except Exception:return          # o Windows pode negar; a pessoa clica na janela
        if self.controller.observer:self.controller.observer.at=0

    def _watch(self):self._do('privacy' if self._watching else 'resume_observation')

    def _note(self):
        text=self.input.text().strip()
        if not text:self.input.setFocus();return
        self.input.clear();self._do('note',{'text':text})

    def _send(self):
        text=self.input.text().strip()
        if not text:self.input.setFocus();return
        send=getattr(self.controller.owner,'_terminal_send',None)
        if send is None:return
        self.input.clear();self.reply.setText('Enviado. Aguardando resposta…');self.reply.show();self.open();self._give_back()
        # A pergunta costuma ser sobre a janela: espera a leitura dela, com limite.
        self._attempts=0;self._deliver=QTimer(self);self._deliver.setSingleShot(True);self._deliver.setInterval(250)
        def deliver():
            observer=self.controller.observer;self._attempts+=1
            if not self.controller._last_handle or observer is None or not observer.enabled or observer.current.get('ok') or self._attempts>=10:send(text)
            else:self._deliver.start()
        self._deliver.timeout.connect(deliver);deliver()

    def eventFilter(self,watched,event):
        if self.input is not None and watched is self.input and event.type()==QEvent.Type.KeyPress and event.key()==Qt.Key.Key_Escape:self.input.clear();self.hide();return True
        return super().eventFilter(watched,event)
