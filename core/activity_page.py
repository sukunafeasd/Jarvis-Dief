"""Configuracoes > Atividade: o que foi feito, o que esta marcado e o registro."""
from datetime import datetime
import threading
from PyQt6.QtCore import Qt,pyqtSignal
from PyQt6.QtWidgets import QHBoxLayout,QLabel,QPushButton,QScrollArea,QTextEdit,QVBoxLayout,QWidget

from core.settings_components import SettingsSection,StatusLabel
from core.ui_assets import glyph

STATES={'proposed':('Preparando','muted'),'awaiting_approval':('Aguardando sua confirmação','notice'),'running':('Em andamento','notice'),'succeeded':('Concluída','ok'),
    'failed':('Não concluída','error'),'cancelled':('Cancelada','muted'),'uncertain':('Sem confirmação do resultado','notice'),'interrupted':('Interrompida','notice')}


class ActivityPage(QScrollArea):
    changed=pyqtSignal()

    def __init__(self,hub):
        super().__init__();self.hub=hub;self.setWidgetResizable(True);holder=QWidget();page=QVBoxLayout(holder);page.setContentsMargins(0,0,8,12);page.setSpacing(14)
        self.reminders=SettingsSection('LEMBRETES','Avisos marcados neste computador.','calendar-days');self.reminder_rows=QVBoxLayout();self.reminder_rows.setSpacing(8);self.reminders.outer.addLayout(self.reminder_rows);page.addWidget(self.reminders)
        self.tasks=SettingsSection('TAREFAS EXECUTADAS','Ações locais, com o resultado confirmado e a opção de desfazer.','list-checks');self.task_rows=QVBoxLayout();self.task_rows.setSpacing(8);self.tasks.outer.addLayout(self.task_rows);page.addWidget(self.tasks)
        log=SettingsSection('REGISTRO DA SESSÃO','Etapas e erros reais das ferramentas.','activity');self.log=QTextEdit();self.log.setReadOnly(True);self.log.setAccessibleName('Registro da sessão');self.log.setMinimumHeight(240);log.outer.addWidget(self.log);page.addWidget(log,1)
        self.setWidget(holder);self._signature=None;self._service=None;self.changed.connect(self.refresh)

    def service(self):
        if self._service is None:
            from core.local_operations import service
            self._service=service()
            def relay(_):
                try:self.changed.emit()
                except RuntimeError:pass
            self._service.subscribe(relay)
        return self._service

    @staticmethod
    def _clear(layout):
        while layout.count():
            item=layout.takeAt(0)
            if item.widget():item.widget().deleteLater()

    def _row(self,layout,title,detail,tone,buttons=()):
        row=QWidget();line=QHBoxLayout(row);line.setContentsMargins(0,0,0,0);line.setSpacing(12);texts=QVBoxLayout();texts.setSpacing(2)
        name=QLabel(title);name.setObjectName('fieldTitle');name.setWordWrap(True);name.setTextFormat(Qt.TextFormat.PlainText);texts.addWidget(name)
        state=StatusLabel();state.setObjectName('connectionState');state.setProperty('tone',tone);state.setText(detail);texts.addWidget(state);line.addLayout(texts,1)
        for label,icon,action in buttons:
            button=QPushButton(label);button.setIcon(glyph(icon));button.setCursor(Qt.CursorShape.PointingHandCursor);button.clicked.connect(lambda _=False,run=action:self._act(run));line.addWidget(button)
        layout.addWidget(row)

    def _act(self,run):
        """A acao pode falar com a interface; por isso nao roda na propria interface."""
        def work():
            try:run()
            except Exception as error:self.hub.window._log_sig.emit('SYS: '+(str(error) if isinstance(error,ValueError) else 'Não foi possível concluir esta ação.'))
            self._signature=None
            try:self.changed.emit()
            except RuntimeError:pass
        threading.Thread(target=work,daemon=True,name='ActivityAction').start()

    def refresh(self):
        from core import reminders
        tasks=self.service().recent(12);pending=reminders.upcoming()[:12]
        signature=repr(([(t['id'],t['state'],t['undone'],len(t['steps'])) for t in tasks],[(r['id'],r['at']) for r in pending],datetime.now().date()))
        if signature==self._signature:return
        self._signature=signature;self._clear(self.reminder_rows);self._clear(self.task_rows)
        for item in pending:self._row(self.reminder_rows,item['message'],reminders.describe(datetime.fromisoformat(item['at'])).capitalize(),'ok',(('Cancelar','x',lambda i=item['id']:reminders.cancel(i)),))
        if not pending:self._row(self.reminder_rows,'Nenhum lembrete marcado.','Diga, por exemplo: me lembre de ligar para o médico amanhã às 10h.','muted')
        for task in tasks:
            label,tone=STATES[task['state']]
            if task['undone']:label,tone='Desfeita','muted'
            detail=label+(' · '+task['steps'][-1]['text'] if task['state']=='running' and task['steps'] else '')+(' · '+task['error']['message'] if task['error'] and task['state']!='succeeded' else '')
            buttons=[]
            if task['state'] in ('running','awaiting_approval','proposed'):buttons.append(('Cancelar','x',lambda i=task['id']:self.service().cancel(i)))
            if task['state']=='succeeded' and task['reversible'] and not task['undone']:buttons.append(('Desfazer','rotate-ccw',lambda i=task['id']:self.service().undo(i)))
            values=' · '.join(str(v) for v in task['parameters'].values())
            self._row(self.task_rows,task['title']+(': '+values[:120] if values else ''),detail,tone,buttons)
        if not tasks:self._row(self.task_rows,'Nada executado ainda.','Notas, tarefas, lembretes e aplicativos abertos aparecem aqui.','muted')
