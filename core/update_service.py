"""Estado unico da atualizacao dentro do aplicativo: consultar, baixar, aplicar."""
import os
from pathlib import Path
import threading
import time

from core.distribution import latest_release,version
from core.release_identity import VERSION,TEST_CHANNEL
from core.update_status import release_status

BUSY=('checking','downloading')


class UpdateService:
    def __init__(self,current=VERSION,root=None,fetch=latest_release,stage=None):
        self.current=current;self.root=Path(root) if root else None;self.fetch=fetch
        if stage is None:
            from core.update_stage import stage
        self._stage=stage;self._lock=threading.RLock();self._stop=threading.Event();self._listeners=[]
        self.release=None
        self._state={'state':'idle','message':'','version':None,'progress':None,'checked_at':None,'managed':bool(self.root)}

    def snapshot(self):
        with self._lock:return dict(self._state)

    def subscribe(self,listener):self._listeners.append(listener)

    def _set(self,**values):
        with self._lock:self._state.update(values);value=dict(self._state)
        for listener in list(self._listeners):
            try:listener(value)
            except Exception:continue

    def check(self,download=False):
        """Uma consulta por vez; devolve False se ja houver trabalho em andamento."""
        with self._lock:
            if self._state['state'] in BUSY:return False
            self._state['state']='checking'
        self._set(message='Consultando o canal oficial…',progress=None)
        threading.Thread(target=self._check,args=(download,),daemon=True,name='UpdateCheck').start()
        return True

    def _check(self,download):
        from core.entry_controller import explain
        if TEST_CHANNEL:
            return self._set(state='current',message='Versão de teste: ela não consulta nem recebe versões oficiais.',checked_at=time.time())
        try:release=self.fetch()
        except Exception as error:
            title,text=explain(error);return self._set(state='failed',message=title+'. '+text,checked_at=time.time())
        self.release=release;status,_=release_status({'current':self.current,'rejected':self._rejected()},release)
        if status=='available':
            self._set(state='available',version=release['version'],message='Versão '+release['version']+' disponível.',checked_at=time.time())
            if download:self.download()
        elif status=='rejected':self._set(state='rejected',version=release['version'],message='A versão '+release['version']+' não abriu neste computador e foi descartada. Você pode tentar de novo.',checked_at=time.time())
        else:self._set(state='current',version=None,message='Você está na versão mais recente.',checked_at=time.time())

    def _rejected(self):
        if not self.root:return None
        from core.distribution import Installation
        try:return Installation(self.root,recover=False).state().get('rejected')
        except (OSError,ValueError):return None

    def download(self):
        if not self.root or not self.release:return False
        with self._lock:
            if self._state['state'] in BUSY:return False
            self._state['state']='downloading'
        self._stop.clear();service=self
        class Progress:
            def __call__(self,name,text,state):service._set(message=text)
            def transfer(self,done,total,resumed=False):service._set(progress=done/max(1,total))
            def steps(self,done,total,name):service._set(progress=min(1,done/total) if total else None)
        def work():
            from core.entry_controller import explain
            try:self._stage(self.root,self.release,Progress(),self._stop)
            except InterruptedError:self._set(state='available',message='Download pausado. Ele continua de onde parou.',progress=None)
            except Exception as error:
                title,text=explain(error,'install');self._set(state='failed',message=title+'. '+text,progress=None)
            else:self._set(state='ready',message='Versão '+self.release['version']+' pronta. Ela entra ao reiniciar.',progress=1)
        threading.Thread(target=work,daemon=True,name='UpdateDownload').start()
        return True

    def cancel(self):self._stop.set()

    def request_restart(self):
        """Pede ao inicializador que aplique a versao preparada ao fechar."""
        from core.distribution import atomic_json
        request=Path(os.environ['DIEF_UPDATE_REQUEST'])
        if request.resolve().parent!=(self.root.resolve()/'sessions'):raise ValueError('Destino de reinicialização inválido.')
        number=self.snapshot()['version'];version(number);atomic_json(request,{'version':number})
