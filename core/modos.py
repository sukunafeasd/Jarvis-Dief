"""Modos que mudam varias coisas e devolvem tudo ao sair, mesmo que o Jarvis tenha sido fechado no meio."""
import json
import os
import re
import subprocess
import threading
import time
from core import ajustes,local_data

WINDOWS=os.name=='nt';ALTO='8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c'
_lock=threading.RLock()


def _path():return local_data.data_file('modo.json')


def atual():
    try:value=json.loads(_path().read_text(encoding='utf-8'));return value if value.get('nome') else None
    except (OSError,ValueError,AttributeError):return None


def _powercfg(*args):return subprocess.run(['powercfg',*args],capture_output=True,text=True,timeout=8,creationflags=0x08000000 if WINDOWS else 0).stdout


def energia(plan=None):
    """Le o plano em uso ou troca e confere."""
    if not WINDOWS:return ''
    try:
        if plan:
            _powercfg('/setactive',plan)
            if plan not in _powercfg('/getactivescheme') and plan==ALTO:
                # Notebook novo esconde o plano de desempenho; ele volta com uma copia.
                made=re.search(r'[0-9a-f-]{36}',_powercfg('/duplicatescheme',ALTO))
                if made:_powercfg('/setactive',made[0])
        found=re.search(r'[0-9a-f-]{36}',_powercfg('/getactivescheme'));return found[0] if found else ''
    except (OSError,subprocess.SubprocessError):return ''


def entrar(nome,mudancas,minutos=0,plano=False,microfone=None,ate=0,player=None):
    """Aplica e guarda como estava. Entrar em outro modo sai do anterior primeiro."""
    with _lock:
        if atual():sair(player)
        before={key:ajustes.valor(key) for key in mudancas};state={'nome':nome,'antes':before,'ate':ate or (time.time()+minutos*60 if minutos else 0),'plano':energia() if plano else '','mudo':microfone is False}
        local_data.atomic_write(_path(),json.dumps(state).encode());ajustes.mudar(**mudancas);out={'modo':nome}
        if plano:now=energia(ALTO);out['energia']='no máximo' if now and now!=state['plano'] or now==ALTO else 'o Windows não trocou o plano de energia'
        if microfone is False and player is not None:player.control_interface('setting','off','microphone')
        return out


def sair(player=None):
    with _lock:
        state=atual()
        if not state:return None
        ajustes.mudar(**{key:value for key,value in state['antes'].items() if key in ajustes.AJUSTES})
        if state.get('plano'):energia(state['plano'])
        if state.get('mudo') and player is not None:player.control_interface('setting','on','microphone')
        _path().unlink(missing_ok=True);return state['nome']


def venceu():
    """O tempo do modo acabou?"""
    state=atual();return bool(state and state.get('ate') and time.time()>=state['ate'])
