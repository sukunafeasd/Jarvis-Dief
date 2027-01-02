"""Coordena a Forja: fases, motor e previa. A previa gerada nunca recebe a ponte do aplicativo."""
import json
import threading
import time
from pathlib import Path

from PyQt6.QtCore import QObject,QRect,QTimer,QUrl,Qt,QEvent,pyqtSignal
from PyQt6.QtGui import QColor
from PyQt6.QtWebEngineCore import QWebEnginePage,QWebEngineProfile,QWebEngineSettings,QWebEngineUrlRequestInterceptor
from PyQt6.QtWebEngineWidgets import QWebEngineView

SPATIAL=Path(__file__).parent/'spatial'


class ForgeRequests(QWebEngineUrlRequestInterceptor):
    preview_port=None
    def interceptRequest(self,info):
        url=info.requestUrl()
        if url.scheme() in ('about','data','blob','qrc'):return
        if url.isLocalFile():
            try:Path(url.toLocalFile()).resolve().relative_to(SPATIAL.resolve());return
            except ValueError:pass
        if url.scheme()=='http' and url.host()=='127.0.0.1' and url.port()==self.preview_port:return
        info.block(True)


class PreviewPage(QWebEnginePage):
    """So a revisao publicada no servidor local; links externos nao navegam."""
    port=None
    def acceptNavigationRequest(self,url,kind,main_frame):
        if url.scheme()=='about':return True
        return url.scheme()=='http' and url.host()=='127.0.0.1' and url.port()==self.port


class ForgePreview(QWebEngineView):
    """O resultado, em perfil isolado. Ele carrega estacionado fora da tela, tira um retrato e so
    entra no lugar quando a cena termina de abrir os blocos: nao ha quadro em branco no caminho."""
    portrait=pyqtSignal(str)
    PARKED=16000
    def __init__(self,parent):
        super().__init__(parent)
        self.profile=QWebEngineProfile(self);self.interceptor=ForgeRequests(self.profile);self.profile.setUrlRequestInterceptor(self.interceptor)
        self._page=PreviewPage(self.profile,self);self.setPage(self._page);self._page.setBackgroundColor(QColor('#05070b'))
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu);self.address='';self.turn=0;self.area=None;self.hide()
        self.loadFinished.connect(self._arrived);self._page.renderProcessTerminated.connect(lambda *_:self.show_address(''))

    def show_address(self,address):
        if address==self.address:return
        self.address=address;self.turn+=1;url=QUrl(address)
        port=url.port() if url.scheme()=='http' and url.host()=='127.0.0.1' else None
        self._page.port=self.interceptor.preview_port=port
        if port:self.park();self.show();self.load(url)
        else:self.hide();self.load(QUrl('about:blank'))

    def park(self):
        size=self.area.size() if self.area is not None else self.size();self.setGeometry(self.PARKED,0,max(200,size.width()),max(160,size.height()))

    @property
    def placed(self):return self.isVisible() and self.x()<self.PARKED

    def _arrived(self,ok):
        turn=self.turn
        if not self.address:return
        # Um respiro para fontes, imagens e a primeira animacao da pagina.
        QTimer.singleShot(650 if ok else 50,lambda:self._photo(turn))

    def _photo(self,turn):
        if turn!=self.turn or not self.address:return
        from PyQt6.QtCore import QBuffer,QByteArray,QIODevice
        data='';picture=self.grab()
        if not picture.isNull() and picture.width()>40:
            if picture.width()>1600:picture=picture.scaledToWidth(1600,Qt.TransformationMode.SmoothTransformation)
            raw=QByteArray();buffer=QBuffer(raw);buffer.open(QIODevice.OpenModeFlag.WriteOnly)
            if picture.save(buffer,'JPG',86):data='data:image/jpeg;base64,'+bytes(raw.toBase64()).decode('ascii')
        self.portrait.emit(data)


