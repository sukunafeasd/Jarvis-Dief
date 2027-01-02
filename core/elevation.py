"""Administrador: o Jarvis so abre com ele, e quem concede e sempre a janela do Windows."""
import ctypes
import os
from pathlib import Path
import subprocess
import sys


def is_admin():
    if os.name != 'nt':
        return True
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except OSError:
        return False


def conta_comum():
    """True quando a conta do Windows nao e de administrador: elevar entraria com outra pessoa."""
    if os.name != 'nt':
        return False
    from ctypes import wintypes
    token, kind, size = wintypes.HANDLE(), wintypes.DWORD(), wintypes.DWORD()
    advapi, kernel = ctypes.WinDLL('advapi32'), ctypes.WinDLL('kernel32')
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    advapi.OpenProcessToken.argtypes = (wintypes.HANDLE, wintypes.DWORD, ctypes.POINTER(wintypes.HANDLE))
    advapi.GetTokenInformation.argtypes = (wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD))
    try:
        if not advapi.OpenProcessToken(kernel.GetCurrentProcess(), 8, ctypes.byref(token)):
            return False
        # 18 = tipo da elevacao: 1 nao ha outra identidade, 2 ja elevado, 3 administrador com o UAC.
        found = advapi.GetTokenInformation(token, 18, ctypes.byref(kind), 4, ctypes.byref(size))
        return bool(found) and kind.value == 1 and not is_admin()
    except OSError:
        return False
    finally:
        if token:
            kernel.CloseHandle(token)


def reabrir_elevado(arguments):
    """Abre este mesmo programa pedindo a permissao. False quando a pessoa recusa."""
    shell = ctypes.windll.shell32
    shell.ShellExecuteW.restype = ctypes.c_void_p
    result = shell.ShellExecuteW(None, 'runas', sys.executable, subprocess.list2cmdline(arguments), str(Path(sys.executable).resolve().parent), 1)
    return (result or 0) > 32


def restart_elevated():
    arguments = sys.argv[1:] if getattr(sys, 'frozen', False) else sys.argv
    executable = sys.executable
    if not getattr(sys, 'frozen', False):
        pythonw = Path(executable).with_name('pythonw.exe')
        if pythonw.exists():
            executable = str(pythonw)
        arguments = [str(Path(sys.argv[0]).resolve()), *sys.argv[1:]]
    result = ctypes.windll.shell32.ShellExecuteW(
        None, 'runas', executable, subprocess.list2cmdline(arguments),
        str(Path(sys.executable if getattr(sys, 'frozen', False) else sys.argv[0]).resolve().parent), 1)
    return result > 32


def require_admin():
    """Tela de confirmacao para uma acao que realmente exige administrador.

    Devolve True se o processo ja esta elevado. Caso contrario mostra o motivo e,
    com a autorizacao do Windows, reabre o Jarvis elevado; esta sessao continua
    ate a nova assumir.
    """
    if is_admin():
        return True
    from core.startup import visual_motion_reduced
    from PyQt6.QtWidgets import QApplication
    from core.elevation_dialog import ElevationDialog
    from core.branding import initialize_application
    app=QApplication.instance()
    if app is None:
        app=QApplication([]);initialize_application(app)
    ElevationDialog(restart_elevated,reduced=visual_motion_reduced()).exec()
    return False
