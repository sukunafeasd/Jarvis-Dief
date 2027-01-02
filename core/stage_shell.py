"""Comportamento da janela quando o palco 3D esta ativo.

A tela fica so com o holograma. Mexer o mouse mostra os controles por instantes,
digitar abre a caixa de texto, e o resto acontece por voz.
"""
import json
import time
from PyQt6.QtCore import QEvent,QObject,QPoint,QTimer,Qt
from PyQt6.QtGui import QCursor
from PyQt6.QtWidgets import QApplication
from core import acesso,themes
from core.fixos_janela import FixosShell
from core.tela_janelas import TelaShell


def _text(value):return json.dumps(value,ensure_ascii=False)


class _Pular(QObject):
    """Enquanto a abertura passa, qualquer clique ou tecla leva direto para a tela."""
    def __init__(self,shell):super().__init__(shell);self.shell=shell;self.at=time.monotonic();QApplication.instance().installEventFilter(self)
    def eventFilter(self,watched,event):
        kind=event.type()
        if kind not in (QEvent.Type.MouseButtonPress,QEvent.Type.KeyPress) or time.monotonic()-self.at<.5:return False
        if kind==QEvent.Type.KeyPress and event.key() in (Qt.Key.Key_F11,Qt.Key.Key_Control,Qt.Key.Key_Shift,Qt.Key.Key_Alt,Qt.Key.Key_Meta,Qt.Key.Key_Tab):return False
        self.fim();self.shell._stage_run('palco.entry.settle()');return True
    def fim(self):
        app=QApplication.instance()
        if app is not None:app.removeEventFilter(self)


class _TeclasExplora(QObject):
    """Esc sai, as setas trocam de astro, esteja o foco onde estiver. Quem digita nao e interrompido."""
    TECLAS={Qt.Key.Key_Right:'depois',Qt.Key.Key_Left:'antes'}
    def __init__(self,shell):super().__init__(shell);self.shell=shell;self.on=False
    def ligar(self,on):
        if on==self.on:return
        self.on=on;app=QApplication.instance();app.installEventFilter(self) if on else app.removeEventFilter(self)
    def eventFilter(self,watched,event):
        kind=event.type()
        if kind not in (QEvent.Type.KeyPress,QEvent.Type.ShortcutOverride):return False
        if kind==QEvent.Type.ShortcutOverride:
            # A janela tem um atalho proprio no Esc, que chegaria antes: aqui a tecla e da exploracao.
            if event.key()==Qt.Key.Key_Escape:event.accept();return True
            return False
        window=QApplication.activeWindow()
        if window is not None and window is not self.shell:return False
        if event.key()==Qt.Key.Key_Escape:action="palco.explora.foco?'geral':'sair'"
        elif event.key() in self.TECLAS and not self.shell._dock.input.hasFocus():action=repr(self.TECLAS[event.key()])
        else:return False
        self.shell._stage_run(f'palco.explora.acao({action})');return True


