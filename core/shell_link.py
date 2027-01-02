"""Atalhos do Windows pela interface COM, sem PowerShell nem dependencias.

Ate a 2.1.1 o atalho era criado por um comando PowerShell codificado. Isso
falha em maquinas com politica restrita e costuma alarmar antivirus.
"""
import ctypes
import os
from pathlib import Path
import uuid
from contextlib import contextmanager

CLSID_SHELL_LINK='{00021401-0000-0000-C000-000000000046}'
IID_SHELL_LINK_W='{000214F9-0000-0000-C000-000000000046}'
IID_PERSIST_FILE='{0000010B-0000-0000-C000-000000000046}'
IID_PROPERTY_STORE='{886D8EEB-8CF2-4446-8D02-CDBA1DBDCF99}'
APP_MODEL_FORMAT='{9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3}'
DESKTOP='{B4BFCC3A-DB2C-424C-B029-7FE99A87C641}'
PROGRAMS='{A77F5D77-2E2B-44C3-A6A2-ABA601054A51}'


class GUID(ctypes.Structure):
    _fields_=[('data',ctypes.c_ubyte*16)]

    def __init__(self,text):
        super().__init__();self.data[:]=uuid.UUID(text).bytes_le


class PropertyKey(ctypes.Structure):
    _fields_=[('format',GUID),('identifier',ctypes.c_uint32)]


class PropertyText(ctypes.Structure):
    _fields_=[('kind',ctypes.c_ushort),('reserved',ctypes.c_ushort*3),('value',ctypes.c_wchar_p),('padding',ctypes.c_void_p)]


def _method(pointer,index,*types):
    table=ctypes.cast(pointer,ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
    return ctypes.WINFUNCTYPE(ctypes.c_long,ctypes.c_void_p,*types)(table[index])


def _call(pointer,index,types=(),values=()):
    result=_method(pointer,index,*types)(pointer,*values)
    if result<0:raise OSError(f'Operacao do Windows recusada (0x{result&0xFFFFFFFF:08X}).')


def known_folder(identifier):
    """Endereco real da pasta, inclusive quando o OneDrive a redirecionou."""
    pointer=ctypes.c_wchar_p()
    shell=ctypes.windll.shell32
    shell.SHGetKnownFolderPath.argtypes=[ctypes.POINTER(GUID),ctypes.c_uint32,ctypes.c_void_p,ctypes.POINTER(ctypes.c_wchar_p)]
    if shell.SHGetKnownFolderPath(ctypes.byref(GUID(identifier)),0,None,ctypes.byref(pointer))!=0:
        raise OSError('Pasta do Windows nao localizada.')
    try:return Path(pointer.value)
    finally:ctypes.windll.ole32.CoTaskMemFree(pointer)


def como_administrador(path):
    """Marca o atalho com "Executar como administrador": o Windows pergunta uma vez, antes de tudo.
    E o mesmo bit que a caixa de Propriedades > Avancado liga. Devolve True se ficou marcado."""
    path=Path(path)
    try:data=bytearray(path.read_bytes())
    except OSError:return False
    if len(data)<76 or data[:4]!=b'L\x00\x00\x00':return False
    if data[0x15]&0x20:return True
    data[0x15]|=0x20
    try:path.write_bytes(data)
    except OSError:return False
    return True


@contextmanager
def _link_interfaces():
    if os.name!='nt':raise OSError('Atalhos exigem Windows.')
    ole=ctypes.windll.ole32
    initialized=ole.CoInitializeEx(None,2)>=0
    link=ctypes.c_void_p();file=ctypes.c_void_p()
    try:
        result=ole.CoCreateInstance(ctypes.byref(GUID(CLSID_SHELL_LINK)),None,1,ctypes.byref(GUID(IID_SHELL_LINK_W)),ctypes.byref(link))
        if result<0:raise OSError('O Windows nao criou o atalho.')
        _call(link,0,(ctypes.POINTER(GUID),ctypes.POINTER(ctypes.c_void_p)),(ctypes.byref(GUID(IID_PERSIST_FILE)),ctypes.byref(file)))
        yield link,file
    finally:
        for pointer in (file,link):
            if pointer:_method(pointer,2)(pointer)
        if initialized:ole.CoUninitialize()


def read_target(path):
    """Lê o destino gravado no atalho sem abri-lo."""
    with _link_interfaces() as (link,file):
        _call(file,5,(ctypes.c_wchar_p,ctypes.c_uint32),(str(path),0))
        buffer=ctypes.create_unicode_buffer(32768)
        _call(link,3,(ctypes.POINTER(ctypes.c_wchar),ctypes.c_int,ctypes.c_void_p,ctypes.c_uint32),
              (buffer,len(buffer),None,4))
        return Path(buffer.value) if buffer.value else None


def create(path,target,working_directory,icon=None,description='',app_id=None):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    with _link_interfaces() as (link,file):
        text=(ctypes.c_wchar_p,)
        _call(link,20,text,(str(target),))
        _call(link,9,text,(str(working_directory),))
        if description:_call(link,7,text,(description,))
        if icon:_call(link,17,(ctypes.c_wchar_p,ctypes.c_int),(str(icon),0))
        if app_id:_set_app_id(link,app_id)
        _call(file,6,(ctypes.c_wchar_p,ctypes.c_int),(str(path),1))
    return path


def _set_app_id(link,app_id):
    """Agrupa a janela e o atalho na barra de tarefas; opcional."""
    store=ctypes.c_void_p()
    try:
        _call(link,0,(ctypes.POINTER(GUID),ctypes.POINTER(ctypes.c_void_p)),(ctypes.byref(GUID(IID_PROPERTY_STORE)),ctypes.byref(store)))
        key=PropertyKey(GUID(APP_MODEL_FORMAT),5);value=PropertyText(31,(ctypes.c_ushort*3)(),app_id,None)
        _call(store,6,(ctypes.POINTER(PropertyKey),ctypes.POINTER(PropertyText)),(ctypes.byref(key),ctypes.byref(value)))
        _call(store,7)
    except OSError:pass
    finally:
        if store:_method(store,2)(store)
