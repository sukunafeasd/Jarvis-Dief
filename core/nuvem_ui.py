"""A nuvem da conta: faixa de estado nas Conexoes e o cartao do PIN."""
import threading
import time
from PyQt6.QtCore import QTimer,Qt,pyqtSignal
from PyQt6.QtWidgets import QDialog,QHBoxLayout,QLabel,QLineEdit,QPushButton,QVBoxLayout,QWidget
from core.settings_components import LightSwitch
from core.ui_assets import symbol_pixmap


def _ha(stamp):
    if not stamp:return 'ainda não salvou'
    seconds=max(0,time.time()-stamp);return 'agora mesmo' if seconds<90 else f'há {seconds/60:.0f} min' if seconds<5400 else f'há {seconds/3600:.0f} h' if seconds<129600 else f'há {seconds/86400:.0f} dias'


class PinCard(QDialog):
    """Cria o PIN ou usa o que ja existe. O PIN fica so com a pessoa."""
    pronto=pyqtSignal(bool,str)
    def __init__(self,window,abrir=False):
        super().__init__(window);from core.settings_style import SETTINGS_STYLE
        self.abrir=abrir;self.setWindowFlag(Qt.WindowType.FramelessWindowHint);self.setModal(True);self.setStyleSheet(SETTINGS_STYLE+'QDialog { border:1px solid #2a7fae; }');self.setFixedWidth(430);box=QVBoxLayout(self);box.setContentsMargins(26,24,26,22);box.setSpacing(12)
        head=QHBoxLayout();mark=QLabel();mark.setPixmap(symbol_pixmap('key-round','#85dfff',30));mark.setFixedSize(34,34);head.addWidget(mark);title=QLabel('Trazer suas conexões' if abrir else 'Proteger suas conexões');title.setObjectName('folhaTitulo');head.addWidget(title,1);box.addLayout(head)
        text=QLabel('Suas configurações já chegaram. Digite o PIN que você criou no outro computador para trazer também as contas e chaves.' if abrir else 'Crie um PIN para as suas contas e chaves seguirem a sua conta do Painel. Elas saem daqui embaralhadas com ele: nem o site consegue ler. Se esquecer o PIN, é só conectar tudo de novo.');text.setObjectName('folhaTexto');text.setWordWrap(True);box.addWidget(text)
        self.pin=QLineEdit();self.pin.setEchoMode(QLineEdit.EchoMode.Password);self.pin.setPlaceholderText('PIN com 8 ou mais números ou letras');self.pin.setAccessibleName('PIN das conexões');self.pin.setMaxLength(64);box.addWidget(self.pin);self.again=QLineEdit();self.again.setEchoMode(QLineEdit.EchoMode.Password);self.again.setPlaceholderText('Repita o PIN');self.again.setAccessibleName('Repetir PIN');self.again.setMaxLength(64);box.addWidget(self.again);self.again.setVisible(not abrir)
        self.notice=QLabel();self.notice.setObjectName('folhaEstado');self.notice.setWordWrap(True);self.notice.hide();box.addWidget(self.notice);row=QHBoxLayout();later=QPushButton('Agora não');later.clicked.connect(self.reject);row.addWidget(later);self.go=QPushButton('Trazer' if abrir else 'Criar PIN');self.go.setObjectName('folhaPrincipal');self.go.setDefault(True);self.go.clicked.connect(self.enviar);row.addWidget(self.go,1);box.addLayout(row);self.pronto.connect(self._fim);self.pin.setFocus()

    def _diz(self,text):self.notice.setText(text);self.notice.setVisible(bool(text))

    def enviar(self):
        from core.nuvem import nuvem
        pin=self.pin.text().strip()
        if not self.abrir and pin!=self.again.text().strip():self._diz('Os dois PINs não são iguais.');return
        self.go.setEnabled(False);self._diz('Conferindo…')
        def work():
            try:
                cloud=nuvem();back=cloud.abrir_com_pin(pin) if self.abrir else cloud.criar_pin(pin)
                if not self.abrir:
                    try:cloud.sincronizar()
                    except Exception:pass   # o PIN ja vale; a copia vai na proxima volta
                good,text=True,('Sua conexão voltou.' if len(back)==1 else f'{len(back)} itens voltaram.') if self.abrir else 'PIN criado. Suas conexões seguem a sua conta.'
            except ValueError as error:good,text=False,str(error)
            except Exception as error:good,text=False,'Não consegui agora ('+type(error).__name__+'). Confira a internet.'
            try:self.pronto.emit(good,text)
            except RuntimeError:pass
        threading.Thread(target=work,daemon=True,name='NuvemPin').start()

    def _fim(self,good,text):
        self.go.setEnabled(True);self._diz(text);self.pin.clear();self.again.clear()
        if good:QTimer.singleShot(1100,self.accept)


