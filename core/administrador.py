"""Ajudante com administrador, so enquanto o Jarvis esta aberto.

Na primeira vez que um pedido exige administrador, o proprio Windows pergunta. Com o
"Sim" da pessoa, um processo a parte executa os comandos elevados desta sessao, sem
perguntar de novo. Ele fala so com o Jarvis que o abriu, por um canal com chave de uso
unico, e termina junto com ele. Nada fica instalado nem abre com o Windows.
"""
import json
import os
from pathlib import Path
import sys
import threading

ROOT=Path(__file__).resolve().parents[1]
_lock=threading.Lock()
_link={'pipe':None}


def _send(pipe,value):pipe.send_bytes(json.dumps(value).encode())
def _receive(pipe):return json.loads(pipe.recv_bytes(64_000_000))


def _launch(arguments):
    """Abre este arquivo pedindo elevacao. A janela de permissao e a do Windows."""
    import ctypes
    from ctypes import wintypes
    class Info(ctypes.Structure):
        _fields_=[('cbSize',wintypes.DWORD),('fMask',wintypes.ULONG),('hwnd',wintypes.HWND),('lpVerb',wintypes.LPCWSTR),('lpFile',wintypes.LPCWSTR),('lpParameters',wintypes.LPCWSTR),('lpDirectory',wintypes.LPCWSTR),('nShow',ctypes.c_int),
            ('hInstApp',wintypes.HINSTANCE),('lpIDList',ctypes.c_void_p),('lpClass',wintypes.LPCWSTR),('hkeyClass',wintypes.HKEY),('dwHotKey',wintypes.DWORD),('hIcon',wintypes.HANDLE),('hProcess',wintypes.HANDLE)]
    from subprocess import list2cmdline
    windowless=Path(sys.executable).with_name('pythonw.exe');info=Info();info.cbSize=ctypes.sizeof(info);info.fMask=0x40|0x400;info.lpVerb='runas';info.lpFile=str(windowless if windowless.is_file() else sys.executable);info.lpParameters=list2cmdline([str(Path(__file__).resolve()),*arguments]);info.lpDirectory=str(ROOT);info.nShow=0
    shell=ctypes.WinDLL('shell32',use_last_error=True)
    if not shell.ShellExecuteExW(ctypes.byref(info)):
        code=ctypes.get_last_error();raise PermissionError('A pessoa não autorizou o administrador na janela do Windows.' if code==1223 else f'O Windows não abriu o ajudante de administrador (código {code}).')


def _connect(seconds=75):
    from multiprocessing.connection import Listener
    from core.cofre import seal
    import secrets,tempfile,uuid
    key=secrets.token_bytes(32);address=r'\\.\pipe\dief-jarvis-'+uuid.uuid4().hex;listener=Listener(address,family='AF_PIPE',authkey=key);handle,name=tempfile.mkstemp(prefix='dief-',suffix='.bin')
    try:
        with os.fdopen(handle,'wb') as stream:stream.write(seal(key))
        _launch([address,name,str(os.getpid())]);box={}
        def wait():
            try:box['pipe']=listener.accept()
            except Exception as error:box['error']=error
        worker=threading.Thread(target=wait,daemon=True);worker.start();worker.join(seconds)
        if 'pipe' not in box:raise TimeoutError('O ajudante de administrador não respondeu. Tente de novo e aceite a janela do Windows.')
        hello=_receive(box['pipe'])
        if not hello.get('admin'):raise PermissionError('O Windows abriu o ajudante sem administrador.')
        return box['pipe']
    finally:
        try:os.unlink(name)
        except OSError:pass
        threading.Thread(target=listener.close,daemon=True).start()


def active():return _link['pipe'] is not None


def run(script,timeout=60):
    from core.elevation import is_admin
    from core.powershell_service import run_script
    if os.name!='nt':raise OSError('Disponível só no Windows.')
    if is_admin():return run_script(script,timeout)
    with _lock:
        for attempt in (0,1):
            if _link['pipe'] is None:_link['pipe']=_connect()
            pipe=_link['pipe']
            try:
                _send(pipe,{'script':script,'timeout':timeout})
                if pipe.poll(timeout+20):return _receive(pipe)
                _link['pipe']=None;pipe.close();return {'ok':False,'error':'O comando de administrador passou do tempo.','uncertain':True}
            except (OSError,EOFError):
                _link['pipe']=None
                if attempt:raise OSError('O ajudante de administrador caiu.') from None


def close():
    with _lock:
        pipe,_link['pipe']=_link['pipe'],None
    if pipe is not None:
        try:_send(pipe,{'sair':True});pipe.close()
        except OSError:pass


def serve(address,key_file,parent):
    from multiprocessing.connection import Client
    from core.cofre import unseal
    from core.elevation import is_admin
    from core.powershell_service import run_script
    key=unseal(Path(key_file).read_bytes());pipe=Client(address,family='AF_PIPE',authkey=key);_send(pipe,{'admin':bool(is_admin())})
    def follow():
        import ctypes
        handle=ctypes.windll.kernel32.OpenProcess(0x00100000,False,int(parent))
        if handle:ctypes.windll.kernel32.WaitForSingleObject(handle,0xFFFFFFFF)
        os._exit(0)
    threading.Thread(target=follow,daemon=True).start()
    while True:
        try:order=_receive(pipe)
        except (EOFError,OSError):return
        if order.get('sair'):return
        try:answer=run_script(str(order['script']),int(order.get('timeout') or 60))
        except Exception as error:answer={'ok':False,'error':str(error)[:400] or type(error).__name__}
        _send(pipe,answer)


if __name__=='__main__':
    sys.path[0]=str(ROOT);serve(*sys.argv[1:4])
