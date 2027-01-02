"""Decisoes da entrada, sem janela: o que abrir, instalar, atualizar ou reparar.

A ordem importa: primeiro o estado local, que nunca depende de rede; depois a
abertura. A consulta de versao acontece com a interface viva e, quando ja ha
uma instalacao valida, quem procura e baixa atualizacoes e o Jarvis aberto.
"""
from dataclasses import dataclass,field
import json
import os
from pathlib import Path
import queue
import re
import sys
import threading
import time
from core.distribution import Installation,latest_release,release_by_version,version,prepare_dependencies,finish_components,essential_ready
from core.release_identity import VERSION


@dataclass
class Plan:
    """action: open | install | update | repair | unlock | unavailable"""
    action:str
    title:str
    detail:str=''
    release:dict|None=None
    report:dict=field(default_factory=dict)
    choices:tuple=()


def bounded(fetch,stop,timeout):
    """Executa uma consulta com prazo; a rede lenta nunca prende a interface."""
    result=queue.Queue(maxsize=1)
    def query():
        try:result.put((True,fetch()))
        except Exception as error:result.put((False,error))
    threading.Thread(target=query,daemon=True,name='ReleaseLookup').start()
    deadline=time.monotonic()+timeout
    while True:
        if stop.is_set():raise InterruptedError('Consulta cancelada.')
        remaining=deadline-time.monotonic()
        if remaining<=0:raise TimeoutError('A consulta de versão demorou demais.')
        try:ok,value=result.get(timeout=min(.1,remaining))
        except queue.Empty:continue
        if not ok:raise value
        return value


def staged_release(installation):
    """Atualizacao que o Jarvis ja baixou e conferiu, se ainda for aplicavel."""
    state=installation.state();current=state.get('current')
    try:number=json.loads((installation.packages/'staged.json').read_text(encoding='utf-8'))['version'];version(number)
    except (OSError,ValueError,KeyError,TypeError):return None
    if not current or version(number)<=version(current) or state.get('rejected')==number:return None
    release=installation.saved_release(number)
    return release if release and installation.package_ready(release) else None


def explain(error,stage='lookup'):
    """Causa em linguagem comum e o que fazer; sem enderecos nem credenciais."""
    import ssl,urllib.error
    reason=getattr(error,'reason',error)
    if isinstance(reason,ssl.SSLError) or isinstance(error,ssl.SSLError):
        return 'Conexão segura recusada','O certificado do servidor não pode ser confirmado. Confira a data do Windows e se um antivírus ou proxy intercepta conexões.'
    if isinstance(error,urllib.error.HTTPError):
        if error.code==404:return 'Pacote não encontrado','A versão procurada não está publicada no canal oficial.'
        return 'Servidor indisponível',f'O GitHub respondeu com o código {error.code}. Tente novamente em alguns minutos.'
    if isinstance(error,(TimeoutError,urllib.error.URLError,ConnectionError)):
        return 'Sem conexão com o servidor','Verifique a internet. O que já foi baixado fica guardado e continua do mesmo ponto.'
    if isinstance(error,PermissionError):
        return 'Acesso negado pelo Windows','Um arquivo da instalação está em uso ou protegido. Feche outras cópias do Jarvis e tente novamente.'
    if isinstance(error,OSError) and getattr(error,'errno',None)==28 or getattr(error,'winerror',None)==112:
        return 'Espaço em disco insuficiente','Libere pelo menos 3 GB na unidade do Windows e tente novamente.'
    from core import release_identity
    if release_identity.TEST_CHANNEL and (type(error).__name__=='InvalidSignature' or isinstance(error,ValueError) and 'artefato local' in str(error).casefold()):
        return 'Pacote de teste incompleto','Faltam arquivos ao lado do instalador. Extraia o ZIP inteiro numa pasta nova e abra por lá.'
    if type(error).__name__=='InvalidSignature':
        return 'Pacote rejeitado','A assinatura não confere com a chave oficial. Nada foi instalado.'
    if isinstance(error,FileNotFoundError):
        return 'Arquivo do instalador ausente','Este EXE está incompleto ou foi alterado. Baixe o instalador novamente.'
    if isinstance(error,ValueError):return 'Pacote rejeitado',str(error)+' Nada foi substituído.'
    technical=getattr(error,'technical','')
    if technical or stage=='components':
        if re.search(r'(?i)no space left|errno 28|winerror 112',technical):cause='Falta espaço em disco: libere pelo menos 3 GB.'
        elif re.search(r'(?i)hash(es)? .*(mismatch|do not match)|DO NOT MATCH',technical):cause='Um componente baixado não confere com o hash aprovado e foi descartado.'
        elif re.search(r'(?i)certificate|ssl',technical):cause='O certificado do servidor de componentes não pôde ser confirmado. Confira a data do Windows e o antivírus.'
        elif re.search(r'(?i)connection|timed? ?out|resolve|network|proxy',technical):cause='A conexão com o servidor de componentes caiu. O que já foi baixado será aproveitado.'
        elif re.search(r'(?i)access is denied|winerror 5\b|permission',technical):cause='O Windows negou acesso a um arquivo. Feche outras cópias do Jarvis e confira o antivírus.'
        else:cause='A instalação dos componentes parou. O detalhe técnico está em Ver registros.'
        return 'Componentes não preparados',cause
    return 'Etapa não concluída',str(error)[:260]