class FaixaNuvem(QWidget):
    """Uma linha: o que esta salvo na conta, desde quando, e o PIN."""
    feito=pyqtSignal(str)
    def __init__(self,hub):
        super().__init__();self.hub=hub;self.setObjectName('faixaNuvem');row=QHBoxLayout(self);row.setContentsMargins(14,8,10,8);row.setSpacing(12);mark=QLabel();mark.setPixmap(symbol_pixmap('cloud-upload','#85dfff',24));mark.setFixedSize(26,26);row.addWidget(mark)
        words=QVBoxLayout();words.setSpacing(1);self.titulo=QLabel();self.titulo.setObjectName('fieldTitle');words.addWidget(self.titulo);self.detalhe=QLabel();self.detalhe.setObjectName('settingsMeta');self.detalhe.setWordWrap(True);words.addWidget(self.detalhe);row.addLayout(words,1)
        self.pin=QPushButton('Criar PIN');self.pin.clicked.connect(self._pin);row.addWidget(self.pin);self.agora=QPushButton('Salvar agora');self.agora.clicked.connect(self._salvar);row.addWidget(self.agora);self.chave=LightSwitch();self.chave.setAccessibleName('Salvar na minha conta');self.chave.toggled.connect(self._ligar);row.addWidget(self.chave);self.feito.connect(self._pronto);self.erro='';self.refresh()

    def refresh(self):
        from core.conta_painel import account
        from core.nuvem import nuvem
        try:now=nuvem().estado()
        except Exception:now={'ligada':True,'pin':False,'trancados':0,'enviado':0}
        on=now['ligada'];name=account().name;self.chave.blockSignals(True);self.chave.setChecked(on);self.chave.blockSignals(False);self.titulo.setText('Tudo salvo na sua conta'+(f', {name}' if name else '') if on else 'Salvando só neste computador')
        self.detalhe.setText(self.erro or ('Ligue para suas configurações, memória e habilidades seguirem você em outro computador.' if not on else f"{now['trancados']} conexões esperando o seu PIN." if now.get('trancados') and not now['pin'] else f"Configurações, memória, habilidades{' e conexões' if now['pin'] else ''}: {_ha(now.get('enviado'))}."+('' if now['pin'] else ' Falta um PIN para levar também as conexões.')))
        self.pin.setText('Digitar PIN' if now.get('trancados') and not now['pin'] else 'Trocar PIN' if now['pin'] else 'Criar PIN');self.pin.setVisible(on);self.agora.setVisible(on)

    def _pin(self):
        from core.nuvem import nuvem
        now=nuvem().estado();card=PinCard(self.window(),abrir=bool(now.get('trancados') and not now['pin']));card.exec();self.refresh()

    def _ligar(self,on):
        from memory.config_manager import mutate_config
        mutate_config(lambda data:data.update(nuvem_desligada=not on));self.erro='';self.refresh()

    def _salvar(self):
        self.agora.setEnabled(False);self.detalhe.setText('Salvando…')
        def work():
            from core.nuvem import nuvem
            try:cloud=nuvem();cloud._sent=0.;cloud.state['pendente']=True;cloud.sincronizar(origem="manual");text=''
            except ValueError as error:text=str(error)
            except Exception as error:text='O site não respondeu agora. Tento de novo sozinho.' if type(error).__name__!='Refused' else 'O site pediu para esperar um pouco. Tento de novo sozinho.'
            try:self.feito.emit(text)
            except RuntimeError:pass
        threading.Thread(target=work,daemon=True,name='NuvemAgora').start()

    def _pronto(self,text):self.erro=text;self.agora.setEnabled(True);self.refresh()
