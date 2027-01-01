"""Painel de comando: conversar, falar e trocar de modo sem decorar frases.

Os botoes de modo usam o mesmo caminho do texto e da voz. Assim o resultado e
igual nas tres entradas, e o estado mostrado vem da cena, nunca do clique.
"""
from PyQt6.QtCore import Qt,QSize,pyqtSignal,QTimer,QRectF
from PyQt6.QtGui import QColor,QPainter,QPen,QLinearGradient
from PyQt6.QtWidgets import QHBoxLayout,QLabel,QLineEdit,QPushButton,QVBoxLayout,QWidget,QSizePolicy

from core.hud_glass import PinnedPreviewFrame
from core.settings_style import SETTINGS_STYLE
from core.ui_assets import glyph

# chave: (nome, icone, cor, entrar, sair, o que muda)
MODES={
    'base':('Conversa','message-circle','#69e7f3','','','Conversa e apresentações no núcleo.'),
    'spectro':('Astral','scan-eye','#8f9bff','ativar modo espectro','sair do modo espectro','Presença sobre a área de trabalho: observar, anotar e apontar.'),
    'forge':('Forja','hammer','#ffb35c','ativar modo forja','sair do modo forja','Criar e editar projetos com prévia real.'),
    'ultron':('Segurança','shield-check','#ff6572','ativar protocolo ultron','desativar protocolo ultron','Diagnóstico defensivo deste computador.'),
    'neural':('Neural','brain','#ccadff','','','Buscar nas lembranças e nos registros locais.'),
}
# Ferramentas de cada modo: (texto, pedido). '@' abre algo na tela.
TOOLS={
    'base':(('Agenda','minha agenda'),('Tarefas','minhas tarefas'),('Computador','como está o computador'),('Lembranças','@memory')),
    'spectro':(('O que você vê?','o que você está vendo'),('Limpar marcas','limpe as marcações'),('Mais discreto','fique mais discreto'),('Outro monitor','vá para outro monitor'),('Pausar observação','pare de observar')),
    'forge':(('Projetos','@projects'),('Como está?','qual o progresso'),('Desfazer','desfaça a última versão'),('Salvar','salve'),('Exportar','exporte para a área de trabalho'),('Conta Codex','@codex')),
    'ultron':(),
    'neural':(('Preferências','preferências'),('Projetos','projetos'),('Pessoas','pessoas'),('Tudo que está salvo','@memory')),
}
STYLE=SETTINGS_STYLE+'''
QWidget { background:transparent; }
QLineEdit { min-height:22px; border-radius:18px; padding:7px 18px; font-size:14px; }
QPushButton#mode { background:transparent; border:1px solid transparent; border-radius:14px; padding:5px 12px; color:#a9cde2; font-size:12px; }
QPushButton#mode:hover { background:rgba(24,70,98,150); border-color:#2f7ea6; color:#ffffff; }
QPushButton#mode:focus { border:1px solid #65e8f3; }
QPushButton#mode:checked { background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #471723,stop:.5 #21121c,stop:1 #45141d); color:#ffffff; border:1px solid #ff5865; }
QPushButton#mode:disabled { color:#5d7a8b; }
QPushButton#round { border-radius:18px; padding:0; min-width:36px; max-width:36px; min-height:36px; max-height:36px; }
QPushButton#round[alert="true"] { border-color:#ff5865; }
QPushButton#go { border-radius:18px; padding:0; min-width:44px; max-width:44px; min-height:36px; max-height:36px;
  background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #51cdff,stop:.16 #0782ce,stop:.52 #075393,stop:1 #18a5ea); border-color:#a1edff; }
QPushButton#tool { background:rgba(8,34,56,170); border:1px solid #1d5575; border-radius:11px; padding:3px 11px; font-size:12px; color:#b9dcf0; }
QPushButton#tool:hover { border-color:#65e8f3; color:#ffffff; }
QLabel#dockState { color:#d7f2ff; font-size:12px; font-weight:600; }
QLabel#dockHint { color:#87b1cb; font-size:12px; }
QPushButton#fix { border-radius:12px; padding:4px 12px; font-size:12px; }
'''
STATES={'INITIALISING':('Iniciando','#69e7f3'),'LISTENING':('Escutando','#29e8a1'),'THINKING':('Analisando','#8fd3ff'),'PROCESSING':('Executando','#8fd3ff'),
    'SPEAKING':('Falando','#ffd58a'),'SLEEPING':('Em repouso','#87b1cb'),'OFFLINE':('Modo local','#ffcb6d'),'ERROR':('Falha','#ff667b'),'WARNING':('Atenção','#ffcb6d')}


