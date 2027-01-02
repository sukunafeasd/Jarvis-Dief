"""Instalacao por versoes, com manifesto assinado e dados fora do pacote."""
from __future__ import annotations
import base64
import hashlib
import http.client
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import ssl
import subprocess
import threading
import time
import urllib.error
import urllib.request
import zipfile
import uuid
from core.release_identity import REPOSITORY, PUBLIC_KEY, SCHEMA, MANIFEST_ASSET

MAX_DOWNLOAD = 1024 * 1024 * 1024
PLATFORM = 'windows-x64'
MANIFESTS = 'releases'


def version(value):
    match = re.fullmatch(r'v?(\d+)\.(\d+)\.(\d+)', str(value))
    if not match: raise ValueError('Versão de release invalida.')
    return tuple(map(int, match.groups()))


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode('utf-8')


def verified_manifest(value, public_key=PUBLIC_KEY):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    body = value['release']
    Ed25519PublicKey.from_public_bytes(base64.b64decode(public_key, validate=True)).verify(
        base64.b64decode(value['signature'], validate=True), canonical(body))
    if body.get('schema') != SCHEMA or body.get('repository') != REPOSITORY:
        raise ValueError('Este pacote não pertence ao canal oficial.')
    if body.get('platform',PLATFORM)!=PLATFORM:raise ValueError('Pacote feito para outra arquitetura.')
    version(body['version'])
    for key in ('application', 'runtime','launcher'):
        item = body[key]
        suffix='exe' if key=='launcher' else 'zip'
        if not re.fullmatch(r'[A-Za-z0-9._-]+\.'+suffix, item['name']): raise ValueError('Nome de arquivo invalido.')
        if not re.fullmatch(r'[a-f0-9]{64}', item['sha256']): raise ValueError('Resumo de integridade invalido.')
        if not isinstance(item['size'], int) or not 0 < item['size'] <= MAX_DOWNLOAD: raise ValueError('Tamanho de pacote invalido.')
    return body


def official_url(value):
    prefix = f'https://github.com/{REPOSITORY}/releases/download/'
    if not value.startswith(prefix) or '?' in value or '#' in value: raise ValueError('Origem de download não autorizada.')
    if len(value[len(prefix):].split('/')) != 2: raise ValueError('Caminho de release invalido.')
    return value


def request_json(url, limit=1024*1024):
    request = urllib.request.Request(url, headers={'User-Agent':'DIEF-JARVIS/1.0', 'Accept':'application/vnd.github+json',
        'Cache-Control':'no-cache', 'Pragma':'no-cache'})
    with urllib.request.urlopen(request, timeout=20) as response:
        data = response.read(limit + 1)
    if len(data) > limit: raise ValueError('Resposta de atualização muito grande.')
    return json.loads(data)


def with_urls(signed):
    """Verifica o manifesto e calcula os enderecos oficiais dos tres pacotes."""
    body=json.loads(json.dumps(verified_manifest(signed)))
    for key in ('application','runtime','launcher'):
        item=body[key]
        item['url']=official_url(f'https://github.com/{REPOSITORY}/releases/download/v{body["version"]}/{item["name"]}')
    body['signed']=signed
    return body


def release_by_version(number):
    """Manifesto de uma versao especifica, usado para reparar sem trocar de versao."""
    version(number)
    body=with_urls(request_json(f'https://github.com/{REPOSITORY}/releases/download/v{number}/{MANIFEST_ASSET}',65536))
    if body['version']!=number:raise ValueError('Tag e manifesto divergem.')
    return body


def latest_release():
    try:
        info = request_json(f'https://api.github.com/repos/{REPOSITORY}/releases/latest')
    except urllib.error.HTTPError as error:
        if error.code not in (403,429,500,502,503,504):raise
        return latest_signed_release()
    except (urllib.error.URLError,TimeoutError):
        return latest_signed_release()
    if info.get('draft') or info.get('prerelease'): raise ValueError('Release não estavel.')
    asset = next(a for a in info['assets'] if a['name'] == MANIFEST_ASSET)
    body = with_urls(request_json(official_url(asset['browser_download_url']), 65536))
    if version(info['tag_name']) != version(body['version']): raise ValueError('Tag e manifesto divergem.')
    urls = {a['name']:a['browser_download_url'] for a in info['assets']}
    for key in ('application', 'runtime','launcher'):
        if official_url(urls[body[key]['name']]) != body[key]['url']:
            raise ValueError('Pacote pertence a outra versão.')
    return body


def latest_signed_release():
    """GitHub's official stable asset route also works without the API quota."""
    return with_urls(request_json(
        f'https://github.com/{REPOSITORY}/releases/latest/download/{MANIFEST_ASSET}',65536))


def _retryable_download_error(error):
    if isinstance(error, urllib.error.HTTPError):
        return error.code in (408,429,500,502,503,504)
    if isinstance(error, urllib.error.URLError):
        return not isinstance(error.reason, ssl.SSLError)
    return isinstance(error,(TimeoutError,ConnectionError,http.client.IncompleteRead))


def report_transfer(progress, done, total, resumed=False):
    """Texto para qualquer interface; numeros reais para quem os aceita."""
    detail=getattr(progress,'transfer',None)
    if detail:detail(done,total,resumed)
    progress(f'Baixando {done*100//max(1,total)}%')


def file_digest(path, stop=None):
    digest=hashlib.sha256()
    with Path(path).open('rb') as stream:
        while chunk:=stream.read(1024*1024):
            if stop is not None and stop.is_set():raise InterruptedError('Verificação cancelada.')
            digest.update(chunk)
    return digest.hexdigest()


