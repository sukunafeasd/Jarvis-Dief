"""Protecao de segredos pelo usuario do Windows (DPAPI), sem pacotes externos.

Serve ao aplicativo e ao instalador. Fora do Windows, usado so em ensaio, o
arquivo fica legivel apenas pelo proprio usuario.
"""
import ctypes
import os


def _call(name,data,label):
    from ctypes import wintypes
    class Blob(ctypes.Structure):_fields_=[('size',wintypes.DWORD),('data',ctypes.POINTER(ctypes.c_char))]
    crypt=ctypes.WinDLL('crypt32',use_last_error=True);kernel=ctypes.WinDLL('kernel32');kernel.LocalFree.argtypes=(ctypes.c_void_p,)
    source=ctypes.create_string_buffer(data,len(data));given,result=Blob(len(data),ctypes.cast(source,ctypes.POINTER(ctypes.c_char))),Blob()
    if not getattr(crypt,name)(ctypes.byref(given),label,None,None,None,1,ctypes.byref(result)):raise ctypes.WinError(ctypes.get_last_error())
    try:return ctypes.string_at(result.data,result.size)
    finally:kernel.LocalFree(ctypes.cast(result.data,ctypes.c_void_p))


def seal(data,label='Dief Jarvis'):return _call('CryptProtectData',data,label) if os.name=='nt' else data
def unseal(data):return _call('CryptUnprotectData',data,None) if os.name=='nt' else data


def write(path,data):
    from core.local_data import atomic_write
    path.parent.mkdir(parents=True,exist_ok=True);atomic_write(path,seal(data))
    if os.name!='nt':path.chmod(0o600)


def read(path):return unseal(path.read_bytes())
