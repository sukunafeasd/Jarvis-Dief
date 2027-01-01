"""A caixa de e-mail da pessoa, por onde ela tiver ligado: senha de app ou Google com um clique."""
import re
from core import correio
from core.correio import Falta,PASSOS,SENHA_DE_APP,sem_citacao


def _google():
    from core import google_web
    return google_web if google_web.ligado() else None


def dados():
    """Ha caixa ligada? A senha de app vem antes, porque faz tudo sem abrir pagina."""
    return correio.dados() or ({'google':True} if _google() else None)


def _por(identifier=''):
    if str(identifier).startswith('web:'):
        web=_google()
        if not web:raise Falta('O Google foi desligado. Ligue de novo em Conexões.')
        return web
    return None if correio.dados() else _google()


def listar(said='',limit=10):
    web=_por()
    if not web:return correio.listar(said,limit)
    return web.procurar(said,limit) if said else web.novas(limit)


def ler(identifier):web=_por(identifier);return web.ler(identifier) if web else correio.ler(identifier)


def marcar(identifier,how='lida'):
    web=_por(identifier)
    # No Gmail, abrir a conversa ja marca como lida.
    return how=='lida' and bool(web.ler(identifier)) if web else correio.marcar(identifier,how)


def tirar(identifier,trash=False):web=_por(identifier);return web.tirar(identifier,trash) if web else correio.tirar(identifier,trash)


def responder(identifier,text,files=()):
    web=_por(identifier)
    if web and files:raise ValueError('Para responder com anexo, ligue o e-mail pela senha de app em Conexões.')
    return web.responder(identifier,text) if web else correio.responder(identifier,text,files)


def enviar(to,subject,text,files=()):
    web=_por()
    if web and files:raise ValueError('Para mandar anexo, ligue o e-mail pela senha de app em Conexões.')
    return web.enviar(to,subject,text) if web else correio.enviar(to,subject,text,files)


def endereco():
    """A conta em uso, para mostrar."""
    from core import conexoes
    return correio.status()['email'] or (conexoes.estado('google').get('conta') if _google() else '')
