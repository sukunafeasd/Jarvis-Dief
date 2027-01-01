"""Modo grafico leve: o Jarvis inteiro sem WebEngine nem WebGL.

Um driver de video com defeito derruba o processo antes de qualquer tratamento
em Python. O inicializador percebe a queda e oferece abrir neste modo; a pessoa
tambem pode escolhe-lo em Configuracoes > Sistema.
"""
import os


def forced():return os.environ.get('DIEF_SAFE_GRAPHICS')=='1'


def _read():
    if forced():return True
    try:
        from memory.config_manager import load_api_keys
        return load_api_keys().get('graphics_mode')=='light'
    except Exception:return False


_active=None


def light():
    """Decidido uma vez por execucao: trocar o motor grafico exige reabrir."""
    global _active
    if _active is None:_active=_read()
    return _active


def require_full():
    if light():raise ImportError('Modo gráfico leve ativo: a cena 3D está desligada.')