def download(item, target, progress, stop):
    """Baixa para <destino>.part e so publica o arquivo depois de conferir o hash.

    Uma queda de rede conserva a parte recebida: a proxima tentativa, nesta ou
    em outra execucao, pede ao servidor apenas o restante.
    """
    target=Path(target)
    if target.exists():raise FileExistsError('O destino do download ja existe.')
    part=target.with_name(target.name+'.part')
    failures=0
    while True:
        if stop.is_set():raise InterruptedError('Instalação cancelada.')
        before=part.stat().st_size if part.exists() else 0
        try:
            _download_once(item,part,progress,stop)
            break
        except Exception as error:
            if not _retryable_download_error(error):raise
            after=part.stat().st_size if part.exists() else 0
            # Avanco real renova o limite; tres tentativas sem avancar encerram.
            failures=1 if after>before else failures+1
            if failures>=3:raise
            progress(f'Conexao interrompida. Nova tentativa {failures+1}/3')
            if stop.wait(2**(failures-1)):raise InterruptedError('Instalação cancelada.')
    if file_digest(part,stop)!=item['sha256']:
        part.unlink(missing_ok=True)
        raise ValueError('Integridade do download não confirmada.')
    os.replace(part,target)


def _download_once(item, part, progress, stop):
    expected=item['size']
    offset=part.stat().st_size if part.exists() else 0
    if offset>expected:part.unlink();offset=0
    if offset==expected:return
    headers={'User-Agent':'DIEF-JARVIS/1.0'}
    if offset:headers['Range']=f'bytes={offset}-'
    request=urllib.request.Request(official_url(item['url']),headers=headers)
    with urllib.request.urlopen(request,timeout=30) as response:
        resumed=bool(offset) and getattr(response,'status',200)==206 and \
            str(response.headers.get('Content-Range','')).startswith(f'bytes {offset}-')
        # Servidor sem suporte a retomada devolve o arquivo inteiro: recomeca limpo.
        size=offset if resumed else 0
        with part.open('ab' if resumed else 'wb') as output:
            while True:
                if stop.is_set():raise InterruptedError('Instalação cancelada.')
                chunk=response.read(256*1024)
                if not chunk:break
                size+=len(chunk)
                if size>expected or size>MAX_DOWNLOAD:raise ValueError('Pacote excedeu o tamanho informado.')
                output.write(chunk)
                report_transfer(progress,size,expected,resumed)
    if size<expected:raise http.client.IncompleteRead(b'',expected-size)


def pe_machine(path):
    """Arquitetura declarada no cabecalho PE; None quando nao e um executavel."""
    import struct
    try:
        with Path(path).open('rb') as stream:
            head=stream.read(64)
            if len(head)<64 or head[:2]!=b'MZ':return None
            stream.seek(struct.unpack_from('<I',head,60)[0])
            mark=stream.read(6)
    except OSError:return None
    return struct.unpack_from('<H',mark,4)[0] if len(mark)==6 and mark[:4]==b'PE\0\0' else None


def require_x64(path):
    machine=pe_machine(path)
    if machine is not None and machine!=0x8664:raise ValueError('O pacote não e compatível com Windows de 64 bits.')


def extract(package, destination):
    destination = Path(destination).resolve()
    with zipfile.ZipFile(package) as archive:
        members = archive.infolist()
        if len(members) > 100000 or sum(i.file_size for i in members) > 4*MAX_DOWNLOAD:
            raise ValueError('Pacote descompactado excede o limite.')
        seen = set()
        for item in members:
            name = item.filename
            if item.orig_filename != name or any(ord(c)<32 for c in name):raise ValueError('Nome de arquivo ambiguo no pacote.')
            relative = PurePosixPath(name)
            key = name.casefold()
            if '\\' in name or ':' in name or relative.is_absolute() or '..' in relative.parts or key in seen:
                raise ValueError('Caminho inseguro no pacote.')
            if any(part.rstrip(' .') != part or part.upper().split('.')[0] in {'CON','PRN','AUX','NUL', *(f'COM{i}' for i in range(1,10)), *(f'LPT{i}' for i in range(1,10))} for part in relative.parts):
                raise ValueError('Nome reservado no pacote.')
            if stat.S_ISLNK(item.external_attr >> 16): raise ValueError('Links não sao aceitos no pacote.')
            target = destination.joinpath(*relative.parts).resolve()
            if not target.is_relative_to(destination): raise ValueError('Extracao fora do destino.')
            seen.add(key)
        archive.extractall(destination)


def atomic_json(path, value):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp')
    try:
        with temporary.open('w', encoding='utf-8') as stream:
            json.dump(value, stream, indent=2); stream.flush(); os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:temporary.unlink(missing_ok=True)


def human_error_log(root,title,text):
    """Linha legivel para suporte, no mesmo texto mostrado na tela."""
    folder=Path(root)/'logs';folder.mkdir(parents=True,exist_ok=True)
    with (folder/'launcher.log').open('a',encoding='utf-8') as stream:
        stream.write(time.strftime('%Y-%m-%d %H:%M:%S ')+title+': '+text.replace('\n',' ')+'\n')


def prepare_spatial_access(application):
    """Allow the current user's restricted renderer to read public assets.

    Elevated mkdtemp directories belong to Administrators on Windows. Chromium
    drops that group in its renderer, so inherited staging ACLs block modules.
    Grant read/execute only to the static scene tree; private data stays separate.
    """
    if os.name != 'nt':
        return
    scene = Path(application) / 'core' / 'spatial'
    if not scene.is_dir():
        return
    flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
    identity = subprocess.run(['whoami.exe', '/user', '/fo', 'csv', '/nh'],
        capture_output=True, check=True, timeout=15, creationflags=flags)
    match = re.search(rb'S-1-5-(?:\d+-)+\d+', identity.stdout)
    if not match:
        raise RuntimeError('Não foi possível identificar o usuario para preparar a cena.')
    sid = match.group().decode('ascii')
    subprocess.run(['icacls.exe', str(scene), '/grant', '*' + sid + ':(OI)(CI)(RX)', '/T', '/Q'],
        capture_output=True, check=True, timeout=60, creationflags=flags)


