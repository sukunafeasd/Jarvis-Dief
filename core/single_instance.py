"""Uma sessao por instalacao; abrir de novo traz a janela existente."""
import ctypes
import hashlib
import json
import os
from pathlib import Path
import time

SIGNAL='show.signal'
RUNNING='running.json'


def mutex_name(root):
    return 'Local\\DIEF.JARVIS.'+hashlib.sha256(str(Path(root).resolve()).casefold().encode()).hexdigest()[:16]


class SessionLock:
    def __init__(self,root):self.name=mutex_name(root);self.handle=None

    def acquire(self,wait=0):
        if os.name!='nt':return True
        kernel=ctypes.windll.kernel32
        kernel.CreateMutexW.restype=ctypes.c_void_p
        deadline=time.monotonic()+wait
        while True:
            handle=kernel.CreateMutexW(None,False,self.name)
            if handle and kernel.GetLastError()!=183:self.handle=handle;return True
            if handle:kernel.CloseHandle(ctypes.c_void_p(handle))
            if time.monotonic()>=deadline:return False
            time.sleep(.2)

    def release(self):
        if self.handle:ctypes.windll.kernel32.CloseHandle(ctypes.c_void_p(self.handle));self.handle=None


def request_window(root,timeout=4):
    """Pede a sessao aberta que se mostre; True quando ela atendeu."""
    signal=Path(root)/'sessions'/SIGNAL
    try:
        signal.parent.mkdir(parents=True,exist_ok=True);signal.write_text(str(os.getpid()),encoding='ascii')
    except OSError:return False
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        if not signal.exists():return True
        time.sleep(.1)
    try:signal.unlink(missing_ok=True)
    except OSError:pass
    return False


def take_request(root):
    """Lado do aplicativo: consome o pedido, uma unica vez."""
    try:(Path(root)/'sessions'/SIGNAL).unlink()
    except OSError:return False
    return True


def record_running(root,pid):
    from core.distribution import atomic_json
    atomic_json(Path(root)/'sessions'/RUNNING,{'pid':int(pid),'time':time.time()})


def _process_image(pid):
    kernel=ctypes.windll.kernel32
    kernel.OpenProcess.restype=ctypes.c_void_p
    handle=kernel.OpenProcess(0x1000,False,int(pid))
    if not handle:return None
    try:
        size=ctypes.c_uint32(32768);text=ctypes.create_unicode_buffer(size.value)
        if not kernel.QueryFullProcessImageNameW(ctypes.c_void_p(handle),0,text,ctypes.byref(size)):return None
        return text.value
    finally:kernel.CloseHandle(ctypes.c_void_p(handle))


def stop_unresponsive(root):
    """Encerra somente o processo registrado e somente se for desta instalacao."""
    root=Path(root).resolve()
    try:pid=json.loads((root/'sessions'/RUNNING).read_text(encoding='utf-8'))['pid']
    except (OSError,ValueError,KeyError,TypeError):return False
    image=_process_image(pid) if os.name=='nt' else None
    if not image or not str(Path(image).resolve()).casefold().startswith(str(root).casefold()+os.sep):return False
    import subprocess
    result=subprocess.run([os.path.join(os.environ.get('SystemRoot','C:\\Windows'),'System32','taskkill.exe'),'/PID',str(int(pid)),'/T','/F'],
        capture_output=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),timeout=20)
    return result.returncode==0
