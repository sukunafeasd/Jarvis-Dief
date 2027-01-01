"""Login do Painel quando a cena 3D nao esta disponivel.

Sem o componente de navegador nao ha como mostrar a pagina do site, entao estes
campos enviam direto para o login oficial. A senha nao e guardada nem registrada.
"""
from pathlib import Path
from PyQt6.QtCore import QUrl,Qt,pyqtSignal
from PyQt6.QtGui import QDesktopServices,QPixmap
from PyQt6.QtWidgets import QFrame,QHBoxLayout,QLabel,QLineEdit,QPushButton,QVBoxLayout
from core import painel_api,themes
from core.settings_style import SETTINGS_STYLE
from core.ui_assets import glyph

LOGO=Path(__file__).resolve().parent/'spatial/palco/img/painel-dief.png'


class LightLogin(QFrame):
    submitted=pyqtSignal(str,str)

    def __init__(self,parent,theme,reason='',identifier=''):
        super().__init__(parent);self.setObjectName('loginLeve');self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground);self.setFixedWidth(452)
        self.setStyleSheet(SETTINGS_STYLE+'\nQFrame#loginLeve{background:#06121d;border:1px solid #1c6f93;border-radius:18px;}QFrame#loginLeve QLabel{background:transparent;border:0;}QFrame#loginLeve QLineEdit{min-height:44px;}')
        box=QVBoxLayout(self);box.setContentsMargins(32,30,32,28);box.setSpacing(10);head=QHBoxLayout();head.setSpacing(14);mark=QLabel();mark.setPixmap(QPixmap(str(LOGO)).scaled(46,46,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation));head.addWidget(mark)
        words=QVBoxLayout();words.setSpacing(2);title=QLabel('Painel Dief');title.setObjectName('settingsTitle');words.addWidget(title);note=QLabel('A mesma conta do site');note.setObjectName('settingsMeta');words.addWidget(note);head.addLayout(words,1);box.addLayout(head);box.addSpacing(10)
        if reason:
            why=QLabel(reason+' Entre de novo para continuar.');why.setWordWrap(True);why.setObjectName('settingsMeta');box.addWidget(why)
        def field(text,widget):
            label=QLabel(text);label.setObjectName('fieldTitle');label.setBuddy(widget);widget.setAccessibleName(text);box.addWidget(label);box.addWidget(widget)
        self.identifier=QLineEdit(identifier);self.identifier.setMaxLength(200);self.identifier.setPlaceholderText('Seu usuário ou e-mail');field('E-mail ou usuário',self.identifier)
        self.password=QLineEdit();self.password.setMaxLength(300);self.password.setEchoMode(QLineEdit.EchoMode.Password);field('Senha',self.password)
        eye=self.password.addAction(glyph('scan-eye'),QLineEdit.ActionPosition.TrailingPosition);eye.setCheckable(True);eye.setToolTip('Mostrar senha');eye.toggled.connect(lambda on:self.password.setEchoMode(QLineEdit.EchoMode.Normal if on else QLineEdit.EchoMode.Password))
        self.message=QLabel();self.message.setWordWrap(True);self.message.setTextFormat(Qt.TextFormat.PlainText);self.message.setStyleSheet('color:#ff8c98;');self.message.hide();box.addWidget(self.message);box.addSpacing(6)
        self.enter=QPushButton('Entrar');self.enter.setObjectName('primaryAction');self.enter.setMinimumHeight(48);self.enter.clicked.connect(self._submit);box.addWidget(self.enter)
        row=QHBoxLayout();row.setSpacing(8)
        for text,path in (('Tenho convite','/?modo=convite'),('Solicitar acesso','/?modo=solicitar-acesso'),('Esqueci a senha','/')):
            button=QPushButton(text);button.setToolTip('Abre o site do Painel no navegador');button.clicked.connect(lambda _=False,p=path:QDesktopServices.openUrl(QUrl(painel_api.site()+p)));row.addWidget(button)
        box.addLayout(row);self.identifier.returnPressed.connect(self.password.setFocus);self.password.returnPressed.connect(self._submit)

    def focus_form(self):(self.password if self.identifier.text() else self.identifier).setFocus()

    def _submit(self):
        identifier,password=self.identifier.text().strip(),self.password.text()
        if not identifier or not password:return self.refuse('Preencha usuário e senha antes de entrar.')
        self.message.hide();self.enter.setEnabled(False);self.enter.setText('Entrando…');self.password.clear();self.submitted.emit(identifier,password)

    def refuse(self,text):
        self.message.setText(text);self.message.show();self.enter.setEnabled(True);self.enter.setText('Entrar');self.password.setFocus();self.adjustSize()

    def finish(self):self.password.clear();self.hide();self.deleteLater()
