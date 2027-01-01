"""A escuta do Jarvis: corrige volume baixo e percebe quando nada chega.

Tres coisas faziam o Jarvis parecer surdo sem nenhum aviso: microfone com
volume baixo no Windows, microfone bloqueado pela privacidade (o som chega, mas
e silencio absoluto) e aparelho trocado durante o uso. Aqui a primeira e
corrigida, e as outras duas sao percebidas em segundos.
"""
import os
import threading
import time
import numpy as np

TARGET=2300.      # volume de fala que o reconhecimento entende bem
MOST=16.          # quanto um microfone muito baixo pode ser aumentado
NOISE_CAP=170.    # o ruido da sala nunca passa disso depois do aumento
SILENT_SECONDS=4.
STALL_SECONDS=2.5


class Gain:
    """Aumenta devagar uma fala baixa; ruido parado nao conta como fala."""
    def __init__(self):self.value=1.;self.noise=None;self.voice=None

    def process(self,samples):
        x=np.asarray(samples,dtype=np.float32).reshape(-1)
        if x.size==0:return np.asarray(samples,dtype=np.int16)
        frames=x[:x.size-x.size%256].reshape(-1,256) if x.size>=256 else x[None]
        rms=np.sqrt(np.mean(frames*frames,axis=1));loud=float(np.percentile(rms,80));quiet=float(rms.min())
        if self.noise is None:self.noise=max(3.,quiet)
        self.noise+=(max(3.,quiet)-self.noise)*(.25 if quiet<self.noise else .006)
        if loud>max(28.,self.noise*2.4):
            self.voice=loud if self.voice is None else self.voice+(loud-self.voice)*(.3 if loud>self.voice else .06)
        if self.voice is not None:
            wanted=min(MOST,max(1.,TARGET/max(1.,self.voice)),max(1.,NOISE_CAP/self.noise))
            self.value+=(wanted-self.value)*(.35 if wanted<self.value else .10)
        if self.value<1.02:return np.asarray(samples,dtype=np.int16)
        y=x*self.value;peak=float(np.abs(y).max())
        # Acima do limite, o pico e curvado em vez de cortado.
        if peak>24000:y=np.where(np.abs(y)>20000,np.sign(y)*(20000+12000*np.tanh((np.abs(y)-20000)/12000)),y)
        return np.clip(y,-32767,32767).astype(np.int16).reshape(np.asarray(samples).shape)


class Health:
    """Acompanha o que o aparelho entrega, sem guardar audio nenhum."""
    def __init__(self,clock=time.monotonic):self.clock=clock;self.restart()
    def restart(self):self.started=self.last=self.clock();self.blocks=0;self.heard=None;self.silent_since=None
    def note(self,samples):
        now=self.clock();self.last=now;self.blocks+=1
        # Um microfone vivo sempre tem algum chiado; zero absoluto e bloqueio.
        if int(np.abs(np.asarray(samples,dtype=np.int32)).max(initial=0))>1:self.heard=now;self.silent_since=None
        elif self.silent_since is None:self.silent_since=now
    @property
    def state(self):
        now=self.clock()
        if now-self.last>STALL_SECONDS:return 'parado'
        if self.silent_since is not None and now-self.silent_since>SILENT_SECONDS:return 'mudo'
        return 'ok' if self.heard else 'aguardando'


def privacy():
    """'bloqueado' quando o Windows nega o microfone aos aplicativos da area de trabalho."""
    if os.name!='nt':return 'liberado'
    import winreg
    base=r'Software\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore\microphone'
    for hive,path in ((winreg.HKEY_LOCAL_MACHINE,base),(winreg.HKEY_CURRENT_USER,base),(winreg.HKEY_CURRENT_USER,base+r'\NonPackaged')):
        try:
            with winreg.OpenKey(hive,path) as key:
                if str(winreg.QueryValueEx(key,'Value')[0]).lower()=='deny':return 'bloqueado'
        except OSError:continue
    return 'liberado'


def open_privacy():
    """Abre a tela do Windows onde a pessoa libera o microfone."""
    try:os.startfile('ms-settings:privacy-microphone');return True
    except (AttributeError,OSError):return False


MESSAGES={
    'bloqueado':'O Windows está bloqueando o microfone. Ligue "Permitir que aplicativos da área de trabalho acessem o microfone" na tela que abri.',
    'mudo':'O microfone está ligado, mas só chega silêncio. Veja se ele não está no mudo, no cabo ou no teclado, ou escolha outro em Configurações > Conversa.',
    'ausente':'Não encontrei nenhum microfone. Conecte um e eu começo a ouvir sozinho.',
    'parado':'O microfone parou de responder. Estou reconectando.',
}


class Watch:
    """Decide o que fazer quando a escuta falha; quem chama so executa.

    `next_device` devolve o proximo microfone a experimentar; None volta ao padrao.
    """
    def __init__(self,health,candidates,say,chosen='',clock=time.monotonic):
        self.health=health;self.candidates=candidates;self.say=say;self.chosen=chosen;self.clock=clock;self.tried=set();self.told=None;self.good=False

    def check(self):
        """None: segue. ('abrir', aparelho): reabrir. ('avisar', motivo): so informar."""
        state=self.health.state
        if state=='ok':
            if self.told and not self.good:self.say('SYS: Microfone funcionando de novo.')
            self.good=True;self.told=None;return None
        if state=='aguardando':return None
        self.good=False
        if state=='parado':
            self.health.restart();self._tell('parado');return ('abrir',self.chosen)
        if privacy()=='bloqueado':
            if self._tell('bloqueado'):open_privacy()
            return ('avisar','bloqueado')
        for name in self.candidates():
            if name not in self.tried and name!=self.chosen:
                self.tried.add(name);self.chosen=name;self.health.restart();self.say('SYS: O microfone atual só envia silêncio. Experimentando "'+name+'".');return ('abrir',name)
        self._tell('mudo');return ('avisar','mudo')

    def _tell(self,reason):
        if self.told==reason:return False
        self.told=reason;self.say('SYS: '+MESSAGES[reason]);return True