class EntryController:
    def __init__(self,root,progress,stop,fetch=latest_release,fetch_version=release_by_version):
        self.root=Path(root);self.progress=progress;self.stop=stop
        self.fetch=fetch;self.fetch_version=fetch_version
        self.installation=Installation(self.root)
        self.installation.clean_leftovers()

    def plan(self,requested=None):
        report=self.installation.inspect();status=report['status']
        if status=='blocked':
            return Plan('unlock','Permissões da versão antiga','A versão anterior rodava como administrador e deixou arquivos que esta conta não pode ler. '
                'O Windows vai pedir sua confirmação uma única vez. Seus dados não são alterados.',report=report)
        if status=='absent':return Plan('install','Pronto para instalar','Fica só nesta conta do Windows e abre como administrador, para fazer o que você pedir.',report=report)
        if status=='damaged':
            if not requested and self.newer_installer(report['current']):
                try:release=self.lookup(8)
                except InterruptedError:raise
                except Exception as error:self.record('lookup',error,report['current'],VERSION)
                else:
                    if version(release['version'])>version(report['current']):
                        return Plan('update','A versão '+report['current']+' está incompleta','A '+release['version']+' substitui os arquivos com falha. Contas, memória e preferências continuam no lugar.',release=release,report=report)
            return Plan('repair','Instalação incompleta','; '.join(report['problems'])+'. O reparo preserva contas, memória e preferências.',report=report)
        staged=staged_release(self.installation)
        if staged:return Plan('update','Atualização pronta','A versão '+staged['version']+' já foi baixada e conferida.',release=staged,report=report)
        # Quem baixa um instalador mais novo quer a versao dele, nao so abrir a antiga.
        offered=not requested and self.newer_installer(report['current'])
        if requested or offered:
            try:release=self.lookup(8)
            except InterruptedError:raise
            except Exception as error:
                self.record('lookup',error,report['current'],requested or VERSION)
                # A pessoa pediu esta versao: explica antes de abrir a que ja existe.
                title,text=explain(error)
                return Plan('unavailable',title,text+' A '+report['current']+' continua instalada e pronta para abrir.',report=report)
            if version(release['version'])>version(report['current']):
                return Plan('update','Atualização disponível','Da '+report['current']+' para a '+release['version']+'. Contas, memória e preferências continuam no lugar.',release=release,report=report)
        return Plan('open','Verificando o Jarvis',report=report)

    def newer_installer(self,current):
        if version(VERSION)<=version(current):return False
        # O lancador instalado nao insiste numa versao que ja falhou e voltou.
        inside=Path(sys.executable).resolve().parent==self.root.resolve()
        return not (inside and self.installation.state().get('rejected')==VERSION)

    def lookup(self,timeout=20):return bounded(self.fetch,self.stop,timeout)

    def record(self,stage,error,current=None,target=None):
        from core.update_diagnostics import record_failure
        record_failure(self.root,stage,error,current,target)
        technical=getattr(error,'technical','')
        if technical:
            from core.distribution import human_error_log
            try:human_error_log(self.root,stage,re.sub(r'https?://\S+','[endereço]',technical))
            except OSError:pass

    def first_install(self):
        release=self.lookup()
        self.progress('Atualizações','Versão '+release['version']+' localizada','ok')
        self.installation.install(release,self.progress,self.stop)
        return release

    def update(self,release,retry=False):
        return self.installation.install(release,self.progress,self.stop,retry_rejected=retry)

    def repair(self):
        """Prefere os pacotes ja guardados; so usa a rede quando faltam."""
        state=self.installation.state();current=state.get('current')
        release=self.installation.saved_release(current) if current else None
        if release is None or not self.installation.package_ready(release,('application',)):
            release=bounded(lambda:self.fetch_version(current),self.stop,20)
        self.installation.repair(release,self.progress,self.stop)
        return release

    def environment_ready(self,application):
        """Abertura rapida: este ambiente ja abriu esta mesma versao."""
        state=self.installation.state();verified=state.get('verified')
        folder=self.installation.environment(application)
        if state.get('starting') or state.get('pending') or not isinstance(verified,dict):return False
        return (verified.get('version')==state.get('current') and verified.get('environment')==folder.name
            and verified.get('application_sha256')==state.get('application_sha256')
            and 0<=time.time()-verified.get('time',0)<30*86400
            and (folder/'Scripts/python.exe').is_file() and ((folder/'dependency-state.json').is_file() or essential_ready(folder,application)))

    def prepare(self,probe,force=False):
        """Ambiente pronto para abrir a versao atual; completo so quando preciso."""
        state=self.installation.state();application=self.installation.application(state['current'])
        folder=self.installation.environment(application)
        if not force and self.environment_ready(application):
            for name in ('Dependências','Arquivos'):self.progress(name,'Conferido na última abertura','ok')
            return folder/'Scripts/python.exe',application
        python=self.installation.prepare_python(self.stop,application)
        prepare_dependencies(python,application,self.progress,self.stop,root=self.root,deep=force)
        probe(python,application)
        return python,application

    def finish(self,application,stop):
        """Depois de aberto: completa as ferramentas em segundo plano."""
        folder=self.installation.environment(application)
        try:return finish_components(folder/'Scripts/python.exe',application,stop,self.root)
        except InterruptedError:return False
        except Exception as error:self.record('components',error,application.name);return False

    def mark_starting(self):self.installation.update_state(starting=True)

    def mark_healthy(self,application):
        state=self.installation.state()
        folder=self.installation.environment(application)
        self.installation.update_state(verified={'version':state['current'],'environment':folder.name,
            'application_sha256':state.get('application_sha256'),'time':time.time()})
        self.installation.confirm()

    def failed_to_open(self):
        """So uma versao recem-trocada volta sozinha; as demais oferecem escolhas."""
        state=self.installation.state()
        self.installation.update_state(verified=None)
        if state.get('pending') and self.installation.rollback():return 'restored'
        return 'choose'


def child_environment(root,application):
    from core.installer_process import environment
    from core.clean_env import sanitize
    env=environment();sanitize(env)
    env['DIEF_MANAGED_ROOT']=str(root);env['PLAYWRIGHT_BROWSERS_PATH']=str(Path(root)/'browsers')
    env['DIEF_PREFLIGHT_COMPLETE']='1'
    return env
