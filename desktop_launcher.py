"""EXE inicial: abre, instala, atualiza e repara o Jarvis.

Não exige Python instalado. Com uma instalação válida, abre sem consultar a rede.
Toda decisão fica em core/entry_controller.py e o visual
em core/entry_surface.py; aqui ficam os processos e a janela.
"""
import argparse
import ctypes
import json
import os
from pathlib import Path
import queue
import shutil
import subprocess
import sys
import threading
import time
import uuid
from core.clean_env import sanitize
from core.distribution import Installation, latest_release, prepare_dependencies, atomic_json, version, human_error_log
from core.entry_controller import EntryController, bounded, child_environment, explain
from core.release_identity import VERSION, CHANNEL, INSTALL_FOLDER, LEGACY_INSTALL_FOLDER, TEST_CHANNEL


def run_probe(python, application, progress, stop, env):
    from core.installer_process import spawn,close_tree
    process = spawn([str(python),'-m','core.distribution_probe'], cwd=application, env=env,
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding='utf-8',
        creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    events = queue.Queue()
    def reader():
        for line in process.stdout:
            try: events.put(json.loads(line))
            except ValueError: pass
    reading=threading.Thread(target=reader, daemon=True);reading.start()
    deadline=time.monotonic()+180
    while process.poll() is None:
        if stop.wait(.1) or time.monotonic()>deadline:
            close_tree(process);reading.join(timeout=5);process.stdout.close()
            raise RuntimeError('Verificação interrompida ou sem resposta.')
        while not events.empty():
            name,text,state=events.get_nowait()
            progress('Conexões' if name in {'Gmail','WhatsApp'} else name,text,state)
    close_tree(process)
    reading.join(timeout=5);process.stdout.close()
    while not events.empty():
        name,text,state=events.get_nowait();progress('Conexões' if name in {'Gmail','WhatsApp'} else name,text,state)
    if process.returncode: raise RuntimeError('O ambiente não passou na verificação. Tente novamente.')


def install_launcher(root,shortcut_folder=None):
    """Copia o EXE para a instalacao e cria atalhos; o atalho nunca e fatal."""
    if not getattr(sys,'frozen',False): return
    root=Path(root);destination=root/'DIEF JARVIS.exe'
    if not destination.exists():
        temporary=root/('launcher-initial-'+uuid.uuid4().hex+'.tmp')
        try:
            shutil.copyfile(sys.executable,temporary)
            os.replace(temporary,destination)
        finally:temporary.unlink(missing_ok=True)
    from core.app_identity import sync_shortcuts
    try:
        sync_shortcuts(root,Path(__file__).resolve().parent/'config/dief-jarvis.ico',shortcut_folder)
    except (OSError,AttributeError):pass


def local_release(artifacts):
    """Return a signed package from an explicit local folder.

    This is deliberately opt-in (``--local-artifacts``) and is used only to
    repair the same person's installed copy before a public release exists.
    The release manifest is still signature- and hash-verified; arbitrary
    folders are never treated as application updates.
    """
    from core.distribution import with_urls
    artifacts=Path(artifacts).resolve()
    body=with_urls(json.loads((artifacts/'release.json').read_text(encoding='utf-8')))
    for key in ('application','runtime','launcher'):
        item=body[key];source=(artifacts/item['name']).resolve()
        if source.parent!=artifacts or not source.is_file():
            raise ValueError('Artefato local ausente ou fora da pasta selecionada.')
        if source.stat().st_size!=item['size']:
            raise ValueError('Tamanho do artefato local divergente.')
        import hashlib
        if hashlib.sha256(source.read_bytes()).hexdigest()!=item['sha256']:
            raise ValueError('Integridade do artefato local não confirmada.')
        item['local_path']=str(source)
    return body


def packages_beside():
    """Pasta do EXE, quando ela traz release.json assinado e os tres pacotes."""
    if not getattr(sys,'frozen',False):return None
    folder=Path(sys.executable).resolve().parent
    # A assinatura e os hashes sao conferidos em local_release, na hora de usar.
    return folder if (folder/'release.json').is_file() and list(folder.glob('*-application.zip')) else None


def local_download(item,target,progress,stop):
    """Copy a verified local artifact with the same cancellation semantics."""
    import hashlib
    source=Path(item['local_path'])
    digest=hashlib.sha256();written=0
    try:
        with source.open('rb') as incoming,Path(target).open('xb') as output:
            while chunk:=incoming.read(256*1024):
                if stop.is_set():raise InterruptedError('Instalação cancelada.')
                written+=len(chunk);digest.update(chunk);output.write(chunk)
                progress(f'Copiando {written*100//item["size"]}%')
        if written!=item['size'] or digest.hexdigest()!=item['sha256']:
            raise ValueError('Integridade da copia local não confirmada.')
        progress('Conferindo e abrindo os arquivos')
    except Exception:
        Path(target).unlink(missing_ok=True)
        raise


class Reporter:
    """Leva o andamento do trabalho para a janela, com numeros reais."""
    def __init__(self,events):self.events=events;self.last=0
    def __call__(self,name,text,state):self.events.put(('progress',name,text,state))
    def transfer(self,done,total,resumed=False):
        now=time.monotonic()
        if now-self.last>.08 or done>=total:self.last=now;self.events.put(('transfer',done,total,resumed))
    def steps(self,done,total,name):self.events.put(('steps',done,total,name))
    def download(self,done,total,names):self.events.put(('download',done,total,names))


class Entry:
    def __init__(self,root,args):
        self.root=root;self.args=args;self.stop=threading.Event();self.events=queue.Queue()
        self.progress=Reporter(self.events);self.window=None;self.surface=None
        self.started=time.monotonic();self.closed=False;self.process=None;self.result=1
        self.shortcuts=None;self.release=None;self.task=0;self.opened=False;self.light=bool(args.light)
        self.controller=self._controller();self.requested=args.update_version

    def _controller(self):
        fetch=latest_release
        if self.args.local_artifacts or self.args.validate_artifacts:
            artifacts=self.args.local_artifacts or self.args.validate_artifacts
            fetch=lambda:local_release(artifacts)
            import core.distribution as distribution
            distribution.download=local_download
            if self.args.validate_artifacts:self.shortcuts=self.root/'test-desktop'
        elif beside:=packages_beside():
            # Pacotes assinados na mesma pasta do instalador: dispensam a rede.
            fetch=lambda:local_release(beside)
            import core.distribution as distribution
            remote=distribution.download
            distribution.download=lambda item,*rest:local_download(item,*rest) if item.get('local_path') else remote(item,*rest)
        return EntryController(self.root,self.progress,self.stop,fetch=fetch,
            **({'fetch_version':lambda number:fetch()} if fetch is not latest_release else {}))

    # -- janela -----------------------------------------------------------
    def build(self):
        import tkinter as tk
        from core.app_identity import brand_tk_window
        from core.entry_surface import EntrySurface,saved_theme
        # Relogio de um milissegundo so enquanto a janela existe: a animacao anda sem trancos.
        try:ctypes.windll.winmm.timeBeginPeriod(1);self.fine_clock=True
        except (AttributeError,OSError):self.fine_clock=False
        sys.setswitchinterval(.001)
        try:ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except (AttributeError,OSError):pass
        self.window=window=tk.Tk();window.withdraw();window.title('DIEF JARVIS');brand_tk_window(window)
        window.configure(bg='#020603');window.overrideredirect(True)
        from core.startup import visual_motion_reduced
        # Transparente desde o nascimento: a entrada clareia e, no fim, se dissolve sem trocar de janela.
        try:window.attributes('-alpha',0.)
        except tk.TclError:pass
        self.surface=surface=EntrySurface(window,reduced=visual_motion_reduced(self.root),version=VERSION,theme=saved_theme(self.root),cheia=True)
        window.geometry(f'{surface.width}x{surface.height}+0+0')
        surface.on_close=self.close;window.bind('<Escape>',lambda _:self.close());window.protocol('WM_DELETE_WINDOW',self.close)
        surface.set_versions(channel=CHANNEL)
        window.deiconify();window.lift()
        try:
            window.update_idletasks()
            show_in_taskbar(window)
        except Exception:pass
        window.focus_force();self._clarear(time.monotonic())

    def _clarear(self,start):
        if self.closed or not self.window or self.surface._saindo:return
        part=1. if self.surface.motion_reduced else min(1.,(time.monotonic()-start-.05)/.38)
        try:self.window.attributes('-alpha',max(0.,part))
        except Exception:return
        if part<1:self.window.after(15,lambda:self._clarear(start))

    def _por_cima(self,on):
        """Enquanto o Jarvis monta a cena, ele monta por baixo: nada aparece pela metade."""
        try:self.window.attributes('-topmost',bool(on))
        except Exception:pass

    def close(self):
        """Fechar durante o preparo cancela o trabalho; depois de aberto, so a janela."""
        if self.closed:return
        self.closed=True;self.stop.set()
        if self.window:self.window.destroy();self.window=None

    def run(self):
        self.build()
        if self.precisa_admin():self.sem_admin()
        else:self.work(lambda:self.events.put(('plan',self.controller.plan(self.requested))))
        self.tick();self.window.mainloop()
        if self.fine_clock:ctypes.windll.winmm.timeEndPeriod(1)
        return self.result

    def work(self,function,stage='lookup'):
        """Uma tarefa por vez; eventos de uma tarefa abandonada sao ignorados."""
        self.task+=1;current=self.task
        def body():
            try:function()
            except InterruptedError:
                if not self.closed:self.events.put(('failed',current,InterruptedError('Etapa interrompida.'),stage))
            except Exception as error:self.events.put(('failed',current,error,stage))
        threading.Thread(target=body,daemon=True,name='EntryWork').start()

    def tick(self):
        if self.closed or not self.window:return
        # Primeiro desenha: a tela responde mesmo com muitos eventos na fila.
        self.surface.animate(time.monotonic()-self.started)
        # O ultimo quadro do dissolver fecha a janela: nao ha mais o que fazer depois dele.
        if self.closed or not self.window:return
        for _ in range(60):
            try:event=self.events.get_nowait()
            except queue.Empty:break
            getattr(self,'on_'+event[0])(*event[1:])
            if self.closed or not self.window:return
        self.window.after(12 if not self.surface.motion_reduced else 80,self.tick)

    # -- administrador ----------------------------------------------------
    def precisa_admin(self):
        from core.elevation import is_admin
        return os.name=='nt' and bool(getattr(sys,'frozen',False)) and not (self.args.prepare_only or self.args.validate_artifacts) and not is_admin()

    def sem_admin(self,recusou=False):
        from core.elevation import conta_comum
        s=self.surface;s.ignite(0)
        text='O Jarvis controla programas, janelas e arquivos deste computador. Para nunca parar no meio, ele só trabalha com essa permissão.'
        if recusou:text='O Windows não recebeu a sua confirmação. Sem ela o Jarvis não abre; quando quiser, é só tentar de novo.'
        elif conta_comum():text='Esta conta do Windows não é de administrador. Peça esse acesso a quem cuida do computador e abra o Jarvis de novo.'
        s.perguntar('O Jarvis precisa de administrador',text,[('Reiniciar como administrador',self.pedir_admin,'primary'),('Sair',self.close,'secondary')])

    def pedir_admin(self):
        from core.elevation import reabrir_elevado
        s=self.surface;s.set_actions([]);s.set_title('Confirme no Windows');s.set_caption('Uma janela do Windows pede a sua permissão.');s.ignite(1);self._por_cima(False);self.window.update_idletasks()
        arguments=[item for item in sys.argv[1:] if not item.startswith('--after-pid')]
        if '--root' not in arguments:arguments+=['--root',str(self.root)]
        if reabrir_elevado([*arguments,'--after-pid',str(os.getpid())]):self.result=0;self.close()
        else:self.sem_admin(True)

    # -- andamento --------------------------------------------------------
    def on_progress(self,name,text,state):
        if state=='ok' and name in ('Dependências','Arquivos'):self.surface.clear_progress()
        elif name=='Dependências' and state=='working' and self.surface._fraction==0:self.surface.set_progress(None)
        self.surface.report(name,text,state)
    def on_transfer(self,done,total,resumed):self.surface.set_transfer(done,total,resumed)
    def on_steps(self,done,total,name):
        self.surface.set_progress(min(1,done/total) if total else None,f'{min(done,total)} de {total} componentes · {name}' if total else name)

    def on_download(self,done,total,names):
        from core.entry_surface import human_size
        friendly={'pyqt6-webengine-qt6':'cena 3D','pyqt6-qt6':'interface','numpy':'cálculo','pillow':'imagens','pywin32':'controle do Windows','cryptography':'proteção de dados','google-genai':'conversa com a IA'}
        now=' e '.join(dict.fromkeys(friendly.get(name,name) for name in names))
        self.surface.set_progress(min(1,done/max(1,total)),f'{human_size(done)} de {human_size(total)}'+(' · '+now if now else ''))

    def on_release(self,release):
        self.release=release
        self.surface.set_versions(available=release['version'],size=self.download_size(release))

    def download_size(self,release):
        from core.entry_surface import human_size
        installation=self.controller.installation;state=installation.state();total=0
        for key in ('application','runtime','launcher'):
            item=release[key];path=installation.packages/(item['sha256']+('.exe' if key=='launcher' else '.zip'))
            if path.exists() or key=='runtime' and state.get('runtime_sha256')==item['sha256']:continue
            if key=='launcher' and (not getattr(sys,'frozen',False) or os.path.getsize(sys.executable)==item['size']):continue
            total+=item['size']
        return human_size(total) if total else 'Já baixado'

    # -- decisoes ---------------------------------------------------------
    def on_plan(self,plan):
        s=self.surface;report=plan.report
        s.set_versions(current=report.get('current') or 'Nenhuma')
        for note in report.get('notes',()):s.set_hint(note,'warning')
        # Instalado, o nucleo aparece vivo; novo, ele nasce durante a instalacao.
        s.ignite(0 if plan.action=='install' else 1)
        if plan.action=='open':return self.open()
        s.set_title({'install':'Instalar o Jarvis','repair':'Reparar o Jarvis','update':'Atualizar o Jarvis','unlock':'Liberar acesso','unavailable':'Atualização não aplicada'}[plan.action])
        s.set_stage(plan.title,plan.detail,'warning' if plan.action in ('repair','unlock','unavailable') else 'working')
        if plan.release:self.on_release(plan.release)
        automatic=self.args.prepare_only or self.args.validate_artifacts
        if plan.action=='install':
            s.set_caption('Aguardando sua escolha')
            if automatic:return self.install()
            s.set_actions([('Instalar',self.install,'primary'),('Agora não',self.close,'secondary')])
            # Preenche versao e tamanho sem segurar o botao Instalar.
            def look():
                try:self.events.put(('release',self.controller.lookup()))
                except Exception as error:self.events.put(('lookup_note',error))
            threading.Thread(target=look,daemon=True).start()
        elif plan.action=='repair':
            if automatic:return self.repair()
            actions=[('Reparar',self.repair,'primary')]
            if report.get('previous'):actions.append(('Voltar para '+report['previous'],self.go_back,'secondary'))
            s.set_actions([*actions,('Ver registros',self.logs,'secondary')])
        elif plan.action=='update':
            if self.requested==plan.release['version'] or automatic:return self.update(plan.release)
            s.set_actions([('Atualizar e abrir',lambda:self.update(plan.release),'primary'),('Abrir a '+report['current'],self.open,'secondary')])
        elif plan.action=='unavailable':
            if automatic:return self.open()
            s.set_caption('Versão atual preservada')
            s.set_actions([('Abrir a '+report['current'],self.open,'primary'),('Tentar novamente',self.again,'secondary'),('Ver registros',self.logs,'secondary')])
        elif plan.action=='unlock':
            s.set_actions([('Liberar acesso',self.unlock,'primary'),('Agora não',self.close,'secondary')])

    def again(self):
        self.begin('Procurando a versão nova','Consultando');self.work(lambda:self.events.put(('plan',self.controller.plan(self.requested))))

    def on_lookup_note(self,error):
        title,text=explain(error);self.controller.record('lookup',error)
        self.surface.set_hint(title+'. '+text,'warning')

    def begin(self,title,caption='Trabalhando'):
        self.surface.set_actions([]);self.surface.set_title(title);self.surface.set_caption(caption);self.surface.set_hint('');self.surface.mostrar_cartao(True)

    def install(self):
        self.begin('Instalando o Jarvis');self.surface.set_hint('Primeiro chega o essencial para abrir. As outras ferramentas terminam de chegar com o Jarvis já aberto.')
        def body():
            self.events.put(('release',self.controller.first_install()));self._prepare(True)
        self.work(body,'install')

    def update(self,release):
        self.begin('Atualizando o Jarvis');self.surface.ignite(0);self.surface.set_hint('A versão anterior fica guardada até a nova abrir.')
        def body():
            try:self.controller.update(release,retry=True)      # sempre um pedido da pessoa
            except InterruptedError:raise
            except Exception as error:
                self.controller.record('install',error,self.controller.installation.state().get('current'),release['version'])
                self.events.put(('hint','Atualização não aplicada: '+explain(error,'install')[0].lower()+'. Abrindo a versão atual.','warning'))
            self.requested=None;self._prepare(False)
        self.work(body,'install')

    def on_hint(self,text,tone):self.surface.set_hint(text,tone)

    def repair(self):
        self.begin('Reparando o Jarvis');self.surface.set_hint('Contas, memória e preferências não são alteradas.')
        def body():
            self.controller.repair();self._prepare(True)
        self.work(body,'repair')

    def go_back(self):
        self.begin('Voltando à versão anterior')
        def body():
            if not self.controller.installation.rollback():raise RuntimeError('Não há uma versão anterior completa neste computador.')
            self._prepare(True)
        self.work(body,'rollback')

    def unlock(self):
        self.begin('Liberando acesso','Confirme no Windows')
        def body():
            from core.access_repair import request_elevated,current_sid
            if not request_elevated(self.root,current_sid()):raise RuntimeError('A confirmação do Windows foi recusada ou não terminou. Nada foi alterado.')
            self.controller=self._controller()
            self.events.put(('plan',self.controller.plan(self.requested)))
        self.work(body,'access')

    def open(self):
        self.begin('Verificando o Jarvis','Conferindo os arquivos e os componentes');self.surface.mostrar_cartao(False)
        self.surface.set_step('version','ok');self.work(lambda:self._prepare(False),'components')

    def _prepare(self,force):
        def probe(python,application):
            run_probe(python,application,self.progress,self.stop,child_environment(self.root,application))
        try:python,application=self.controller.prepare(probe,force)
        except InterruptedError:raise
        except Exception as error:
            if not self.controller.installation.state().get('pending'):raise
            self.controller.record('prepare',error,None,self.controller.installation.state().get('current'))
            if self.controller.failed_to_open()!='restored':raise
            self.progress('Atualizações','Versão nova não passou na verificação. Anterior restaurada','warning')
            python,application=self.controller.prepare(probe,True)
        install_launcher(self.root,self.shortcuts)
        self.events.put(('ready',python,application))

    # -- abertura ---------------------------------------------------------
    def on_ready(self,python,application):
        s=self.surface
        for key in ('version','components','files','checks'):
            if s.states[key]!='warning':s.set_step(key,'ok')
        s.set_versions(current=self.controller.installation.state()['current'])
        if self.args.prepare_only:self.result=0;return self.close()
        self._abrir(python,application)

    def _abrir(self,python,application):
        s=self.surface;s.set_actions([])   # as escolhas da pergunta anterior saem junto com ela
        s.set_step('open','working');s.set_title('Acordando o Jarvis');s.mostrar_cartao(False)
        s.set_stage('Tudo certo','');s.set_progress(None)
        self._wake_lines=('Acendendo o núcleo holográfico…','Alinhando os anéis de luz…','Carregando sua memória e preferências…','Abrindo o espaço do Jarvis…')
        self._wake_i=0;s.set_caption(self._wake_lines[0]);s.acordar()
        self.launch(python,application)

    def launch(self,python,application):
        from core.installer_process import spawn
        from core.single_instance import record_running
        sessions=self.root/'sessions';sessions.mkdir(exist_ok=True)
        self.ready_file=sessions/(uuid.uuid4().hex+'.ready');self.update_request=self.ready_file.with_suffix('.update-request.json')
        env=child_environment(self.root,application)
        env['DIEF_READY_FILE']=str(self.ready_file);env['DIEF_UPDATE_REQUEST']=str(self.update_request)
        env['DIEF_LAUNCHER_VERSION']=VERSION
        if self.args.validate_artifacts:env['DIEF_VALIDATION']='1'
        if self.light:env['DIEF_SAFE_GRAPHICS']='1'
        logs=self.root/'logs';logs.mkdir(exist_ok=True);log=logs/'application.log'
        try:
            if log.exists() and log.stat().st_size>2*1024*1024:os.replace(log,logs/'application.previous.log')
        except OSError:pass
        self.controller.mark_starting();self.application=application
        with log.open('ab') as stream:
            stream.write(('\n--- '+time.strftime('%Y-%m-%d %H:%M:%S')+' versão '+application.name+'\n').encode())
            stream.flush()
            self.process=spawn([str(python),str(application/'main.py')],cwd=application,env=env,stdin=subprocess.DEVNULL,stdout=stream,stderr=stream,
                creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        record_running(self.root,self.process.pid)
        # O Jarvis vai receber a frente da tela: so quem esta nela pode passar a vez.
        try:ctypes.windll.user32.AllowSetForegroundWindow(-1)
        except (AttributeError,OSError):pass
        self._por_cima(True);self.launch_time=time.monotonic();self.watch()

    def watch(self):
        if self.closed or not self.window:return
        from core.installer_process import close_tree,detach_tree
        elapsed=time.monotonic()-self.launch_time
        if self.ready_file.exists() and self.process.poll() is None:
            detach_tree(self.process);self.ready_file.unlink(missing_ok=True)
            self.controller.mark_healthy(self.application);self.opened=True
            atomic_json(self.root/'logs/last-start.json',{'version':self.application.name,'launcher':VERSION,
                'total_seconds':round(time.monotonic()-self.started,2),'application_seconds':round(elapsed,2),'time':time.time()})
            self.surface.set_step('open','ok');self.surface.set_stage('Jarvis aberto','','ok');self.surface.set_title('');self.surface.set_caption('')
            return self.surface.dissolver(self.finish_entry)
        if self.process.poll() is not None or elapsed>150:
            code=self.process.poll();close_tree(self.process)
            return self.not_opened('fechou durante a abertura' if code is not None else 'não respondeu em 150 segundos',code)
        if elapsed>25:
            self._por_cima(False);self.surface.set_stage('Abrindo o painel','Está demorando mais que o normal. Na primeira vez, o antivírus pode examinar os componentes.')
            self.surface.set_caption('Está demorando mais que o normal. Na primeira vez, o antivírus pode examinar os componentes.')
        elif getattr(self,'_wake_lines',None):
            want=min(len(self._wake_lines)-1,int(elapsed/2.2))
            if want!=self._wake_i:self._wake_i=want;self.surface.set_caption(self._wake_lines[want])
        self.window.after(120,self.watch)

    def finish_entry(self):
        if self.window:self.window.destroy();self.window=None
        self.closed=True;self.result=0

    def not_opened(self,reason,code=None):
        outcome=self.controller.failed_to_open();s=self.surface;s.clear_progress();self._por_cima(False)
        current=self.controller.installation.state().get('current')
        s.set_step('open','error');s.set_title('O Jarvis não abriu');s.set_caption('Abertura interrompida')
        detail='O aplicativo '+reason+'.'+(' '+last_fault(self.root) if last_fault(self.root) else '')
        if outcome=='restored':
            s.set_versions(current=current)
            s.set_stage('Versão '+current+' restaurada',detail+' A anterior está pronta para abrir.','warning')
        else:s.set_stage('Abertura não concluída',detail,'error')
        previous=self.controller.installation.state().get('previous')
        actions=[('Abrir novamente',self.open,'primary')]
        if self.crashed_natively(code):
            s.set_hint('A falha ocorreu no componente gráfico. O modo leve abre sem a cena 3D e mantém todas as funções.','warning')
            actions=[('Abrir em modo leve',self.open_light,'primary'),('Abrir novamente',self.open,'secondary')]
        actions.append(('Reparar',self.repair,'secondary'))
        if outcome!='restored' and previous:actions.append(('Voltar para '+previous,self.go_back,'secondary'))
        s.set_actions([*actions,('Ver registros',self.logs,'secondary')])
        if self.args.validate_artifacts:self.close()

    @staticmethod
    def crashed_natively(code):
        """Codigos NTSTATUS de queda nativa; um erro Python encerra com 1."""
        return code is not None and (code&0xFFFFFFFF)>=0xC0000000

    def open_light(self):
        self.light=True;self.open()

    def on_failed(self,task,error,stage):
        if task!=self.task:return
        state=self.controller.installation.state()
        self.controller.record(stage,error,state.get('current'),(self.release or {}).get('version'))
        title,text=explain(error,stage);s=self.surface;s.clear_progress()
        s.set_versions(current=state.get('current') or 'Nenhuma')
        if s.active:s.set_step(s.active,'error')
        s.set_stage(title,text,'error');s.set_caption('Interrompido')
        retry={'install':self.install if not state.get('current') else self.open,'repair':self.repair,'access':self.unlock,'rollback':self.go_back}.get(stage,self.open if state.get('current') else self.install)
        actions=[('Tentar novamente',retry,'primary')]
        if state.get('current') and stage!='repair':actions.append(('Reparar',self.repair,'secondary'))
        if state.get('current') and state.get('previous') and stage!='rollback':actions.append(('Voltar para '+state['previous'],self.go_back,'secondary'))
        s.set_actions([*actions,('Ver registros',self.logs,'secondary')])
        if self.args.prepare_only or self.args.validate_artifacts:
            human_error_log(self.root,title,text);self.close()

    def logs(self):
        folder=self.root/'logs';folder.mkdir(exist_ok=True)
        try:os.startfile(str(folder))
        except (AttributeError,OSError):self.surface.set_hint('Registros em '+str(folder))

    # -- depois de aberto -------------------------------------------------
    def supervise(self):
        """Espera o Jarvis fechar. Devolve 'closed', 'crashed' ou a versao pedida."""
        stop=threading.Event();work=threading.Thread(target=self.controller.finish,args=(self.application,stop),daemon=True,name='Componentes');work.start()
        code=self.process.wait()
        # Fechar interrompe o download; o que ja chegou fica guardado para a proxima vez.
        stop.set();work.join(20)
        if self.args.validate_artifacts:
            release=local_release(self.args.validate_artifacts)
            atomic_json(self.root/'validation.json',{'version':self.application.name,'installer_opened':True,'application_opened':code==0,'exit_code':code,
                'artifacts':{key:release[key]['sha256'] for key in ('application','runtime','launcher')}})
        requested=None
        try:requested=json.loads(self.update_request.read_text(encoding='utf-8'))['version'];version(requested)
        except (OSError,ValueError,KeyError,TypeError):requested=None
        finally:self.update_request.unlink(missing_ok=True)
        if requested and version(requested)>version(self.controller.installation.state()['current']):return requested
        return 'crashed' if code else 'closed'


def last_fault(root):
    """Tipo do ultimo erro registrado pelo aplicativo, sem mensagens pessoais."""
    try:
        path=Path(root)/'logs/application.log'
        with path.open('rb') as stream:
            stream.seek(max(0,path.stat().st_size-6000));text=stream.read().decode('utf-8',errors='replace')
    except OSError:return ''
    text=text.rsplit('\n--- ',1)[-1]
    import re
    found=re.findall(r'(?m)^([A-Za-z_.]*(?:Error|Exception|Interrupt))\b',text)
    return 'Erro registrado: '+found[-1]+'.' if found else ''


def show_in_taskbar(window):
    """Janela sem moldura continua visivel na barra de tarefas e no Alt+Tab."""
    if os.name!='nt':return
    user=ctypes.windll.user32
    user.GetParent.restype=ctypes.c_void_p
    handle=ctypes.c_void_p(user.GetParent(ctypes.c_void_p(window.winfo_id())))
    style=user.GetWindowLongW(handle,-20)
    user.SetWindowLongW(handle,-20,(style&~0x80)|0x40000)
    corner=ctypes.c_int(2)
    try:ctypes.windll.dwmapi.DwmSetWindowAttribute(handle,33,ctypes.byref(corner),4)
    except (AttributeError,OSError):pass
    window.withdraw();window.after(10,window.deiconify)


def already_open(root):
    """Abrir de novo mostra a sessao existente ou explica por que nao pode."""
    from core.single_instance import request_window,stop_unresponsive
    if request_window(root):return None
    import tkinter as tk
    from core.app_identity import brand_tk_window
    from core.entry_surface import EntrySurface
    window=tk.Tk();window.title('DIEF JARVIS');brand_tk_window(window);window.overrideredirect(True)
    surface=EntrySurface(window,reduced=True,version=VERSION)
    window.geometry(f'{surface.width}x{surface.height}+{max(0,(window.winfo_screenwidth()-surface.width)//2)}+{max(0,(window.winfo_screenheight()-surface.height)//2)}')
    result={}
    def restart():
        if stop_unresponsive(root):result['retry']=True;window.destroy()
        else:surface.set_stage('Não foi possível encerrar a sessão','Feche o Jarvis pelo Gerenciador de Tarefas e abra novamente.','error')
    surface.on_close=window.destroy;window.bind('<Escape>',lambda _:window.destroy())
    surface.set_title('O Jarvis já está em execução');surface.set_step('open','warning')
    surface.set_stage('A janela aberta não respondeu','Ela pode estar iniciando ou travada. Encerrar perde apenas o que ainda não foi salvo.','warning')
    surface.set_actions([('Aguardar',window.destroy,'primary'),('Encerrar e abrir de novo',restart,'secondary')])
    surface.animate(0);window.mainloop()
    return bool(result.get('retry'))


def self_test(root,destination):
    """Usado na compilacao e no suporte: relata cada componente do EXE."""
    from core.launcher_probe import check_components
    report={'version':VERSION,'frozen':bool(getattr(sys,'frozen',False)),'ok':False}
    try:report.update(check_components());report['ok']=True
    except Exception as error:report['error_type']=type(error).__name__;report['error']=str(error)[:300]
    atomic_json(destination,report)
    return 0 if report['ok'] else 1


def arguments():
    parser=argparse.ArgumentParser(prog='DIEF JARVIS')
    parser.add_argument('--root',type=Path,help='pasta da instalação')
    parser.add_argument('--prepare-only',action='store_true',help='instala ou verifica sem abrir')
    parser.add_argument('--validate-artifacts',type=Path)
    parser.add_argument('--local-artifacts',type=Path,help='pasta com pacotes assinados')
    parser.add_argument('--update-version');parser.add_argument('--launcher-probe');parser.add_argument('--self-test',type=Path)
    parser.add_argument('--light',action='store_true',help='abre sem a cena 3D')
    parser.add_argument('--reminder',help='mostra um lembrete com o Jarvis fechado')
    parser.add_argument('--after-pid',type=int);parser.add_argument('--repair-access')
    return parser


def main(argv=None):
    sanitize()
    if os.name=='nt' and getattr(sys,'frozen',False):ctypes.windll.kernel32.SetDllDirectoryW(None)
    args=arguments().parse_args(argv)
    if args.validate_artifacts and not args.root:raise ValueError('O teste exige uma pasta isolada explicita.')
    root=(args.root or default_root()).resolve()
    if args.self_test:return self_test(root,args.self_test)
    if args.launcher_probe:
        from core.launcher_probe import run
        return run(root,args.launcher_probe)
    if args.repair_access:
        from core.access_repair import repair
        return repair(root,args.repair_access)
    if args.reminder:
        from core.reminder_card import show
        return show(root,args.reminder)
    from core.single_instance import SessionLock
    lock=SessionLock(root)
    if not lock.acquire(wait=30 if args.after_pid else 0):
        retry=already_open(root)
        if not retry or not lock.acquire(wait=10):return 0
    from core.launcher_update import schedule,clean_old
    clean_old(root)
    if getattr(sys,'frozen',False):
        # A voz padrao vem em um arquivo ao lado do instalador e vai para o cofre do Windows.
        from core.voz_padrao import collect
        collect(Path(sys.executable).parent,root/'data')
    while True:
        entry=Entry(root,args)
        result=entry.run()
        if not entry.opened:
            schedule(entry.controller.installation);lock.release()
            return result
        outcome=entry.supervise()
        if outcome=='closed' or args.validate_artifacts:break
        if outcome=='crashed':
            if not crashed_window(root,entry):break
            args.update_version=None
        else:args.update_version=outcome
    schedule(entry.controller.installation);lock.release()
    return 0


def crashed_window(root,entry):
    """Uma falha durante o uso nunca troca de versao sozinha."""
    import tkinter as tk
    from core.app_identity import brand_tk_window
    from core.entry_surface import EntrySurface
    window=tk.Tk();window.title('DIEF JARVIS');brand_tk_window(window);window.overrideredirect(True)
    surface=EntrySurface(window,reduced=True,version=VERSION);result={}
    window.geometry(f'{surface.width}x{surface.height}+{max(0,(window.winfo_screenwidth()-surface.width)//2)}+{max(0,(window.winfo_screenheight()-surface.height)//2)}')
    state=entry.controller.installation.state()
    def choose(value):result['value']=value;window.destroy()
    def previous():
        if entry.controller.installation.rollback():choose(True)
        else:surface.set_stage('Versão anterior indisponível','Ela não está mais completa neste computador. Use Abrir novamente.','warning')
    surface.on_close=window.destroy;window.bind('<Escape>',lambda _:window.destroy())
    surface.set_versions(current=state.get('current'),channel=CHANNEL)
    surface.set_title('O Jarvis fechou inesperadamente');surface.set_step('open','error')
    surface.set_stage('Sessão interrompida',(last_fault(root)+' ' if last_fault(root) else '')+'Seus dados estão preservados e o registro ficou em logs.','error')
    actions=[('Abrir novamente',lambda:choose(True),'primary')]
    if state.get('previous'):actions.append(('Voltar para '+state['previous'],previous,'secondary'))
    surface.set_actions([*actions,('Fechar',window.destroy,'secondary')])
    surface.animate(0);window.mainloop()
    entry.controller.installation.update_state(verified=None)
    return bool(result.get('value'))


def default_root():
    base=os.environ.get('LOCALAPPDATA')
    parent=Path(base) if base else Path.home()/'.local/share'
    legacy=parent/LEGACY_INSTALL_FOLDER
    # Instaladores já distribuídos continuam usando este endereço no primeiro upgrade.
    if not TEST_CHANNEL and (legacy/'installation.json').is_file():
        return legacy
    return parent/INSTALL_FOLDER


if __name__=='__main__':
    try:code=main()
    except Exception as error:
        try:human_error_log(default_root(),type(error).__name__,str(error))
        except Exception:pass
        if os.name=='nt':
            ctypes.windll.user32.MessageBoxW(None,explain(error,'start')[0]+'\n\n'+explain(error,'start')[1],'DIEF JARVIS',0x10)
            code=1
        else:raise
    raise SystemExit(code)
