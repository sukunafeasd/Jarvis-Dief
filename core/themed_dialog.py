"""Pergunta curta na mesma linguagem visual, com teclado e resposta explicita."""
from PyQt6.QtCore import QEventLoop,Qt
from PyQt6.QtGui import QColor,QPainter
from PyQt6.QtWidgets import QHBoxLayout,QLabel,QPushButton,QVBoxLayout,QWidget

from core.hud_glass import PinnedPreviewFrame
from core.settings_style import SETTINGS_STYLE


class Question(QWidget):
    """Cobre a janela dona; Esc equivale a ultima opcao, a que nao muda nada."""
    def __init__(self,owner,title,text,choices,reduced=False,accent='#7ebcff'):
        super().__init__(owner);self.answer=choices[-1][1];self._loop=QEventLoop();self.setGeometry(owner.rect());self.setStyleSheet(SETTINGS_STYLE);self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.frame=PinnedPreviewFrame(self);self.frame.set_accent(accent);self.frame.set_motion_reduced(reduced);self.frame.setFixedWidth(min(520,owner.width()-40));self.frame.setAccessibleName(title);self.frame.setAccessibleDescription(text)
        layout=QVBoxLayout(self.frame);layout.setContentsMargins(30,26,30,24);layout.setSpacing(14)
        head=QLabel(title);head.setStyleSheet('font-size:20px;font-weight:600;color:#d7f2ff;');layout.addWidget(head);body=QLabel(text);body.setWordWrap(True);body.setTextFormat(Qt.TextFormat.PlainText);layout.addWidget(body)
        row=QHBoxLayout();row.setSpacing(10);row.addStretch();first=None
        for label,value,kind in reversed(choices):
            button=QPushButton(label);button.setCursor(Qt.CursorShape.PointingHandCursor)
            if kind=='primary':button.setObjectName('primaryAction');first=button
            button.clicked.connect(lambda _=False,v=value:self._finish(v));row.addWidget(button)
        layout.addLayout(row);self.frame.adjustSize();self.frame.move((self.width()-self.frame.width())//2,(self.height()-self.frame.height())//2);self._first=first

    def _finish(self,value):self.answer=value;self._loop.quit()
    def keyPressEvent(self,event):
        if event.key()==Qt.Key.Key_Escape:self._loop.quit()
        else:super().keyPressEvent(event)
    def paintEvent(self,event):painter=QPainter(self);painter.fillRect(self.rect(),QColor(1,6,12,175));painter.end()

    def ask(self):
        self.show();self.raise_();(self._first or self).setFocus();self._loop.exec();self.hide();self.deleteLater();return self.answer


def choose(owner,title,text,choices,reduced=False,accent='#7ebcff'):
    """choices: (texto, valor, 'primary'|'secondary'); a ultima nao altera nada."""
    return Question(owner,title,text,choices,reduced,accent).ask()
