"""Aviso de atualizacao: baixa em segundo plano e so entao pergunta."""
import os
import time

from PyQt6.QtCore import QObject,QTimer,pyqtSignal

from core.update_service import UpdateService


class UpdateNotice(QObject):
    changed=pyqtSignal(object)
    INTERVAL=6*3600

    def __init__(self,window,service=None):
        super().__init__(window);self.window=window;self.service=service or getattr(window,'_update_service',None) or UpdateService()
        self.open=False;self.offered=set();self._next=0;self._failures=0
        self.changed.connect(self._changed);self.service.subscribe(self._relay)
        self.timer=QTimer(self);self.timer.setInterval(5000);self.timer.timeout.connect(self.poll)
        if self.service.root and os.environ.get('QT_QPA_PLATFORM')!='offscreen':self.timer.start();self._next=time.monotonic()+20

    def _relay(self,value):
        try:self.changed.emit(value)
        except RuntimeError:pass

    def _changed(self,value):
        if value['state']=='failed':
            self._failures=min(6,self._failures+1);self._next=time.monotonic()+min(3600,60*2**self._failures)
        elif value['state'] in ('current','available','ready','rejected'):self._failures=0;self._next=time.monotonic()+self.INTERVAL

    def _automatic(self):
        from memory.config_manager import load_api_keys
        return load_api_keys().get('auto_download_updates',True) is not False

    def poll(self,now=None):
        """Fora da abertura e fora da conversa; uma oferta por versao."""
        now=time.monotonic() if now is None else now;value=self.service.snapshot()
        if now>=self._next and value['state'] not in ('checking','downloading','ready'):self._next=now+self.INTERVAL;self.service.check(download=self._automatic());return
        if value['state']!='ready' or value['version'] in self.offered or self.open or self._busy():return
        self.offered.add(value['version'])
        announce=getattr(self.window,'on_update_available',None)
        if callable(announce):
            try:announce(value['version'])
            except Exception:pass
        self.offer(value['version'])

    def _busy(self):
        window=self.window;hud=getattr(window,'hud',None);hub=getattr(window,'_settings_hub',None)
        if not window.isVisible() or window.isMinimized() or not getattr(window,'_scene_header_visible',True) or hub is not None and hub.isVisible():return True
        return bool(hud and (hud.speaking or hud.state in ('THINKING','PROCESSING','SPEAKING'))) or getattr(getattr(window,'_forge_controller',None),'active',False) is True

    def offer(self,number):
        from core.themed_dialog import choose
        self.open=True
        try:answer=choose(self.window.centralWidget(),'Atualização pronta','A versão '+number+' foi baixada e conferida. Reiniciar leva alguns segundos e mantém contas, memória e fixados. Se ela não abrir, a atual volta sozinha.',
            (('Reiniciar agora','now','primary'),('Na próxima abertura','later','secondary')),reduced=bool(getattr(self.window.hud,'motion_reduced',False)))
        finally:self.open=False
        if answer=='now':self.restart(lambda text:self.window._log.append_log('SYS: '+text))

    def restart(self,report=lambda text:None):
        """Salva o contexto da conversa antes de fechar; se falhar, nao fecha."""
        prepare=getattr(self.window,'on_prepare_update',None)
        try:future=prepare() if callable(prepare) else None
        except Exception as error:report(str(error));return False
        report('Salvando a conversa antes de reiniciar…')
        def finish():
            if future is not None and not future.done():QTimer.singleShot(100,finish);return
            try:
                if future is not None:future.result()
                self.service.request_restart()
            except Exception as error:report('Reinício adiado: '+(str(error) or type(error).__name__)+'.');return
            hub=getattr(self.window,'_settings_hub',None)
            if hub is not None:hub._leaving=True
            self.window.close()
        finish();return True
