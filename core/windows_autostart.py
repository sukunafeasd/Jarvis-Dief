"""Abrir com o Windows, para esta conta, sem administrador.

Usa a chave Run do usuario, a mesma que a pessoa ve no Gerenciador de Tarefas.
Ate a 2.1.1 uma tarefa agendada abria o Jarvis elevado; ela e removida quando
o Windows permite, e a preferencia salva continua valendo.
"""
import json
import os
from pathlib import Path

from core.local_data import ROOT, atomic_write

PREFERENCE = ROOT / 'autostart.json'
PROJECT = Path(__file__).resolve().parent.parent
RUN_KEY = r'Software\Microsoft\Windows\CurrentVersion\Run'
APPROVED_KEY = r'Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run'
VALUE = 'DIEF JARVIS'
LEGACY_VALUES = ('JARVIS_AI',)


def launch_root():
    managed = os.environ.get('DIEF_MANAGED_ROOT')
    if not managed:
        return PROJECT
    root = Path(managed)
    if not root.is_absolute():
        raise ValueError('Pasta de instalacao invalida.')
    root = root.resolve()
    if PROJECT.resolve().parent.parent != root or PROJECT.resolve().parent.name != 'versions':
        raise ValueError('O codigo nao pertence a esta instalacao gerenciada.')
    return root


def command(root=None):
    return '"' + str((root or launch_root()) / 'DIEF JARVIS.exe') + '"'


def _read(path, name):
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as key:
            return winreg.QueryValueEx(key, name)[0]
    except FileNotFoundError:
        return None


def enabled():
    """Estado real no Windows, inclusive se foi desligado no Gerenciador de Tarefas."""
    if os.name != 'nt':
        return False
    value = _read(RUN_KEY, VALUE)
    if not isinstance(value, str) or os.path.normcase(value) != os.path.normcase(command()):
        return False
    approved = _read(APPROVED_KEY, VALUE)
    return not (isinstance(approved, bytes) and approved and approved[0] & 1)


def _delete(path, name):
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path, 0, winreg.KEY_SET_VALUE) as key:
            winreg.DeleteValue(key, name)
    except FileNotFoundError:
        pass


def remove_legacy():
    """Devolve False se a tarefa elevada antiga existe e o Windows negou a remocao."""
    for name in LEGACY_VALUES:
        _delete(RUN_KEY, name)
    try:
        import pythoncom
        import win32api
        import win32security
        from win32com.client import Dispatch
    except ImportError:
        return True
    pythoncom.CoInitialize()
    service = folder = None
    try:
        token = win32security.OpenProcessToken(win32api.GetCurrentProcess(), 8)
        try:
            sid = win32security.ConvertSidToStringSid(
                win32security.GetTokenInformation(token, win32security.TokenUser)[0])
        finally:
            token.Close()
        name = 'DIEF-JARVIS-Logon-' + sid
        service = Dispatch('Schedule.Service')
        service.Connect()
        folder = service.GetFolder('\\')
        if not any(task.Name == name for task in folder.GetTasks(1)):
            return True
        try:
            folder.DeleteTask(name, 0)
        except Exception:
            return False
        return True
    except Exception:
        # Sem o servico de tarefas nao existe tarefa antiga para competir.
        return True
    finally:
        folder = service = None
        pythoncom.CoUninitialize()


def set_enabled(value):
    """Altera, confere no Windows e so entao guarda a preferencia."""
    if os.name != 'nt':
        raise OSError('A inicializacao automatica exige Windows.')
    import winreg
    if value:
        root = launch_root()
        if not (root / 'DIEF JARVIS.exe').is_file():
            raise FileNotFoundError('O EXE do Jarvis nao foi encontrado nesta instalacao.')
        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
            winreg.SetValueEx(key, VALUE, 0, winreg.REG_SZ, command(root))
        _delete(APPROVED_KEY, VALUE)
    else:
        _delete(RUN_KEY, VALUE)
    removed = remove_legacy()
    if enabled() != bool(value):
        raise RuntimeError('O Windows nao confirmou a alteracao.')
    atomic_write(PREFERENCE, json.dumps({'enabled': bool(value)}).encode('utf-8'))
    if not removed and not value:
        raise PermissionError('Resta uma tarefa antiga criada como administrador. Remova "DIEF-JARVIS-Logon" no Agendador de Tarefas.')


def ensure_default():
    """Aplica a escolha ja feita. Sem escolha registrada, nada e ligado."""
    if os.name != 'nt' or os.environ.get('DIEF_VALIDATION') == '1' or os.environ.get('DIEF_JARVIS_DATA_DIR') or os.environ.get('QT_QPA_PLATFORM') == 'offscreen':
        return
    try:
        preference = json.loads(PREFERENCE.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return
    if not isinstance(preference, dict) or preference.get('enabled') is not True:
        return
    # Desligado no Gerenciador de Tarefas e uma decisao da pessoa.
    if _read(RUN_KEY, VALUE) is None:
        set_enabled(True)
    else:
        remove_legacy()