class Installation:
    """Uma instalacao gerenciada.

    installation.json   versao atual, anterior e estado da ultima troca
    versions/<versao>/  codigo de cada versao (sem dados pessoais)
    runtime/, env/<id>/ Python e um ambiente por conjunto de dependencias
    packages/           pacotes assinados ja conferidos, para reparo offline
    data/               perfil local; nunca removido por esta classe
    """

    def __init__(self, root, recover=True):
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self.state_file = self.root/'installation.json'
        self.journal=self.root/'transaction.json'
        self.packages=self.root/'packages'
        self.notes=[]
        if recover:self.recover()

    # -- estado -----------------------------------------------------------
    def recover(self):
        """Desfaz uma troca interrompida; registro ilegivel nunca impede abrir."""
        if self.journal.exists():
            try:self._recover_transaction()
            except (ValueError,KeyError,TypeError,AttributeError):
                self._set_aside(self.journal)
                self.notes.append('Registro de atualização interrompida ilegível; estado recalculado.')

    def _recover_transaction(self):
        transaction=json.loads(self.journal.read_text(encoding='utf-8'))
        number=transaction['next'];version(number)
        prior=transaction['prior']
        backup_name=transaction['backup']
        if not re.fullmatch(r'runtime-backup-[a-f0-9]{32}',backup_name):raise ValueError('Registro de recuperacao invalido.')
        current=self.state()
        if current.get('current')==number:
            self.journal.unlink();return
        backup=self.root/backup_name
        launcher_name=transaction.get('launcher_next')
        if launcher_name:
            if not re.fullmatch(r'launcher-next-[a-f0-9]{32}\.exe',launcher_name):raise ValueError('Registro de inicializador invalido.')
            (self.root/launcher_name).unlink(missing_ok=True)
        if transaction['runtime_changed']:
            if backup.exists():
                self.discard(self.root/'runtime');os.replace(backup,self.root/'runtime')
            elif not transaction['had_runtime']:self.discard(self.root/'runtime')
        if prior.get('current'):
            version(prior['current']);self.activate_shared(self.application(prior['current']))
        self.discard(self.application(number))
        atomic_json(self.state_file,prior);self.journal.unlink()
        self.notes.append('Atualização interrompida desfeita. Versão anterior preservada.')

    def _set_aside(self,path):
        try:os.replace(path,path.with_name(path.name+'.corrupt'))
        except OSError:path.unlink(missing_ok=True)

    def state(self):
        try:
            value = json.loads(self.state_file.read_text(encoding='utf-8'))
            if not isinstance(value,dict):raise ValueError('Estado de instalação invalido.')
            for field in ('current','previous'):
                if value.get(field): version(value[field])
        except FileNotFoundError:return self._rebuild_state()
        except ValueError:
            self._set_aside(self.state_file)
            self.notes.append('Registro da instalação danificado; versão localizada pelos arquivos.')
            return self._rebuild_state()
        return value

    def _rebuild_state(self):
        """Sem registro, os arquivos completos em versions/ dizem o que existe."""
        found=[]
        folder=self.root/'versions'
        if not folder.is_dir():return {}
        for path in folder.iterdir():
            if not re.fullmatch(r'\d+\.\d+\.\d+',path.name) or path.is_symlink() or path.is_junction():continue
            try:declared=json.loads((path/'VERSION.json').read_text(encoding='utf-8'))['version']
            except (OSError,ValueError,KeyError,TypeError):continue
            if declared==path.name and (path/'main.py').is_file():found.append(path.name)
        if not found:return {}
        found.sort(key=version)
        value={'current':found[-1],'previous':found[-2] if len(found)>1 else None,'pending':False,'rebuilt':True}
        atomic_json(self.state_file,value)
        return value

    def update_state(self,**changes):
        state=self.state();state.update(changes);atomic_json(self.state_file,state)
        return state

    def application(self, number):
        version(number)
        path=self.root/'versions'/number
        if not path.resolve().is_relative_to(self.root):raise ValueError('Pasta de versão fora da instalação.')
        return path

    def inspect(self):
        """Responde, sem rede e em milissegundos, se ha algo que possa abrir.

        status: absent | ready | damaged | blocked. 'blocked' indica arquivos
        gravados por uma versao antiga em modo administrador, que esta conta
        nao consegue ler; e corrigivel, nao e dano.
        """
        report={'status':'absent','current':None,'previous':None,'problems':[],'notes':list(self.notes)}
        try:state=self.state()
        except PermissionError:
            return {**report,'status':'blocked','problems':['O registro da instalação não pode ser lido por esta conta.']}
        report['notes']=list(self.notes)
        current=state.get('current')
        if not current:return report
        report.update(current=current,previous=state.get('previous'),pending=bool(state.get('pending')))
        application=self.application(current)
        try:
            problems=self._application_problems(application,current)
            if not (self.root/'runtime/python.exe').is_file():problems.append('Python privado ausente')
            else:
                with (self.root/'runtime/python.exe').open('rb') as stream:stream.read(2)
        except PermissionError:
            return {**report,'status':'blocked','problems':['Arquivos da versão '+current+' foram gravados em modo administrador.']}
        report['problems']=problems
        report['status']='damaged' if problems else 'ready'
        return report

    def _application_problems(self,application,number):
        problems=[]
        if not application.is_dir():return ['Pasta da versão '+number+' ausente']
        required=('main.py','VERSION.json','requirements.txt','core/startup.py','config/defaults.json','memory/config_manager.py')
        missing=[name for name in required if not (application/name).is_file()]
        try:listing=json.loads((application/'files.json').read_text(encoding='utf-8'))
        except FileNotFoundError:listing={}
        except ValueError:listing={};problems.append('Lista de arquivos da versão ilegível')
        for name,size in (listing.items() if isinstance(listing,dict) else ()):
            path=application/name
            try:
                if path.stat().st_size!=size:missing.append(name)
            except FileNotFoundError:missing.append(name)
        if missing:
            unique=sorted(set(missing))
            problems.append(f'{len(unique)} arquivo(s) ausente(s) ou alterado(s): '+', '.join(unique[:3]))
        return problems

    def activate_shared(self,application):
        """So versoes ate 2.1.1 mantem codigo em data/config e data/memory."""
        for folder in ('config','memory'):
            source=application/'.shared-code'/folder
            if not source.is_dir():continue
            shared=self.root/'data'/folder
            shared.mkdir(parents=True,exist_ok=True)
            for file in source.iterdir():
                temporary=shared/(file.name+'.update-tmp')
                shutil.copyfile(file,temporary);os.replace(temporary,shared/file.name)

    def discard(self,path):
        path=Path(path)
        if not path.resolve().is_relative_to(self.root) or path.resolve()==self.root:raise ValueError('Limpeza fora da instalação.')
        if path.exists():shutil.rmtree(path)

    def clean_leftovers(self):
        """Restos de execucoes interrompidas; chamado so pelo dono do bloqueio."""
        removed=[]
        if self.journal.exists():return removed
        for pattern in ('jarvis-stage-*','stage-*','replaced-*','runtime.rejected'):
            for path in self.root.glob(pattern):
                if not path.is_dir() or path.is_symlink() or path.is_junction():continue
                try:self.discard(path);removed.append(path.name)
                except OSError:continue
        for path in self.root.glob('launcher-initial-*.tmp'):
            try:path.unlink();removed.append(path.name)
            except OSError:continue
        sessions=self.root/'sessions'
        if sessions.is_dir():
            for path in sessions.iterdir():
                if path.is_file() and path.suffix in {'.ready','.json','.signal'}:
                    try:path.unlink()
                    except OSError:continue
        return removed

    # -- pacotes ----------------------------------------------------------
    def package(self,item,progress,stop):
        """Pacote conferido em packages/, baixado uma vez e reaproveitado."""
        self.packages.mkdir(exist_ok=True)
        suffix='.exe' if str(item.get('name','')).endswith('.exe') else '.zip'
        path=self.packages/(item['sha256']+suffix)
        if path.exists():
            if path.stat().st_size==item['size'] and file_digest(path,stop)==item['sha256']:return path
            path.unlink()
        def text(value):progress('Atualizações',value,'working')
        detail=getattr(progress,'transfer',None)
        if detail:text.transfer=detail
        download(item,path,text,stop)
        return path

    def remember_manifest(self,release):
        signed=release.get('signed')
        if signed:atomic_json(self.packages/MANIFESTS/(release['version']+'.json'),signed)

    def saved_release(self,number):
        """Manifesto local reverificado pela assinatura; None se nao houver."""
        version(number)
        try:signed=json.loads((self.packages/MANIFESTS/(number+'.json')).read_text(encoding='utf-8'))
        except (OSError,ValueError):return None
        try:body=with_urls(signed)
        except Exception:return None
        return body if body['version']==number else None

    def package_ready(self,release,keys=('application','runtime','launcher')):
        for key in keys:
            item=release[key]
            if key=='runtime' and self.state().get('runtime_sha256')==item['sha256'] and (self.root/'runtime/python.exe').exists():continue
            path=self.packages/(item['sha256']+('.exe' if key=='launcher' else '.zip'))
            if not path.is_file() or path.stat().st_size!=item['size']:return False
        return True

    # -- instalar, atualizar, reparar -------------------------------------
    def _stage(self):
        # mkdir comum herda as permissoes da pasta do usuario. tempfile.mkdtemp
        # restringia o acesso ao grupo Administradores no Python 3.12.
        stage=self.root/('stage-'+uuid.uuid4().hex);stage.mkdir()
        return stage

    def _prepare_application(self,stage,release,progress,stop):
        extract(self.package(release['application'],progress,stop),stage/'application')
        app=stage/'application'
        required = ('main.py','requirements.txt','core/startup.py','config/defaults.json','memory/config_manager.py')
        if not all((app/file).is_file() for file in required): raise ValueError('Aplicativo incompleto.')
        if json.loads((app/'VERSION.json').read_text(encoding='utf-8'))['version'] != release['version']: raise ValueError('Versão interna divergente.')
        for folder in ('config','memory'):
            for file in (app/folder).iterdir():
                if not (file.is_file() and (file.suffix in {'.py','.ico','.png'} or file.name == 'defaults.json')):
                    raise ValueError('Estado pessoal inesperado no pacote.')
            (self.root/'data'/folder).mkdir(parents=True,exist_ok=True)
        listing={path.relative_to(app).as_posix():path.stat().st_size for path in app.rglob('*') if path.is_file()}
        atomic_json(app/'files.json',listing)
        try:prepare_spatial_access(app)
        except (OSError,RuntimeError,subprocess.SubprocessError):
            # A pasta ja herda as permissoes da conta; este ajuste so ajuda
            # quando o processo esta elevado.
            pass
        return app

    def _prepare_runtime(self,stage,release,progress,stop):
        extract(self.package(release['runtime'],progress,stop),stage/'runtime')
        if not (stage/'runtime/python.exe').is_file():raise ValueError('Runtime incompleto.')
        require_x64(stage/'runtime/python.exe')
        return stage/'runtime'

    def repair(self,release,progress,stop):
        """Recoloca a versao atual a partir de pacotes assinados.

        Dados em data/ nao sao tocados. Cada pasta e trocada por renomeacao; se
        o processo for interrompido, a verificacao seguinte oferece o reparo de novo.
        """
        number=release['version'];state=self.state()
        if state.get('current') and state['current']!=number:raise ValueError('O reparo exige os pacotes da versão instalada.')
        stage=self._stage()
        try:
            progress('Arquivos','Conferindo os pacotes da versão '+number,'working')
            app=self._prepare_application(stage,release,progress,stop)
            runtime=self._prepare_runtime(stage,release,progress,stop)
            if stop.is_set():raise InterruptedError('Reparo cancelado.')
            for source,target in ((runtime,self.root/'runtime'),(app,self.application(number))):
                target.parent.mkdir(exist_ok=True)
                aside=self.root/('replaced-'+uuid.uuid4().hex)
                if target.exists():os.replace(target,aside)
                try:os.replace(source,target)
                except OSError:
                    if aside.exists():os.replace(aside,target)
                    raise
                try:self.discard(aside)
                except OSError:pass
            state.update(current=number,runtime_sha256=release['runtime']['sha256'],
                application_sha256=release['application']['sha256'],verified=None)
            atomic_json(self.state_file,state)
            self.remember_manifest(release)
            progress('Arquivos','Versão '+number+' reparada. Dados pessoais preservados','ok')
        finally:
            try:self.discard(stage)
            except OSError:pass
        return self.application(number)

    def install(self, release, progress, stop, *, retry_rejected=False):
        number = release['version']; version(number)
        state = self.state()
        if state.get('rejected') == number and state.get('current') and not retry_rejected:
            return self.application(state['current'])
        if state.get('current') and version(number) <= version(state['current']):
            if number==state['current']:self.ensure_launcher(release,progress,stop)
            return self.application(state['current'])
        stage=self._stage()
        try:
            for key in ('runtime','application'):
                if key == 'runtime' and state.get('runtime_sha256') == release[key]['sha256'] and (self.root/'runtime/python.exe').exists(): continue
                if key=='runtime':self._prepare_runtime(stage,release,progress,stop)
                else:
                    progress('Arquivos', 'Conferindo os arquivos da versão '+number, 'working')
                    self._prepare_application(stage,release,progress,stop)
            launcher_next=self._stage_launcher(stage,release,progress,stop)
            app = stage/'application'
            destination = self.application(number)
            destination.parent.mkdir(exist_ok=True)
            if destination.exists():self.discard(destination)
            runtime_changed=(stage/'runtime').exists();swapped=False
            old=self.root/('runtime-backup-'+uuid.uuid4().hex)
            atomic_json(self.journal,{'next':number,'prior':state,'runtime_changed':runtime_changed,
                'had_runtime':(self.root/'runtime').exists(),'backup':old.name,'launcher_next':launcher_next})
            try:
                if runtime_changed:
                    if (self.root/'runtime').exists():os.replace(self.root/'runtime',old)
                    os.replace(stage/'runtime',self.root/'runtime');swapped=True
                os.replace(app, destination)
                self.activate_shared(destination)
                if launcher_next:os.replace(stage/'launcher.exe',self.root/launcher_next)
                atomic_json(self.state_file, {'current':number,'previous':state.get('current'),
                    'runtime_sha256':release['runtime']['sha256'],'previous_runtime_sha256':state.get('runtime_sha256'),
                    'runtime_changed':runtime_changed,'runtime_backup':old.name,'application_sha256':release['application']['sha256'],
                    'previous_application_sha256':state.get('application_sha256'),
                    'pending_launcher':{'name':launcher_next,'sha256':release['launcher']['sha256']} if launcher_next else None,'pending':True})
                self.journal.unlink()
            except Exception:
                if swapped:self.discard(self.root/'runtime')
                if runtime_changed and old.exists():os.replace(old,self.root/'runtime')
                if state.get('current'):self.activate_shared(self.application(state['current']))
                self.discard(destination)
                if launcher_next:(self.root/launcher_next).unlink(missing_ok=True)
                self.journal.unlink(missing_ok=True)
                raise
            self.remember_manifest(release)
            progress('Atualizações','Versão '+number+' aplicada','ok')
            progress('Arquivos','Arquivos da versão '+number+' conferidos','ok')
            (self.packages/'staged.json').unlink(missing_ok=True)
            return destination
        finally:
            try:self.discard(stage)
            except OSError:pass

    # -- inicializador ----------------------------------------------------
    def _launcher_is_current(self,expected):
        target=self.root/'DIEF JARVIS.exe'
        return target.is_file() and file_digest(target)==expected

    def _stage_launcher(self,stage,release,progress,stop):
        import sys
        if not getattr(sys,'frozen',False):return None
        expected=release['launcher']['sha256']
        if self._launcher_is_current(expected):return None
        own=Path(sys.executable)
        # O instalador baixado pela pessoa costuma ser exatamente este arquivo.
        source=own if own.stat().st_size==release['launcher']['size'] and file_digest(own,stop)==expected \
            else self.package(release['launcher'],progress,stop)
        require_x64(source)
        shutil.copyfile(source,stage/'launcher.exe')
        return 'launcher-next-'+uuid.uuid4().hex+'.exe'

    def ensure_launcher(self,release,progress,stop):
        """Repair the updater even when application files are already current."""
        if not getattr(__import__('sys'),'frozen',False):return False
        state=self.state()
        if state.get('current')!=release['version']:return False
        expected=release['launcher']['sha256']
        if self._launcher_is_current(expected):return False
        pending=state.get('pending_launcher') or {}
        name=pending.get('name','')
        if re.fullmatch(r'launcher-next-[a-f0-9]{32}\.exe',name) and pending.get('sha256')==expected:
            path=self.root/name
            if path.is_file() and file_digest(path)==expected:return False
        stage=self._stage()
        try:
            name=self._stage_launcher(stage,release,progress,stop)
            if not name:return False
            os.replace(stage/'launcher.exe',self.root/name)
            try:self.update_state(pending_launcher={'name':name,'sha256':expected})
            except Exception:
                (self.root/name).unlink(missing_ok=True)
                raise
        finally:
            try:self.discard(stage)
            except OSError:pass
        return True

    # -- confirmacao, limpeza, volta --------------------------------------
    def confirm(self):
        state = self.state(); state['pending'] = False;state.pop('starting',None)
        atomic_json(self.state_file, state)
        # Cleanup is maintenance, never a reason to roll back a healthy launch.
        try:self.prune()
        except OSError:pass

    def prune(self):
        state=self.state()
        if state.get('pending') or self.journal.exists() or not state.get('current'):return []
        keep={state.get('current'),state.get('previous')}
        versions=self.root/'versions'
        removed=[]
        def remove(path):
            try:self.discard(path);removed.append(path.name)
            except OSError:pass
        if versions.is_symlink() or versions.is_junction():return removed
        if versions.is_dir():
            for path in versions.iterdir():
                if path.name in keep or not re.fullmatch(r'\d+\.\d+\.\d+',path.name):continue
                if not path.is_dir() or path.is_symlink() or path.is_junction():continue
                if path.resolve().parent!=versions.resolve():continue
                remove(path)
        for path in self.root.glob('runtime-backup-*'):
            if state.get('runtime_changed') and path.name==state.get('runtime_backup'):continue
            if not re.fullmatch(r'runtime-backup-[a-f0-9]{32}',path.name):continue
            if not path.is_dir() or path.is_symlink() or path.is_junction():continue
            if path.resolve().parent!=self.root:continue
            remove(path)
        self._prune_environments(state,keep-{None},remove)
        self._prune_packages(keep-{None},removed)
        return removed

    def _prune_environments(self,state,versions_kept,remove):
        folder=self.root/'env'
        if not folder.is_dir() or folder.is_symlink() or folder.is_junction():return
        used={self.environment(self.application(number)).name for number in versions_kept if self.application(number).is_dir()}
        for path in folder.iterdir():
            if re.fullmatch(r'[a-f0-9]{12}',path.name) and path.name not in used and path.is_dir() and not path.is_symlink() and not path.is_junction():remove(path)

    def _prune_packages(self,versions_kept,removed):
        folder=self.packages/MANIFESTS
        if not folder.is_dir():return
        wanted=set()
        for path in folder.glob('*.json'):
            body=self.saved_release(path.stem) if re.fullmatch(r'\d+\.\d+\.\d+',path.stem) else None
            newer=body and versions_kept and version(body['version'])>max(map(version,versions_kept))
            if body and (body['version'] in versions_kept or newer):
                wanted.update(body[key]['sha256'] for key in ('application','runtime','launcher'))
        if not wanted:return
        staged=(self.packages/'staged.json').is_file()
        for path in self.packages.glob('wheels-*'):
            # Depois de instalados, os componentes ja vivem no ambiente da versao.
            if path.is_dir() and not staged and re.fullmatch(r'wheels-[a-f0-9]{12}(?:\.partial)?',path.name):
                try:self.discard(path);removed.append(path.name)
                except OSError:continue
        for path in self.packages.iterdir():
            digest=re.match(r'([a-f0-9]{64})\.(?:zip|exe)(?:\.part)?$',path.name)
            if path.is_file() and digest and digest.group(1) not in wanted:
                try:path.unlink();removed.append(path.name)
                except OSError:continue

    def rollback(self):
        state = self.state()
        if not state.get('previous') or not self.application(state['previous']).is_dir(): return False
        state['rejected']=state['current']
        pending=state.get('pending_launcher')
        if pending:
            if not re.fullmatch(r'launcher-next-[a-f0-9]{32}\.exe',pending['name']):raise ValueError('Inicializador pendente invalido.')
            (self.root/pending['name']).unlink(missing_ok=True);state['pending_launcher']=None
        state['current'],state['previous'] = state['previous'],None
        state['pending'] = False;state['verified']=None;state.pop('starting',None)
        state['application_sha256']=state.get('previous_application_sha256')
        backup_name=state.get('runtime_backup','')
        if backup_name and not re.fullmatch(r'runtime-backup-[a-f0-9]{32}',backup_name):raise ValueError('Pasta de recuperacao invalida.')
        backup=self.root/backup_name if backup_name else None
        if state.get('runtime_changed') and backup and backup.exists():
            rejected=self.root/'runtime.rejected'
            self.discard(rejected)
            os.replace(self.root/'runtime',rejected);os.replace(backup,self.root/'runtime')
            state['runtime_sha256']=state.get('previous_runtime_sha256')
        self.activate_shared(self.application(state['current']))
        atomic_json(self.state_file, state)
        return True

    # -- ambiente Python --------------------------------------------------
    def environment(self,application=None):
        """Um ambiente por conjunto de dependencias.

        A versao anterior conserva o proprio ambiente, entao voltar de uma
        atualizacao com falha nao precisa de internet.
        """
        legacy=self.root/'environment'
        if application is None:return legacy
        lock=requirements_file(application)
        try:digest=hashlib.sha256(lock.read_bytes()).hexdigest()
        except OSError:return legacy
        try:saved=json.loads((legacy/'dependency-state.json').read_text(encoding='utf-8')).get('requirements_sha256')
        except (OSError,ValueError,AttributeError):saved=None
        if saved==digest and (legacy/'Scripts/python.exe').exists():return legacy
        return self.root/'env'/digest[:12]

    def prepare_python(self, stop, application=None):
        folder=self.environment(application)
        executable = folder/'Scripts/python.exe'
        if executable.exists():
            try:run([str(executable),'-I','-c','import ssl,venv'],stop,timeout=30)
            except InterruptedError:raise
            except Exception:self.discard(folder)
            else:return executable
        quick=[]
        if not executable.exists():
            folder.parent.mkdir(parents=True,exist_ok=True)
            from core.motor_pacotes import engine
            # Com o motor rapido o pip vem junto dos componentes; preparar um antes so atrasa.
            quick=['--without-pip'] if engine(self.root) else []
            run([str(self.root/'runtime/python.exe'),'-I','-m','venv',*quick,str(folder)], stop)
        if not executable.exists(): raise RuntimeError('Ambiente Python não foi criado.')
        run([str(executable),'-I','-c','import ssl,venv' if quick else 'import pip,ssl,venv'],stop,timeout=30)
        return executable


