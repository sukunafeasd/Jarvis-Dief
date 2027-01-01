"""Ctrl+Alt+J, de qualquer programa: chama o Jarvis, alterna entre o painel e o Astral."""
import os
from PyQt6.QtCore import QAbstractNativeEventFilter,QTimer
from PyQt6.QtGui import QGuiApplication


class TeclaGlobal(QAbstractNativeEventFilter):
    ID=0x4D54
    NOME='Ctrl+Alt+J'

    def __init__(self,window,run):super().__init__();self.window=window;self.run=run;self.on=False

    def start(self):
        if os.name!='nt' or self.on or os.environ.get('QT_QPA_PLATFORM')=='offscreen':return False
        import ctypes
        from ctypes import wintypes
        api=ctypes.WinDLL('user32',use_last_error=True);api.RegisterHotKey.argtypes=[wintypes.HWND,ctypes.c_int,wintypes.UINT,wintypes.UINT];api.RegisterHotKey.restype=wintypes.BOOL
        # Sem janela: o aviso chega a linha principal mesmo com o painel escondido.
        self.on=bool(api.RegisterHotKey(None,self.ID,0x4003,0x4A))
        if self.on:QGuiApplication.instance().installNativeEventFilter(self)
        return self.on

    def nativeEventFilter(self,kind,message):
        from ctypes import wintypes
        msg=wintypes.MSG.from_address(int(message))
        if msg.message==0x0312 and msg.wParam==self.ID:QTimer.singleShot(0,self.run);return True,0
        return False,0

    def stop(self):
        if not self.on:return
        import ctypes
        ctypes.windll.user32.UnregisterHotKey(None,self.ID);QGuiApplication.instance().removeNativeEventFilter(self);self.on=False
