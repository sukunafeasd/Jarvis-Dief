"""Navegador privado de automacao, preparado com o Jarvis ja aberto."""
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import threading

_lock=threading.Lock()
_state={'state':'unknown','message':''}


def browsers_folder():
    root=os.environ.get('PLAYWRIGHT_BROWSERS_PATH')
    return Path(root) if root else None


def ready():
    if importlib.util.find_spec('playwright') is None:return False
    folder=browsers_folder() or Path(os.environ.get('LOCALAPPDATA') or Path.home()/'.cache')/'ms-playwright'
    names=('chrome.exe','headless_shell.exe','chrome','headless_shell')
    return any(path.name in names and path.is_file() for part in folder.glob('chromium*') for path in part.rglob('*') if path.name in names) if folder.is_dir() else False


def status():
    with _lock:value=dict(_state)
    if value['state'] in ('installing','failed'):return value
    return {'state':'ready','message':'Pronto para WhatsApp e automação.'} if ready() else {'state':'missing','message':'Ainda não preparado. O download tem cerca de 150 MB.'}


def install(done=None):
    """Uma instalacao por vez; a falha nunca afeta o resto do aplicativo."""
    with _lock:
        if _state['state']=='installing':return False
        _state.update(state='installing',message='Baixando o navegador privado…')
    def work():
        try:
            result=subprocess.run([sys.executable,'-m','playwright','install','chromium'],capture_output=True,timeout=1800,stdin=subprocess.DEVNULL,
                creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            okay=result.returncode==0 and ready();message='Pronto para WhatsApp e automação.' if okay else 'O download não terminou. Verifique a internet e tente novamente.'
        except (OSError,subprocess.SubprocessError):okay=False;message='Não foi possível iniciar o download.'
        with _lock:_state.update(state='unknown' if okay else 'failed',message=message)
        if done:
            try:done(okay,message)
            except Exception:pass
    threading.Thread(target=work,daemon=True,name='BrowserRuntime').start()
    return True
