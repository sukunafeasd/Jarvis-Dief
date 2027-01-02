"""Os quatro segundos antes da abertura: o Jarvis confere a si mesmo, de verdade.

Cada arco do anel e uma pergunta real. A abertura so comeca quando o tempo passou e a consulta de
atualizacao respondeu; se a internet estiver lenta, ele nao fica preso: segue e termina por tras.
"""
import json
import threading
import time
from PyQt6.QtCore import QObject,QTimer,pyqtSignal

SEGUNDOS,LIMITE=4.,6.5
ITENS=(('versao','Atualizações','refresh-cw'),('voz','Voz','volume-2'),('memoria','Memória','brain'),('conexoes','Conexões','plug'))


def voz():
    from core.fish_audio import status
    return ('ok','Pronta') if status().get('configured') else ('ok','Voz nativa da IA')


def memoria():
    """Abre o arquivo de verdade: um dano aparece aqui, e nao no meio de uma conversa."""
    from memory.memory_manager import load_memory
    load_memory(strict=True);return 'ok','Íntegra'


def conexoes(conectado):
    if not conectado:return 'ok','Entram com a sua conta'
    from core import conexoes as book
    rows=book.ligadas();bad=[row for row in rows if row['estado']=='expirou']
    if bad:return 'aviso',bad[0]['nome']+' pede reconexão' if len(bad)==1 else f'{len(bad)} pedem reconexão'
    return 'ok',f"{len(rows)} ligada{'s' if len(rows)!=1 else ''}" if rows else 'Nenhuma ligada ainda'


def versao(value):
    """O texto do servico de atualizacao, curto. None enquanto ele ainda consulta."""
    state=value.get('state');number=value.get('version') or ''
    if state in ('idle','checking'):return None
    if state=='current':
        from core.release_identity import TEST_CHANNEL,VERSION
        return 'ok','Versão '+VERSION+(' de teste' if TEST_CHANNEL else ', a mais recente')
    if state in ('available','downloading'):return 'ok',f'{number} encontrada, baixando'.strip()
    if state=='ready':return 'ok',f'{number} pronta para instalar'.strip()
    if state=='rejected':return 'aviso',f'{number} não abriu aqui'.strip()
    return 'aviso','Sem resposta agora'


class Preludio(QObject):
    resposta=pyqtSignal(str,str,str)

    def __init__(self,window,segundos=SEGUNDOS,limite=LIMITE):
        super().__init__(window);self.window=window;self.segundos=segundos;self.limite=limite;self.respostas={};self.acabou=False;self.resposta.connect(self._chegou)
        self.timer=QTimer(self);self.timer.setInterval(60);self.timer.timeout.connect(self._olhar)

    def _run(self,code):self.window._stage_run(code)

    def comecar(self,depois):
        self.depois=depois;self.at=time.monotonic();self._run('palco.preludio?.abrir('+json.dumps({'itens':[{'id':key,'nome':name,'icone':icon} for key,name,icon in ITENS]},ensure_ascii=False)+')')
        self._passo('versao','agora','Consultando');service=getattr(self.window,'_update_service',None);self.service=service
        if service is not None:
            try:service.check(download=self._baixa())
            except Exception:self.service=None
        connected=bool(self.window._panel_account().connected)
        # Em ordem e sem pressa: as respostas sao rapidas, mas a pessoa precisa conseguir ler.
        for at,key,work in ((.9,'voz',voz),(1.7,'memoria',memoria),(2.5,'conexoes',lambda:conexoes(connected))):QTimer.singleShot(int(at*1000),lambda key=key,work=work:self._perguntar(key,work))
        self.timer.start()

    def _baixa(self):
        try:
            from memory.config_manager import load_api_keys
            return load_api_keys().get('auto_download_updates',True) is not False
        except Exception:return False

    def _perguntar(self,key,work):
        if self.acabou:return
        self._passo(key,'agora','Conferindo')
        def go():
            try:state,text=work()
            except Exception as error:state,text='aviso','Não respondeu';print('[Preludio] '+key+': '+type(error).__name__)
            try:self.resposta.emit(key,state,text)
            except RuntimeError:pass
        threading.Thread(target=go,daemon=True,name='Preludio').start()

    def _passo(self,key,state,text):self._run(f'palco.preludio?.passo({json.dumps(key)},{json.dumps(state)},{json.dumps(text,ensure_ascii=False)})')

    def _chegou(self,key,state,text):
        if key in self.respostas:return
        self.respostas[key]=(state,text);self._passo(key,state,text)

    def _olhar(self):
        past=time.monotonic()-self.at
        # A consulta costuma voltar na hora; meio segundo de giro mostra que ela existiu.
        if 'versao' not in self.respostas and past>.6:
            found=versao(self.service.snapshot()) if self.service is not None else ('ok','Conferida pelo inicializador')
            if found:self._chegou('versao',*found)
            elif past>=self.limite-.4:self._chegou('versao','aviso','Continua por trás')
        if past>=self.limite or past>=self.segundos and len(self.respostas)==len(ITENS):self.terminar()

    def terminar(self):
        if self.acabou:return
        self.acabou=True;self.timer.stop();self._run('palco.preludio?.fim()')
        # O anel fecha; quem vem depois entra por dentro da luz dele.
        QTimer.singleShot(320,self.depois)
