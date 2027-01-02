"""A porta do Jarvis: login do Painel, trava sem conta, perfil e tema em dia.

Mistura da janela principal. Todo caminho de abertura passa por aqui: sem uma
conta conectada a janela mostra so o login, e a sessao que termina durante o
uso volta para ele na hora.
"""
import base64
import json
import os
import sys
import threading
import time
from PyQt6.QtCore import QObject,QRect,QTimer,Qt,pyqtSignal
from PyQt6.QtGui import QShortcut
from core import acesso,themes


def _text(value):return json.dumps(value,ensure_ascii=False)


def local_root():
    from core.local_data import ROOT
    return ROOT


class _Bridge(QObject):
    """Leva os avisos da linha de trabalho para a interface."""
    event=pyqtSignal(str,object)


class AccountShell:
    def _panel_account(self):
        from core.conta_painel import account
        return account()

    def _active_theme(self):
        """O tema equipado no site manda. Sem conta, o Matrix do login."""
        return self._panel_account().theme or themes.find(themes.DEFAULT)

    # -- inicio -----------------------------------------------------------
    def _account_begin(self):
        if getattr(self,'_account_bridge',None):return
        from core.conta_sync import AccountSync
        self._account_bridge=_Bridge(self);self._account_bridge.event.connect(self._account_event);self._panel_login=None;self._account_entered=False
        self._account_sync=AccountSync(self._panel_account(),self._account_bridge.event.emit);self._account_sync.in_use=lambda:self._account_in_use
        self._account_in_use=True;self._account_seen=time.monotonic()
        if acesso.liberado():
            # So em ensaio automatizado; instalado, comeca trancado.
            if self._overlay is not None and not self._ready:self._overlay.show();self._overlay.raise_()
            else:self._reveal_scene_header()
            return
        if self._panel_account().connected:self._account_open()
        else:self._account_login()

    def _account_open(self):
        """Conta reconhecida: destrava e segue para a abertura."""
        acesso.liberar();self._account_locked(False);self._account_sync.start();self._account_entered=True
        if self._stage is not None:self._stage_finish_login()
        else:self._light_finish_login()

    def _light_finish_login(self):
        if self._overlay is not None and not self._ready:self._light_scene(True);self._overlay.greet(self._panel_account());self._overlay.show();self._place_setup(self._overlay);self._overlay.raise_();return
        self._light_scene(False);self._reveal_scene_header();self._layout_scene()

    # -- trava ------------------------------------------------------------
    def _account_locked(self,locked):
        """Sem conta, nenhum painel, atalho ou controle responde."""
        for shortcut in self.findChildren(QShortcut):
            if shortcut is not self._fullscreen_shortcut:shortcut.setEnabled(not locked)
        if not locked:return
        self._scene_header_visible=False;self._hide_chrome();self._dock.hide();self._close_setup();self._close_controls()
        if hasattr(self,'_descartar_configs'):self._descartar_configs()
        forge=getattr(self,'_forge_controller',None)
        if forge is not None and getattr(forge,'active',False):
            try:forge._restore()
            except Exception as error:self._log.append_log('SYS: Forja encerrada com a sessão ('+type(error).__name__+').')
        for panel in (self._center_split,self._content_panel,self._terminal,self._execution,getattr(self,'_security_panel',None),self._cam_preview,self._clipboard_panel,self._overlay):
            if panel is not None:panel.hide()
        for preview in self._pin_previews.values():preview['widget'].hide()

    def _account_lock(self,reason=''):
        """A sessao terminou: para a conversa e volta ao login."""
        # O que uma conta pos na tela nao aparece para a proxima.
        from core import ajudante,tela
        ajudante.parar()
        if tela.itens():tela.retirar(list(tela.itens()));tela._antes.clear();self._tela_refresh()
        acesso.trancar();self._account_locked(True);self._account_farewell(lambda:self._account_login(reason))

    def _account_farewell(self,depois):
        """O holograma se recolhe quando a sessao acaba; so depois o login sobe."""
        if self._stage is not None and getattr(self,'_stage_woke',False):
            try:self._stage_run('palco.entry.farewell()')
            except Exception:pass
            QTimer.singleShot(1100,depois)
        else:
            depois()

    # -- login ------------------------------------------------------------
    def _account_page(self):
        account=self._panel_account();expired=account.state=='expirada'
        from core.painel_login import PanelLogin
        return PanelLogin(self._overlay_host(),self._active_theme(),(account.person or {}).get('username','') if expired else '')

    def _account_preload(self):
        """Sem conta, a pagina do site comeca a carregar junto com a janela, nao depois da cena."""
        if acesso.liberado() or self._panel_account().connected or self._stage is None:return
        try:
            login=self._account_early=self._account_page();host=self._overlay_host()
            # Bem longe: a janela ainda vai crescer, e a largura de agora cairia no meio da tela.
            login.setGeometry(QRect(16000,0,min(560,max(320,host.width())),max(480,host.height())));login.show()
        except Exception as error:
            self._account_early=None;self._log.append_log('SYS: Login do site indisponível ('+type(error).__name__+').')

    def _account_view(self,screen,**data):
        if self._stage is None:return
        account=self._panel_account();person=data.pop('pessoa',None)
        if person is None and account.person:person=self._account_card()
        self._stage_run(f"palco.entry.show({_text(screen)},{_text({'motivo':'','mensagem':'',**data,'pessoa':person})})")

    def _account_card(self):
        account=self._panel_account();photo=''
        try:photo='data:image/png;base64,'+base64.b64encode(account.photo.read_bytes()).decode('ascii')
        except OSError:pass
        return {'nome':account.name,'cargo':account.role,'foto':photo}

    def _account_login(self,reason=''):
        account=self._panel_account();self._account_locked(True);self._wear_theme();self._account_drop()
        expired=account.state=='expirada';self._account_reason=(reason or account.reason or 'Sua sessão terminou.') if expired else ''
        if self._stage is None:return self._light_login()
        self._stage_open=True;stage=self._stage;stage.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents,False)
        self._account_view('abrindo',motivo=self._account_reason)
        try:
            login,self._account_early=getattr(self,'_account_early',None),None
            if login is None or login._done:login=self._account_page()
        except Exception as error:
            self._log.append_log('SYS: Login do site indisponível ('+type(error).__name__+').');return self._light_login()
        self._panel_login=login;login.signed.connect(self._account_check);login.opened.connect(self._account_card_ready);login.broken.connect(self._account_broken)
        # A pagina desenha fora da vista ate o cartao existir; assim nao ha tela branca.
        self._place_login();login.show()
        if login.shown:self._account_card_ready()

    def _place_login(self):
        login=getattr(self,'_panel_login',None)
        if login is None:return
        host=self._overlay_host();space,h=host.width(),host.height()
        if self._stage is None:
            login.adjustSize();w,h=min(login.width(),space-24),min(login.sizeHint().height(),h-24)
            login.setGeometry(space-w-round(space*.06) if space>w*1.7 else (space-w)//2,(host.height()-h)//2,w,h);return
        w=min(560,space);left=max(0,space-w-round(space*.05)) if space>980 else (space-w)//2
        login.setGeometry(QRect(left if login.shown else space+20,0,w,h))

    def _account_card_ready(self):
        login=self._panel_login
        if login is None:return
        self._account_view('site',motivo=self._account_reason);self._place_login();login.raise_()
        if self.isActiveWindow():login.focus_form()

    def _account_drop(self):
        login=getattr(self,'_panel_login',None);self._panel_login=None
        if login is not None:login.finish() if hasattr(login,'finish') else login.deleteLater()

    def _account_broken(self):
        self._account_drop();self._account_view('erro',motivo=self._account_reason);self._account_retry_later()

    def _account_retry_later(self):
        """Sem rede na abertura (Wi-Fi ainda subindo), tenta de novo sozinho."""
        self._account_tries=getattr(self,'_account_tries',0)+1
        if self._account_tries<=6:QTimer.singleShot(12000,lambda:self._account_login(self._account_reason) if self._panel_login is None and not acesso.liberado() and not getattr(self,'_account_checking',False) else None)

    def _account_check(self,token):
        """O site abriu a sessao; confirma de quem ela e."""
        self._account_view('reconhecendo',pessoa={});self._account_drop();self._account_checking=True;emit=self._account_bridge.event.emit;client=self._account_sync.client
        def work():
            from core.painel_api import PanelError
            try:user=client.me(token);emit('entrou',(token,user,self._account_sync.picture(token,user)))
            except PanelError as error:emit('negado',(type(error).__name__,str(error)))
            except Exception as error:emit('negado',('Offline','O login não foi confirmado ('+type(error).__name__+').'))
        threading.Thread(target=work,daemon=True,name='ContaLogin').start()

    def _account_signed(self,token,user,photo=b''):
        self._account_checking=False;account=self._panel_account()
        try:result=account.connect(token,user)
        except (OSError,ValueError) as error:
            self._log.append_log('ERR: Conta não gravada neste computador ('+type(error).__name__+').');self._account_view('erro',mensagem='Não consegui guardar a sessão neste computador. Tente de novo.');return
        self._account_sync._photo_tried=account.person.get('avatar_url');self._account_sync.keep_photo(photo);self._account_drop();self._wear_theme()
        if result=='switch':
            self._account_view('trocando');self._log.append_log('SYS: Conta '+account.name+' carregada. Reabrindo com os dados dela.');QTimer.singleShot(1700,self._account_restart);return
        self._account_view('reconhecendo')
        if result=='claimed' or not (local_root()/'nuvem.json').exists():return self._account_cloud()
        # O perfil aparece por instantes ao lado do nucleo antes de a abertura seguir.
        QTimer.singleShot(200 if self.hud.motion_reduced or self._stage is None else 1700,self._account_open)

    def _account_cloud(self):
        """Primeira vez desta conta aqui: traz os ajustes dela antes de abrir, com limite de tempo."""
        emit=self._account_bridge.event.emit;client=self._account_sync.client;done=threading.Event()
        def work():
            from core import nuvem
            try:result=nuvem.nuvem(client).sincronizar(enviar=False)
            except Exception as error:result={'trouxe':0,'trancados':0,'nomes':[]};print('[Nuvem] primeira vez:',type(error).__name__)
            if not done.is_set():done.set();emit('nuvem_pronta',result)
        def give_up():
            if not done.is_set():done.set();emit('nuvem_pronta',{'trouxe':0,'trancados':0,'nomes':[]})
        threading.Thread(target=work,daemon=True,name='NuvemPrimeira').start();QTimer.singleShot(9000,give_up)

    def _cloud_arrived(self,result):
        """Algo mudou em outro computador: vale aqui sem reabrir."""
        names=result.get('nomes') or []
        if names:
            self._log.append_log('SYS: Seus ajustes chegaram da sua conta ('+str(len(names))+').')
            hub=getattr(self,'_settings_hub',None)
            try:
                if hub is not None and hub.pronta:hub.load_fields();hub.refresh()
            except Exception as error:print('[Nuvem] tela:',type(error).__name__)
            if 'config:gemini_api_key' in names and self.on_voice_change and acesso.liberado():self.on_voice_change()
        if result.get('trancados') and not getattr(self,'_cloud_asked',False):self._cloud_asked=True;QTimer.singleShot(2600 if acesso.liberado() else 7000,self._cloud_pin)

    def _cloud_pin(self):
        """Computador novo: um PIN traz as conexoes de volta."""
        if getattr(self,'_closed_for_shutdown',False) or not acesso.liberado():self._cloud_asked=False;return
        from core.nuvem_ui import PinCard
        self._cloud_card=PinCard(self,abrir=True);self._cloud_card.show()

    def _account_restart(self):
        """Os dados de cada conta sao carregados na abertura; trocar de pessoa reabre."""
        root=os.environ.get('DIEF_MANAGED_ROOT')
        try:
            if root and os.name=='nt':
                from core.launcher_update import restart
                restart(root)
            else:
                from PyQt6.QtCore import QProcess
                QProcess.startDetached(sys.executable,sys.argv)
        except OSError as error:self._log.append_log('ERR: Abra o Jarvis de novo para usar a outra conta ('+type(error).__name__+').')
        self.close()

    def _account_leave(self):
        """Sair, a pedido da pessoa; entrar com outra conta carrega os dados dela."""
        account=self._panel_account();token=account.leave();client=self._account_sync.client;self._account_sync.stop()
        if token:threading.Thread(target=client.logout,args=(token,),daemon=True,name='ContaSaida').start()
        self._account_tries=0;acesso.trancar();self._account_farewell(self._account_login)

    # -- avisos do site ---------------------------------------------------
    def _account_event(self,name,value):
        if getattr(self,'_closed_for_shutdown',False):return
        if name=='entrou':return self._account_signed(*value)
        if name=='negado':
            self._account_checking=False;kind,message=value
            if self._stage is None:return self._light_refused(message)
            self._account_view('bloqueada' if kind=='Blocked' else 'erro',mensagem=message);return
        if name=='nuvem_pronta':self._cloud_arrived(value);return QTimer.singleShot(900,self._account_open)
        if name=='nuvem':return self._cloud_arrived(value)
        account=self._panel_account()
        if name=='tema' and acesso.liberado():self._wear_theme()
        elif name=='recusa':self._account_notice(value);self._wear_theme()
        elif name=='fim':self._log.append_log('SYS: '+str(value)+' Entre de novo para continuar.');self._account_tries=0;self._account_lock(str(value))
        elif name=='rede' and value is False:self._log.append_log('SYS: Sem contato com o site do Painel. O último tema continua carregado.')
        page=getattr(getattr(self,'_settings_hub',None),'theme_page',None)
        if page is not None:page.refresh()

    def _account_notice(self,text):
        self._log.append_log('SYS: Painel: '+str(text))
        if self._stage is not None:self._stage_caption(str(text),seconds=6)
        else:self._dock.show_note(str(text),seconds=6)

    def _equip_theme(self,identifier):
        """Escolher no Jarvis equipa no site. A troca aparece na hora e o site confirma."""
        account=self._panel_account();theme=themes.find(identifier)
        if theme is None or not account.connected:return False
        if not account.owns(theme['id']):self._account_notice('O tema '+theme['name']+' ainda não é seu. Ele fica na loja do Painel.');return False
        self._wear_theme(themes.equipped(theme['id'],account.person.get('accent')));self._account_sync.equip(theme['id']);return True

    def _account_tick(self):
        """Consulta o site com mais calma quando ninguem esta olhando."""
        if getattr(self,'_account_bridge',None) is None:return
        if self.isActiveWindow():self._account_seen=time.monotonic()
        self._account_in_use=self.isVisible() and not self.isMinimized() and time.monotonic()-self._account_seen<600

    # -- sem a cena 3D ----------------------------------------------------
    def _light_login(self):
        from core.light_login import LightLogin
        self._account_drop();login=LightLogin(self._overlay_host(),self._active_theme(),self._account_reason,(self._panel_account().person or {}).get('username',''))
        self._panel_login=login;login.submitted.connect(self._light_check);self._light_scene(True);self._place_login();login.show();login.raise_();login.focus_form()

    def _light_scene(self,login):
        """Sem 3D, o holograma gravado ocupa a tela e abre espaco para o cartao."""
        stage=self._scene_stage;self.hud.light_shift=round(stage.width()*.17) if login and stage.width()>=960 else 0
        self._center_split.setGeometry(stage.rect());self._center_split.show();self.hud.update()

    def _light_check(self,identifier,password):
        self._account_checking=True;emit=self._account_bridge.event.emit;client=self._account_sync.client
        def work():
            from core.painel_api import PanelError
            try:token,user=client.login(identifier,password);emit('entrou',(token,user,self._account_sync.picture(token,user)))
            except PanelError as error:emit('negado',(type(error).__name__,str(error)))
            except Exception as error:emit('negado',('Offline','O login não foi confirmado ('+type(error).__name__+').'))
        threading.Thread(target=work,daemon=True,name='ContaLogin').start()

    def _light_refused(self,message):
        if self._panel_login is not None:self._panel_login.refuse(message)
