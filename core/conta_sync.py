"""Mantem a conta viva e o tema igual ao do site, nos dois sentidos.

Uma unica linha de trabalho faz tudo em ordem: le o perfil, renova a sessao e
envia o tema escolhido no Jarvis. Assim uma leitura antiga nunca desfaz uma
troca que acabou de ser feita aqui.
"""
from collections import deque
import io
import threading
import time
from core.painel_api import Blocked,Offline,PanelClient,PanelError,Refused,SessionEnded,token_expiry

ACTIVE_SECONDS=15
IDLE_SECONDS=60
RENEW_SECONDS=3600


class AccountSync:
    """`notify(evento, valor)` roda na linha de trabalho; quem mostra leva para a interface."""
    def __init__(self,account,notify,client=None,clock=time.time):
        self.account=account;self.notify=notify;self.client=client or PanelClient();self.clock=clock
        self.in_use=lambda:True;self._wake=threading.Condition();self._jobs=deque();self._stop=False;self._thread=None;self._renewed=0.;self._read=0.;self.online=None

    def start(self):
        if self._thread and self._thread.is_alive():return
        self._stop=False;self._thread=threading.Thread(target=self._run,daemon=True,name='ContaPainel');self._thread.start()

    def stop(self):
        with self._wake:self._stop=True;self._jobs.clear();self._wake.notify_all()

    def farewell(self,seconds=3.5):
        """Ao fechar, manda o que mudou por ultimo, sem prender a janela."""
        from core import nuvem
        cloud=nuvem.nuvem(self.client)
        if nuvem.desligada() or not self.account.connected or not (cloud.state.get('pendente') or cloud._mudou()):return
        def work():
            try:cloud._sent=0.;cloud.sincronizar()
            except Exception as error:print('[Nuvem] despedida:',type(error).__name__)
        thread=threading.Thread(target=work,daemon=True,name='NuvemDespedida');thread.start();thread.join(seconds)

    def nudge(self):
        """A pessoa voltou ao Jarvis: confere agora se algo mudou no site."""
        with self._wake:
            if self.clock()-self._read>3 and 'read' not in self._jobs:self._jobs.append('read');self._wake.notify_all()

    def equip(self,theme):
        with self._wake:
            self._jobs=deque(job for job in self._jobs if not isinstance(job,tuple));self._jobs.append(('theme',str(theme)));self._wake.notify_all()

    def _next(self):
        with self._wake:
            if not self._jobs and not self._stop:self._wake.wait(ACTIVE_SECONDS if self.in_use() else IDLE_SECONDS)
            if self._stop:return None
            return self._jobs.popleft() if self._jobs else 'read'

    def _run(self):
        self.step('read')
        while (job:=self._next()) is not None:self.step(job)

    def _online(self,value):
        if value!=self.online:self.online=value;self.notify('rede',value)

    def step(self,job):
        account=self.account
        if not account.connected:return
        identifier=account.identifier;token=account.token
        try:
            if isinstance(job,tuple):
                try:data=self.client.set_theme(token,identifier,job[1])
                except Refused as error:self.notify('recusa',str(error));return
                self._apply(data.get('user') or {});self._online(True);return
            now=self.clock()
            if now-self._renewed>RENEW_SECONDS or token_expiry(token)-now<RENEW_SECONDS*2:
                fresh,user=self.client.refresh(token)
                if not account.renew(fresh,expected_token=token):return
                token=fresh or token;self._renewed=now
            else:user=self.client.profile(token,identifier)
            self._read=self.clock();self._online(True);self._warm()
            if user.get('role') in ('banned','pending'):raise Blocked('O acesso desta conta mudou no Painel.')
            self._apply(user);self._cloud()
        except (SessionEnded,Blocked) as error:
            if account.expire(str(error),expected_token=token):self.notify('fim',str(error))
        except Offline:self._online(False)
        except PanelError as error:self.notify('recusa',str(error))
        except Exception as error:print('[Conta] sincronizacao adiada: '+type(error).__name__)

    def _cloud(self):
        """Ajustes, memoria e conexoes seguem a conta. Problema aqui nunca derruba a sessao."""
        from core import nuvem
        cloud=nuvem.nuvem(self.client)
        if self.clock()<getattr(self,'_cloud_after',0.) or not cloud.precisa():return
        try:
            result=cloud.sincronizar();cloud.message=''
            if result['trouxe'] or result['trancados'] or result['mandou']:self.notify('nuvem',result)
        except (PanelError,ValueError) as error:cloud.message=str(error);self._cloud_after=self.clock()+(600 if isinstance(error,Refused) else 90)
        except Exception as error:cloud.message='A nuvem não respondeu.';self._cloud_after=self.clock()+300;print('[Nuvem] adiada:',type(error).__name__)

    def _warm(self):
        """Le o mascote de tempos em tempos, para ele estar na ponta da lingua."""
        if self.clock()-getattr(self,'_warmed',0.)<600:return
        self._warmed=self.clock()
        try:
            from core import painel_vivo
            painel_vivo.mascote(0)
        except Exception as error:print('[Conta] mascote adiado: '+type(error).__name__)

    def _apply(self,user):
        changed=self.account.update(user)
        if 'theme' in changed or 'accent' in changed:self.notify('tema',self.account.person.get('theme'))
        if changed-{'theme','accent'}:self.notify('perfil',sorted(changed))
        if 'avatar_url' in changed or self.account.person.get('avatar_url') and not self.account.photo.is_file():self._photo(user)

    def _photo(self,user):
        """Foto do perfil refeita como PNG pequeno; nada do arquivo original e guardado."""
        if getattr(self,'_photo_tried',None)==self.account.person.get('avatar_url'):return
        self._photo_tried=self.account.person.get('avatar_url');self.keep_photo(self.picture(self.account.token,user));self.notify('foto',str(self.account.photo))

    def picture(self,token,user):
        try:
            data=self.client.picture(token,user.get('avatar_url')) if user.get('avatar_url') else b''
            if not data:return b''
            from PIL import Image,ImageOps
            with Image.open(io.BytesIO(data)) as image:
                if image.width*image.height>40_000_000:return b''
                picture=ImageOps.fit(ImageOps.exif_transpose(image).convert('RGB'),(256,256),Image.Resampling.LANCZOS);out=io.BytesIO();picture.save(out,'PNG')
            return out.getvalue()
        except Exception as error:print('[Conta] foto ignorada: '+type(error).__name__);return b''

    def keep_photo(self,data):
        if data:
            from core.local_data import atomic_write
            atomic_write(self.account.photo,data)
        else:self.account.photo.unlink(missing_ok=True)
