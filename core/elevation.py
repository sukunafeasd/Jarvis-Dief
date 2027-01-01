"""Elevacao sob demanda: o Jarvis abre sem administrador e pede so quando precisa."""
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