class LevelMeter(QWidget):
    """Nivel real do microfone ou da voz; parado quando nao ha som."""
    def __init__(self,parent=None):
        super().__init__(parent);self.level=0.;self.color='#69e7f3';self.muted=False;self.setFixedSize(74,20)
    def set_level(self,level,color,muted):
        level=max(0.,min(1.,float(level)))
        if abs(level-self.level)<.01 and color==self.color and muted==self.muted:return
        self.level,self.color,self.muted=level,color,muted;self.update()
    def paintEvent(self,event):
        p=QPainter(self);count=12;step=self.width()/count;middle=(count-1)/2
        for index in range(count):
            shape=(1-abs(index-middle)/(middle+.6))**.7;height=2 if self.muted else 2+self.level*16*shape
            color=QColor('#5d7a8b' if self.muted else self.color);color.setAlpha(110+int(140*min(1,self.level*2)))
            p.fillRect(QRectF(index*step+1,(self.height()-height)/2,step-2.5,height),color)
        p.end()


class CommandDock(PinnedPreviewFrame):
    submitted=pyqtSignal(str);mode_requested=pyqtSignal(str,bool);microphone=pyqtSignal();interrupted=pyqtSignal()
    attach=pyqtSignal();tool_requested=pyqtSignal(str,object);fix_requested=pyqtSignal(str);history_requested=pyqtSignal()

    def __init__(self,parent=None):
        super().__init__(parent);self.setObjectName('commandDock');self.setStyleSheet(STYLE)
        self.setAccessibleName('Painel de comando');self.mode='base';self._pending=None;self._reason='';self._history=[];self._cursor=0;self._neural=False
        outer=QVBoxLayout(self);outer.setContentsMargins(22,14,22,14);outer.setSpacing(9)
        top=QHBoxLayout();top.setSpacing(4);self.modes={}
        for key,(name,icon,color,_,_,tip) in MODES.items():
            button=QPushButton(name);button.setObjectName('mode');button.setCheckable(True);button.setIcon(glyph(icon,color));button.setIconSize(QSize(16,16))
            button.setToolTip(tip);button.setAccessibleName('Modo '+name);button.setAccessibleDescription(tip);button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(lambda _=False,k=key:self._choose(k));self.modes[key]=button;top.addWidget(button)
        self.modes['base'].setChecked(True);top.addStretch(1)
        self.meter=LevelMeter();top.addWidget(self.meter);top.addSpacing(8)
        self.state=QLabel('Iniciando');self.state.setObjectName('dockState');top.addWidget(self.state)
        outer.addLayout(top)
        row=QHBoxLayout();row.setSpacing(8)
        self.clip=self._round('paperclip','Anexar foto ou arquivo');self.clip.clicked.connect(self.attach);row.addWidget(self.clip)
        self.input=QLineEdit();self.input.setMaxLength(12000);self.input.setAccessibleName('Mensagem para o Jarvis')
        self.input.setPlaceholderText('Fale ou escreva para o Jarvis');self.input.returnPressed.connect(self.send);self.input.installEventFilter(self);row.addWidget(self.input,1)
        self.mic=self._round('mic','Desligar microfone (F4)');self.mic.clicked.connect(self.microphone);row.addWidget(self.mic)
        self.stop=self._round('square','Interromper (Esc)');self.stop.clicked.connect(self.interrupted);self.stop.hide();row.addWidget(self.stop)
        self.log=self._round('history','Abrir a conversa (Ctrl+L)');self.log.clicked.connect(self.history_requested);row.addWidget(self.log)
        self.go=QPushButton();self.go.setObjectName('go');self.go.setIcon(glyph('send-horizontal','#ffffff'));self.go.setToolTip('Enviar');self.go.setAccessibleName('Enviar mensagem')
        self.go.setCursor(Qt.CursorShape.PointingHandCursor);self.go.clicked.connect(self.send);row.addWidget(self.go)
        outer.addLayout(row)
        self.tools=QWidget();self._tools=QHBoxLayout(self.tools);self._tools.setContentsMargins(2,0,2,0);self._tools.setSpacing(6);outer.addWidget(self.tools);self._tools_for=None
        note=QHBoxLayout();note.setSpacing(10)
        self.hint=QLabel();self.hint.setObjectName('dockHint');self.hint.setWordWrap(True);self.hint.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Preferred);note.addWidget(self.hint,1)
        self.fix=QPushButton();self.fix.setObjectName('fix');self.fix.setCursor(Qt.CursorShape.PointingHandCursor);self.fix.clicked.connect(lambda:self.fix_requested.emit(self._reason));note.addWidget(self.fix)
        self.note=QWidget();self.note.setLayout(note);note.setContentsMargins(4,0,4,0);self.note.hide();outer.addWidget(self.note)
        self._timeout=QTimer(self);self._timeout.setSingleShot(True);self._timeout.setInterval(20000);self._timeout.timeout.connect(self._mode_timeout)
        self._clear=QTimer(self);self._clear.setSingleShot(True);self._clear.timeout.connect(lambda:self.show_note(''))
        self._connection_note='';self._show_tools('base')
        # Clicar num botao nao tira o teclado do campo; Tab continua passando por todos.
        for button in self.findChildren(QPushButton):button.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.setFocusProxy(self.input)

    def _show_tools(self,mode):
        if mode==self._tools_for:return
        self._tools_for=mode
        while self._tools.count():
            item=self._tools.takeAt(0)
            if item.widget():item.widget().deleteLater()
        for label,command in TOOLS.get(mode,()):
            button=QPushButton(label);button.setObjectName('tool');button.setFocusPolicy(Qt.FocusPolicy.TabFocus);button.setCursor(Qt.CursorShape.PointingHandCursor);button.setAccessibleName(label)
            button.clicked.connect(lambda _=False,c=command,b=button:self.tool_requested.emit(c,b) if c.startswith('@') else self._send_text(c));self._tools.addWidget(button)
        self._tools.addStretch(1);self.tools.setVisible(bool(TOOLS.get(mode)) and not getattr(self,'_slim',False))
        parent=self.parentWidget()
        if parent and self.isVisible():self.place(parent.width(),parent.height())

    def set_slim(self,value):
        """So a caixa de texto, o microfone e o envio."""
        if value==getattr(self,'_slim',False):return
        self._slim=value
        for widget in (*self.modes.values(),self.meter,self.state,self.clip,self.log):widget.setVisible(not value)
        self.tools.setVisible(not value and bool(TOOLS.get(self.mode)));self.layout().setContentsMargins(*((16,11,16,11) if value else (22,14,22,14)));self.layout().setSpacing(4 if value else 9)
        parent=self.parentWidget()
        if parent:self.place(parent.width(),parent.height())

    def refresh_icons(self):
        for key,button in self.modes.items():button.setIcon(glyph(MODES[key][1],MODES[key][2]))
        for button,icon in ((self.clip,'paperclip'),(self.log,'history'),(self.stop,'square')):button.setIcon(glyph(icon))
        self.mic.setProperty('alert',None)

    def _round(self,icon,label):
        button=QPushButton();button.setObjectName('round');button.setIcon(glyph(icon));button.setIconSize(QSize(17,17));button.setToolTip(label);button.setAccessibleName(label)
        button.setCursor(Qt.CursorShape.PointingHandCursor);return button

    # -- movimento --------------------------------------------------------
    def resume_motion(self):
        # O painel fica sempre na tela: em repouso, a moldura nao se move.
        if getattr(self,'_lively',False):super().resume_motion()

    def _set_lively(self,value):
        if value==getattr(self,'_lively',False):return
        self._lively=value
        if value:super().resume_motion()
        else:self.suspend_motion();self.update()

    # -- entrada ----------------------------------------------------------
    def send(self):
        text=self.input.text().strip()
        if not text:self.input.setFocus();return
        self._history=(self._history+[text])[-40:];self._cursor=len(self._history);self.input.clear()
        self._send_text(text)

    def _send_text(self,text):
        self.submitted.emit(('o que você lembra sobre '+text) if self._neural and not text.casefold().startswith(('o que','sair','volt')) else text)

    def eventFilter(self,watched,event):
        from PyQt6.QtCore import QEvent
        if watched is self.input and event.type()==QEvent.Type.KeyPress and event.key() in (Qt.Key.Key_Up,Qt.Key.Key_Down) and self._history:
            self._cursor=max(0,min(len(self._history),self._cursor+(-1 if event.key()==Qt.Key.Key_Up else 1)))
            self.input.setText(self._history[self._cursor] if self._cursor<len(self._history) else '');return True
        return super().eventFilter(watched,event)

    def mousePressEvent(self,event):self.input.setFocus();super().mousePressEvent(event)

    def type_text(self,text):
        """Digitar com o painel em primeiro plano escreve no campo, sem clicar antes."""
        if not self.isVisible():return False
        self.input.setFocus();self.input.insert(text);return True

    # -- modos ------------------------------------------------------------
    def _choose(self,key):
        for name,button in self.modes.items():button.setChecked(name==('neural' if self._neural else self.mode))
        if key=='neural':return self.set_neural(not self._neural)
        if self._neural:self.set_neural(False)
        if self._pending or key==self.mode:return
        target=self.mode if key=='base' else key
        self._pending=(key,key!='base');self._busy(True);self.show_note(('Saindo de ' if key=='base' else 'Entrando em ')+MODES[target][0]+'…');self._timeout.start()
        self.mode_requested.emit(target,key!='base')

    def _busy(self,value):
        for button in self.modes.values():button.setEnabled(not value)

    def set_mode(self,mode):
        """Chamado com o estado observado da cena."""
        if mode not in MODES or mode=='neural':return
        changed=mode!=self.mode;self.mode=mode
        if self._pending and mode==self._pending[0]:
            self._pending=None;self._timeout.stop();self._busy(False);self.show_note(MODES[mode][5],seconds=5)
            if self.isVisible():self.input.setFocus()
        if changed or not self._neural:
            for name,button in self.modes.items():button.setChecked(name==('neural' if self._neural else mode))
        if not self._neural:self._show_tools(mode)
        if changed:self.set_accent(MODES[mode][2] if mode!='base' else '#8dcaff')
        if not self._neural:self.input.setPlaceholderText({'forge':'Descreva o que criar ou mudar neste projeto','ultron':'Peça um diagnóstico, monitoramento ou limpeza segura',
            'spectro':'Peça para marcar, anotar ou explicar a janela'}.get(mode,'Fale ou escreva para o Jarvis'))

    def _mode_timeout(self):
        self._pending=None;self._busy(False);self.set_mode(self.mode)
        self.show_note('O modo não respondeu. Veja o motivo em Atividade ou tente novamente.',tone='warning')

    def mode_refused(self,message):
        if not self._pending:return
        self._pending=None;self._timeout.stop();self._busy(False);self.set_mode(self.mode);self.show_note(message,tone='warning',seconds=9)

    def set_neural(self,value):
        self._neural=bool(value)
        for name,button in self.modes.items():button.setChecked(name==('neural' if value else self.mode))
        self.input.setPlaceholderText('Buscar nas lembranças: pessoa, projeto, preferência…' if value else 'Fale ou escreva para o Jarvis')
        self.show_note('A busca usa só o que está salvo neste perfil e mostra a origem.' if value else '',seconds=7)
        self._show_tools('neural' if value else self.mode)
        if value:self.input.setFocus()
        else:self.set_mode(self.mode)

    # -- estado -----------------------------------------------------------
    def set_state(self,state,speaking=False,muted=False,level=0.):
        text,color=STATES.get('SPEAKING' if speaking else state,STATES['INITIALISING'])
        if muted and not speaking and state in ('LISTENING','SLEEPING'):text,color='Microfone desligado','#87b1cb'
        if self.state.text()!=text:self.state.setText(text)
        style=f'color:{color};'
        if self.state.styleSheet()!=style:self.state.setStyleSheet(style)
        self.meter.set_level(level,color,muted)
        busy=speaking or state in ('THINKING','PROCESSING');self._set_lively(busy or self._pending is not None)
        if self.stop.isVisible()!=busy and self.isVisible():self.stop.setVisible(busy)
        if self.mic.property('alert')!=muted:
            self.mic.setProperty('alert',muted);self.mic.setIcon(glyph('mic-off' if muted else 'mic','#ff8791' if muted else '#85dfff'))
            label='Ligar microfone (F4)' if muted else 'Desligar microfone (F4)';self.mic.setToolTip(label);self.mic.setAccessibleName(label)
            self.mic.style().unpolish(self.mic);self.mic.style().polish(self.mic)

    def set_connection(self,message,reason):
        """Aviso permanente enquanto a IA estiver fora, com a acao que resolve."""
        self._reason=reason or '';self._connection_note=message or ''
        self.fix.setText({'no_key':'Conectar IA','invalid_key':'Trocar chave'}.get(reason,'Tentar agora'))
        self.show_note('')

    def show_note(self,text,tone='info',seconds=0):
        from core.accentuation import accent
        text=accent(text) if text else '';self._clear.stop();shown=text or self._connection_note
        self.hint.setText(shown);self.hint.setStyleSheet('color:#ffcb6d;' if tone=='warning' or not text and shown else '')
        self.fix.setVisible(bool(shown) and not text and self._reason not in ('','connecting'))
        self.note.setVisible(bool(shown))
        if text and seconds:self._clear.start(int(seconds*1000))
        parent=self.parentWidget()
        if parent:self.place(parent.width(),parent.height())

    def place(self,width,height):
        w=min(620 if getattr(self,'_slim',False) else 980,width-36);self.setFixedWidth(max(420,w));compact=w<760
        for key,button in self.modes.items():button.setText('' if compact else MODES[key][0])
        h=self.layout().heightForWidth(self.width()) if self.layout().hasHeightForWidth() else self.sizeHint().height()
        h=max(h,self.minimumSizeHint().height());self.resize(self.width(),h);self.move((width-self.width())//2,height-h-16)
