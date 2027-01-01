"""Devolve a conta da pessoa o acesso a pastas gravadas em modo administrador.

Ate a 2.1.1 o Jarvis so abria elevado e parte de versions/ e runtime/ ficou
restrita ao grupo Administradores. A correcao acontece uma vez, com a
confirmacao normal do Windows, e so dentro da pasta da instalacao.
"""
import ctypes
import os
from pathlib import Path
import subprocess
import sys
import re


def valid_root(root):
    root=Path(root).resolve()
    if root.parent==root or len(root.parts)<3:raise ValueError('Pasta de instalação invalida.')
    if not any((root/name).exists() for name in ('versions','installation.json','runtime')):
        raise ValueError('A pasta informada não e uma instalação do Jarvis.')
    return root


def request_elevated(root,sid,timeout=300):
    """Abre a confirmacao do Windows e espera; False se a pessoa recusar."""
    from ctypes import wintypes as w
    class Execute(ctypes.Structure):
        _fields_=[('size',w.DWORD),('mask',w.ULONG),('window',w.HWND),('verb',w.LPCWSTR),('file',w.LPCWSTR),
            ('parameters',w.LPCWSTR),('directory',w.LPCWSTR),('show',ctypes.c_int),('instance',w.HINSTANCE),
            ('list',ctypes.c_void_p),('class_name',w.LPCWSTR),('key',w.HKEY),('hotkey',w.DWORD),('icon',w.HANDLE),('process',w.HANDLE)]
    arguments=['--root',str(root),'--repair-access',sid]
    if not getattr(sys,'frozen',False):arguments=[str(Path(sys.argv[0]).resolve()),*arguments]
    info=Execute(ctypes.sizeof(Execute),0x40,None,'runas',sys.executable,subprocess.list2cmdline(arguments),None,0)
    if not ctypes.windll.shell32.ShellExecuteExW(ctypes.byref(info)) or not info.process:return False
    kernel=ctypes.windll.kernel32;code=w.DWORD()
    try:
        if kernel.WaitForSingleObject(info.process,int(timeout*1000))!=0:return False
        kernel.GetExitCodeProcess(info.process,ctypes.byref(code))
        return code.value==0
    finally:kernel.CloseHandle(info.process)


def current_sid():
    result=subprocess.run([system_tool('whoami.exe'),'/user','/fo','csv','/nh'],capture_output=True,check=True,timeout=15,
        creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    match=re.search(rb'S-1-(?:\d+-)+\d+',result.stdout)
    if not match:raise RuntimeError('Conta do Windows não identificada.')
    return match.group().decode('ascii')


def system_tool(name):
    return os.path.join(os.environ.get('SystemRoot','C:\\Windows'),'System32',name)


def repair(root,sid):
    """Executado elevado: dono e permissoes herdadas, sem afrouxar para outras contas."""
    root=valid_root(root)
    if not re.fullmatch(r'S-1-(?:\d+-)+\d+',sid):raise ValueError('Conta invalida.')
    flags=getattr(subprocess,'CREATE_NO_WINDOW',0)
    for folder in ('versions','runtime','env','environment','packages','installation.json'):
        target=root/folder
        if not target.exists() or target.is_symlink() or target.is_junction():continue
        # /L trata juncoes como o proprio objeto, sem seguir para fora da pasta.
        for arguments in (['/setowner','*'+sid,'/T','/C','/L','/Q'],['/reset','/T','/C','/L','/Q']):
            subprocess.run([system_tool('icacls.exe'),str(target),*arguments],capture_output=True,timeout=600,creationflags=flags)
    return 0
