"""Ligar o e-mail com senha de app, sem projeto no Google."""
import threading
from PyQt6.QtCore import QUrl,pyqtSignal
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import QFormLayout,QHBoxLayout,QLabel,QLineEdit,QPushButton,QVBoxLayout,QWidget


class EmailConnection(QWidget):
    """Cartao com endereco e senha de app. So guarda depois de entrar de verdade nos dois servidores."""
    _done=pyqtSignal(bool,str)

    def __init__(self,hub):
        super().__init__();from core.settings_connections import ConnectionRow;from core import correio
        self.hub=hub;self.setProperty('connectionTile',True);outer=QVBoxLayout(self);outer.setContentsMargins(0,0,0,0);outer.setSpacing(0)
        self.row=ConnectionRow('gmail','E-mail','Ler e responder · Gmail, Yahoo, iCloud, UOL e outros',None,self.activate,self.toggle);outer.addWidget(self.row)
        self.editor=QWidget();self.editor.setObjectName('credentialsEditor');box=QVBoxLayout(self.editor);box.setContentsMargins(48,12,16,20);box.setSpacing(10)
        guide=QLabel('1. Abra a página de senhas de app da sua conta do Google.\n2. Se ela pedir, ligue a verificação em duas etapas.\n3. Crie uma senha com o nome Jarvis e cole as 16 letras aqui.');guide.setObjectName('settingsMeta');guide.setWordWrap(True);box.addWidget(guide)
        form=QFormLayout();form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows);form.setSpacing(12);box.addLayout(form)
        self.address=QLineEdit(correio.status()['email']);self.address.setPlaceholderText('voce@gmail.com');self.address.setAccessibleName('Endereço de e-mail');form.addRow('E-mail',self.address)
        self.password=QLineEdit();self.password.setEchoMode(QLineEdit.EchoMode.Password);self.password.setPlaceholderText('Senha de app, não a senha normal');self.password.setAccessibleName('Senha de app');form.addRow('Senha de app',self.password);self.password.returnPressed.connect(self.connect_mail)
        line=QHBoxLayout();line.setSpacing(8);page=QPushButton('Criar senha no Google');page.clicked.connect(lambda:QDesktopServices.openUrl(QUrl(correio.SENHA_DE_APP)));line.addWidget(page)
        self.link=QPushButton('Ligar e-mail');self.link.setObjectName('primaryAction');self.link.clicked.connect(self.connect_mail);line.addWidget(self.link);self.forget=QPushButton('Desligar');self.forget.clicked.connect(self.disconnect_mail);line.addWidget(self.forget);line.addStretch();box.addLayout(line)
        self.notice=QLabel('');self.notice.setObjectName('settingsMeta');self.notice.setWordWrap(True);box.addWidget(self.notice);outer.addWidget(self.editor);self.editor.hide();self._done.connect(self._finish);self.refresh()

    def refresh(self):
        from core import correio
        now=correio.status();self.row.set_state('connected' if now['connected'] else 'disconnected',now['email']+' · lê, responde e envia' if now['connected'] else None,'Testar' if now['connected'] else 'Ligar');self.forget.setVisible(now['connected'])

    def toggle(self):self.editor.setVisible(not self.editor.isVisible())

    def activate(self):
        from core import correio
        value=correio.dados()
        if not value:self.editor.show();self.address.setFocus();return
        self._start(lambda:correio.listar('',1) and 'E-mail respondendo.')

    def connect_mail(self):
        from core import correio
        address,password=self.address.text(),self.password.text();self.password.clear();self._start(lambda:'E-mail ligado: '+correio.conectar(address,password)['email'])

    def disconnect_mail(self):
        from core import correio
        correio.esquecer();self.notice.setText('E-mail desligado. A senha foi apagada deste computador.');self.refresh()

    def _start(self,work):
        self.row.set_state('testing');self.link.setEnabled(False);self.notice.setText('Conferindo com o servidor…')
        def run():
            try:good,text=True,work()
            except ValueError as error:good,text=False,str(error)
            except Exception as error:good,text=False,'Não consegui conferir ('+type(error).__name__+').'
            try:self._done.emit(good,text)
            except RuntimeError:pass
        threading.Thread(target=run,daemon=True,name='CorreioTeste').start()

    def _finish(self,good,text):
        self.link.setEnabled(True);self.notice.setText(text);self.refresh()
        if good:self.editor.hide();self.hub.connection_notice.setText(text)
        else:self.editor.show();self.row.set_state('error',text,'Tentar de novo')
