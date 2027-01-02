"""O Jarvis roda como administrador; o que ele abre para a pessoa, nao.

Um programa aberto por um processo elevado nasce elevado tambem: navegador, Spotify e jogos
ganhariam poder que nunca pediram. Aqui eles nascem com a identidade comum da area de trabalho,
a mesma de quando a pessoa clica duas vezes no icone.
"""
import ctypes
import os
import subprocess

# Ferramentas do proprio Windows que so servem com a permissao: seguem com ela, sem perguntar de novo.
DO_SISTEMA=('.msc','taskmgr.exe','regedit.exe','resmon.exe','perfmon.exe','msconfig.exe','eventvwr.exe','cleanmgr.exe')
_original=getattr(os,'startfile',None)


def elevado():
    if os.name!='nt':return False
    from core.elevation import is_admin
    return is_admin()


def _como_a_pessoa(command,folder=None):
    """Abre a linha de comando com a identidade do Explorer. OSError se o Windows nao deixar."""
    from ctypes import wintypes
    user,kernel,api=ctypes.WinDLL('user32'),ctypes.WinDLL('kernel32',use_last_error=True),ctypes.WinDLL('advapi32',use_last_error=True);HANDLE=wintypes.HANDLE
    class Startup(ctypes.Structure):_fields_=[('cb',wintypes.DWORD),('a',wintypes.LPWSTR),('desktop',wintypes.LPWSTR),('title',wintypes.LPWSTR),*((name,wintypes.DWORD) for name in ('x','y','w','h','cw','ch','fill','flags')),('show',wintypes.WORD),('cb2',wintypes.WORD),('b',ctypes.c_void_p),('i',HANDLE),('o',HANDLE),('e',HANDLE)]
    class Process(ctypes.Structure):_fields_=[('process',HANDLE),('thread',HANDLE),('pid',wintypes.DWORD),('tid',wintypes.DWORD)]
    user.GetShellWindow.restype=wintypes.HWND;user.GetWindowThreadProcessId.argtypes=(wintypes.HWND,ctypes.POINTER(wintypes.DWORD));kernel.OpenProcess.restype=HANDLE;kernel.CloseHandle.argtypes=(HANDLE,)
    api.OpenProcessToken.argtypes=(HANDLE,wintypes.DWORD,ctypes.POINTER(HANDLE));api.DuplicateTokenEx.argtypes=(HANDLE,wintypes.DWORD,ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.POINTER(HANDLE))
    api.CreateProcessWithTokenW.argtypes=(HANDLE,wintypes.DWORD,wintypes.LPCWSTR,wintypes.LPWSTR,wintypes.DWORD,ctypes.c_void_p,wintypes.LPCWSTR,ctypes.c_void_p,ctypes.c_void_p)
    shell=user.GetShellWindow();pid=wintypes.DWORD();user.GetWindowThreadProcessId(shell,ctypes.byref(pid))
    if not shell or not pid.value:raise OSError('A area de trabalho do Windows nao respondeu.')
    opened=[]
    try:
        process=kernel.OpenProcess(0x0400,False,pid.value)
        if not process:raise ctypes.WinError(ctypes.get_last_error())
        opened.append(process);token,copy=HANDLE(),HANDLE()
        if not api.OpenProcessToken(process,0x0002,ctypes.byref(token)):raise ctypes.WinError(ctypes.get_last_error())
        opened.append(token)
        if not api.DuplicateTokenEx(token,0x0001|0x0002|0x0008|0x0080|0x0100,None,2,1,ctypes.byref(copy)):raise ctypes.WinError(ctypes.get_last_error())
        opened.append(copy);start=Startup();start.cb=ctypes.sizeof(start);made=Process()
        if not api.CreateProcessWithTokenW(copy,0,None,ctypes.create_unicode_buffer(command),0,None,str(folder) if folder else None,ctypes.byref(start),ctypes.byref(made)):raise ctypes.WinError(ctypes.get_last_error())
        opened+=[made.process,made.thread];return made.pid
    finally:
        for handle in opened:kernel.CloseHandle(handle)


def _do_sistema(target):
    name=str(target).strip().strip('"').casefold();return name.endswith(DO_SISTEMA)


def startfile(path,operation=None,arguments='',cwd=None,show_cmd=1):
    """Lugar do os.startfile: mesma chamada, sem passar o administrador adiante."""
    def plain():
        if cwd is not None or show_cmd!=1:return _original(path,operation or 'open',arguments,*(x for x in (cwd,show_cmd) if x is not None))
        return _original(path,operation or 'open',arguments) if arguments else _original(path,operation) if operation else _original(path)
    if operation not in (None,'open') or not elevado() or _do_sistema(path):return plain()
    target=os.fspath(path)
    try:
        # O proprio Windows resolve o endereco: programa, pasta, documento, link ou aplicativo da loja.
        _como_a_pessoa('rundll32.exe shell32.dll,ShellExec_RunDLL '+subprocess.list2cmdline([target])+(' '+arguments if arguments else ''),cwd);return None
    except OSError as error:
        print('[Abrir] sem elevacao nao deu ('+type(error).__name__+'); pelo caminho comum');return plain()


def lancar(command,**options):
    """Um programa da pessoa, com argumentos. Mesmo retorno verdadeiro do Popen."""
    if elevado() and not _do_sistema(command[0]):
        try:return _como_a_pessoa(subprocess.list2cmdline([str(part) for part in command]),options.get('cwd')) or True
        except OSError as error:print('[Abrir] sem elevacao nao deu ('+type(error).__name__+'); pelo caminho comum')
    return subprocess.Popen(command,**{'stdout':subprocess.DEVNULL,'stderr':subprocess.DEVNULL,**options})


def instalar():
    """Vale para o aplicativo inteiro, inclusive para o webbrowser, que usa o mesmo caminho."""
    if _original is not None and os.startfile is _original:os.startfile=startfile
