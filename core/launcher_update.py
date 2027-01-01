"""Troca o inicializador instalado por um EXE ja conferido e testado.

O Windows permite renomear um executavel em uso. Por isso a troca nao depende
de um processo auxiliar nem de PowerShell: o EXE novo e testado ainda com o
nome temporario; so depois os nomes mudam. O antigo fica como copia.
"""
from datetime import datetime, timezone
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import uuid
from core.distribution import atomic_json,file_digest
from core.installer_process import environment

TARGET='DIEF JARVIS.exe'
PREVIOUS='DIEF JARVIS.previous.exe'


def _child_environment():
    env=environment();env['PYINSTALLER_RESET_ENVIRONMENT']='1'
    return env


def probe(executable,root,expected,timeout=45):
    """O EXE candidato desenha a tela, prepara TLS e devolve o proprio hash."""
    nonce=uuid.uuid4().hex
    ready=Path(root)/'sessions'/('launcher-'+nonce+'.ready')
    process=subprocess.Popen([str(executable),'--root',str(root),'--launcher-probe',nonce],env=_child_environment(),
        stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    try:
        code=process.wait(timeout=timeout)
        return code==0 and ready.is_file() and ready.read_text(encoding='ascii').strip()==expected
    except subprocess.TimeoutExpired:
        process.kill();process.wait(timeout=10)
        return False
    finally:
        try:ready.unlink(missing_ok=True)
        except OSError:pass


def replace(root,source,expected):
    """Renomeacoes atomicas; se a segunda falhar, a primeira e desfeita."""
    root=Path(root);target=root/TARGET;previous=root/PREVIOUS
    if file_digest(source)!=expected:raise ValueError('Inicializador pendente danificado.')
    if target.exists():
        try:previous.unlink(missing_ok=True)
        except OSError:
            # Copia antiga ainda em uso: conserva-a com outro nome.
            os.replace(previous,root/('launcher-old-'+uuid.uuid4().hex+'.exe'))
        os.replace(target,previous)
        try:os.replace(source,target)
        except OSError:
            os.replace(previous,target)
            raise
    else:os.replace(source,target)


def apply_pending(installation,check=probe):
    """'none' | 'current' | 'updated' | 'rejected' | 'failed'."""
    state=installation.state();pending=state.get('pending_launcher')
    if not pending:return 'none'
    if not re.fullmatch(r'launcher-next-[a-f0-9]{32}\.exe',pending['name']):raise ValueError('Inicializador pendente invalido.')
    if not re.fullmatch(r'[a-f0-9]{64}',pending['sha256']):raise ValueError('Hash de inicializador invalido.')
    root=installation.root;source=root/pending['name'];expected=pending['sha256']
    def finish(result,error=None):
        if result!='failed':
            installation.update_state(pending_launcher=None)
            source.unlink(missing_ok=True)
        try:atomic_json(root/'logs/launcher-update.json',{'result':result,'expected_sha256':expected,
            'error_type':type(error).__name__ if error else None,'time':datetime.now(timezone.utc).isoformat()})
        except OSError:pass
        return result
    target=root/TARGET
    if target.is_file() and file_digest(target)==expected:return finish('current')
    if not source.is_file() or file_digest(source)!=expected:return finish('rejected')
    if not check(source,root,expected):return finish('rejected')
    for attempt in range(5):
        try:replace(root,source,expected)
        except OSError as error:
            if attempt==4:return finish('failed',error)
            time.sleep(.5)
        else:return finish('updated')


def restart(root,version=None):
    """Abre o inicializador instalado; ele espera este processo terminar."""
    if version is not None and not re.fullmatch(r'\d+\.\d+\.\d+',version):raise ValueError('Versao invalida.')
    target=Path(root)/TARGET
    command=[str(target),'--root',str(root),'--after-pid',str(os.getpid())]
    if version:command+=['--update-version',version]
    subprocess.Popen(command,cwd=str(root),env=_child_environment(),stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
        creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    return command


def clean_old(root):
    for path in Path(root).glob('launcher-old-*.exe'):
        if not re.fullmatch(r'launcher-old-[a-f0-9]{32}\.exe',path.name):continue
        try:path.unlink()
        except OSError:continue


def schedule(installation,restart_version=None):
    """Ultimo passo antes de o inicializador encerrar."""
    if os.name!='nt' or not getattr(sys,'frozen',False):return False
    result=apply_pending(installation)
    if restart_version:restart(installation.root,restart_version)
    return result=='updated' or bool(restart_version)
