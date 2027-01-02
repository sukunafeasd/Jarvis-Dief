"""Identidade nativa antes de criar janelas; nao depende de Qt."""
import ctypes
import json
import os
from pathlib import Path

APP_ID='DIEF.JARVIS.Stable'
NAME='Dief JARVIS'


def register_windows_identity():
    if os.name!='nt':return False
    return ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)==0


def brand_tk_window(window):
    register_windows_identity()
    icon=Path(__file__).resolve().parents[1]/'config/dief-jarvis.ico'
    if os.name=='nt' and icon.exists():
        try:window.iconbitmap(str(icon))
        except Exception:pass


def brand_shortcut(path):
    if os.name!='nt':return False
    from win32com.propsys import propsys,pscon
    from win32com.shell import shellcon
    store=propsys.SHGetPropertyStoreFromParsingName(str(path),None,shellcon.GPS_READWRITE,propsys.IID_IPropertyStore)
    store.SetValue(pscon.PKEY_AppUserModel_ID,propsys.PROPVARIANTType(APP_ID));store.Commit()
    return True


def sync_shortcuts(root, icon_source, shortcut_folder=None):
    """Atualiza apenas atalhos desta instalação e preserva o perfil original."""
    if os.name != 'nt':
        return
    from core import shell_link
    from core.distribution import atomic_json
    from core.local_data import atomic_write
    from core.release_identity import INSTALL_FOLDER, LEGACY_INSTALL_FOLDER, TEST_CHANNEL

    root=Path(root).resolve()
    launcher=root/'DIEF JARVIS.exe'
    if not launcher.is_file():
        return
    label=INSTALL_FOLDER if TEST_CHANNEL else NAME
    marker=root/'shortcuts.json'
    if shortcut_folder is None:
        try:
            if json.loads(marker.read_text(encoding='utf-8')).get('label')==label:
                return
        except (OSError,ValueError,AttributeError):
            pass
    icon=root/'dief-jarvis-v2.ico'
    if not icon.is_file() and Path(icon_source).is_file():
        atomic_write(icon,Path(icon_source).read_bytes())
    folders=[Path(shortcut_folder)] if shortcut_folder else [
        shell_link.known_folder(shell_link.DESKTOP),shell_link.known_folder(shell_link.PROGRAMS)]
    updated=False
    for folder in folders:
        path=folder/f'{label}.lnk'
        if path.is_file() and shell_link.read_target(path)!=launcher:
            continue
        shell_link.create(path,launcher,root,icon if icon.is_file() else launcher,f'Abrir o {label}',APP_ID)
        shell_link.como_administrador(path)
        old=folder/f'{LEGACY_INSTALL_FOLDER}.lnk'
        if not TEST_CHANNEL and old.is_file() and shell_link.read_target(old)==launcher:
            old.unlink()
        updated=True
    if updated and shortcut_folder is None:
        atomic_json(marker,{'created':True,'label':label})