class ForgeController(QObject):
    """A Forja mora na propria cena 3D (palco/forja.mjs): aqui ficam as fases, o motor e a previa."""
    snapshot_ready=pyqtSignal(object)
    validation_ready=pyqtSignal(object)

    def __init__(self,window):
        super().__init__(window)
        self.window=window;self.phase='normal';self.generation=0
        self._request=None;self._saved=[];self._polling=False;self._snapshot={};self._signature=''
        self._deadline=0.;self.preview=None;self._showing=False
        self.timer=QTimer(self);self.timer.setInterval(60);self.timer.timeout.connect(self._tick)
        self.poll_timer=QTimer(self);self.poll_timer.setInterval(1000);self.poll_timer.timeout.connect(self._poll)
        self.reveal_timer=QTimer(self);self.reveal_timer.setSingleShot(True);self.reveal_timer.timeout.connect(self._place_preview)
        self.snapshot_ready.connect(self._update)
        self.validation_ready.connect(self._validated)
        self._validating=None;self._validated_revisions=set()
        self._core_host=None;self._hud_sync=None
        window._scene_stage.installEventFilter(self)

    @property
    def active(self):return self.phase!='normal'

    def _alive_stage(self):
        return getattr(self.window,'_stage',None)

    def eventFilter(self,watched,event):
        if event.type()==QEvent.Type.Resize and self.active:self.layout()
        return False

    def _scene(self,code):
        """Fala com a cena da Forja no palco."""
        self.window._stage_run('palco.forja && ('+code+')')

    def request(self,packet):
        action=packet.get('action')
        if action=='enter':
            if self.active:
                self._finish(packet,{'ok':self.phase=='ready','phase':self.phase});return
            from core.graphics_mode import light
            if light() or not self._alive_stage():
                self._finish(packet,{'ok':False,'error':'A Forja precisa da cena 3D completa. Desligue o modo gráfico leve em Configurações > Sistema e reabra o Jarvis.'});return
            if not self.window._ready:
                self._finish(packet,{'ok':False,'error':'Configure a IA principal antes de entrar na Forja.'});return
            self.window._cancel_neural_memory()
            self.generation+=1;self._request=packet;self.phase='preparing'
            self._deadline=time.monotonic()+25;self._signature='';self._showing=False
            self._saved=[]
            self._old_style=self.window.hud.hud_style;self.window.hud.hud_style='core'
            for widget in self._ordinary_widgets():
                self._saved.append((widget,widget.isVisible()));widget.hide()
            for animation in getattr(self.window,'_scene_animations',[]):animation.stop()
            self.window._settle_timer.stop()
            self.window._center_split.setGeometry(self.window._scene_stage.rect());self.window._center_split.show()
            self._take_core();self.layout();self.timer.start();return
        if action=='exit':
            if not self.active:self._finish(packet,{'ok':True,'phase':'normal'});return
            if self._request:self._finish(self._request,{'ok':False,'cancelled':True})
            self.generation+=1;self._request=packet;self.phase='exiting';self._deadline=time.monotonic()+12
            self.poll_timer.stop();self._drop_preview();self._mouse(False);self.window._center_split.show()
            self.window._stage_run('window.exitForgeTransition && window.exitForgeTransition('+json.dumps({'reduced':self.window.hud.motion_reduced})+')')
            self.timer.start();return
        if action=='snapshot':self._update(packet.get('snapshot',{}));self._finish(packet,{'ok':True});return
        self._finish(packet,{'ok':False,'error':'Comando de cena desconhecido.'})

    def _ordinary_widgets(self):
        widgets=[]
        for name in ('_floating_controls','_title_lbl','_clock_lbl','_date_lbl','_content_panel','_terminal','_execution'):
            value=getattr(self.window,name,None)
            if value is not None:widgets.append(value)
        refresh=getattr(self.window,'_daily_refresh_view',None)
        if refresh is not None:refresh.hide()
        for pin in getattr(self.window,'_pin_previews',{}).values():
            widget=pin.get('widget')
            if widget is not None:widgets.append(widget)
        visual=getattr(self.window,'_visual_scene',None)
        layer=getattr(visual,'layer',None)
        if layer is not None:widgets.append(layer)
        for fragment in getattr(visual,'fragments',{}).values():
            widget=getattr(fragment,'view',None)
            if widget is not None:widgets.append(widget)
        return widgets

    def layout(self):
        if not self.active:return
        core=getattr(self.window.hud,'_spatial_core',None)
        if self._core_host and core:core.setGeometry(self.window._scene_stage.rect())
        if self.phase in ('preparing','travelling','exiting'):
            self.window._center_split.setGeometry(self.window._scene_stage.rect())
        if self.preview:
            self.preview.area=self._area()
            if self.preview.placed:self.preview.setGeometry(self.preview.area)
            else:self.preview.park()
            if self._showing:self._scene('palco.forja.moldura('+json.dumps(self._box())+')')

    def _area(self):
        """O resultado ocupa a cena; a esquerda fica o painel pequeno do andamento."""
        room=self.window._scene_stage.rect();w,h=room.width(),room.height()
        if w<860:return room.adjusted(16,16,-16,-round(h*.34))
        side=min(330,round(w*.24))+40;wide=w-side-44;tall=h-148
        return QRect(side,72,max(200,wide),max(160,tall))

    def _box(self):
        area=self._area();return {'x':area.x(),'y':area.y(),'w':area.width(),'h':area.height()}

    def _mouse(self,on):
        """O palco recebe o mouse so na Forja: e dele o botao de sair do painel."""
        stage=self._alive_stage()
        if stage is not None and hasattr(stage,'setAttribute'):stage.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents,not on)

    def on_scene(self,value):
        """Avisos da cena: `aberta` quando os blocos sairam da frente, `sair` pelo botao do painel."""
        if value=='aberta' and self.phase=='ready':self._place_preview()
        elif value=='sair' and self.phase=='ready':
            callback=getattr(self.window,'on_forge_command',None)
            if callback:callback({'action':'exit'})

    def _portrait(self,picture):
        if self.phase!='ready' or not self.preview or not self.preview.address:return
        self._showing=True;self.reveal_timer.start(9000)
        self._scene('palco.forja.revelar('+json.dumps(self._box())+','+json.dumps(picture)+')')

    def _place_preview(self):
        self.reveal_timer.stop();preview=self.preview
        if not preview or self.phase!='ready' or not preview.address or not self._showing:return
        preview.area=self._area();preview.setGeometry(preview.area);preview.show();preview.raise_()
        if getattr(self.window,'_dock',None) and self.window._dock.isVisible():self.window._dock.raise_()
        if getattr(self.window,'_floating_controls',None):self.window._floating_controls.raise_()

    def _drop_preview(self):
        self.reveal_timer.stop();self._showing=False
        if self.preview:self.preview.show_address('');self.preview.hide()

    def _take_core(self):
        core=getattr(self.window.hud,'_spatial_core',None)
        if not core or self._core_host:return
        hud=self.window.hud
        self._core_host=(core.parentWidget(),core.geometry(),core.isVisible())
        self._hud_sync=(hud._sync_spatial_core,'_sync_spatial_core' in hud.__dict__)
        # The HUD timer owns a shorter avatar rectangle. Suspend that ownership
        # while the existing WebEngine occupies the native stage.
        hud._sync_spatial_core=lambda now:None
        core.setParent(self.window._scene_stage);core.setGeometry(self.window._scene_stage.rect())
        core.show();core.raise_();core.sync({**core._payload,'visible':True})

    def _release_core(self):
        core=getattr(self.window.hud,'_spatial_core',None)
        if self._core_host and core:
            parent,geometry,visible=self._core_host
            core.setParent(parent);core.setGeometry(geometry);core.setVisible(visible)
        self._core_host=None
        if self._hud_sync:
            callback,was_instance=self._hud_sync
            if was_instance:self.window.hud._sync_spatial_core=callback
            else:del self.window.hud._sync_spatial_core
            self._hud_sync=None

    def _tick(self):
        if not self.active:self.timer.stop();return
        if time.monotonic()>self._deadline and self.phase!='ready':
            self._fail('A transicao da Forja nao concluiu. Restaurei o Jarvis; o projeto permanece salvo.');return
        core=getattr(self.window.hud,'_spatial_core',None);token=self.generation
        if not core or not core._ready:return
        if self.phase=='preparing':
            core.page().runJavaScript('!window.neuralMemoryDiagnostics?.().active',lambda settled:self._start_travel(settled,token))
        elif self.phase in ('travelling','exiting'):
            core.page().runJavaScript('window.forgeTransitionPhase',lambda phase:self._moved(phase,token))

    def _start_travel(self,settled,token):
        if token!=self.generation or self.phase!='preparing' or not settled:return
        self._take_core()
        self.phase='travelling';core=self.window.hud._spatial_core
        core.page().runJavaScript('window.enterForgeTransition && window.enterForgeTransition('+json.dumps({'reduced':self.window.hud.motion_reduced})+')')

    def _moved(self,phase,token):
        """A cena avisa em que ponto esta: `blackout` e o espaco pronto, `normal` e o holograma de volta."""
        if token!=self.generation:return
        if self.phase=='travelling' and phase=='blackout':
            self.phase='ready';self.timer.stop();self.window._center_split.hide();self._mouse(True)
            self._scene("palco.forja.estado({state:'idle',activities:[]})")
            self.poll_timer.start();self._poll()
            self._finish(self._request,{'ok':True,'phase':'ready'});self._request=None
        elif self.phase=='exiting' and phase=='normal':
            packet=self._request;self._restore();self._finish(packet,{'ok':True,'phase':'normal'})

    def _poll(self):
        runtime=getattr(self.window,'_forge_runtime',None)
        if not runtime or self._polling or self.phase!='ready':return
        token=object();self._polling=token;generation=self.generation
        def read():
            try:snapshot=runtime.snapshot()
            except Exception:snapshot={'phase':'error','error':'Motor da Forja indisponivel. O projeto foi preservado.'}
            try:self.snapshot_ready.emit({'poll_token':token,'generation':generation,'snapshot':snapshot})
            except RuntimeError:pass
        threading.Thread(target=read,name='ForgeSceneSnapshot',daemon=True).start()

    def _update(self,snapshot):
        if not isinstance(snapshot,dict):return
        if 'poll_token' in snapshot:
            if snapshot['poll_token'] is not self._polling:return
            self._polling=False
            if snapshot.get('generation')!=self.generation:return
            snapshot=snapshot.get('snapshot')
        if self.phase!='ready' or not isinstance(snapshot,dict):return
        from core.forge_status import snapshot_current
        if not snapshot_current(snapshot,getattr(self.window,'_forge_runtime',None)):return
        if (type(snapshot.get('serial')) is int and type(self._snapshot.get('serial')) is int
                and snapshot['serial']<self._snapshot['serial']):return
        self._snapshot=snapshot
        revision=snapshot.get('candidate_revision')
        candidate=snapshot.get('candidate_preview_url')
        project=snapshot.get('project') or {}
        validation_key=(project.get('id'),revision,candidate)
        if candidate and revision and snapshot.get('phase')!='running' and self._validating is None and validation_key not in self._validated_revisions:
            self._validating=validation_key
            generation=self.generation
            runtime=getattr(self.window,'_forge_runtime',None)
            def validate():
                if generation!=self.generation or self.phase!='ready':return
                try:
                    from core.forge_validation import validate_candidate
                    evidence=validate_candidate(candidate)
                    if generation!=self.generation or self.phase!='ready':return
                    result=runtime.command('validate_preview',project_id=validation_key[0],revision=revision,candidate_url=candidate,evidence=evidence)
                except Exception as error:result={'accepted':False,'error':'Previa ainda nao validada ('+type(error).__name__+').'}
                try:self.validation_ready.emit({'revision':revision,'key':validation_key,'result':result,'generation':generation})
                except RuntimeError:pass
            threading.Thread(target=validate,name='ForgePreviewValidation',daemon=True).start()
        from core.forge_status import project_snapshot
        projected=project_snapshot(snapshot)
        address=str(projected.pop('preview_url') or '');projected['has_preview']=bool(address)
        shown=getattr(self,'preview',None)
        # Enquanto ele trabalha, quem aparece e a construcao; a previa volta quando a etapa termina.
        working=projected.get('state')=='running' or snapshot.get('command_pending') is True
        if address and not working and shown is None:
            shown=self.preview=ForgePreview(self.window._scene_stage);shown.portrait.connect(self._portrait)
        if shown:
            wanted='' if working else address
            if wanted!=shown.address:self.reveal_timer.stop();self._showing=False
            shown.area=self._area();shown.show_address(wanted)
        signature=json.dumps(projected,sort_keys=True,ensure_ascii=False,default=str)
        if self.phase=='ready' and signature!=self._signature:
            self._signature=signature
            self._scene('palco.forja.estado('+json.dumps(projected,ensure_ascii=False,default=str)+')')
            callback=getattr(self.window,'on_forge_snapshot',None)
            if callback:callback(snapshot)

    def _validated(self,payload):
        if self.phase!='ready' or payload.get('generation',self.generation)!=self.generation:return
        key=payload.get('key')
        if self._validating==key:self._validating=None
        current=(self._snapshot.get('project') or {}).get('id'),self._snapshot.get('candidate_revision'),self._snapshot.get('candidate_preview_url')
        if key!=current:return
        result=payload['result']
        if result.get('accepted') or result.get('validation_failed'):self._validated_revisions.add(key)
        if result.get('retryable'):return
        if not result.get('accepted'):
            self.window._log.append_log('SYS: '+str(result.get('error') or 'Previa nao validada. Mantive a ultima versao utilizavel.'))
        self._poll()

    def _restore(self):
        moving=self.phase!='normal'
        self.generation+=1;self.phase='normal';self.timer.stop();self.poll_timer.stop()
        self._polling=False;self._validating=None;self._drop_preview();self._mouse(False)
        self.window.hud.hud_style=getattr(self,'_old_style',self.window.hud.hud_style)
        core=getattr(self.window.hud,'_spatial_core',None)
        if core:
            core.show();core.sync({**core._payload,'visible':True})
            if moving:core.page().runJavaScript('window.exitForgeTransition && window.exitForgeTransition({reduced:true})')
        self._release_core()
        for widget,visible in self._saved:widget.setVisible(visible)
        self._saved=[];self._request=None
        self.window._center_split.show();self.window._layout_scene()
        if not getattr(self.window,'_pins_restored',True):QTimer.singleShot(0,self.window._restore_saved_pins)

    def _fail(self,message):
        packet=self._request;self._restore();self._finish(packet,{'ok':False,'error':message})
        self.window._log.append_log('SYS: '+message)
        callback=getattr(self.window,'on_forge_scene_failure',None)
        if callback:callback(self.generation)

    @staticmethod
    def _finish(packet,result):
        if packet is not None:
            packet['result']=result
            done=packet.get('done')
            if done:done.set()

    def close(self):
        self.timer.stop();self.poll_timer.stop();self.generation+=1
        self._polling=False;self._validating=None;self.phase='normal'
        self._release_core()
        self._finish(self._request,{'ok':False,'cancelled':True});self._request=None
        self.reveal_timer.stop()
        if self.preview:self.preview.stop();self.preview.close()