def requirements_file(application):
    locked=Path(application)/'requirements-win.lock'
    return locked if locked.exists() else Path(application)/'requirements.txt'


class PreparationError(RuntimeError):
    """Etapa externa que falhou; a saida tecnica vai para o registro, nao para a tela."""
    def __init__(self,technical=''):
        super().__init__('Não foi possível preparar o ambiente.');self.technical=technical[-4000:]


def run(command, stop, timeout=1800, env=None, cwd=None, on_line=None):
    from core.installer_process import spawn,close_tree,environment
    process = spawn(command, stdout=subprocess.PIPE if on_line else subprocess.DEVNULL,
        stderr=subprocess.PIPE, env=env or environment(), cwd=cwd)
    # Drain stderr while waiting so a verbose installer cannot fill the pipe.
    tail = bytearray()
    def drain():
        while chunk := process.stderr.read(8192):
            tail.extend(chunk)
            if len(tail)>16384: del tail[:-16384]
    def lines():
        for raw in process.stdout:
            try:on_line(raw.decode('utf-8',errors='replace').strip())
            except Exception:continue
    readers=[threading.Thread(target=drain, daemon=True)]
    if on_line:readers.append(threading.Thread(target=lines,daemon=True))
    for reader in readers:reader.start()
    def finish():
        for reader in readers:reader.join(timeout=5)
        process.stderr.close()
        if process.stdout:process.stdout.close()
    until = time.monotonic()+timeout
    while process.poll() is None:
        if stop.wait(.2) or time.monotonic()>until:
            close_tree(process);finish()
            raise InterruptedError('Preparação cancelada.' if stop.is_set() else 'Tempo de preparacao esgotado.')
    close_tree(process)
    finish()
    if process.returncode: raise PreparationError(tail.decode('utf-8',errors='replace'))


