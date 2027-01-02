"""Arrastar arquivos para o Jarvis com ele como administrador.

O Windows nao deixa um programa comum (o Explorer) soltar nada, pelo caminho moderno, sobre um
programa elevado. O caminho antigo continua valendo, desde que a janela diga que aceita.
"""
import ctypes
import os
from pathlib import Path
from PyQt6.QtCore import QAbstractNativeEventFilter,QTimer
from PyQt6.QtGui import QGuiApplication

SOLTOU=0x0233


def arquivos(handle):
    """Os caminhos que vieram no arrasto."""
    from ctypes import wintypes
    shell=ctypes.WinDLL('shell32');shell.DragQueryFileW.argtypes=(ctypes.c_void_p,wintypes.UINT,wintypes.LPWSTR,wintypes.UINT);shell.DragFinish.argtypes=(ctypes.c_void_p,);out=[]
    try:
        for index in range(min(20,shell.DragQueryFileW(handle,0xFFFFFFFF,None,0))):
            size=shell.DragQueryFileW(handle,index,None,0)+1;text=ctypes.create_unicode_buffer(size);shell.DragQueryFileW(handle,index,text,size);out.append(text.value)
    finally:shell.DragFinish(handle)
    return out


class Soltar(QAbstractNativeEventFilter):
    def __init__(self,window,entregar):
        super().__init__();self.window=window;self.entregar=entregar;self.pronto=False

    def ligar(self):
        """Chamar com a janela na tela. Repetir nao faz mal: a janela pode ter sido recriada."""
        from ctypes import wintypes
        from core.sem_admin import elevado
        if os.name!='nt' or not elevado():return False
        try:
            user,shell,ole=ctypes.WinDLL('user32'),ctypes.WinDLL('shell32'),ctypes.WinDLL('ole32');handle=wintypes.HWND(int(self.window.winId()));ole.RevokeDragDrop.argtypes=(wintypes.HWND,);ole.RevokeDragDrop(handle)
            user.ChangeWindowMessageFilterEx.argtypes=(wintypes.HWND,wintypes.UINT,wintypes.DWORD,ctypes.c_void_p)
            for message in (SOLTOU,0x004A,0x0049):user.ChangeWindowMessageFilterEx(handle,message,1,None)
            shell.DragAcceptFiles.argtypes=(wintypes.HWND,wintypes.BOOL);shell.DragAcceptFiles(handle,True)
        except (OSError,AttributeError):return False
        if not self.pronto:self.pronto=True;QGuiApplication.instance().installNativeEventFilter(self)
        return True

    def nativeEventFilter(self,kind,message):
        if bytes(kind)!=b'windows_generic_MSG':return False,0
        from ctypes import wintypes
        event=wintypes.MSG.from_address(int(message))
        if event.message!=SOLTOU:return False,0
        paths=[path for path in arquivos(event.wParam) if Path(path).exists()]
        if paths:QTimer.singleShot(0,lambda:self.entregar(paths))
        return True,0


def entregar(window,paths):
    """No terminal aberto, vira anexo dele; em qualquer outro lugar, o arquivo da conversa."""
    from PyQt6.QtGui import QCursor
    first=next((path for path in paths if Path(path).is_file()),None)
    if first is None:return False
    terminal=getattr(window,'_terminal',None)
    if terminal is not None and terminal.isVisible() and terminal.rect().contains(terminal.mapFromGlobal(QCursor.pos())):terminal.attached.emit(first);return True
    window._drop_zone._set_file(first);return True
