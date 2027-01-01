"""Central de memoria: ver, corrigir, criar, apagar e pausar o que e lembrado."""
from datetime import datetime
import re
import sqlite3
import unicodedata
from PyQt6.QtCore import Qt,QTimer
from PyQt6.QtWidgets import QComboBox,QHBoxLayout,QLabel,QLineEdit,QListWidget,QListWidgetItem,QPushButton,QTextEdit,QVBoxLayout,QWidget

from core.settings_components import LightSwitch,StatusLabel
from core.ui_assets import glyph

CATEGORIES={'identity':'Sobre você','preferences':'Preferências','projects':'Projetos','relationships':'Pessoas','wishes':'Desejos','notes':'Notas'}


def key_from(text):
    plain=unicodedata.normalize('NFKD',text.casefold());plain=''.join(c for c in plain if not unicodedata.combining(c))
    return re.sub(r'[^a-z0-9]+','_',plain).strip('_')[:48] or 'nota'


class MemoryCenter(QWidget):
    def __init__(self,parent=None):
        super().__init__(parent);from memory import config_manager,memory_manager
        self.config=config_manager;self.store=memory_manager;self._editing=None;self._armed=None
        outer=QVBoxLayout(self);outer.setContentsMargins(0,0,0,0);outer.setSpacing(12)
        top=QHBoxLayout();self.search=QLineEdit();self.search.setPlaceholderText('Buscar no que está salvo');self.search.setAccessibleName('Buscar lembranças');self.search.textChanged.connect(self.reload);top.addWidget(self.search,1)
        self.filter=QComboBox();self.filter.addItem('Todos os assuntos','')
        for key,name in CATEGORIES.items():self.filter.addItem(name,key)
        self.filter.setAccessibleName('Assunto');self.filter.currentIndexChanged.connect(self.reload);top.addWidget(self.filter)
        self.new=QPushButton('Nova lembrança');self.new.setIcon(glyph('pencil'));self.new.clicked.connect(lambda:self.edit(None));top.addWidget(self.new);outer.addLayout(top)
        self.list=QListWidget();self.list.setAccessibleName('Lembranças salvas');self.list.setMinimumHeight(220);self.list.itemActivated.connect(lambda item:self.edit(item.data(Qt.ItemDataRole.UserRole)));self.list.currentItemChanged.connect(self._selection);outer.addWidget(self.list,1)
        self.empty=QLabel();self.empty.setObjectName('settingsMeta');self.empty.setWordWrap(True);outer.addWidget(self.empty)
        self.editor=QWidget();form=QVBoxLayout(self.editor);form.setContentsMargins(0,0,0,0);form.setSpacing(8);line=QHBoxLayout()
        self.kind=QComboBox()
        for key,name in CATEGORIES.items():self.kind.addItem(name,key)
        self.kind.setAccessibleName('Assunto da lembrança');line.addWidget(self.kind);self.title=QLineEdit();self.title.setMaxLength(60);self.title.setPlaceholderText('Do que se trata');self.title.setAccessibleName('Título da lembrança');line.addWidget(self.title,1);form.addLayout(line)
        self.value=QTextEdit();self.value.setPlaceholderText('O que devo lembrar');self.value.setAccessibleName('Texto da lembrança');self.value.setAcceptRichText(False);self.value.setFixedHeight(74);form.addWidget(self.value)
        line=QHBoxLayout();line.addStretch();cancel=QPushButton('Cancelar');cancel.clicked.connect(self.close_editor);line.addWidget(cancel);self.save_button=QPushButton('Salvar');self.save_button.setObjectName('primaryAction');self.save_button.clicked.connect(self.save);line.addWidget(self.save_button);form.addLayout(line)
        self.editor.hide();outer.addWidget(self.editor)
        line=QHBoxLayout();self.change=QPushButton('Corrigir');self.change.setIcon(glyph('pencil'));self.change.clicked.connect(lambda:self.edit(self._current()));line.addWidget(self.change)
        self.remove=QPushButton('Apagar');self.remove.setIcon(glyph('trash-2'));self.remove.clicked.connect(self.delete);line.addWidget(self.remove)
        self.undo=QPushButton('Desfazer');self.undo.setIcon(glyph('rotate-ccw'));self.undo.clicked.connect(self.restore);self.undo.hide();line.addWidget(self.undo);line.addStretch()
        label=QLabel('Pausar memória');label.setObjectName('fieldTitle');line.addWidget(label);self.pause=LightSwitch();self.pause.setAccessibleName('Pausar memória');self.pause.setChecked(self.config.get_memory_paused());self.pause.toggled.connect(self._pause);line.addWidget(self.pause);outer.addLayout(line)
        line=QHBoxLayout();self.history=QLabel();self.history.setObjectName('settingsMeta');self.history.setWordWrap(True);line.addWidget(self.history,1)
        self.clear=QPushButton('Apagar conversas antigas');self.clear.clicked.connect(self.clear_history);line.addWidget(self.clear);outer.addLayout(line)
        self.status=StatusLabel();self.status.setObjectName('connectionState');self.status.setWordWrap(True);outer.addWidget(self.status)
        self._disarm=QTimer(self);self._disarm.setSingleShot(True);self._disarm.setInterval(7000);self._disarm.timeout.connect(self._reset_arm);self._deleted=None
        self.reload()

    def say(self,text,tone='ok'):
        self.status.setProperty('tone',tone);self.status.style().unpolish(self.status);self.status.style().polish(self.status);self.status.setText(text);self.status.setVisible(bool(text))

    def reload(self,*_):
        try:self.store.load_memory(strict=True);rows=self.store.all_entries_for_ui()
        except (OSError,ValueError) as error:
            self.list.clear();self.empty.setText(str(error));self.empty.show();self._selection();return
        words=key_from(self.search.text()).split('_') if self.search.text().strip() else [];kind=self.filter.currentData()
        rows=[row for row in rows if row['category'] in CATEGORIES and (not kind or row['category']==kind) and all(word in key_from(row['key']+' '+row['value']+' '+CATEGORIES[row['category']])  for word in words)]
        self.list.clear()
        for row in rows:
            item=QListWidgetItem(f"{row['value']}\n{CATEGORIES[row['category']]} · {row['key'].replace('_',' ')}"+(f" · {self._day(row['updated'])}" if row['updated'] else ''));item.setData(Qt.ItemDataRole.UserRole,row);self.list.addItem(item)
        self.list.setVisible(bool(rows));self.empty.setText('' if rows else 'Nada encontrado com esses termos.' if words or kind else 'Nenhuma lembrança salva. Conte algo ao Jarvis e peça para lembrar, ou crie uma aqui.');self.empty.setVisible(not rows)
        self._selection();self._history()

    @staticmethod
    def _day(value):
        try:return datetime.fromisoformat(value).strftime('%d/%m/%Y')
        except ValueError:return value

    def _current(self):
        item=self.list.currentItem();return item.data(Qt.ItemDataRole.UserRole) if item else None
    def _selection(self,*_):
        chosen=self._current() is not None and self.list.isVisibleTo(self);self.change.setEnabled(chosen);self.remove.setEnabled(chosen);self._reset_arm()

    def edit(self,row):
        self._editing=row;self.kind.setCurrentIndex(max(0,self.kind.findData(row['category'])) if row else self.kind.findData('notes'));self.kind.setEnabled(row is None)
        self.title.setText(row['key'].replace('_',' ') if row else '');self.title.setEnabled(row is None);self.value.setPlainText(row['value'] if row else '');self.editor.show();self.say('')
        (self.value if row else self.title).setFocus()

    def close_editor(self):self._editing=None;self.editor.hide()

    def save(self):
        value=' '.join(self.value.toPlainText().split());row=self._editing
        if not value:self.say('Escreva o que devo lembrar.','notice');return
        category=row['category'] if row else self.kind.currentData();key=row['key'] if row else key_from(self.title.text() or value)
        try:
            if not row and key in self.store.load_memory(strict=True).get(category,{}):self.say('Já existe uma lembrança com esse título. Corrija a existente ou mude o título.','notice');return
            stored=self.store.update_memory({category:{key:{'value':value}}})
            if self.store._entry_value(stored[category][key])!=value[:self.store.MAX_VALUE_LENGTH].strip() and len(value)<=self.store.MAX_VALUE_LENGTH:raise ValueError('A gravação não foi confirmada.')
        except (OSError,ValueError) as error:self.say(str(error),'error');return
        self.close_editor();self.reload();self.say('Lembrança salva.' if len(value)<=self.store.MAX_VALUE_LENGTH else 'Salva, mas o texto passou do limite e foi abreviado.','ok' if len(value)<=self.store.MAX_VALUE_LENGTH else 'notice')

    def _reset_arm(self):self._armed=None;self.remove.setText('Apagar');self.clear.setText('Apagar conversas antigas')

    def delete(self):
        row=self._current()
        if not row:return
        try:self.store.forget(row['key'],row['category'])
        except (OSError,ValueError) as error:self.say(str(error),'error');return
        self._deleted=row;self.undo.show();self.reload();self.say('Lembrança apagada.')

    def restore(self):
        row=self._deleted
        if not row:return
        try:self.store.update_memory({row['category']:{row['key']:{'value':row['value']}}})
        except (OSError,ValueError) as error:self.say(str(error),'error');return
        self._deleted=None;self.undo.hide();self.reload();self.say('Lembrança recuperada.')

    def _pause(self,on):
        try:self.config.save_memory_paused(on)
        except (OSError,ValueError):self.say('Não consegui salvar. A memória continua como estava.','error');self.pause.blockSignals(True);self.pause.setChecked(not on);self.pause.blockSignals(False);return
        self.say('Memória pausada. Nada novo será guardado; o que já existe continua disponível.' if on else 'Memória ativa.','notice' if on else 'ok')

    def _history(self):
        from core import conversation_memory
        try:count=conversation_memory.count()
        except (OSError,sqlite3.Error):self.history.setText('Histórico de conversas indisponível.');self.clear.setEnabled(False);return
        self.history.setText(f'{count} mensagens guardadas neste perfil para dar continuidade às conversas.' if count else 'Nenhuma conversa guardada.');self.clear.setEnabled(bool(count))

    def clear_history(self):
        if self._armed!='history':self._reset_arm();self._armed='history';self.clear.setText('Confirmar: apagar tudo');self._disarm.start();self.say('Isto apaga as mensagens guardadas. As lembranças acima ficam. Não há como desfazer.','notice');return
        from core import conversation_memory
        self._reset_arm()
        try:conversation_memory.clear()
        except (OSError,sqlite3.Error):self.say('Não consegui apagar as conversas.','error');return
        self._history();self.say('Conversas apagadas.')
