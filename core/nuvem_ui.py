"""Backup na conta e recuperação opcional do formato antigo."""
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
    """Importa uma cópia antiga que ainda está protegida pelo PIN original."""
    pronto=pyqtSignal(bool,str)
    def __init__(self,window):
        super().__init__(window);from core.settings_style import SETTINGS_STYLE
        self.setWindowFlag(Qt.WindowType.FramelessWindowHint);self.setModal(True);self.setStyleSheet(SETTINGS_STYLE+'QDialog { border:1px solid #2a7fae; }');self.setFixedWidth(430);box=QVBoxLayout(self);box.setContentsMargins(26,24,26,22);box.setSpacing(12)
        head=QHBoxLayout();mark=QLabel();mark.setPixmap(symbol_pixmap('key-round','#85dfff',30));mark.setFixedSize(34,34);head.addWidget(mark);title=QLabel('Importar conexões antigas');title.setObjectName('folhaTitulo');head.addWidget(title,1);box.addLayout(head)
        text=QLabel('Digite o PIN usado naquela cópia. Depois da importação, as conexões ficam no backup da sua conta.');text.setObjectName('folhaTexto');text.setWordWrap(True);box.addWidget(text)
        self.pin=QLineEdit();self.pin.setEchoMode(QLineEdit.EchoMode.Password);self.pin.setPlaceholderText('PIN do backup antigo');self.pin.setAccessibleName('PIN do backup antigo');self.pin.setMaxLength(64);box.addWidget(self.pin)
        self.notice=QLabel();self.notice.setObjectName('folhaEstado');self.notice.setWordWrap(True);self.notice.hide();box.addWidget(self.notice);row=QHBoxLayout();later=QPushButton('Agora não');later.clicked.connect(self.reject);row.addWidget(later);self.go=QPushButton('Importar');self.go.setObjectName('folhaPrincipal');self.go.setDefault(True);self.go.clicked.connect(self.enviar);row.addWidget(self.go,1);box.addLayout(row);self.pronto.connect(self._fim);self.pin.setFocus()

    def _diz(self,text):self.notice.setText(text);self.notice.setVisible(bool(text))

    def enviar(self):
        from core.nuvem import nuvem
        pin=self.pin.text().strip()
        if not pin:self._diz('Digite o PIN do backup antigo.');return
        self.go.setEnabled(False);self._diz('Conferindo…')
        def work():
            try:
                cloud=nuvem();cloud.abrir_com_pin(pin);cloud.salvar_agora()
                good,text=True,'Conexões antigas importadas e backup salvo.'
            except ValueError as error:good,text=False,str(error)
            except Exception as error:good,text=False,'Não consegui agora ('+type(error).__name__+'). Confira a internet.'
            try:self.pronto.emit(good,text)
            except RuntimeError:pass
        threading.Thread(target=work,daemon=True,name='NuvemPin').start()

    def _fim(self,good,text):
        self.go.setEnabled(True);self._diz(text);self.pin.clear()
        if good:QTimer.singleShot(1100,self.accept)


class FaixaNuvem(QWidget):
    """Mostra os salvamentos confirmados e os itens pendentes."""
    feito=pyqtSignal(str)
    def __init__(self,hub):
        super().__init__();self.hub=hub;self.setObjectName('faixaNuvem');row=QHBoxLayout(self);row.setContentsMargins(14,8,10,8);row.setSpacing(12);mark=QLabel();mark.setPixmap(symbol_pixmap('cloud-upload','#85dfff',24));mark.setFixedSize(26,26);row.addWidget(mark)
        words=QVBoxLayout();words.setSpacing(1);self.titulo=QLabel();self.titulo.setObjectName('fieldTitle');words.addWidget(self.titulo);self.detalhe=QLabel();self.detalhe.setObjectName('settingsMeta');self.detalhe.setWordWrap(True);words.addWidget(self.detalhe);row.addLayout(words,1)
        self.pin=QPushButton('Importar backup antigo');self.pin.clicked.connect(self._pin);row.addWidget(self.pin);self.agora=QPushButton('Salvar agora');self.agora.clicked.connect(self._salvar);row.addWidget(self.agora);self.chave=LightSwitch();self.chave.setAccessibleName('Salvar na minha conta');self.chave.toggled.connect(self._ligar);row.addWidget(self.chave);self.feito.connect(self._pronto);self.refresh()

    def refresh(self):
        from core.nuvem import nuvem
        try:now=nuvem().estado()
        except Exception:now={'ligada':True,'aviso':'Backup indisponível agora.'}
        on=now['ligada'];self.chave.blockSignals(True);self.chave.setChecked(on);self.chave.blockSignals(False)
        self.titulo.setText('Backup na sua conta' if on else 'Salvando só neste computador')
        if not on:detail='Ative para salvar configurações e conexões na sua conta.'
        elif not self.agora.isEnabled():detail='Salvando…'
        elif now.get('aviso'):detail=now['aviso']
        elif now.get('trancados'):detail='Há conexões antigas disponíveis para importar.'
        elif not now.get('enviado'):detail='Aguardando o primeiro salvamento neste computador.'
        else:detail=f"Último salvamento confirmado: {_ha(now['enviado'])}."
        self.detalhe.setText(detail);self.pin.setVisible(on and bool(now.get('trancados')));self.agora.setVisible(on)

    def _pin(self):
        PinCard(self.window()).exec();self.refresh()

    def _ligar(self,on):
        from memory.config_manager import mutate_config
        mutate_config(lambda data:data.update(nuvem_desligada=not on));self.refresh()

    def _salvar(self):
        self.agora.setEnabled(False);self.detalhe.setText('Salvando…')
        def work():
            from core.nuvem import nuvem
            from core.painel_api import PanelError
            try:nuvem().salvar_agora();text=''
            except (PanelError,ValueError) as error:text=str(error)
            except Exception as error:
                text='Não consegui concluir o backup. Vou tentar de novo.'
                print('[Nuvem] salvamento:',type(error).__name__)
            try:self.feito.emit(text)
            except RuntimeError:pass
        threading.Thread(target=work,daemon=True,name='NuvemAgora').start()

    def _pronto(self,text):
        from core.nuvem import nuvem
        nuvem().message=text;self.agora.setEnabled(True);self.refresh()
