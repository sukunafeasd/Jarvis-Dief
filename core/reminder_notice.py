"""Aviso de lembrete com o Jarvis aberto, acima de qualquer aplicativo."""
from datetime import datetime
from PyQt6.QtCore import Qt,QTimer
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtWidgets import QHBoxLayout,QLabel,QPushButton,QVBoxLayout

from core import reminders
from core.hud_glass import PinnedPreviewFrame
from core.settings_style import SETTINGS_STYLE
from core.ui_assets import symbol_pixmap


class ReminderNotice(PinnedPreviewFrame):
    def __init__(self,item,reduced=False):
        super().__init__();self.item=item;self.alive=True
        self.setWindowFlags(Qt.WindowType.Tool|Qt.WindowType.FramelessWindowHint|Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground);self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setStyleSheet(SETTINGS_STYLE);self.setWindowTitle('Lembrete');self.setAccessibleName('Lembrete: '+item['message']);self.set_accent('#ffd58a');self.set_motion_reduced(reduced)
        layout=QVBoxLayout(self);layout.setContentsMargins(24,18,24,18);layout.setSpacing(10)
        head=QHBoxLayout();mark=QLabel();mark.setPixmap(symbol_pixmap('calendar-days','#ffd58a',18));head.addWidget(mark)
        title=QLabel('LEMBRETE');title.setObjectName('sectionHeading');head.addWidget(title);head.addStretch()
        moment=QLabel(reminders.describe(datetime.fromisoformat(item['at'])));moment.setObjectName('settingsMeta');head.addWidget(moment);layout.addLayout(head)
        text=QLabel(item['message']);text.setWordWrap(True);text.setTextFormat(Qt.TextFormat.PlainText);text.setStyleSheet('font-size:16px;color:#edfaff;');layout.addWidget(text,1)
        row=QHBoxLayout();row.addStretch();later=QPushButton('Adiar 10 min');done=QPushButton('Concluir');done.setObjectName('primaryAction')
        later.clicked.connect(self._later);done.clicked.connect(self.close);row.addWidget(later);row.addWidget(done);layout.addLayout(row)
        self.setFixedWidth(430);self.adjustSize()

    def _later(self):reminders.snooze(self.item['id'],10);self.close()

    def show_at(self,index):
        area=QGuiApplication.primaryScreen().availableGeometry()
        self.move(area.right()-self.width()-18,max(area.top()+18,area.bottom()-(self.height()+12)*(index+1)-6));self.show()

    def closeEvent(self,event):self.alive=False;super().closeEvent(event);QTimer.singleShot(0,self.deleteLater)
