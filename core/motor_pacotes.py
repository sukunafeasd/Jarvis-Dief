"""Instala os componentes do Python em paralelo, com o uv que vem no pacote.

Baixa varios arquivos ao mesmo tempo, confere o hash aprovado de cada um e liga
os arquivos ao ambiente sem copiar de novo. A mesma guarda serve a proxima
versao, que so baixa o que mudou. Se o motor falhar, quem chama usa o pip.
"""
import json
import os
from pathlib import Path
import re
import subprocess
import threading
import time

ESSENTIAL='requirements-essencial.txt'
LOCAL='resources/rodas'
BELOW_NORMAL=0x4000


def name_of(text):return re.sub('[-_.]+','-',re.match(r'\s*([A-Za-z0-9_.-]+)',text)[1]).lower()


def entries(lock):
    """{nome: trecho com versao e hashes} de um arquivo de trava."""
    found={};current=[]
    for line in Path(lock).read_text(encoding='utf-8').splitlines():
        if not line.strip() or line.lstrip().startswith('#'):continue
        current.append(line)
        if not line.rstrip().endswith('\\'):found[name_of(current[0])]='\n'.join(current);current=[]
    return found


def essential(application):
    path=Path(application)/ESSENTIAL
    try:return {name_of(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip() and not line.startswith('#')}
    except OSError:return set()


def engine(root):
    path=Path(root)/'runtime/uv.exe';return path if path.is_file() else None


def sizes(application):
    try:return json.loads((Path(application)/'requirements-win.json').read_text(encoding='utf-8'))
    except (OSError,ValueError):return {}


class Transfer:
    """Traduz a saida do motor em nomes e porcentagem real de bytes baixados."""
    def __init__(self,wanted,weights,cache,progress):
        self.weights={name:weights.get(name,0) for name in wanted};self.total=max(1,sum(self.weights.values()));self.cache=Path(cache);self.progress=progress
        self.active=[];self.done=0;self.start=self._size();self.last=0.;self.stage='Preparando';self.share=0.
    def _size(self):
        """Bytes que chegaram na guarda, sem abrir nenhum arquivo."""
        total=0;stack=[self.cache]
        while stack:
            try:
                with os.scandir(stack.pop()) as items:
                    for item in items:
                        try:
                            if item.is_dir(follow_symlinks=False):stack.append(item.path)
                            else:total+=item.stat(follow_symlinks=False).st_size
                        except OSError:continue
            except OSError:continue
        return total
    def line(self,text):
        if match:=re.match(r'\s*Downloading (\S+)',text):self.active.append(name_of(match[1]));self.report()
        elif match:=re.match(r'\s*Downloaded (\S+)',text):
            name=name_of(match[1])
            if name in self.active:self.active.remove(name)
            self.done+=self.weights.get(name,0);self.report()
        elif re.match(r'\s*Prepared ',text):self.stage='Organizando os componentes';self.share=.97;self.report()
        elif re.match(r'\s*Installed ',text):self.stage='Componentes instalados';self.share=1.;self.report()
    def poll(self):
        # Descompactado ocupa cerca de 2,7 vezes o download; serve so de indicador entre dois avisos.
        grown=(self._size()-self.start)/2.7;self.share=max(self.share,min(.95,max(grown,self.done)/self.total));self.report()
    def report(self):
        steps=getattr(self.progress,'download',None);big=[name for name in sorted(self.active,key=lambda n:-self.weights.get(n,0))][:2]
        if steps:steps(round(self.share*self.total),self.total,big)


def environment(root,low=False):
    from core.installer_process import environment as clean
    env=clean();env.update(UV_CACHE_DIR=str(Path(root)/'packages/uv'),UV_NO_CONFIG='1',UV_NO_PROGRESS='1',UV_PYTHON_DOWNLOADS='never',UV_HTTP_TIMEOUT='60',UV_CONCURRENT_DOWNLOADS='12')
    if low:env.update(UV_CONCURRENT_DOWNLOADS='4',UV_CONCURRENT_INSTALLS='2')
    return env


def install(root,python,application,names,progress,stop,low=False):
    """Instala os nomes pedidos da trava. Devolve False quando nao ha motor; erro real sobe com o texto tecnico."""
    motor=engine(root)
    if motor is None:return False
    from core.distribution import PreparationError
    from core.installer_process import close_tree,spawn
    application=Path(application);found=entries(application/'requirements-win.lock');wanted=[name for name in found if name in names]
    if not wanted:return True
    folder=Path(root)/'packages';folder.mkdir(parents=True,exist_ok=True);lock=folder/('trava-'+str(os.getpid())+'-'+str(threading.get_ident())+'.txt');lock.write_text('\n'.join(found[name] for name in wanted)+'\n',encoding='utf-8')
    command=[str(motor),'pip','install','--python',str(python),'--require-hashes','--no-deps','--no-build','--find-links',str(application/LOCAL),'--index-url','https://pypi.org/simple','-r',str(lock)]
    transfer=Transfer(wanted,sizes(application),Path(root)/'packages/uv',progress);last=''
    try:
        # A segunda tentativa usa os certificados do Windows: alguns antivirus so aparecem neles.
        for extra in ([],['--system-certs']):
            tail=[];process=spawn([*command,*extra],stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,env=environment(root,low),creationflags=BELOW_NORMAL if os.name=='nt' else 0)
            def read():
                for raw in process.stderr:
                    text=raw.decode('utf-8',errors='replace').rstrip();tail.append(text);del tail[:-60];transfer.line(text)
            reader=threading.Thread(target=read,daemon=True);reader.start();until=time.monotonic()+3600;beat=time.monotonic()
            while process.poll() is None:
                if stop.wait(.15) or time.monotonic()>until:
                    close_tree(process);reader.join(5);process.stderr.close();raise InterruptedError('Preparação cancelada.')
                if time.monotonic()-beat>.8:transfer.poll();beat=time.monotonic()
            close_tree(process);reader.join(5);process.stderr.close()
            if process.returncode==0:return True
            last='\n'.join(tail)
            if not re.search(r'(?i)certificate|invalid peer|unknownissuer|tls|ssl',last):break
        raise PreparationError(last)
    finally:lock.unlink(missing_ok=True)


def clean(root,stop=None):
    """Tira da guarda o que nenhuma versao instalada usa mais."""
    motor=engine(root)
    if motor is None or not (Path(root)/'packages/uv').is_dir():return
    from core.installer_process import close_tree,spawn
    process=spawn([str(motor),'cache','prune'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,env=environment(root))
    try:process.wait(timeout=300)
    except subprocess.TimeoutExpired:pass
    finally:close_tree(process)
