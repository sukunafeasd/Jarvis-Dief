"""Onde o Jarvis esta em relacao ao trabalho: dentro do painel, no Astral, na frente ou nao."""
import json
import os
import time


def on_gui(player,run,seconds=5):
    """Executa na linha da interface e devolve o resultado, sem prender a conversa."""
    call=getattr(player,'on_gui',None)
    if not callable(call):raise ValueError('A interface não está disponível.')
    return call(run,seconds)


def spectro(player):return getattr(getattr(player,'_win',None),'_spectro_controller',None)


def astral(player):
    control=spectro(player);return bool(control and control.active)


def enter(player,seconds=9):
    """Sai da janela para o modo Astral e espera ficar pronto."""
    if astral(player) and spectro(player).ready:return False
    result=player.control_interface('spectro','enter','{}')
    if not result.get('ok'):raise ValueError(result.get('error') or 'Não consegui sair da frente.')
    until=time.monotonic()+seconds
    while time.monotonic()<until:
        control=spectro(player)
        if control and control.ready:time.sleep(.15);return True
        time.sleep(.1)
    raise ValueError('O modo Astral não carregou a tempo. Minimize o painel e tente de novo.')


CAMADAS=('DIEF JARVIS - Tela','DIEF JARVIS - Marcas')   # deixam o clique passar: nao contam como estar na frente


def _own_at(point):
    import ctypes
    from ctypes import wintypes
    user=ctypes.windll.user32;user.WindowFromPoint.argtypes=[wintypes.POINT];user.WindowFromPoint.restype=wintypes.HWND;user.GetAncestor.restype=wintypes.HWND;handle=user.WindowFromPoint(wintypes.POINT(*map(int,point)))
    if not handle:return False
    pid=wintypes.DWORD();user.GetWindowThreadProcessId(wintypes.HWND(handle),ctypes.byref(pid))
    if pid.value!=os.getpid():return False
    top=user.GetAncestor(wintypes.HWND(handle),2) or handle;title=ctypes.create_unicode_buffer(80);user.GetWindowTextW(wintypes.HWND(top),title,80);return title.value not in CAMADAS


def clear(player,point,exigir=True):
    """Garante que nada do Jarvis cobre o ponto. Conta se precisou se mexer.

    `exigir`: para clicar o caminho precisa estar livre; para marcar, a marca fica por cima.
    """
    if os.name!='nt' or player is None or not _own_at(point):return ''
    if not astral(player):enter(player);moved='Saí da frente: estou no modo Astral agora.'
    else:moved=''
    if _own_at(point):
        player.control_interface('spectro','position',json.dumps({'anchor':'opposite'}));time.sleep(.45);moved=moved or 'Mudei de lado para não cobrir.'
    if exigir and _own_at(point):raise ValueError('Ainda estou cobrindo esse ponto. Peça para eu ir para outro canto.')
    return moved