def pip_reporter(requirements,progress):
    """Traduz a saida do pip em etapas reais; nao inventa porcentagem de tempo."""
    try:total=len(re.findall(r'(?m)^[A-Za-z0-9][A-Za-z0-9._-]*==',Path(requirements).read_text(encoding='utf-8')))
    except OSError:total=0
    seen=0
    detail=getattr(progress,'steps',None)
    def on_line(line):
        nonlocal seen
        if match:=re.match(r'Collecting ([A-Za-z0-9._-]+)',line):
            seen+=1
            if detail:detail(seen,total,match.group(1))
            progress('Dependências',f'Obtendo {match.group(1)}'+(f' ({min(seen,total)} de {total})' if total else ''),'working')
        elif line.startswith('Installing collected packages'):
            progress('Dependências','Instalando os componentes obtidos','working')
    return on_line


def pip_command(python,requirements,*,wheels=None,locked=True):
    command=[str(python),'-I','-u','-m','pip','--isolated','install','--no-input','--disable-pip-version-check','--retries','4','--timeout','30']
    if wheels is not None and (Path(wheels)/'complete.json').is_file() and (Path(wheels)/'local.lock').is_file():
        # Componentes ja conferidos em segundo plano: nenhuma conexao e feita.
        return [*command,'--no-index','--find-links',str(wheels),'--no-deps','--require-hashes','-r',str(Path(wheels)/'local.lock')]
    return [*command,'--index-url','https://pypi.org/simple',*(['--require-hashes'] if locked else []),'-r',str(requirements)]


