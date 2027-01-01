"""Bibliotecas grandes, carregadas so quando uma funcao precisa delas.

A abertura fica mais rapida e nao depende de componentes que ainda estao sendo
preparados em segundo plano.
"""
import importlib
import importlib.util
import threading

_lock=threading.RLock()


def available(name):
    try:return importlib.util.find_spec(name) is not None
    except (ImportError,ValueError):return False


def load(name):
    with _lock:
        try:return importlib.import_module(name)
        except ModuleNotFoundError:
            # O pacote pode ter chegado depois da abertura.
            importlib.invalidate_caches();return importlib.import_module(name)


class Later:
    """Se comporta como o modulo; a importacao acontece no primeiro uso."""
    def __init__(self,name):object.__setattr__(self,'_name',name)
    def __getattr__(self,attribute):
        if attribute.startswith('__'):raise AttributeError(attribute)
        return getattr(load(self._name),attribute)
    def __bool__(self):return available(self._name)
    def __repr__(self):return '<depois '+self._name+'>'
