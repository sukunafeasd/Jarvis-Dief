"""Private per-user data, separated from the executable/source directory."""
import json
import os
import re
from pathlib import Path
import tempfile
import threading

_override=os.environ.get('DIEF_JARVIS_DATA_DIR')
_isolated=os.environ.get('QT_QPA_PLATFORM')=='offscreen'
_managed=os.environ.get('DIEF_MANAGED_ROOT')
BASE=Path(_override) if _override else Path(tempfile.mkdtemp(prefix='dief-isolated-data-')) if _isolated else Path(_managed)/'data' if _managed else Path(os.environ.get('LOCALAPPDATA',Path.home()/'.local/share'))/'DIEF-JARVIS/data'
ACCOUNT_FILE='conta_ativa.json'
_ACCOUNT=re.compile(r'[A-Za-z0-9_-]{1,64}')


def active_account(base=None):
    """Quem usa este computador agora: {'dono','ativa'}, ou vazio antes do primeiro login."""
    try:
        saved=json.loads((Path(base or BASE)/ACCOUNT_FILE).read_text(encoding='utf-8'))
        if all(isinstance(saved.get(key),str) and _ACCOUNT.fullmatch(saved[key]) for key in ('dono','ativa')):return {key:saved[key] for key in ('dono','ativa')}
    except (OSError,ValueError,AttributeError):pass
    return {}


def account_root(base,saved=None):
    """A primeira conta fica com os dados que ja existiam; cada outra tem a propria pasta."""
    saved=active_account(base) if saved is None else saved
    return Path(base)/'contas'/saved['ativa'] if saved and saved['ativa']!=saved['dono'] else Path(base)


ROOT=account_root(BASE)
PROJECT=Path(__file__).resolve().parents[1]
ALLOW_LEGACY=not (_override or _isolated) and ROOT==BASE
LOCK=threading.RLock()


def atomic_write(path,data):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    handle,name=tempfile.mkstemp(prefix=path.name+'.',suffix='.tmp',dir=path.parent)
    try:
        with os.fdopen(handle,'wb') as stream:stream.write(data);stream.flush();os.fsync(stream.fileno())
        os.replace(name,path)
    finally:Path(name).unlink(missing_ok=True)


def claim_account(identifier,base=None):
    """Registra quem entrou. 'same' e 'claimed' seguem; 'switch' pede reabrir com os dados da pessoa."""
    if not isinstance(identifier,str) or not _ACCOUNT.fullmatch(identifier):raise ValueError('Conta invalida.')
    base=Path(base or BASE)
    with LOCK:
        saved=active_account(base)
        if saved.get('ativa')==identifier:return 'same'
        result='switch' if saved else 'claimed'
        saved={'dono':saved.get('dono') or identifier,'ativa':identifier}
        account_root(base,saved).mkdir(parents=True,exist_ok=True)
        atomic_write(base/ACCOUNT_FILE,json.dumps(saved).encode('utf-8'))
        return result


def legacy_location(relative):
    """Onde versoes anteriores guardavam um dado pessoal, ou None.

    Ate a 2.1.1 a instalacao ligava config/ e memory/ do codigo a data/ por
    juncao NTFS. As versoes novas nao usam juncao; por isso o endereco antigo
    e procurado primeiro dentro de data/ e so depois ao lado do codigo.
    """
    if not ALLOW_LEGACY:return None
    relative=Path(relative)
    if relative.is_absolute() or '..' in relative.parts:raise ValueError('Caminho de dado local invalido.')
    for base in (ROOT,PROJECT):
        candidate=base/relative
        if candidate.exists():return candidate
    return None


def migrate(legacy,name):
    target=ROOT/name
    if not ALLOW_LEGACY:return target
    legacy=Path(legacy)
    with LOCK:
        if target.exists():return target
        candidates=[legacy]
        if legacy.is_relative_to(PROJECT):candidates.insert(0,ROOT/legacy.relative_to(PROJECT))
        for source in candidates:
            if source==target or not source.is_file():continue
            data=source.read_bytes()
            if name.endswith('.json'):
                try:
                    if not isinstance(json.loads(data),dict):continue
                except (ValueError,UnicodeDecodeError):continue
            atomic_write(target,data)
            break
    return target


def data_file(relative):
    """Arquivo pessoal em ROOT, copiado uma unica vez do endereco antigo."""
    return migrate(PROJECT/relative,Path(relative).as_posix())


def data_dir(relative):
    """Pasta pessoal em ROOT; uma pasta antiga ja existente continua valendo."""
    target=ROOT/relative
    if not target.exists():
        found=legacy_location(relative)
        if found is not None and found.is_dir():return found
    return target
