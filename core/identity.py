"""Quem usa este Jarvis. Hoje existe um unico provedor: o perfil local.

A interface abaixo e o ponto de extensao para um provedor futuro (o Painel
Dief). Nenhum outro provedor e registrado, consultado ou anunciado nesta versao.
"""
from dataclasses import dataclass
import getpass
import hashlib
import os
from typing import Protocol


@dataclass(frozen=True)
class Identity:
    provider:str
    subject:str       # identificador opaco e estavel, nunca um e-mail
    display_name:str
    verified:bool=False


class IdentityProvider(Protocol):
    name:str
    def current(self)->Identity|None:...
    def sign_out(self)->None:...


class LocalIdentityProvider:
    """Perfil deste usuario do Windows; nao ha senha nem conta na nuvem."""
    name='local'

    def current(self):
        from memory.config_manager import get_user_name
        from core.local_data import ROOT
        account=os.environ.get('USERDOMAIN','')+'\\'+getpass.getuser()
        subject=hashlib.sha256((account.casefold()+'|'+str(ROOT).casefold()).encode()).hexdigest()[:24]
        return Identity(self.name,subject,get_user_name() or getpass.getuser(),True)

    def sign_out(self):raise NotImplementedError('O perfil local acompanha a conta do Windows.')


_provider:IdentityProvider=LocalIdentityProvider()


def current():return _provider.current()
