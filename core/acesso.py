"""Trava unica do Jarvis: sem uma conta do Painel conectada, nada funciona.

A interface, a conversa, as ferramentas e o acesso pelo celular perguntam aqui.
"""
import os
import sys
import threading

MENSAGEM='Entre com a sua conta do Painel Dief para usar o Jarvis.'
_aberto=threading.Event()
_ouvintes=[]
# Testes automatizados abrem a trava; uma instalacao nunca.
if not os.environ.get('DIEF_MANAGED_ROOT') and ('pytest' in sys.modules or os.environ.get('QT_QPA_PLATFORM')=='offscreen'):_aberto.set()


def liberado():return _aberto.is_set()


def ao_mudar(ouvinte):_ouvintes.append(ouvinte)


def _mudar(valor):
    if valor==_aberto.is_set():return
    (_aberto.set if valor else _aberto.clear)()
    for ouvinte in list(_ouvintes):
        try:ouvinte(valor)
        except Exception as error:print('[Acesso] aviso nao entregue: '+type(error).__name__)


def liberar():_mudar(True)
def trancar():_mudar(False)