class StageShell(FixosShell,TelaShell):
    CHROME_SECONDS=2.8
    DOCK_SECONDS=9

    # -- palco ------------------------------------------------------------
    @property
    def _stage(self):
        view=getattr(self,'_space_view',None)
        return view if view is not None and hasattr(view,'wear') and not view.failed else None

    def _stage_run(self,code):
        stage=self._stage
        if stage:stage.run(code)

    def _stage_config(self):
        from ui import _read_full_config
        return _read_full_config()

    def _overlay_host(self):
        """Paineis sobre a cena ficam junto dela, senao os cantos perdem a transparencia."""
        return self._scene_stage if themes.installed() else self.centralWidget()

    def _clean_screen(self):
        """Tela limpa e o padrao; a barra fixa volta por Configuracoes > Aparencia."""
        return self._stage is not None and self._stage_config().get('interface_limpa',True) is not False

    # -- tema ------------------------------------------------------------
    def _wear_theme(self,theme=None):
        wanted=theme or self._active_theme()
        if wanted['id']!=themes.current()['id'] and hasattr(self,'_descartar_configs'):self._descartar_configs()
        if themes.wear(wanted):
            sounds=getattr(self,'_ui_sounds',None)
            if sounds:sounds.play('space')

    def _theme_changed(self,theme):
        self.centralWidget().setStyleSheet('QWidget#JarvisScene { background: '+theme['colors']['bg']+'; }')
        for view in [getattr(self,'_content_spatial',None),*[item.get('view') for item in getattr(self,'_pin_previews',{}).values()]]:self._dress(view)
        dock=getattr(self,'_dock',None)
        if dock:dock.refresh_icons()

    def _dress(self,view,page='presentation.html'):
        """Leva o tema para as paginas de cartoes, fixados e Forja."""
        if view is None:return
        try:themes.dress(view,page)
        except (RuntimeError,AttributeError):pass

    # -- abertura e login -------------------------------------------------
    def _stage_begin(self):
        stage=self._stage;stage.action.connect(self._stage_action);self._stage_open=False
        if hasattr(stage,'unavailable'):stage.unavailable.connect(self._pins_sem_3d)
        themes.on_change(self._theme_changed);self._stage_sound()
        if acesso.liberado() or self._scene_header_visible:self._account_begin();self._mostrar_pronta();return
        from core.preludio import Preludio
        self._preludio=Preludio(self,*((1.2,2.5) if self.hud.motion_reduced else ()));self._preludio.comecar(self._account_begin);QTimer.singleShot(140,self._mostrar_pronta)

    def _mostrar_pronta(self):
        """A cena esta no ar por baixo do inicializador: agora ele pode se dissolver nela."""
        ready=getattr(self,'_ao_ficar_pronta',None)
        if ready is not None:self._ao_ficar_pronta=None;ready()

    def _stage_sound(self):
        """A trilha obedece ao volume e ao mudo dos sons do painel e ao horario de silencio."""
        from core import ajustes
        sounds=getattr(self,'_ui_sounds',None);quiet=sounds is None or not sounds.enabled or sounds.muted or ajustes.silencio()
        self._stage_run(f'palco.som?.ajustar({0 if quiet else round(min(1.,.55*sounds.gain),3)})')

    def _stage_close_login(self):
        self._stage_open=False;stage=self._stage
        if stage:stage.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents,True);stage.run('palco.entry.hide()')
        if self._overlay is None or self._ready:self._center_split.show()

    def _stage_action(self,name,value):
        if name=='entrar':self._account_tries=0;self._account_login(getattr(self,'_account_reason',''))
        elif name=='desperto':self._stage_awake()
        elif name=='explorar':self._explorar_acao(value)
        elif name=='forja':
            forge=getattr(self,'_forge_controller',None)
            if forge:forge.on_scene(value)
        else:self._tela_action(name,value)

    def _stage_finish_login(self):
        self._stage_close_login()
        if getattr(self,'_stage_woke',False) and self._ready:
            self._scene_header_visible=True;self._layout_scene()
            for preview in self._pin_previews.values():preview['widget'].show()
            # A foto de perfil vira particulas e o nucleo renasce: nunca fica preso na forma da foto.
            name=str(self._stage_config().get('user_name') or '').strip()[:40] or self._panel_account().name
            self._stage_run(f"palco.entry.reawaken({_text({'name':name,'pessoa':{**self._account_card(),**({'nome':name} if name else {})}})})")
            return
        self._stage_after_login()

    def _stage_after_login(self):
        if self._overlay is not None and not self._ready:
            self._overlay.greet(self._panel_account());self._stage_run('palco.entry.aside(true)');self._overlay.show();self._place_setup(self._overlay);self._overlay.raise_();return
        self._stage_awaken()

    def _stage_awaken(self):
        if getattr(self,'_stage_woke',False):return
        self._stage_woke=True
        name=str(self._stage_config().get('user_name') or '').strip()[:40] or self._panel_account().name
        from core import ajustes,video
        first=video.first_today();mode=ajustes.valor('entrada');quick=mode=='curta' or mode=='primeira' and not first;self._stage_sound()
        self._stage_run(f"palco.entry.awaken({_text({'name':name,'reduced':self.hud.motion_reduced,'rapido':quick,'pessoa':{**self._account_card(),**({'nome':name} if name else {})}})})")
        self._pular=_Pular(self)
        # Se o aviso do palco se perder, a entrada termina mesmo assim.
        QTimer.singleShot(8000 if quick or self.hud.motion_reduced else 19000,self._stage_awake)

    def _video_tuned(self,data):
        from core import video
        self._video_now=data;note=video.record(data)
        if note:self._log.append_log(note)

    def _tune_stage(self,view=None):
        """Ajustes finos que o palco obedece; vale tambem para a janela do Astral."""
        from core import ajustes
        code=f"palco.animo?.({ {'calma':.45,'agitada':2.1}.get(ajustes.valor('vida'),1.)})"
        if view is not None:view.run(code)
        else:self._stage_run(code)

    def _stage_awake(self):
        if self._scene_header_visible:return
        if getattr(self,'_pular',None) is not None:self._pular.fim();self._pular=None
        self._tune_stage()
        # Preparos pesados esperam um respiro: feitos agora, engasgariam a abertura do dia.
        QTimer.singleShot(5000,lambda:self._num_respiro(self._ensure_content_renderer))
        if hasattr(self,'_aquecer_configs'):QTimer.singleShot(9000,lambda:self._num_respiro(self._aquecer_configs))
        self._scene_header_visible=True;self._restore_saved_pins();self._layout_scene()
        self._chrome_at=time.monotonic()
        if getattr(self,'_tecla_global',None) is None:
            from core.tecla_global import TeclaGlobal
            self._tecla_global=TeclaGlobal(self,self._call_jarvis);self._tecla_global.start()

    def _num_respiro(self,work,calmo=0,tentativas=90):
        """Roda quando ele esta quieto ha uns tres segundos: sem falar, pensar nem apresentar nada."""
        if getattr(self,'_closed_for_shutdown',False):return
        busy=str(getattr(self.hud,'state','')) in ('SPEAKING','THINKING','PROCESSING') or getattr(self,'_apresentando',False) or bool(getattr(self,'_presentation',None)) or time.monotonic()-getattr(self,'_chrome_at',-99)<1.2
        calmo=0 if busy else calmo+1
        if calmo>=3 or tentativas<=0:work();return
        QTimer.singleShot(1000,lambda:self._num_respiro(work,calmo,tentativas-1))

    # -- exploracao ---------------------------------------------------------
    def _explorar_acao(self,value):
        """Clique ou tecla na propria cena: o aplicativo acompanha, e a voz conta a mesma historia."""
        scene=self._environment
        if value.startswith('contar:'):
            from core import exploracao
            data=exploracao.fatos(value[7:])
            if data and callable(self.on_text_command):
                import threading
                threading.Thread(target=self.on_text_command,args=(f"Me conta mais sobre {data['name']}, com curiosidades que não estão na tela.",),daemon=True).start()
            return
        try:scene.command({'sair':'normal','sistema':'exploration'}.get(value,value))
        except ValueError:return
        self._curiosidade=0;self._ui_sounds.play('space');self._sync_environment()

    def _explorar_tela(self,on):
        """Dentro da exploracao a cena recebe o mouse e as teclas; fora, volta a deixar passar."""
        self._explorando=on;stage=self._stage
        if stage is None:return
        stage.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents,not on)
        if on:
            self._hide_chrome();self._dock.hide();self._center_split.hide();self._teclas_explora=getattr(self,'_teclas_explora',None) or _TeclasExplora(self);self._teclas_explora.ligar(True);stage.setFocus()
        else:
            if getattr(self,'_teclas_explora',None):self._teclas_explora.ligar(False)
            if self._ready and not getattr(self,'_stage_open',False):self._center_split.show()
            self._layout_scene(True);self.setFocus()

    # -- controles que so aparecem quando a pessoa procura -------------------
    def _hide_chrome(self):
        self._floating_controls.hide()
        for label in (self._title_lbl,self._clock_lbl,self._date_lbl):label.hide()

    def _typing(self):self._dock_until=time.monotonic()+self.DOCK_SECONDS;self._stage_run("palco.caption('')")

    def _wants_dock(self):
        """Caixa de texto: digitando, com o mouse na borda de baixo ou com texto pendente."""
        now=time.monotonic();point=self.mapFromGlobal(QCursor.pos());moved=point!=getattr(self,'_chrome_point',None)
        self._chrome_point=point;inside=self.isActiveWindow() and self.rect().contains(point)
        if moved and inside:
            self._chrome_at=now
            if point.y()>self.height()-74:self._dock_until=now+3.2
        dock=self._dock
        if dock.isVisible() and (dock.input.text() or dock._pending or dock.geometry().contains(point) and inside):self._dock_until=max(getattr(self,'_dock_until',0),now+2.4)
        chrome=now-getattr(self,'_chrome_at',-99)<self.CHROME_SECONDS or self._floating_controls.underMouse()
        ready=self._scene_header_visible and acesso.liberado() and not getattr(self,'_stage_open',False) and not getattr(self,'_explorando',False) and getattr(self._forge_controller,'phase','normal') in ('normal','ready')
        if chrome and ready!=self._floating_controls.isVisible() or self._floating_controls.isVisible() and not (chrome and ready):
            self._floating_controls.setVisible(chrome and ready)
            if chrome and ready:self._place_chrome()
        return acesso.liberado() and now<getattr(self,'_dock_until',0)

    def _place_chrome(self):
        bar=self._floating_controls;bar.adjustSize();bar.move(self.centralWidget().width()-bar.width()-18,14);bar.raise_()

    # -- fala, acoes e legenda ---------------------------------------------
    @property
    def _scene_icons(self):
        icons=getattr(self,'_scene_icons_state',None)
        if icons is None:
            from core.icones_cena import SceneIcons
            icons=self._scene_icons_state=SceneIcons()
        return icons

    def _stage_icons(self,commands):
        # Com algo exposto na tela livre, os icones de acao nao disputam espaco.
        if getattr(self,'_tela_rows',None) or getattr(self,'_explorando',False):commands=[item for item in commands or [] if item[0]!='show']
        if commands:
            self._stage_run(f'palco.topics?.run({_text(commands)})')
            if any(item[0]=='show' for item in commands):self._zelador.acordar()

    @property
    def _zelador(self):
        """Quem confere o que esta mesmo na tela e tira o que ficou para tras."""
        item=self.__dict__.get('_zelador_item')
        if item is None:
            from core.zelador import Zelador
            item=self.__dict__['_zelador_item']=Zelador(self)
        return item

    def _stage_operation(self,name,state):
        if state=='running':
            args=getattr(self,'_operation_args',{}).pop(str(name).partition(':')[0],None)
            # Consulta instantanea nao pisca um icone na tela.
            if self._scene_icons.begin(name,args):QTimer.singleShot(370,lambda:self._stage_icons(self._scene_icons.due()))
        else:self._stage_icons(self._scene_icons.end(name,state))

    def _stage_asked(self,text):
        from core import ajustes
        self._scene_icons.ask(text if ajustes.valor('icones')=='sim' else '');self._stage_icons([('hide',{'id':'fala'})]);self._zelador.pediu(text)

    def _stage_speech(self,text,at=None,duration=None):
        """O assunto falado chama a imagem no instante em que a palavra soa."""
        clock=getattr(self,'_topic_clock',None)
        if clock is None:
            from core.presentation_clock import PresentationClock
            clock=self._topic_clock=PresentationClock();clock.elapsed=clock.next_cue=getattr(self,'_narration_elapsed',0.)
        clock.enqueue(text,at,duration)

    def _stage_advance(self,seconds):
        clock=getattr(self,'_topic_clock',None)
        if clock is None:return
        for cue in clock.advance(seconds).get('cues',[]):self._stage_icons(self._scene_icons.say(cue))

    def _stage_caption(self,text,who='jarvis',seconds=None):
        options={'who':who,**({'seconds':seconds} if seconds else {})}
        self._stage_run(f'palco.caption({_text(str(text))},{_text(options)})')

    def _stage_reply(self,text):
        """Resposta escrita so quando a voz nao vai dizer, ou com legendas ligadas."""
        voiced=bool(getattr(self,'_connection_status',{}).get('connected')) and not self._offline_reason_active()
        if not voiced or self._stage_config().get('legendas') is True:self._stage_caption(text)
        if not voiced:self._stage_icons(self._scene_icons.say(text[:240]))

    def _offline_reason_active(self):return getattr(self,'_offline_reason',None) not in (None,'')

    def _stage_pointer(self):
        if not self.isActiveWindow():return None
        point=self.mapFromGlobal(QCursor.pos())
        if not self.rect().contains(point):return None
        return [round((point.x()/max(1,self.width())-.5)*2,3),round((point.y()/max(1,self.height())-.5)*2,3)]

    # -- cartoes no palco ----------------------------------------------------
    STAGE_CARDS=('weather','system','tasks','calendar','gmail','whatsapp','files','search','data')

    def _stage_card(self,data):
        """Desenha o cartao no palco; a pagina antiga segue calculando fala e foco."""
        QTimer.singleShot(60,self._tela_handles_show)
        native=bool(data) and data.get('kind') in self.STAGE_CARDS and not data.get('compact') and not data.get('refreshTransaction')
        panel=self._content_panel;self._scene_icons.card=native
        if native:self._zelador.acordar()
        if native:
            # Um cartao pedido no meio do passeio: a cena volta para mostra-lo.
            if self._environment.override=='exploration':self._environment.command('normal');self._sync_environment()
            model={key:value for key,value in data.items() if key not in ('image','images')}
            model['items']=[{key:value for key,value in item.items() if key!='image'} for item in data.get('items') or [] if isinstance(item,dict)][:24]
            self._stage_run(f"palco.card({_text(model)},{int((self._presentation or {}).get('focus') or 0)})")
        else:self._stage_run('palco.card(null)')
        panel.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents,native)
        view=getattr(self,'_content_spatial',None)
        if view is not None:view.page().runJavaScript('document.documentElement.dataset.oculto='+('"sim"' if native else '""'))
