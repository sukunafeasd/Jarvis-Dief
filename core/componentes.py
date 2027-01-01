"""Estado dos componentes: o Jarvis abre com o essencial e recebe o restante depois.

O inicializador escreve; o aplicativo so le. O arquivo mora dentro do proprio
ambiente Python, entao acompanha a versao certa.
"""
import json
from pathlib import Path
import sys
import time

FILE='componentes.json'


def write(folder,state,done=0,total=0):
    path=Path(folder)/FILE;temporary=path.with_suffix('.tmp')
    try:
        temporary.write_text(json.dumps({'estado':state,'feito':int(done),'total':int(total),'quando':time.time()}),encoding='utf-8');temporary.replace(path)
    except OSError:temporary.unlink(missing_ok=True)


def read(folder=None):
    """{'estado': 'completo' | 'essencial' | 'preparando' | 'falhou', 'feito', 'total'}"""
    try:
        value=json.loads((Path(folder or sys.prefix)/FILE).read_text(encoding='utf-8'))
        if value.get('estado') in ('completo','essencial','preparando','falhou'):return value
    except (OSError,ValueError,AttributeError):pass
    return {'estado':'completo','feito':0,'total':0}


def complete(folder=None):return read(folder)['estado']=='completo'


def message(folder=None):
    """Explicacao para a pessoa quando uma funcao precisa do que ainda nao chegou."""
    value=read(folder)
    if value['estado']=='completo':return ''
    if value['estado']=='falhou':return 'Um componente desta função não terminou de baixar. Confira a internet e reabra o Jarvis; ele continua de onde parou.'
    share=f" ({value['feito']*100//value['total']}%)" if value.get('total') else ''
    return 'Esta função usa um componente que ainda está sendo preparado'+share+'. O resto já funciona; tente de novo em instantes.'


def missing(name):
    """Texto unico para uma biblioteca que nao abriu, sem mandar ninguem usar o pip."""
    return message() or 'Falta um componente desta função ('+name+'). Feche o Jarvis, abra o instalador e escolha Reparar.'
