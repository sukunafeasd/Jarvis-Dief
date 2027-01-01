"""Voz Fish ja pronta na primeira abertura.

A chave vem em um arquivo ao lado do instalador (voz-padrao.json), nunca dentro
do EXE nem do codigo. O instalador a guarda no cofre do Windows e o Jarvis passa
a usar. Se a pessoa trocar ou remover a chave depois, a escolha dela vale.
"""
import json
from pathlib import Path
import re

FILE='voz-padrao.json'
VAULT='secrets/voz_padrao.bin'
KEY=re.compile(r'[A-Za-z0-9_.-]{16,200}')


def collect(folder,data_root):
    """Instalador: leva a chave do arquivo vizinho para o cofre. True quando guardou."""
    from core import cofre
    source=Path(folder)/FILE
    try:
        if not source.is_file() or source.stat().st_size>4096:return False
        value=json.loads(source.read_text(encoding='utf-8-sig')).get('fish_audio')
        if not isinstance(value,str) or not KEY.fullmatch(value.strip()):return False
        cofre.write(Path(data_root)/VAULT,json.dumps({'token':value.strip()}).encode('utf-8'));return True
    except (OSError,ValueError,AttributeError):return False


def adopt():
    """Aplicativo: usa a voz recebida nesta conta, uma unica vez."""
    from core import cofre,integration_tokens
    from core.local_data import BASE
    from memory.config_manager import load_api_keys,mutate_config
    vault=BASE/VAULT
    try:
        if not vault.is_file() or load_api_keys().get('voz_padrao_aplicada') is True:return False
        value=json.loads(cofre.read(vault))
        if not KEY.fullmatch(str(value.get('token') or '')):return False
        fresh=not integration_tokens.read('fish_audio').get('token')
        if fresh:integration_tokens.write('fish_audio',{'token':value['token']})
        mutate_config(lambda data:data.update(voz_padrao_aplicada=True,**({'speech_provider':'fish_audio'} if fresh else {})));return fresh
    except (OSError,ValueError,KeyError) as error:print('[Voz] voz padrao nao aplicada: '+type(error).__name__);return False