def wheels_folder(root,application):
    digest=hashlib.sha256(requirements_file(application).read_bytes()).hexdigest()
    return Path(root)/'packages'/('wheels-'+digest[:12])


def _lock_digest(application):return hashlib.sha256(requirements_file(application).read_bytes()).hexdigest()


def _record_state(python,application,stop):
    run([str(python),'-I',str(Path(application)/'core/dependency_integrity.py'),'--requirements',str(requirements_file(application)),
        '--stamp',str(Path(python).parents[1]/'dependency-state.json'),'--record-state'],stop,timeout=60)


def _full_state(python,application,stop):
    try:run([str(python),'-I',str(Path(application)/'core/dependency_integrity.py'),'--requirements',str(requirements_file(application)),
        '--stamp',str(Path(python).parents[1]/'dependency-state.json'),'--check-state'],stop,timeout=30)
    except InterruptedError:raise
    except RuntimeError:return False
    return True


def essential_ready(folder,application):
    """O ambiente ja tem o que esta versao precisa para abrir."""
    try:return json.loads((Path(folder)/'essencial.json').read_text(encoding='utf-8')).get('requirements_sha256')==_lock_digest(application)
    except (OSError,ValueError,AttributeError):return False


def prepare_essential(python, application, progress, stop, root, deep=False):
    """Caminho rapido: instala o essencial em paralelo e deixa o resto para depois de abrir."""
    from core import componentes,motor_pacotes
    folder=Path(python).parents[1];names=set(motor_pacotes.entries(requirements_file(application)));first=motor_pacotes.essential(application)&names or names
    known=(folder/'dependency-state.json').is_file() or (folder/'essencial.json').is_file()
    if deep and known:
        # So um reparo confere arquivo por arquivo; o que acabou de ser instalado ja passou pelo hash.
        from core.dependency_integrity import repair
        repair(python,application,progress,stop)
    if (folder/'dependency-state.json').is_file() and _full_state(python,application,stop):componentes.write(folder,'completo');progress('Dependências','Componentes conferidos','ok');return
    if not essential_ready(folder,application):
        progress('Dependências','Baixando os componentes','working')
        motor_pacotes.install(root,python,application,first,progress,stop)
        run([str(python),'-I','-c','import pip,ssl;from PyQt6 import QtCore'],stop,timeout=60)
        atomic_json(folder/'essencial.json',{'requirements_sha256':_lock_digest(application)})
    componentes.write(folder,'completo' if first==names else 'essencial',0,len(names-first))
    if first==names:_record_state(python,application,stop)
    progress('Dependências','Componentes de abertura prontos','ok')


