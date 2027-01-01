"""Credenciais de provedores protegidas pelo usuario do Windows."""
import json
import base64
import threading
from pathlib import Path

LEGACY_ROOT=Path(__file__).resolve().parents[1]/'config'
from core.local_data import ROOT as DATA_ROOT,atomic_write,ALLOW_LEGACY
ROOT=DATA_ROOT/'secrets'
DEFAULT_ROOT=ROOT
LOCK=threading.RLock()


def read(name):
    path=ROOT/('token_'+name+'.bin')
    with LOCK:
        if ALLOW_LEGACY and ROOT==DEFAULT_ROOT and not path.exists():
            # Instalacoes ate 2.1.1 ligavam config/ a data/config por juncao.
            path=next((found for found in (DATA_ROOT/'config'/path.name,LEGACY_ROOT/path.name) if found.exists()),path)
        if not path.exists():return {}
        from core.cofre import unseal
        data=path.read_bytes()
        if data.startswith(b'DPAPI1\n'):data=base64.b64decode(data.split(b'\n',1)[1].strip(),validate=True)
        return json.loads(unseal(data))


def write(name,value):
    from core.cofre import seal
    with LOCK:
        path=ROOT/('token_'+name+'.bin')
        atomic_write(path,seal(json.dumps(value).encode(),'Dief Jarvis '+name))


def remove(name):
    with LOCK:
        # A tombstone prevents an old pending authorization reappearing from the legacy directory.
        write(name,{})
