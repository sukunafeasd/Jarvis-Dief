"""Configuracoes > Sistema: versao, abertura, desempenho e manutencao."""
import json
import os
from pathlib import Path
import platform
import time
from PyQt6.QtCore import Qt,QTimer,pyqtSignal
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtWidgets import QComboBox,QHBoxLayout,QLabel,QProgressBar,QPushButton,QScrollArea,QVBoxLayout,QWidget

from core.release_identity import CHANNEL,VERSION
from core.settings_components import LightSwitch,SettingsSection,StatusLabel,field_label
from core.ui_assets import glyph

DEFAULTS=('ui_color','hud_style','reduce_motion','presentation_hold','panel_sounds_muted','panel_sounds_volume','voice_volume','news_count','morning_brief_enabled',
    'speech_provider','voice_name','push_to_talk_enabled','graphics_mode','auto_download_updates','controle_total','modelo_de_voz')


def set_tone(label,text,tone):
    label.setProperty('tone',tone);label.style().unpolish(label);label.style().polish(label);label.setText(text)


class SystemPage(QScrollArea):
    changed=pyqtSignal(object);browser_done=pyqtSignal(bool,str)

    def __init__(self,hub):
        super().__init__();self.hub=hub;self.setWidgetResizable(True);holder=QWidget();page=QVBoxLayout(holder);page.setContentsMargins(0,0,8,12);page.setSpacing(14)
        self.updates=getattr(hub.window,'_update_service',None);config=hub._config()
        section=SettingsSection('VERSÃO E ATUALIZAÇÃO','A nova versão é baixada, conferida e só entra ao reiniciar.','download');page.addWidget(section)
        self.version=QLabel(f'DIEF JARVIS {VERSION}  ·  canal {CHANNEL.lower()}');self.version.setStyleSheet('font-size:18px;color:#edfaff;');section.outer.insertWidget(1,self.version)
        self.state=StatusLabel();self.state.setObjectName('connectionState');self.state.setWordWrap(True);section.outer.insertWidget(2,self.state)
        self.bar=QProgressBar();self.bar.setRange(0,1000);self.bar.setTextVisible(False);self.bar.setFixedHeight(10)
        self.bar.setStyleSheet('QProgressBar {background:#031321;border:1px solid #285f80;border-radius:4px;} QProgressBar::chunk {background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #0877bd,stop:.7 #29c7ff,stop:1 #b8f4ff);border-radius:3px;}')
        section.outer.insertWidget(3,self.bar)
        row=QHBoxLayout();self.check=QPushButton('Procurar atualização');self.check.setIcon(glyph('refresh-cw'));self.check.clicked.connect(self._check);row.addWidget(self.check)
        self.get=QPushButton('Baixar agora');self.get.setIcon(glyph('download'));self.get.clicked.connect(self._download);row.addWidget(self.get)
        self.restart=QPushButton('Reiniciar e atualizar');self.restart.setObjectName('primaryAction');self.restart.clicked.connect(self._restart);row.addWidget(self.restart);row.addStretch();section.outer.insertLayout(4,row)
        self.automatic=self._switch('Baixar atualizações em segundo plano',config.get('auto_download_updates',True) is not False);self.automatic.toggled.connect(lambda on:self._save(auto_download_updates=on))
        section.form.addRow(field_label('Baixar em segundo plano','Nada é instalado sem você reiniciar.','download'),self.automatic)

        section=SettingsSection('ABERTURA E DESEMPENHO','Como o Jarvis inicia e quanto usa do computador.','power');page.addWidget(section)
        if os.name=='nt':
            hub.autostart=self._switch('Abrir com o Windows',False);hub.autostart_notice=QLabel();hub.autostart_notice.setObjectName('settingsMeta');hub.autostart_notice.setWordWrap(True)
            from core.windows_autostart import enabled
            try:hub.autostart.setChecked(enabled())
            except Exception:hub.autostart.setEnabled(False);hub.autostart_notice.setText('Não consegui consultar a inicialização no Windows.')
            hub.autostart.toggled.connect(hub._set_windows_autostart)
            section.form.addRow(field_label('Abrir com o Windows','Somente nesta conta, sem administrador.','power'),hub.autostart);section.form.addRow(hub.autostart_notice);hub.autostart_notice.setVisible(bool(hub.autostart_notice.text()))
        self.graphics=QComboBox();self.graphics.addItem('Completo: cena 3D','full');self.graphics.addItem('Leve: sem cena 3D','light');self.graphics.setAccessibleName('Modo gráfico')
        self.graphics.setCurrentIndex(1 if config.get('graphics_mode')=='light' else 0);self.graphics.setMaximumWidth(320);self.graphics.currentIndexChanged.connect(self._graphics)
        section.form.addRow(field_label('Modo gráfico','O leve usa menos CPU e ajuda quando o driver de vídeo falha. A Forja exige o completo.','monitor'),self.graphics)
        self.graphics_note=QLabel();self.graphics_note.setObjectName('settingsMeta');self.graphics_note.setWordWrap(True);self.graphics_note.hide();section.form.addRow(self.graphics_note)

        section=SettingsSection('CONTROLE DO COMPUTADOR','O que o Jarvis faz sozinho quando você pede.','shield-check');page.addWidget(section)
        self.control=self._switch('Controle total do computador',config.get('controle_total',True) is not False);self.control.toggled.connect(lambda on:self._save(controle_total=on))
        section.form.addRow(field_label('Controle total','Ligado, ele cria, apaga, instala e executa direto. Desligado, pergunta antes. O que apaga um disco ou o Windows ele sempre pergunta.','shield-check'),self.control)
        self.panel_remote = self._switch('Chat remoto do Painel Dief', bool(config.get('painel_remote_chat')))
        self.panel_remote.toggled.connect(lambda on: self._save(painel_remote_chat=on))
        section.form.addRow(field_label('Chat remoto do Painel', 'Receba comandos da sua conta do Painel neste PC. Ative apenas nos seus computadores.', 'monitor'), self.panel_remote)
        self.relink = QPushButton('Vincular este PC de novo')
        self.relink.clicked.connect(self._relink_panel)
        section.form.addRow(field_label('Computador desvinculado', 'Use depois de remover este PC no site do Painel.', 'monitor'), self.relink)
        shortcut=QLabel('Ctrl+Alt+J chama o Jarvis de qualquer programa e alterna entre o painel e o Astral.');shortcut.setObjectName('settingsMeta');shortcut.setWordWrap(True);section.form.addRow(shortcut)

        section=SettingsSection('MANUTENÇÃO','Diagnóstico e recuperação.','hard-drive');page.addWidget(section)
        self.browser=StatusLabel();self.browser.setObjectName('connectionState');self.browser_button=QPushButton('Preparar');self.browser_button.clicked.connect(self._browser);line=QHBoxLayout();line.addWidget(self.browser,1);line.addWidget(self.browser_button)
        section.form.addRow(field_label('Navegador de automação','Usado pelo WhatsApp e por tarefas na web.','monitor'),self._wrap(line))
        self.admin=StatusLabel();self.admin.setObjectName('connectionState');self.elevate=QPushButton('Reabrir como administrador');self.elevate.clicked.connect(self._elevate);line=QHBoxLayout();line.addWidget(self.admin,1);line.addWidget(self.elevate)
        section.form.addRow(field_label('Permissões do Windows','Só alguns reparos precisam de administrador.','shield-check'),self._wrap(line))
        line=QHBoxLayout();logs=QPushButton('Abrir registros');logs.setIcon(glyph('folder-open'));logs.clicked.connect(self._logs);line.addWidget(logs)
        copy=QPushButton('Copiar diagnóstico');copy.setIcon(glyph('file-text'));copy.setToolTip('Versões e estados, sem contas, chaves nem conversas.');copy.clicked.connect(self._copy);line.addWidget(copy);line.addStretch()
        section.form.addRow(field_label('Suporte','Registros locais, sem conteúdo pessoal.','file-text'),self._wrap(line))
        self.reset=QPushButton('Restaurar preferências');self.reset.setIcon(glyph('rotate-ccw'));self.reset.clicked.connect(self._reset);line=QHBoxLayout();line.addWidget(self.reset);line.addStretch()
        section.form.addRow(field_label('Padrão de fábrica','Aparência, voz, sons e rotina. Contas, chave, nome, memória e conversas ficam.','rotate-ccw'),self._wrap(line))
        self.notice=QLabel();self.notice.setObjectName('connectionNotice');self.notice.setWordWrap(True);page.addWidget(self.notice);page.addStretch();self.setWidget(holder)
        self.changed.connect(self._show_update);self.browser_done.connect(lambda *_:self.refresh())
        if self.updates:self.updates.subscribe(self._relay)
        self._armed=False;self._disarm=QTimer(self);self._disarm.setSingleShot(True);self._disarm.setInterval(8000);self._disarm.timeout.connect(self._disarm_reset)
        self.refresh()

    @staticmethod
    def _switch(name,value):
        switch=LightSwitch();switch.setAccessibleName(name);switch.setChecked(value);return switch
    @staticmethod
    def _wrap(layout):
        widget=QWidget();layout.setContentsMargins(0,0,0,0);layout.setSpacing(10);widget.setLayout(layout);return widget

    def _relay(self,value):
        try:self.changed.emit(value)
        except RuntimeError:pass

    def refresh(self):
        from core.browser_runtime import status
        from core.elevation import is_admin
        browser=status();set_tone(self.browser,browser['message'],{'ready':'ok','failed':'error','installing':'notice'}.get(browser['state'],'muted'))
        self.browser_button.setVisible(browser['state'] in ('missing','failed'))
        admin=is_admin() if os.name=='nt' else False
        set_tone(self.admin,'Aberto como administrador.' if admin else 'Permissões normais. É o recomendado.','notice' if admin else 'ok');self.elevate.setVisible(os.name=='nt' and not admin)
        self._show_update(self.updates.snapshot() if self.updates else {'state':'idle','managed':False})

    def _show_update(self,value):
        state=value.get('state');managed=value.get('managed')
        text=value.get('message') or ('Ainda não consultado nesta sessão.' if managed else 'Executando pelo código-fonte: a atualização é feita pelo Git.')
        if value.get('checked_at'):text+=' Consulta às '+time.strftime('%H:%M',time.localtime(value['checked_at']))+'.'
        set_tone(self.state,text,{'current':'ok','ready':'ok','available':'notice','rejected':'notice','failed':'error'}.get(state,'muted'))
        self.bar.setVisible(state=='downloading')
        if value.get('progress') is None:self.bar.setRange(0,0) if state=='downloading' else self.bar.setRange(0,1000)
        else:self.bar.setRange(0,1000);self.bar.setValue(int(value['progress']*1000))
        self.check.setEnabled(bool(managed) and state not in ('checking','downloading'));self.get.setVisible(state in ('available','rejected','failed') and bool(value.get('version')));self.restart.setVisible(state=='ready')

    def _check(self):self.updates.check()
    def _download(self):self.updates.download()
    def _restart(self):
        notice=getattr(self.hub.window,'_update_notice',None)
        if notice:notice.restart(self.notice.setText)

    def _relink_panel(self):
        from core.painel_relay import device_identity
        try:
            device_identity(reset=True)
            self.notice.setText('O Jarvis aparecerá como um novo computador no Painel.')
        except (OSError, ValueError):
            self.notice.setText('Não consegui vincular este computador de novo.')

    def _save(self,**values):
        from memory.config_manager import mutate_config
        try:mutate_config(lambda config:config.update(values),path=self.hub.config_path);return True
        except (OSError,ValueError):self.notice.setText('Não consegui salvar esta preferência. Confira o acesso à pasta do Jarvis.');return False

    def _graphics(self):
        value=self.graphics.currentData()
        if self._save(graphics_mode=value):
            from core.graphics_mode import light
            different=(value=='light')!=light();self.graphics_note.setText('A mudança vale na próxima abertura do Jarvis.' if different else '');self.graphics_note.setVisible(different)

    def _browser(self):
        from core.browser_runtime import install
        install(lambda ok,message:self.browser_done.emit(ok,message));self.refresh()

    def _elevate(self):
        from core.elevation import restart_elevated
        try:accepted=restart_elevated()
        except OSError:accepted=False
        self.notice.setText('O Windows está abrindo uma cópia com administrador. Feche esta janela quando ela aparecer.' if accepted else 'O Windows não autorizou. O Jarvis continua com permissões normais.')

    def _folder(self):
        managed=os.environ.get('DIEF_MANAGED_ROOT')
        from core.local_data import ROOT
        return Path(managed)/'logs' if managed else ROOT/'logs'

    def _logs(self):
        from PyQt6.QtCore import QUrl
        from PyQt6.QtGui import QDesktopServices
        folder=self._folder();folder.mkdir(parents=True,exist_ok=True)
        if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder))):self.notice.setText('Registros em '+str(folder))

    def diagnostic(self):
        """Nunca inclui nome, e-mail, chave, caminho do usuario ou texto de conversa."""
        from core.browser_runtime import status
        from core.graphics_mode import light
        last={}
        for name in ('last-start.json','last-update-error.json','launcher-update.json'):
            try:last[name]=json.loads((self._folder()/name).read_text(encoding='utf-8'))
            except (OSError,ValueError):continue
        connection=getattr(self.hub.window,'_connection_status',{})
        return json.dumps({'jarvis':VERSION,'canal':CHANNEL,'inicializador':os.environ.get('DIEF_LAUNCHER_VERSION'),'sistema':platform.platform(),'python':platform.python_version(),
            'modo_grafico':'leve' if light() else 'completo','ia_conectada':bool(connection.get('connected')),'motivo_sem_ia':getattr(self.hub.window,'_offline_reason',None),
            'navegador':status()['state'],'telas':len(QGuiApplication.screens()),'escala':QGuiApplication.primaryScreen().devicePixelRatio(),'registros':last},ensure_ascii=False,indent=2)

    def _copy(self):QGuiApplication.clipboard().setText(self.diagnostic());self.notice.setText('Diagnóstico copiado. Ele não contém contas, chaves nem conversas.')

    def _disarm_reset(self):self._armed=False;self.reset.setText('Restaurar preferências')

    def _reset(self):
        if not self._armed:
            self._armed=True;self.reset.setText('Confirmar restauração');self._disarm.start()
            self.notice.setText('Isto volta aparência, voz, sons e rotina ao padrão de fábrica. Contas, chave da IA, nome, cidade, memória e conversas não mudam. Clique de novo para confirmar.');return
        self._disarm.stop();self._disarm_reset()
        from core.factory_defaults import ROOT
        template=json.loads((ROOT/'config/defaults.json').read_text(encoding='utf-8'))
        def restore(config):
            from core.ajustes import AJUSTES
            for key in (*DEFAULTS,*('aj_'+name for name in AJUSTES)):
                if key in template:config[key]=template[key]
                else:config.pop(key,None)
        from memory.config_manager import mutate_config
        try:mutate_config(restore,path=self.hub.config_path)
        except (OSError,ValueError):self.notice.setText('Não consegui restaurar. Nada foi alterado.');return
        self.hub.load_fields();self.hub.apply_preferences();self.notice.setText('Preferências restauradas.')