def finish_components(python, application, stop, root):
    """Com o Jarvis aberto: traz os componentes das ferramentas, sem disputar o computador."""
    from core import componentes,motor_pacotes
    folder=Path(python).parents[1]
    from core.enxugar import uma_vez
    if componentes.read(folder)['estado']=='completo':uma_vez(root,folder,stop.is_set);return False
    if motor_pacotes.engine(root) is None:return False
    names=set(motor_pacotes.entries(requirements_file(application)));rest=names-motor_pacotes.essential(application);componentes.write(folder,'preparando')
    class Quiet:
        last=0.
        def __call__(self,*_):pass
        def download(self,done,total,_):
            if time.monotonic()-self.last>1:self.last=time.monotonic();componentes.write(folder,'preparando',done,total)
    try:motor_pacotes.install(root,python,application,rest,Quiet(),stop,low=True)
    except InterruptedError:componentes.write(folder,'essencial');raise
    except Exception:componentes.write(folder,'falhou');raise
    _record_state(python,application,stop);componentes.write(folder,'completo');uma_vez(root,folder,stop.is_set)
    # Preparar os modulos agora deixa a proxima abertura mais rapida.
    try:run([str(python),'-I','-m','compileall','-q','-j','2',str(folder/'Lib/site-packages')],stop,timeout=900)
    except (InterruptedError,RuntimeError):pass
    motor_pacotes.clean(root);return True


