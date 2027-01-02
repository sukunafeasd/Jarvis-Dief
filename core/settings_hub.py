"""Settings surfaces backed by existing assistant callbacks and preferences."""
import json
import re
import threading
import os
import weakref
import queue
import time
from core.bounded_work import BoundedWork
from pathlib import Path
from PyQt6.QtCore import QTimer, pyqtSignal, Qt, QSize, QEvent
from PyQt6.QtGui import QFont, QColor
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QStackedWidget, QListWidget, QWidget,
    QFormLayout, QLineEdit, QTextEdit, QSpinBox, QPushButton, QLabel, QComboBox, QCheckBox, QScrollArea, QFrame, QFileDialog, QStyle, QListWidgetItem, QColorDialog)
from core.settings_style import SettingsSurface, settings_icon
from core.settings_components import SettingsSection, field_label, CorePreview, RailClock, LightSwitch
from core.ui_assets import glyph

CONNECTION_TIMEOUT=60
AUTHORIZATION_TIMEOUT=180
_CONNECTION_WORK=BoundedWork(workers=3,capacity=6,name='ConnectionSetup')

class SettingsHub(SettingsSurface):
    connection_done = pyqtSignal(object)
    caca_pronta = pyqtSignal(str)

    def __init__(self, window, config_path, palette, aos_poucos=False):
        """`aos_poucos`: monta uma pagina por vez, entre um quadro e outro, sem prender a tela."""
        super().__init__(window)
        self.pronta=False;self._animado=False;self._obra=self._montar(window,config_path)
        if aos_poucos:
            next(self._obra);self._pedreiro=QTimer(self);self._pedreiro.setInterval(45);self._pedreiro.timeout.connect(self._etapa);self._pedreiro.start()
        else:self.terminar()

    def _etapa(self):
        try:next(self._obra)
        except StopIteration:self._pedreiro.stop();self.pronta=True;self._aquecer()

    def terminar(self):
        """Conclui agora o que faltar montar."""
        if self.pronta:return
        if hasattr(self,'_pedreiro'):self._pedreiro.stop()
        for _ in self._obra:pass
        self.pronta=True

    def _aquecer(self):
        """Mede e pinta cada pagina uma vez, escondida: a primeira visita ja sai pronta."""
        screen=self.window.screen() if hasattr(self.window,'screen') else None
        if screen is not None:self.resize(screen.size())
        from PyQt6.QtCore import QRect
        from core.hud_glass import HudGlassFrame
        from core.observatory_theme import adiantar
        self.ensurePolished();pages=list(range(self.tabs.count()));fila=[]
        # Um pouquinho por vez: o holograma segue animando enquanto isto acontece. As chapas de
        # vidro, que sao o que pesa, saem em outra linha.
        def one():
            if self.isVisible() or self._closed:self._calor.stop();return
            until=time.perf_counter()+.007
            while fila and time.perf_counter()<until:
                widget=fila.pop(0)
                try:
                    if widget.width()*widget.height()<160_000:widget.grab()
                except RuntimeError:continue
            if fila:return
            if not pages:self._calor.stop();return
            page=self.tabs.widget(pages.pop(0))
            if page is None:return
            page.ensurePolished();page.resize(self.tabs.size());page.grab(QRect(0,0,1,1));inside=page.findChildren(QWidget)
            adiantar([(item.width(),item.height(),item.devicePixelRatioF(),item._accent) for item in inside if isinstance(item,HudGlassFrame)])
            fila.extend(item for item in inside if type(item).__name__ in ('Placa','ThemeTile'))
        self.layout().activate();self._calor=QTimer(self);self._calor.setInterval(28);self._calor.timeout.connect(one);self._calor.start()

    def _montar(self, window, config_path):
        self.window, self.config_path = window, config_path
        from core.connection_states import ConnectionChecks
        self._connection_checks=getattr(window,'_connection_checks',None) or ConnectionChecks();self._closed=False
        self._ai_check=None;self._ai_timeout=QTimer(self);self._ai_timeout.setSingleShot(True);self._ai_timeout.timeout.connect(self._ai_test_timeout)
        self.page_indices={}
        self.setWindowTitle("DIEF JARVIS · Configurações")
        from core.branding import app_icon
        self.setWindowIcon(app_icon())
        self.resize(1200, 800)
        self.setFont(QFont('Segoe UI',10))
        layout = QHBoxLayout(self); layout.setContentsMargins(0,0,0,0); layout.setSpacing(0)
        rail = QFrame(); rail.setObjectName('settingsRail'); rail.setFixedWidth(190);self.rail=rail
        rail_layout = QVBoxLayout(rail); rail_layout.setContentsMargins(12,26,12,18)
        brand = QLabel('DIEF JARVIS'); brand.setObjectName('settingsBrand'); rail_layout.addWidget(brand)
        label = QLabel('CENTRAL DE CONTROLE'); label.setObjectName('sectionTitle'); rail_layout.addWidget(label)
        self.navigation=QListWidget(); self.navigation.setIconSize(QSize(20,20)); rail_layout.addWidget(self.navigation,1)
        self.navigation.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        rail_layout.addWidget(RailClock())
        layout.addWidget(rail)
        workspace = QVBoxLayout(); workspace.setContentsMargins(22,18,22,18); workspace.setSpacing(16);self.workspace_layout=workspace
        layout.addLayout(workspace,1)
        header = QHBoxLayout(); self.section_title=QLabel('Perfil'); self.section_title.setObjectName('settingsTitle'); header.addWidget(self.section_title); header.addStretch()
        close = QPushButton(); close.setObjectName('settingsClose'); close.setIcon(glyph('x')); close.setFixedSize(38,38)
        close.setAccessibleName('Voltar ao Jarvis'); close.setToolTip('Voltar ao Jarvis'); close.clicked.connect(self.fechar_suave); header.addWidget(close);self.sair=close
        workspace.addLayout(header)
        self.tabs = QStackedWidget(); workspace.addWidget(self.tabs,1)
        self.navigation.currentRowChanged.connect(self.tabs.setCurrentIndex)
        self.navigation.currentRowChanged.connect(self.animate_entry)
        self.navigation.currentTextChanged.connect(self.section_title.setText)
        def add_page(page,title,icon,key):
            from core.system_knowledge import SETTINGS_PAGES
            title=SETTINGS_PAGES[key]['title']
            icons={'profile':'user-round','account':'palette','appearance':'monitor','connections':'link','skills':'wand-sparkles','tuning':'sliders-horizontal','plugins':'blocks','ai':'brain','chat':'message-circle','activity':'activity','system':'cpu'}
            item = QListWidgetItem(glyph(icons[key]), title)
            self.page_indices[key]=self.tabs.count()
            self.navigation.addItem(item);self.tabs.addWidget(page)
        yield
        cfg = self._config()
        profile = QWidget(); profile_layout=QVBoxLayout(profile);profile_layout.setContentsMargins(0,0,8,12);profile_layout.setSpacing(14)
        self.profile_top=QHBoxLayout();self.profile_top.setSpacing(12);profile_layout.addLayout(self.profile_top)
        identity=SettingsSection('IDENTIDADE E LOCALIZAÇÃO','Personalize como o JARVIS conversa com você.','user-round');self.profile_top.addWidget(identity,3)
        self.core_preview=CorePreview(self);self.profile_top.addWidget(self.core_preview,2)
        form=identity.form
        self.name = QLineEdit(cfg.get("user_name", "")); form.addRow(field_label('Como chamar você','Seu nome ou apelido.','message-circle'), self.name)
        self.assistant_name = QLineEdit(cfg.get('assistant_name','DIEF JARVIS')); form.addRow(field_label('Nome do assistente','A identidade do seu assistente.','bot'),self.assistant_name)
        self.city = QLineEdit(cfg.get("city", "")); form.addRow(field_label('Cidade do clima','Local das previsões.','map-pin'), self.city)
        self.visual = QComboBox(); self.visual.addItem("Rosto","face"); self.visual.addItem("Núcleo","core"); self.visual.setCurrentIndex(1 if window.hud.hud_style=="core" else 0); visual_row=field_label('Visual do holograma','','box');form.addRow(visual_row,self.visual)
        from core import themes
        if themes.installed():
            # O Jarvis agora e sempre o holograma; a preferencia antiga fica guardada.
            for widget in (visual_row,self.visual):widget.hide()
            form.setRowVisible(self.visual,False)
        self.panel_sounds_muted=LightSwitch();self.panel_sounds_muted.setAccessibleName('Silenciar sons do painel');self.panel_sounds_muted.setChecked(cfg.get('panel_sounds_muted') is True);form.addRow(field_label('Silenciar sons do painel','Sons de interação da interface.','volume-2'),self.panel_sounds_muted)
        self.panel_sounds_muted.toggled.connect(self._set_panel_sounds_muted)
        self._set_panel_sounds_muted(self.panel_sounds_muted.isChecked())
        routine=SettingsSection('NOTÍCIAS E ROTINA','Informações e preferências para o seu dia.','newspaper');profile_layout.addWidget(routine);form=routine.form
        self.interests = QTextEdit(); self.interests.setPlainText(cfg.get("news_interests", "")); self.interests.setFixedHeight(54); form.addRow(field_label('Preferências de notícias','Temas separados por vírgula.','newspaper'), self.interests)
        self.count = QSpinBox(); self.count.setRange(1,10); self.count.setValue(int(cfg.get("news_count",5)));self.count.setMaximumWidth(110); form.addRow(field_label('Quantidade de notícias','','hash'),self.count)
        self.brief=LightSwitch();self.brief.setAccessibleName('Atualização do dia ao iniciar ou retomar a conversa');self.brief.setChecked(bool(cfg.get('morning_brief_enabled',True)));form.addRow(field_label('Atualização do dia','Ao iniciar ou retomar a conversa.','sunrise'),self.brief)
        from core.personality_view import PersonalityView
        personality_section=SettingsSection('PERSONALIDADE DO JARVIS','Perfil atual','brain')
        self.personality_view=PersonalityView();personality_section.outer.addWidget(self.personality_view)
        profile_layout.addWidget(personality_section)
        save = QPushButton("Salvar perfil");save.setFixedWidth(320);save.setIcon(glyph('save')); save.setObjectName('primaryAction'); save.clicked.connect(self.save);profile_layout.addLayout(self._save_row(save))
        self.notice = QLabel(""); self.notice.setWordWrap(True); profile_layout.addWidget(self.notice);profile_layout.addStretch()
        profile_scroll=QScrollArea();profile_scroll.setWidgetResizable(True);profile_scroll.setFrameShape(QFrame.Shape.NoFrame);profile_scroll.setWidget(profile)
        add_page(profile_scroll,"Perfil",QStyle.StandardPixmap.SP_FileDialogInfoView,'profile')
        yield
        appearance_page = QWidget();appearance_layout=QVBoxLayout(appearance_page);appearance_layout.setContentsMargins(0,0,8,12);appearance_layout.setSpacing(14)
        projection=SettingsSection('HOLOGRAMA E PROJEÇÕES','Movimento, cor e permanência das informações.','box');appearance_layout.addWidget(projection);form=projection.form
        self.reduced=LightSwitch();self.reduced.setAccessibleName('Reduzir movimento');self.reduced.setChecked(bool(cfg.get('reduce_motion',False)));form.addRow(field_label('Reduzir movimento','Mantém as informações e para as animações.','sliders-horizontal'),self.reduced)
        self.reduced.toggled.connect(self._preview_motion)
        self.clean=LightSwitch();self.clean.setAccessibleName('Tela limpa');self.clean.setChecked(cfg.get('interface_limpa',True) is not False);form.addRow(field_label('Tela limpa','Só o holograma. Controles aparecem ao mexer o mouse ou digitar.','monitor'),self.clean)
        self.captions=LightSwitch();self.captions.setAccessibleName('Legendas da fala');self.captions.setChecked(cfg.get('legendas') is True);form.addRow(field_label('Legendas da fala','Mostra o que o Jarvis diz, na parte de baixo.','message-circle'),self.captions)
        self.hold = QSpinBox(); self.hold.setRange(0,120); self.hold.setSuffix(" s"); self.hold.setSpecialValueText("Manter na tela"); self.hold.setValue(int(cfg.get("presentation_hold",15))); self.hold.setMaximumWidth(170); form.addRow("Recolher após a fala",self.hold)
        self.selected_color = cfg.get('ui_color') or '#00d4ff'
        self.color_button = QPushButton(); self.color_button.setAccessibleName('Cor do holograma'); self.color_button.setToolTip('Cor do holograma'); self.color_button.setFixedSize(60,38)
        self.color_button.clicked.connect(self.pick_color); self._update_swatch(); self.color_button.setParent(appearance_page); self.color_button.hide()  # a cor vem do tema da conta
        self.quality=QComboBox()
        for text,value in (('Automática','auto'),('Máxima','maxima'),('Alta','alta'),('Média','media'),('Leve','leve')):self.quality.addItem(text,value)
        self.quality.setAccessibleName('Qualidade 3D');self.quality.setMaximumWidth(320);self.quality.setCurrentIndex(max(0,self.quality.findData(cfg.get('qualidade_3d','auto'))));form.addRow(field_label('Qualidade 3D','Automática acompanha a placa de vídeo e se ajusta sozinha.','cpu'),self.quality)
        self.video_compat=QComboBox();self.video_compat.setAccessibleName('Vídeo');self.video_compat.setMaximumWidth(320)
        for text,value in (('Sem piscar (recomendado)','compativel'),('Equilibrado','estavel'),('Direto na placa (mais rápido)','direto')):self.video_compat.addItem(text,value)
        from core.video import modo
        self.video_compat.setCurrentIndex(max(0,self.video_compat.findData(modo())));self.video_compat.currentIndexChanged.connect(lambda _:self._set_video_compat(self.video_compat.currentData()));form.addRow(field_label('Vídeo','"Sem piscar" desliga a composição direta e acaba com a piscada preta, inclusive com outra janela por cima. Vale na próxima abertura.','monitor'),self.video_compat)
        from core import video
        self.video_notice=QLabel(video.summary() or 'A medição aparece aqui depois da primeira abertura.');self.video_notice.setObjectName('settingsMeta');self.video_notice.setWordWrap(True);form.addRow(self.video_notice)
        copy_video=QPushButton('Copiar diagnóstico de vídeo');copy_video.clicked.connect(self._copy_video);form.addRow(copy_video)
        self.caca=QPushButton('Procurar piscadas por 45 segundos');self.caca.setAccessibleDescription('Use o Jarvis normalmente enquanto ele olha a própria tela');self.caca_pronta.connect(self._cacou);self.caca.clicked.connect(self._cacar);form.addRow(self.caca)
        yield
        voice_section=SettingsSection('VOZ E ÁUDIO','Voz principal e dispositivos de áudio.','volume-2');appearance_layout.addWidget(voice_section);form=voice_section.form
        self.speech_provider=QComboBox();self.speech_provider.addItem('Fish Audio · voz DIEF JARVIS','fish_audio');self.speech_provider.addItem('Voz nativa da IA','gemini')
        from core.fish_audio import status as fish_status
        fish_ready=bool(fish_status().get('configured'))
        selected=cfg.get('speech_provider','fish_audio')
        # No personal key is bundled with the app. A new installation must
        # speak immediately instead of selecting a silent provider.
        self.speech_provider.setCurrentIndex(0 if selected=='fish_audio' and fish_ready else 1);self.speech_provider.setMaximumWidth(320);form.addRow('Voz principal',self.speech_provider)
        self._saved_speech_provider=selected
        fish_settings=QPushButton('Configurar voz Fish Audio');fish_settings.clicked.connect(lambda:self.open_plugin_settings('fish_audio'));form.addRow(fish_settings)
        from memory.config_manager import AVAILABLE_VOICES, DEFAULT_VOICE
        self.voice = QComboBox(); self.voice.addItems(AVAILABLE_VOICES); self.voice.setCurrentText(cfg.get('voice_name') or DEFAULT_VOICE); self.voice.setMaximumWidth(320); form.addRow('Voz nativa da IA',self.voice)
        self.reasoning=QComboBox()
        for text,value in (('Rápido','rapido'),('Equilibrado','equilibrado'),('Profundo','profundo')):self.reasoning.addItem(text,value)
        self.reasoning.setAccessibleName('Raciocínio');self.reasoning.setMaximumWidth(320);self.reasoning.setCurrentIndex(max(0,self.reasoning.findData(cfg.get('raciocinio','equilibrado'))));form.addRow(field_label('Raciocínio','Quanto o Jarvis pensa antes de falar. Profundo demora um pouco mais.','brain'),self.reasoning)
        audio = QPushButton('Dispositivos de áudio'); audio.clicked.connect(lambda:self.open_overlay(window._open_audio_devices)); form.addRow(audio)
        self.voice_volume=self._volume('Volume da voz',cfg.get('voice_volume',100));form.addRow(field_label('Volume da voz','Só a fala do Jarvis.','volume-2'),self.voice_volume)
        self.sound_volume=self._volume('Volume dos sons do painel',cfg.get('panel_sounds_volume',50));form.addRow(field_label('Volume dos sons','Cliques, avisos e ambiente.','volume-2'),self.sound_volume)
        self.sound_volume.sliderReleased.connect(self._preview_sound)
        listen=SettingsSection('ESCUTA','Quando o microfone é usado.','mic');appearance_layout.addWidget(listen);form=listen.form
        from memory.config_manager import get_push_to_talk_enabled
        from core.hotkey import chord_label as hotkey_label
        self.microphone=LightSwitch();self.microphone.setAccessibleName('Microfone ligado');self.microphone.setChecked(not getattr(window,'_muted',False));self.microphone.toggled.connect(self._set_microphone);form.addRow(field_label('Microfone','Também pela tecla F4.','mic'),self.microphone)
        self.push_to_talk=LightSwitch();self.push_to_talk.setAccessibleName('Apertar para falar');self.push_to_talk.setChecked(get_push_to_talk_enabled());self.push_to_talk.toggled.connect(self._set_push_to_talk);form.addRow(field_label('Apertar para falar','O Jarvis só ouve enquanto você segura '+hotkey_label()+'.','keyboard'),self.push_to_talk)
        self.listen_notice=QLabel();self.listen_notice.setObjectName('settingsMeta');self.listen_notice.setWordWrap(True);self.listen_notice.hide();form.addRow(self.listen_notice)
        save_appearance = QPushButton('Salvar aparência');save_appearance.setFixedWidth(320);save_appearance.setIcon(glyph('save')); save_appearance.setObjectName('primaryAction'); save_appearance.clicked.connect(self.save); appearance_layout.addLayout(self._save_row(save_appearance))
        self.appearance_notice = QLabel(); self.appearance_notice.setWordWrap(True); appearance_layout.addWidget(self.appearance_notice);appearance_layout.addStretch()
        appearance_scroll=QScrollArea();appearance_scroll.setWidgetResizable(True);appearance_scroll.setWidget(appearance_page)
        add_page(appearance_scroll,'Aparência',QStyle.StandardPixmap.SP_ComputerIcon,'appearance')
        yield
        from core.activity_page import ActivityPage
        activity=self.activity_page=ActivityPage(self);self.activity=activity.log;add_page(activity,"Atividade",QStyle.StandardPixmap.SP_FileDialogDetailedView,'activity')
        chat = QWidget(); cl = QVBoxLayout(chat); self.chat = QTextEdit(); self.chat.setReadOnly(True); self.chat.setPlaceholderText('A conversa desta sessão aparece aqui.'); cl.addWidget(self.chat)
        row = QHBoxLayout(); self.message = QLineEdit(); self.message.setPlaceholderText('Mensagem para o Jarvis'); row.addWidget(self.message); send = QPushButton("Enviar"); send.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_ArrowForward)); row.addWidget(send); cl.addLayout(row); send.clicked.connect(self.send); self.message.returnPressed.connect(self.send); add_page(chat,"Conversa",QStyle.StandardPixmap.SP_MessageBoxInformation,'chat')
        self.connection_done.connect(self._connection_finished)
        yield
        from core.ajustes_ui import PaginaAjustes
        from core.conexoes_ui import PaginaConexoes
        from core.habilidades_ui import PaginaHabilidades
        self.services_page=PaginaConexoes(self);self.connection_notice=self.services_page.recado;add_page(self.services_page,'Conexões',QStyle.StandardPixmap.SP_DriveNetIcon,'connections')
        yield
        self.skills_page=PaginaHabilidades(self);add_page(self.skills_page,'Habilidades',QStyle.StandardPixmap.SP_ComputerIcon,'skills')
        yield
        self.tuning_page=PaginaAjustes(self);add_page(self.tuning_page,'Ajuste fino',QStyle.StandardPixmap.SP_ComputerIcon,'tuning')
        yield
        ai = QWidget(); il = QVBoxLayout(ai);il.setContentsMargins(0,0,8,12);il.setSpacing(14)
        engine=SettingsSection('INTELIGÊNCIA PRINCIPAL','Conexão e estado do assistente.','brain');il.addWidget(engine)
        self.ai = QLabel(); self.ai.setWordWrap(True); engine.outer.addWidget(self.ai)
        key_form=engine.form
        self.ai_key=QLineEdit(); self.ai_key.setEchoMode(QLineEdit.EchoMode.Password); self.ai_key.setPlaceholderText('Credencial salva' if cfg.get('gemini_api_key') else 'Chave Gemini'); self.ai_key.setAccessibleName('Chave da IA Gemini'); key_form.addRow('Chave Gemini',self.ai_key)
        key_save=QPushButton('Salvar chave da IA');key_save.setIcon(glyph('save'));key_save.setMaximumWidth(230); key_save.clicked.connect(self.save_ai_key); engine.outer.addWidget(key_save)
        self.voice_model=QComboBox()
        for text,value in (('Automático: o mais novo que responder',''),('Gemini Live 1','gemini-live-1'),('Gemini 4 Live','gemini-4-live'),('Gemini 3.1 Live (o de antes)','gemini-3.1-flash-live-preview')):self.voice_model.addItem(text,value)
        self.voice_model.setAccessibleName('Modelo de conversa');self.voice_model.setMaximumWidth(320);self.voice_model.setCurrentIndex(max(0,self.voice_model.findData(cfg.get('modelo_de_voz') or '')));self.voice_model.currentIndexChanged.connect(self._set_voice_model)
        key_form.addRow(field_label('Modelo de conversa','No automático ele troca sozinho se um modelo parar de responder.','brain'),self.voice_model)
        self.ai_notice=QLabel(); self.ai_notice.setWordWrap(True); engine.outer.addWidget(self.ai_notice)
        memory_section=SettingsSection('MEMÓRIA','O que o Jarvis guarda neste perfil. Uma instrução sua agora sempre vale mais que uma lembrança antiga.','book-open');il.addWidget(memory_section,1)
        from core.memory_center import MemoryCenter
        self.memory_center=MemoryCenter();memory_section.outer.addWidget(self.memory_center,1)
        ai_scroll=QScrollArea();ai_scroll.setWidgetResizable(True);ai_scroll.setFrameShape(QFrame.Shape.NoFrame);ai_scroll.setWidget(ai); add_page(ai_scroll,"IA e memória",QStyle.StandardPixmap.SP_DriveHDIcon,'ai')
        yield
        from core.settings_system import SystemPage
        self.system_page=SystemPage(self);add_page(self.system_page,'Sistema',QStyle.StandardPixmap.SP_ComputerIcon,'system')
        yield
        from core.theme_page import ThemePage
        self.theme_page=ThemePage(self);add_page(self.theme_page,'Conta e tema',QStyle.StandardPixmap.SP_ComputerIcon,'account')
        yield
        order=['profile','account','connections','skills','tuning','appearance','ai','chat','activity','system']
        pages={key:self.tabs.widget(index) for key,index in self.page_indices.items()}
        items={key:self.navigation.item(index).clone() for key,index in self.page_indices.items()}
        self.navigation.blockSignals(True);self.navigation.clear()
        for page in pages.values():self.tabs.removeWidget(page)
        for key in order:
            self.page_indices[key]=self.tabs.count();self.tabs.addWidget(pages[key]);self.navigation.addItem(items[key])
        self.navigation.blockSignals(False)
        yield
        for field, name in ((self.name,'Como chamar você'),(self.city,'Cidade do clima'),(self.interests,'Preferências de notícias'),(self.count,'Quantidade de notícias'),(self.message,'Mensagem para o Jarvis')):
            field.setAccessibleName(name)
        self._saved_fields=self._fields()
        for button in self.findChildren(QPushButton):
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            if button not in (close,self.color_button):
                button.setMaximumWidth(600)
        from core.hud_glass import HudGlassFrame
        for frame in self.findChildren(HudGlassFrame):frame.set_motion_reduced(cfg.get('reduce_motion',False))
        self.navigation.currentRowChanged.connect(self._page_selected)
        self.navigation.setCurrentRow(0)
        self.timer = QTimer(self); self.timer.timeout.connect(self._refresh_tick); self.refresh()

    # -- alteracoes pendentes ----------------------------------------------
    def _save_row(self,save):
        row=QHBoxLayout();row.setSpacing(12);row.addStretch();discard=QPushButton('Descartar');discard.setIcon(glyph('rotate-ccw'));discard.clicked.connect(self.discard);row.addWidget(discard);row.addWidget(save);row.addStretch()
        return row

    def _volume(self,name,value):
        from PyQt6.QtWidgets import QSlider
        slider=QSlider(Qt.Orientation.Horizontal);slider.setRange(0,100);slider.setAccessibleName(name);slider.setMaximumWidth(320);slider.setMinimumHeight(26)
        slider.setValue(int(value) if isinstance(value,(int,float)) and not isinstance(value,bool) else 100);slider.setToolTip(str(slider.value())+'%');slider.valueChanged.connect(lambda v:slider.setToolTip(str(v)+'%'))
        return slider

    def _fields(self):
        return {'name':self.name.text(),'assistant':self.assistant_name.text(),'city':self.city.text(),'visual':self.visual.currentData(),'muted':self.panel_sounds_muted.isChecked(),
            'interests':self.interests.toPlainText(),'count':self.count.value(),'brief':self.brief.isChecked(),'reduced':self.reduced.isChecked(),'hold':self.hold.value(),'clean':self.clean.isChecked(),'captions':self.captions.isChecked(),'color':self.selected_color,
            'provider':self.speech_provider.currentData(),'voice':self.voice.currentText(),'voice_volume':self.voice_volume.value(),'sound_volume':self.sound_volume.value(),'quality':self.quality.currentData(),'reasoning':self.reasoning.currentData()}

    def pending_changes(self):return self._fields()!=self._saved_fields

    def load_fields(self):
        """Volta os campos ao que esta salvo, sem gravar nada."""
        cfg=self._config()
        self.name.setText(cfg.get('user_name',''));self.assistant_name.setText(cfg.get('assistant_name','DIEF JARVIS'));self.city.setText(cfg.get('city',''))
        self.visual.setCurrentIndex(max(0,self.visual.findData(cfg.get('hud_style','face'))));self.panel_sounds_muted.setChecked(cfg.get('panel_sounds_muted') is True)
        self.interests.setPlainText(cfg.get('news_interests',''));self.count.setValue(int(cfg.get('news_count',5)));self.brief.setChecked(bool(cfg.get('morning_brief_enabled',True)))
        self.reduced.setChecked(bool(cfg.get('reduce_motion',False)));self.clean.setChecked(cfg.get('interface_limpa',True) is not False);self.captions.setChecked(cfg.get('legendas') is True);self.hold.setValue(int(cfg.get('presentation_hold',15)));self.selected_color=cfg.get('ui_color') or '#00d4ff';self._update_swatch()
        from core.fish_audio import status as fish_status
        self.speech_provider.setCurrentIndex(0 if cfg.get('speech_provider','fish_audio')=='fish_audio' and fish_status().get('configured') else 1)
        from memory.config_manager import DEFAULT_VOICE
        self.voice.setCurrentText(cfg.get('voice_name') or DEFAULT_VOICE);self.voice_volume.setValue(int(cfg.get('voice_volume',100)));self.sound_volume.setValue(int(cfg.get('panel_sounds_volume',50)))
        self.quality.setCurrentIndex(max(0,self.quality.findData(cfg.get('qualidade_3d','auto'))));self.reasoning.setCurrentIndex(max(0,self.reasoning.findData(cfg.get('raciocinio','equilibrado'))))
        self._saved_fields=self._fields();self.core_preview.sync_preview()

    def _set_voice_model(self):
        from memory.config_manager import mutate_config
        try:mutate_config(lambda cfg:cfg.update(modelo_de_voz=self.voice_model.currentData()),path=self.config_path)
        except (OSError,ValueError):self.ai_notice.setText('Não foi possível salvar esta opção.');return
        self.ai_notice.setText('Reconectando com o modelo escolhido.')
        if callable(getattr(self.window,'on_connection_test',None)):self.window.on_connection_test()

    def _set_video_compat(self,mode):
        from memory.config_manager import mutate_config
        try:mutate_config(lambda cfg:cfg.update(video_modo=str(mode)),path=self.config_path);self.video_notice.setText('Feche e abra o Jarvis para aplicar.')
        except (OSError,ValueError):self.video_notice.setText('Não foi possível salvar esta opção.')

    def _cacar(self):
        from core import cacador
        try:started=cacador.unico.comecar(45,lambda result:self.caca_pronta.emit(cacador.frase(result)))
        except OSError as error:self.video_notice.setText(str(error));return
        if started:self.caca.setEnabled(False);self.video_notice.setText('Olhando. Feche esta tela e use o Jarvis como sempre; o resultado aparece aqui e em Atividade.')

    def _cacou(self,text):
        self.caca.setEnabled(True);self.video_notice.setText(text);self.window.hud.append_log('SYS: '+text)

    def _copy_video(self):
        from core import video
        from PyQt6.QtWidgets import QApplication
        QApplication.clipboard().setText(video.report());self.video_notice.setText('Diagnóstico copiado. Ele traz placa, quadros e tempos, sem dados pessoais.')

    def discard(self):
        changed=self.pending_changes();self.load_fields();self._preview_motion(self.reduced.isChecked())
        text='Alterações descartadas.' if changed else 'Não havia alterações para descartar.';self.notice.setText(text);self.appearance_notice.setText(text)

    def apply_preferences(self):self.save(quiet=True)

    def _preview_motion(self,reduced):
        from core.hud_glass import HudGlassFrame
        for frame in self.findChildren(HudGlassFrame):frame.set_motion_reduced(reduced)

    def _preview_sound(self):
        sounds=getattr(self.window,'_ui_sounds',None)
        if sounds:sounds.set_volume(self.sound_volume.value());sounds.play('listening')

    def _set_microphone(self,on):
        if getattr(self.window,'_muted',False)==on:self.window._toggle_mute()

    def _set_push_to_talk(self,on):
        from memory.config_manager import get_push_to_talk_enabled
        if get_push_to_talk_enabled()!=on:self.window._toggle_ptt()
        actual=get_push_to_talk_enabled()
        if actual!=on:self.push_to_talk.blockSignals(True);self.push_to_talk.setChecked(actual);self.push_to_talk.blockSignals(False)
        self.listen_notice.setText('' if actual==on else 'Não consegui ativar o atalho neste computador.');self.listen_notice.setVisible(actual!=on)

    def _config(self):
        try:
            return json.loads(self.config_path.read_text(encoding="utf-8"))
        except (OSError,ValueError):
            return {}

    def open_overlay(self,callback):
        before = set(self.window.centralWidget().findChildren(QWidget, options=Qt.FindChildOption.FindDirectChildrenOnly))
        callback()
        created = [w for w in self.window.centralWidget().findChildren(QWidget, options=Qt.FindChildOption.FindDirectChildrenOnly) if w not in before and w.isVisible()]
        if not created:
            from ui import _FuiOverlay
            created=[w for w in self.window.centralWidget().findChildren(_FuiOverlay,options=Qt.FindChildOption.FindDirectChildrenOnly) if w.isVisible()]
        if not created:return
        self._mount_detail(created[-1])

    def _mount_detail(self,overlay,title=None):
        self._detail_transition=True
        self._return_page = self.navigation.currentRow()
        if getattr(self,'_detail_page',None):
            self.tabs.removeWidget(self._detail_page); self._detail_page.deleteLater()
        page=QWidget(); page_layout=QVBoxLayout(page); page_layout.setContentsMargins(0,0,0,0)
        back=QPushButton('Voltar'); back.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_ArrowBack)); back.setMaximumWidth(140)
        back.clicked.connect(self._leave_detail); page_layout.addWidget(back)
        scroll=QScrollArea(); scroll.setWidgetResizable(True); page_layout.addWidget(scroll,1)
        overlay.hide(); overlay.setParent(scroll); overlay.setMinimumSize(0,0); overlay.setMaximumSize(1080,16777215)
        for widget in [overlay,*overlay.findChildren(QWidget)]:
            widget.setStyleSheet('')
            widget.setFont(QFont('Segoe UI',10))
            if isinstance(widget,(QLineEdit,QComboBox,QPushButton)):
                widget.setMinimumHeight(40); widget.setMaximumHeight(16777215)
        scroll.setWidget(overlay); overlay.installEventFilter(self)
        self._detail_page=page; self._detail_overlay=overlay
        self.tabs.addWidget(page); self.tabs.setCurrentWidget(page); overlay.show()
        self.section_title.setText(title or self.navigation.currentItem().text())
        self._detail_transition=False

    def _leave_detail(self):
        overlay=getattr(self,'_detail_overlay',None)
        if overlay:
            overlay.hide()
        self.tabs.setCurrentIndex(self._return_page)
        self.section_title.setText(self.navigation.item(self._return_page).text())

    def eventFilter(self,watched,event):
        if watched is getattr(self,'_detail_overlay',None) and event.type()==QEvent.Type.Hide and not getattr(self,'_detail_transition',False):
            def restore():
                if not self._closed and watched is getattr(self,'_detail_overlay',None) and not watched.isVisible() and self.tabs.currentWidget() is getattr(self,'_detail_page',None):self._leave_detail()
            QTimer.singleShot(0,restore)
        return super().eventFilter(watched,event)

    def _update_swatch(self):
        self.color_button.setStyleSheet(f'background:{self.selected_color}; border:2px solid #4bb7c9; border-radius:4px;')

    def pick_color(self):
        color=QColorDialog.getColor(QColor(self.selected_color),self,'Cor do holograma')
        if color.isValid():
            self.selected_color=color.name(); self._update_swatch()

    def save_ai_key(self):
        key=self.ai_key.text().strip()
        if not key:
            self.ai_notice.setText('Informe a chave para substituir a credencial salva.'); return
        from memory.config_manager import save_api_keys
        try:
            save_api_keys(key,path=self.config_path)
        except (OSError,ValueError):
            self.ai_notice.setText('Não foi possível salvar a credencial. Confira o acesso à pasta do Jarvis.'); return
        self.ai_key.clear(); self.ai_key.setPlaceholderText('Credencial salva')
        self.ai_notice.setText('Credencial salva. Reconectando para verificar a IA.')
        if self.window.on_voice_change:
            if self._ai_check:
                self._connection_checks.invalidate('ai');self._ai_check=None
            self.check_ai(reset_session=True)

    def _connection_worker(self, callback,provider='gmail',connecting=False):
        generation=self._connection_checks.begin(provider,connecting)
        if generation is None:
            self.connection_notice.setText('Já existe uma verificação ou autorização em andamento para esta conexão.');return
        self.connection_notice.setText("Aguardando conexão/autorização…")
        self.refresh()
        reference=weakref.ref(self);checks=self._connection_checks
        def complete(state,message,ok=False):
            if not checks.finish(provider,generation,state,message):return
            target=reference()
            if target is not None and not target._closed:
                try:target.connection_done.emit({'provider':provider,'generation':generation,'ok':ok,'message':message})
                except RuntimeError:pass
        future=None
        def expired():
            if future is not None:future.cancel()
            complete('error','A conexão demorou demais. Confira a autorização ou a rede e tente novamente.')
        timeout=threading.Timer(AUTHORIZATION_TIMEOUT if connecting else CONNECTION_TIMEOUT,expired)
        timeout.daemon=True
        def worker():
            try:
                value=callback()
                if isinstance(value,dict):
                    ok=bool(value.get('ok'));message=value.get('message','');state=value.get('state','connected' if ok else 'error')
                else:
                    ok,message=value;state='connected' if ok else 'auth_required'
            except Exception as error:
                if provider=='spotify_control':
                    from core.spotify_service import error_details
                    details=error_details(error);state=details['state'];ok=False;message=details['message']
                elif provider in ('google_drive','google_calendar','gmail_compose'):
                    from core.google_services import error_details
                    details=error_details(error);state=details['state'];ok=False;message=details['message']
                else:
                    code=getattr(getattr(error,'resp',None),'status',None)
                    state='auth_required' if code==401 else 'error'
                    from core.connection_errors import describe
                    ok,message=False,describe(error)
            timeout.cancel()
            complete(state,message,ok)
        try:future=_CONNECTION_WORK.submit(worker)
        except (queue.Full,RuntimeError):
            complete('error','Há conexões ocupadas. Aguarde as consultas atuais e tente novamente.')
            return
        timeout.start()
        if not checks.get(provider).get('busy'):timeout.cancel()

    def _connection_finished(self, result):
        if self._closed:return
        current=self._connection_checks.get(result['provider'])
        if current.get('generation')!=result.get('generation') or current.get('busy'):return
        self.connection_notice.setText(result['message'])
        if 'connections_page' in self.__dict__:self.connections_page._local_at=0;self.connections_page._external_local.clear()
        busy=bool(self._connection_checks.get('gmail').get('busy'))
        for button in self.connection_buttons if 'connections_page' in self.__dict__ else ():
            if self.connections_page.gmail_editor.isAncestorOf(button):button.setEnabled(not busy)
        self.refresh()

    def connect_whatsapp(self):
        from core.whatsapp_web import transport
        def connect():
            result=transport.call('connect')
            return {'ok':bool(result.get('connected')),'state':'connected' if result.get('connected') else 'awaiting' if result.get('ok') else 'error',
                'message':result.get('status') or result.get('error') or 'Autorize o WhatsApp pelo código QR.'}
        self._connection_worker(connect,'whatsapp',connecting=True)

    def check_whatsapp(self):
        from core.whatsapp_web import transport
        def check():
            result=transport.call("status")
            connected=bool(result.get('connected'))
            return {'ok':connected,'state':'connected' if connected else 'disconnected' if result.get('needs_link') else 'error',
                'message':result.get('status') if connected else result.get('error','Não confirmei a conexão do WhatsApp Web.')}
        self._connection_worker(check,'whatsapp')

    def import_gmail_credentials(self):
        from core import gmail_connection as gmail
        path,_=QFileDialog.getOpenFileName(self,"Selecionar JSON OAuth do Google para computador",str(Path.home()),"Credenciais Google (*.json)")
        if not path:
            return
        if not gmail.LOCK.acquire(blocking=False):
            self.connection_notice.setText('A autorização anterior do Gmail ainda está encerrando. Aguarde antes de alterar a credencial.')
            return
        try:
            gmail.import_credentials(path)
            self.gmail_client.setText(gmail.credential_client_id()); self.gmail_secret.clear()
            self.gmail_secret.setPlaceholderText("Credencial salva")
            self.connection_notice.setText("Credencial importada. Autorização da conta pendente.")
            self._connection_checks.invalidate('gmail');self.connections_page._local_at=0;self.refresh()
        except Exception as error:
            self.connection_notice.setText(str(error) if isinstance(error,ValueError) else "Arquivo de credenciais inválido.")
        finally:gmail.LOCK.release()

    def save_gmail_credentials(self):
        from core import gmail_connection as gmail
        from core.local_data import LOCK,atomic_write
        from memory import config_manager
        if self._connection_checks.get('gmail').get('busy'):
            self.connection_notice.setText('Aguarde a verificação ou autorização atual do Gmail.');return False
        if not gmail.LOCK.acquire(blocking=False):
            self.connection_notice.setText('A autorização anterior do Gmail ainda está encerrando. Aguarde antes de alterar a credencial.')
            return False
        rollback_failed=False
        try:
            client = self.gmail_client.text().strip()
            secret = self.gmail_secret.text().strip()
            email = self.gmail_email.text().strip()
            if email and not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
                raise ValueError("Informe um endereço de e-mail válido.")
            with LOCK:
                gmail.prepare_storage();config_manager.prepare_storage()
                paths=(gmail.CREDENTIALS,config_manager.CONFIG_FILE)
                previous={path:path.read_bytes() if path.exists() else None for path in paths}
                try:
                    if secret or client != gmail.credential_client_id() or not gmail.CREDENTIALS.exists():
                        gmail.configure_credentials(client, secret)
                    gmail.save_expected_account(email)
                except Exception:
                    # Restore both stores, including a file created by this attempt.
                    for path,data in previous.items():
                        try:
                            current=path.read_bytes() if path.exists() else None
                            if current==data:continue
                            if data is None:path.unlink(missing_ok=True)
                            else:atomic_write(path,data)
                        except Exception:rollback_failed=True
                    raise
            self.gmail_secret.clear(); self.gmail_secret.setPlaceholderText("Credencial salva")
            self.connection_notice.setText("Credencial e conta desejada salvas. A conexão depende da autorização do Google.")
            self._connection_checks.invalidate('gmail');self.connections_page._local_at=0
            self.refresh()
            return True
        except Exception as error:
            if rollback_failed:
                message='Falha ao salvar o Gmail e ao restaurar os arquivos anteriores. As credenciais podem ter sido alteradas; confira a configuracao antes de autorizar novamente.'
                self._connection_checks.invalidate('gmail')
                generation=self._connection_checks.begin('gmail')
                self._connection_checks.finish('gmail',generation,'error',message)
                self.connections_page._local_at=0
                self.refresh()
                self.connection_notice.setText(message)
            else:
                self.connection_notice.setText(str(error) if isinstance(error, ValueError) else "Não foi possível salvar a credencial Gmail.")
            return False
        finally:gmail.LOCK.release()

    def connect_gmail(self):
        from core import gmail_connection as gmail
        if not self.save_gmail_credentials():
            return
        email = self.gmail_email.text().strip()
        self._connection_worker(lambda: gmail.connect(email),'gmail',connecting=True)

    def check_gmail(self):
        from core import gmail_connection as gmail
        email = self.gmail_email.text().strip()
        self._connection_worker(lambda: gmail.verify(email),'gmail')

    def connect_iphone(self):
        import os
        try:
            os.startfile("shell:AppsFolder\\Microsoft.YourPhone_8wekyb3d8bbwe!App")
            self.connection_notice.setText("No Vincular ao Celular, escolha iPhone e siga o pareamento Bluetooth. Mensagens, chamadas e notificações dependem das permissões do iPhone; isso não libera controle de todos os aplicativos.")
        except OSError:
            self.connection_notice.setText("Não consegui abrir Vincular ao Celular. Confira a instalação do aplicativo da Microsoft.")

    def _set_windows_autostart(self, checked):
        from core.windows_autostart import set_enabled, enabled
        try:
            set_enabled(checked)
            actual = enabled()
            if actual != checked:
                raise RuntimeError('Estado nao confirmado pelo Windows.')
        except Exception:
            try:
                actual = enabled()
            except Exception:
                actual = not checked
            self.autostart_notice.setText('Não consegui confirmar a alteração no Windows. Confira também em Gerenciador de Tarefas > Aplicativos de inicialização.')
        else:
            self.autostart_notice.setText('Início com o Windows ativado.' if actual else 'Início com o Windows desativado.')
        self.autostart.blockSignals(True)
        self.autostart.setChecked(actual)
        self.autostart.blockSignals(False)
        self.window._update_autostart_btn(actual)
        self.autostart_notice.show()

    def _set_panel_sounds_muted(self,muted):
        sounds=getattr(self.window,'_ui_sounds',None)
        if sounds is not None:sounds.set_muted(muted)

    def save(self,quiet=False):
        from memory.config_manager import mutate_config,AVAILABLE_VOICES,DEFAULT_VOICE
        name=self.assistant_name.text().strip() or 'DIEF JARVIS'
        user_name=self.name.text().strip()[:100]
        color=self.selected_color.strip().lower()
        visual=self.visual.currentData()
        voice=self.voice.currentText().strip()
        try:
            def update(cfg):
                cfg.update(speech_provider=self.speech_provider.currentData(),assistant_name=name,user_name=user_name,ui_color=color,
                           hud_style=visual if visual in ('face','core') else 'face',voice_name=voice if voice in AVAILABLE_VOICES else DEFAULT_VOICE,interface_limpa=self.clean.isChecked(),legendas=self.captions.isChecked(),city=self.city.text().strip()[:120],
                           news_interests=self.interests.toPlainText().strip()[:1000],news_count=self.count.value(),presentation_hold=self.hold.value(),morning_brief_enabled=self.brief.isChecked(),reduce_motion=self.reduced.isChecked(),voice_volume=self.voice_volume.value(),panel_sounds_volume=self.sound_volume.value(),panel_sounds_muted=self.panel_sounds_muted.isChecked(),qualidade_3d=self.quality.currentData(),raciocinio=self.reasoning.currentData())
            before=dict(getattr(self,'_saved_fields',{}));mutate_config(update,path=self.config_path)
        except (OSError,ValueError):
            message='Não foi possível salvar o perfil e a aparência. Confira o arquivo de preferências e o acesso à pasta do Jarvis.'
            self.notice.setText(message);self.appearance_notice.setText(message)
            return
        self._saved_fields=self._fields()
        if before.get('quality')!=self.quality.currentData() and hasattr(self.window,'_stage_run'):
            from core.stage_view import LEVELS
            self.window._stage_run('palco.quality('+str(LEVELS.get(self.quality.currentData(),'null'))+')')
        if before.get('reasoning')!=self.reasoning.currentData() and callable(getattr(self.window,'on_connection_test',None)):self.window.on_connection_test()
        self._set_panel_sounds_muted(self.panel_sounds_muted.isChecked())
        sounds=getattr(self.window,'_ui_sounds',None)
        if sounds is not None and hasattr(sounds,'set_volume'):sounds.set_volume(self.sound_volume.value())
        self.window.hud.hud_style=visual if visual in ('face','core') else 'face'
        SettingsHub._apply_saved_identity(self,name,color)
        self.window._update_brief_btn(self.brief.isChecked())
        from core.hud_glass import HudGlassFrame
        for frame in self.window.findChildren(HudGlassFrame):
            frame.set_motion_reduced(self.reduced.isChecked())
        for key in ('_terminal','_execution'):
            panel=getattr(self.window,key,None)
            if panel: panel.surface.set_motion_reduced(self.reduced.isChecked())
        self.animate_entry()
        self.core_preview.sync_preview()
        provider=self.speech_provider.currentData()
        if provider!=self._saved_speech_provider and self.window.on_voice_change:
            self.window.on_voice_change()
        self._saved_speech_provider=provider
        if quiet:return
        self.notice.setText("Perfil salvo. Clima e notícias usam essas preferências nas próximas consultas.")
        self.appearance_notice.setText('Aparência salva.')

    def _apply_saved_identity(self,name,color):
        # The window's identity callback also writes config; apply only its UI here.
        from ui import current_palette,apply_ui_accent,retheme_all_widgets
        window=self.window;display=name.upper()
        window._assistant_name=name;window.hud._assistant_name=display
        window.setWindowTitle('DIEF JARVIS')
        title=getattr(window,'_title_lbl',None)
        if title is not None:title.setText(display)
        subtitle=getattr(window,'_sub_lbl',None)
        if subtitle is not None:
            subtitle.setText('Assistente pessoal de inteligência artificial' if display in ('JARVIS','J.A.R.V.I.S') else 'Assistente pessoal de IA')
        log=getattr(window,'_log',None)
        if log is not None:
            log._ai_name_lc=name.lower()
            log.append_log('SYS: Identidade atualizada: '+display)
        if color:
            old=current_palette()
            if apply_ui_accent(color):retheme_all_widgets(old,current_palette())

    def send(self):
        text = self.message.text().strip()
        if text and self.window.on_text_command:
            self.window._log.append_log("Você: " + text)
            threading.Thread(target=self.window.on_text_command,args=(text,),daemon=True).start()
            self.message.clear()

    def _refresh_tick(self):
        if self.isVisible() and not self.isMinimized():self.refresh(active_only=True)

    def refresh(self,active_only=False):
        page=next((key for key,index in self.page_indices.items() if index==self.tabs.currentIndex()),None) if active_only else None
        if not active_only or page=='profile':self.personality_view.refresh()
        if not active_only or page=='activity':self.activity_page.refresh()
        if page=='system':self.system_page.refresh()
        if page=='account':self.theme_page.refresh()
        if page=='appearance' and self.microphone.isChecked()==getattr(self.window,'_muted',False):
            self.microphone.blockSignals(True);self.microphone.setChecked(not self.window._muted);self.microphone.blockSignals(False)
        if not active_only or page in ('activity','chat'):
            log = self.window._log.toPlainText()[-40000:]
            if (not active_only or page=='activity') and self.activity.toPlainText()!=log:
                self.activity.setPlainText(log); self.activity.verticalScrollBar().setValue(self.activity.verticalScrollBar().maximum())
            if (not active_only or page=='chat') and getattr(self,'_chat_source_log',None)!=log:
                self._chat_source_log=log
                dialogue = "\n".join(line for line in log.splitlines() if any(name in line.lower() for name in ("você:","you:","jarvis:","dief jarvis:")))
                if self.chat.toPlainText()!=dialogue:
                    self.chat.setPlainText(dialogue); self.chat.verticalScrollBar().setValue(self.chat.verticalScrollBar().maximum())
        state = getattr(self.window,"_connection_status",{"connected":False,"model":"--"})
        self._complete_ai_check(state)
        if page=='connections':self.services_page.refresh()
        if page=='tuning':self.tuning_page.refresh()
        if 'connections_page' in self.__dict__ and (not active_only or self.connections_page.isVisible()):
            self.connections_page.refresh(self.window.get_plugins() if self.window.get_plugins else [],state)
        self.connection_notice.setVisible(bool(self.connection_notice.text()))
        if active_only and page!='ai':return
        from core.locale_pt_br import state_label, VISUALS
        self.ai.setText(f"Conexão: {'conectada' if state['connected'] else 'desconectada'}\nModelo: {state.get('model','--')}\nEstado: {state_label(self.window.hud.state)}\nMicrofone: {'silenciado' if self.window._muted else 'ativo'}\nVisual: {VISUALS.get(self.window.hud.hud_style,'Indisponível')}")

    # -- entrar, trocar de pagina e sair com movimento ------------------------------------
    def reabrir(self):
        """A mesma tela de novo, com o que mudou desde a ultima vez."""
        self.terminar();self._closed=False;self._leaving=False;self._animado=False
        if getattr(self,'_detail_page',None) is not None:self._leave_detail();self.tabs.removeWidget(self._detail_page);self._detail_page.deleteLater();self._detail_page=None;self._detail_overlay=None
        self.load_fields();self.notice.clear();self.appearance_notice.clear();self.services_page.volta()
        from memory.config_manager import get_push_to_talk_enabled
        self.push_to_talk.blockSignals(True);self.push_to_talk.setChecked(get_push_to_talk_enabled());self.push_to_talk.blockSignals(False)
        self._vencidas={'skills','ai','chat','activity','profile'};self.navigation.setCurrentRow(0)

    def _renovar(self,key):
        if key not in getattr(self,'_vencidas',()):return
        self._vencidas.discard(key)
        if key=='skills':self.skills_page.montar()
        elif key=='ai':self.memory_center.reload()
        elif key=='profile':self.personality_view.refresh()

    def _parado(self):return bool(self._config().get('reduce_motion',False))

    def _retrato(self):
        """O que esta na tela agora, para trocar de uma para a outra sem janela semitransparente:
        no Windows, mudar a opacidade de uma janela com video pisca preto."""
        owner=self.window
        if getattr(owner,'_stage',None) is None or not owner.isVisible() or owner.isMinimized():return None
        picture=owner.grab();return None if picture.isNull() else picture

    def _tela(self):
        from core.entradas import Entrada
        layer=self._camada=getattr(self,'_camada',None) or Entrada(self);return layer

    def abrir(self):
        """Entra por cima do holograma: a tela clareia enquanto os blocos sobem ate o lugar."""
        self.terminar();self._animado=False
        from core.video import sem_piscar
        if self._parado():sem_piscar(self,self.showFullScreen,90);self._animado=True;return
        self._antes=self._retrato();layer=self._tela()
        if self._antes is not None:layer.cobrir(self.screen().geometry().translated(-self.screen().geometry().topLeft()),self._antes)
        sem_piscar(self,self.showFullScreen,120,layer if self._antes is not None else None);QTimer.singleShot(0,self._entrada)

    def _entrada(self):
        if not self.isVisible():return
        from core.entradas import Bloco,_foto,blocos
        self.layout().activate();page=self.tabs.currentWidget();parts=[Bloco(_foto(self.rail),self.rail.geometry(),(-70,0),1.,0.),Bloco(_foto(self.section_title),self.section_title.geometry(),(0,-18),1.,.05),Bloco(_foto(self.sair),self.sair.geometry(),(0,-18),1.,.05)]
        if page is not None:parts+=blocos(page,self,.07,.04,(0,52))
        self._tela().tocar(self.rect(),self.chapa(),parts,.5,antes=self._antes);self._antes=None;self._animado=True

    def _entrar_pagina(self):
        if not self.isVisible() or self._parado() or getattr(self,'_detail_transition',False):return
        from core.entradas import blocos
        page=self.tabs.currentWidget()
        if page is None:return
        self.layout().activate();area=self.tabs.geometry();plate=self.chapa();self._tela().tocar(area,plate.copy(area),blocos(page,self,0.,.028,(0,26)),.34)

    def fechar_suave(self):
        """O X: some em um sopro. Com alteracao pendente, pergunta antes."""
        if self._parado() or not self.isVisible() or self.pending_changes():self.close();return
        picture=self._retrato()
        if picture is None:self.close();return
        self._tela().sair(picture,self.close)

    def closeEvent(self,event):
        if not getattr(self,'_leaving',False) and not getattr(self.window,'_closed_for_shutdown',False) and self.isVisible() and hasattr(self,'_saved_fields') and self.pending_changes():
            event.ignore();self._ask_pending();return
        self._closed=True;self._animado=False
        if not self.pronta:
            # Fechada no meio do preparo (tema ou conta trocou): para a obra e sai inteira.
            if hasattr(self,'_pedreiro'):self._pedreiro.stop()
            self._obra=iter(());super().closeEvent(event);return
        self.services_page.solta()
        if getattr(self,'_camada',None) is not None:self._camada.acabar()
        if self._ai_check:
            self._connection_checks.invalidate('ai');self._ai_check=None
        self._ai_timeout.stop()
        self.timer.stop(); super().closeEvent(event)

    def _ask_pending(self):
        """Fechar com alteracoes nao salvas nunca as perde em silencio."""
        from core.themed_dialog import choose
        answer=choose(self,'Alterações não salvas','Você mudou o perfil ou a aparência e ainda não salvou.',(('Salvar','save','primary'),('Descartar','discard','secondary'),('Continuar editando','stay','secondary')),reduced=self.reduced.isChecked())
        if answer=='save':self.save(quiet=True)
        elif answer=='discard':self.load_fields()
        else:return
        self._leaving=True;self.close()

    # A pagina antiga de credenciais proprias (OAuth do Gmail e afins) nao tem mais aba: nasce
    # so se alguma parte antiga precisar dela.
    _ANTIGAS=frozenset(('connections_page','connections','connection_buttons','gmail_email','gmail_client','gmail_secret','gmail_account'))

    def __getattr__(self,name):
        if name in SettingsHub._ANTIGAS and 'services_page' in self.__dict__ and not self.__dict__.get('_criando_antiga'):
            from core.settings_connections import ConnectionsPage
            self._criando_antiga=True
            try:page=ConnectionsPage(self)
            finally:self._criando_antiga=False
            page.setParent(self);page.hide();self.connections_page=page;page.refresh(self.window.get_plugins() if self.window.get_plugins else [],getattr(self.window,'_connection_status',{'connected':False,'model':'--'}))
            return self.__dict__[name]
        raise AttributeError(name)

    def open_page(self,key):
        if key=='plugins':key='connections';self.services_page.mostrar_so('Ferramentas do Jarvis')
        if key not in self.page_indices:raise ValueError('Seção de configurações desconhecida.')
        self.navigation.setCurrentRow(self.page_indices[key]);self.tabs.setCurrentIndex(self.page_indices[key])

    def check_ai(self,reset_session=False):
        self.open_page('ai')
        callback=(None if reset_session else getattr(self.window,'on_connection_test',None)) or self.window.on_voice_change
        if callback is None:
            self.ai_notice.setText('Inicie o assistente para verificar a sessão da IA.');return
        generation=self._connection_checks.begin('ai')
        if generation is None:return
        self._ai_check=(generation,getattr(self.window,'_connection_status',{}).get('revision',0))
        self.ai_notice.setText('Reconectando para verificar a sessão da IA…');self.refresh();self._ai_timeout.start(45000)
        try:callback()
        except Exception:
            self._ai_test_timeout()

    def _ai_test_timeout(self):
        if not self._ai_check:return
        if self._complete_ai_check(getattr(self.window,'_connection_status',{})):return
        self._ai_timeout.stop()
        self._connection_checks.finish('ai',self._ai_check[0],'error','Não houve confirmação de uma nova conexão da IA. Confira a chave e a internet.')
        self._ai_check=None;self.ai_notice.setText('O teste não confirmou a conexão. Confira a chave e a internet.');self.refresh()

    def _complete_ai_check(self,state):
        if not self._ai_check or not state.get('connected') or state.get('revision',0)<=self._ai_check[1]:return False
        self._connection_checks.finish('ai',self._ai_check[0],'connected','Sessão da IA reconectada e confirmada.')
        self._ai_check=None;self._ai_timeout.stop();self.ai_notice.setText('Conexão da IA confirmada.')
        return True

    def _page_selected(self,index):
        if self.isVisible():
            self._renovar(next((key for key,at in self.page_indices.items() if at==index),''));self.refresh(active_only=True)
            if self._animado:QTimer.singleShot(0,self._entrar_pagina)
        if index!=self.page_indices.get('connections') or not self.isVisible():return
        if os.environ.get('QT_QPA_PLATFORM')=='offscreen':return
        if hasattr(self.window,'_verify_saved_connections'):
            self.window._verify_saved_connections()

    def showEvent(self,event):
        self._closed=False;super().showEvent(event)
        if hasattr(self,'timer'):self.timer.start(1000)
        if hasattr(self,'services_page'):self._page_selected(self.navigation.currentRow())

    def hideEvent(self,event):
        if hasattr(self,'timer'):self.timer.stop()
        layer=getattr(self,'_camada',None)
        if layer is not None:layer.hide();layer.antes=layer.fundo=None
        super().hideEvent(event)

    def resizeEvent(self,event):
        super().resizeEvent(event)
        if hasattr(self,'rail'):
            self.rail.setFixedWidth(172 if self.width()<1100 else 190)
            margin=12 if self.width()<1000 else 22
            self.workspace_layout.setContentsMargins(margin,18,margin,18)
        if hasattr(self,'profile_top'):
            self.profile_top.setDirection(QHBoxLayout.Direction.TopToBottom if self.width()<1150 else QHBoxLayout.Direction.LeftToRight)
            self.core_preview.setVisible(self.width()>=1150)

    def enable_plugin(self,name):
        from memory.config_manager import save_plugin_enabled
        save_plugin_enabled(name,True)
        if self.window.on_voice_change:self.window.on_voice_change()
        self.refresh()

    def activate_plugin(self,name):
        plugins={p['name']:p for p in (self.window.get_plugins() if self.window.get_plugins else [])}
        record=plugins.get(name,{})
        if not record.get('valid'):self.open_overlay(self.window._open_plugin_manager);return
        if not record.get('enabled'):self.enable_plugin(name);return
        if name=='fish_audio':self.open_plugin_settings(name);return
        from core.extension_suite import CATALOG,status,verify
        if name in CATALOG:
            state=status(name)
            if not state['installed']:
                from core.extension_install import install
                self._connection_worker(lambda:install(name),'plugin:'+name if not state['account_required'] else name)
            elif not state['authorized']:self.open_plugin_settings(name)
            else:self._connection_worker(lambda:verify(name),'plugin:'+name if not state['account_required'] else name)
            return
        from core.resource_policy import LOCAL,local_status
        if name in LOCAL:
            def check_local():
                value=local_status(name)
                return {'ok':value['local_available'],'state':value['state'],'message':value['message']}
            self._connection_worker(check_local,'desktop' if name=='desktop_accessibility' else 'plugin:'+name);return
        if name=='notion_service':
            from core import notion_service as service
            if service.status()['connected']:self._connection_worker(service.verify,name)
            else:self.open_plugin_settings(name)
            return
        if name in ('outlook_service','mcp_bridge'):
            from importlib import import_module
            service=import_module('core.'+name);local=service.status()
            if self._connection_checks.get(name).get('state')=='auth_required':
                self.reauthorize_plugin(name)
            elif local.get('connected') or name=='mcp_bridge' and local.get('configured'):
                self._connection_worker(service.verify,name)
            elif name=='outlook_service' and local.get('configured'):
                self.reauthorize_plugin(name)
            else:self.open_plugin_settings(name)
            return
        if name in ('google_calendar','google_drive','spotify_control','gmail_compose','home_automation'):
            if name=='home_automation':
                from core import home_automation as service
                local=service.status();check=service.verify
                # Token entry belongs to the settings action, not to a model call.
                if local.get('connected'):
                    self._connection_worker(check,name)
                else:self.open_plugin_settings(name)
                return
            elif name=='spotify_control':
                from core import spotify_service as service
                local=service.status();check=service.verify;connect=service.connect
            else:
                from core import google_services as service
                local=service.status(name);check=lambda:service.verify(name);connect=lambda:service.connect(name)
            checked=self._connection_checks.get(name)
            if checked.get('state')=='auth_required':
                self.reauthorize_plugin(name)
            elif local.get('connected') or local.get('authorization_pending') or checked.get('state') in ('connected','error','pending'):
                self._connection_worker(check,name)
            elif local.get('configured'):
                self._connection_worker(connect,name,connecting=True)
            else:self.open_plugin_settings(name)
            return
        self.open_plugin_settings(name)

    def reauthorize_plugin(self,name):
        from core.resource_policy import EXTERNAL,external_status
        if name not in EXTERNAL:raise ValueError('Esta ferramenta nao exige autorizacao de conta.')
        if name=='fish_audio':self.open_plugin_settings(name);return
        from core.extension_suite import CATALOG
        if name in CATALOG:self.open_plugin_settings(name);return
        plugins={p['name']:p for p in (self.window.get_plugins() if self.window.get_plugins else [])}
        record=plugins.get(name,{})
        if not record.get('valid'):self.open_overlay(self.window._open_plugin_manager);return
        if not record.get('enabled'):self.enable_plugin(name);return
        if self._connection_checks.get(name).get('busy'):
            self.connection_notice.setText('Aguarde a verificação atual antes de iniciar outra autorização.');return
        local=external_status(name)
        if name in ('home_automation','mcp_bridge','notion_service') or not local.get('configured'):
            self.open_plugin_settings(name);return
        if name in ('google_calendar','google_drive','gmail_compose'):
            from core.google_services import connect
            self._connection_worker(lambda:connect(name),name,connecting=True)
        else:
            from importlib import import_module
            service=import_module('core.spotify_service' if name=='spotify_control' else 'core.'+name)
            self._connection_worker(service.connect,name,connecting=True)

    def open_plugin_settings(self,name):
        sections=self.window.get_plugin_settings() if self.window.get_plugin_settings else []
        selected=[section for section in sections if section.get('plugin')==name or section.get('namespace')==name]
        if not selected:self.open_overlay(self.window._open_plugin_manager);return
        from ui import PluginSettingsOverlay
        panel=PluginSettingsOverlay(selected,self)
        panel._test_done.connect(lambda ns,ok,msg:self._plugin_authorization_finished(ns,ok,msg))
        self._mount_detail(panel,selected[0].get('title') or name)

    def _plugin_authorization_finished(self,name,ok,message):
        from core.resource_policy import LOCAL
        provider=('desktop' if name=='desktop_accessibility' else 'plugin:'+name) if name in LOCAL else name
        self._connection_checks.invalidate(provider)
        if 'connections_page' in self.__dict__:self.connections_page._external_local.pop(name,None)
        generation=self._connection_checks.begin(provider)
        if generation is not None:
            state='connected' if ok else 'error'
            from core.resource_policy import external_status
            from core.resource_policy import LOCAL,local_status
            local=local_status(name) if name in LOCAL else external_status(name)
            if ok and name not in LOCAL and not local.get('connected'):state='pending'
            self._connection_checks.finish(provider,generation,state,message)
        self.connection_notice.setText(message)
        self.refresh()