def prepare_dependencies(python, application, progress, stop, root=None, deep=False):
    from core import motor_pacotes
    base=Path(root) if root else Path(python).resolve().parents[2]
    if motor_pacotes.engine(base) and (Path(application)/'requirements-win.lock').is_file():
        try:return prepare_essential(python,application,progress,stop,base,deep)
        except PreparationError as error:
            # O caminho antigo continua disponivel para redes e antivirus dificeis.
            human_error_log(base,'components',re.sub(r'https?://\S+','[endereço]',error.technical)[-1500:]);progress('Dependências','Tentando pelo modo compatível','working')
            try:run([str(python),'-I','-c','import pip'],stop,timeout=30)
            except RuntimeError:run([str(python),'-I','-m','ensurepip','--default-pip'],stop,timeout=300)
    progress('Dependências', 'Verificando e reparando pacotes desta versão', 'working')
    locked=application/'requirements-win.lock'
    requirements=requirements_file(application)
    stamp=Path(python).resolve().parents[1]/'dependency-state.json'
    root=Path(root) if root else Path(python).resolve().parents[2]
    state_command=[str(python),'-I',str(application/'core/dependency_integrity.py'),
                   '--requirements',str(requirements),'--stamp',str(stamp)]
    modern=True
    try:run([str(python),'-I',str(application/'core/dependency_integrity.py'),'--state-capability'],stop,timeout=30)
    except InterruptedError:raise
    except RuntimeError:modern=False
    ready=False
    if modern:
        try:run([*state_command,'--check-state'],stop,timeout=30);ready=True
        except InterruptedError:raise
        except RuntimeError:pass
    if not ready:
        command=pip_command(python,requirements,wheels=wheels_folder(root,application),locked=locked.exists())
        try:run(command,stop,timeout=3600,on_line=pip_reporter(requirements,progress))
        except PreparationError as error:
            # Alguns antivirus e politicas quebram o repositorio de certificados
            # do Windows. O pip traz o proprio; a validacao continua ativa.
            if not re.search(r'(?i)certificate|\bssl|truststore|CertGetCertificateChain|ProtocolError.*Invalid parameter|-2147024809',error.technical):raise
            progress('Dependências','Repetindo com os certificados do próprio pip','working')
            command.insert(command.index('install')+1,'--use-deprecated=legacy-certs')
            run(command,stop,timeout=3600,on_line=pip_reporter(requirements,progress))
    else:
        progress('Dependências','Versões conferidas; verificando integridade local','working')
    from core.dependency_integrity import repair
    repair(python,application,progress,stop)
    from core.installer_process import environment
    env=environment();env['PLAYWRIGHT_BROWSERS_PATH']=str(root/'browsers')
    check='from pathlib import Path;from playwright.sync_api import sync_playwright;p=sync_playwright().start();ready=Path(p.chromium.executable_path).is_file();p.stop();raise SystemExit(0 if ready else 1)'
    browser=True
    try:run([str(python),'-I','-c',check],stop,timeout=30,env=env)
    except InterruptedError:
        if stop.is_set():raise
        browser=False
    except RuntimeError:browser=False
    if modern:run([*state_command,'--record-state'],stop,timeout=30)
    # O navegador privado serve a automacao e ao WhatsApp. Sua falta nao pode
    # impedir a abertura: o proprio Jarvis o prepara depois de aberto.
    progress('Dependências', 'Ambiente Python preparado' if browser else 'Ambiente pronto; navegador de automação será preparado com o Jarvis aberto', 'ok')
