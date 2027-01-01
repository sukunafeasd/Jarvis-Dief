"""Uma falha num botao nao pode fechar o Jarvis inteiro.

O PyQt6 encerra o processo quando um tratador Python lanca uma excecao e nao ha
excepthook proprio. Aqui a falha vai para um arquivo local, a pessoa ve uma linha
em Atividade e o restante do painel continua.
"""
from datetime import datetime
from pathlib import Path
import sys
import threading
import traceback

LIMIT=512*1024
_seen={}
_lock=threading.Lock()


def _place(tb):
    frames=traceback.extract_tb(tb)
    return ' > '.join(f'{Path(f.filename).name}:{f.lineno} {f.name}' for f in frames[-6:]),(f'{Path(frames[-1].filename).name}:{frames[-1].lineno}' if frames else '')


def record(folder,kind,error,tb,notify=None):
    trail,where=_place(tb);key=(kind.__name__,where)
    with _lock:
        count=_seen[key]=_seen.get(key,0)+1
        if count>20:return            # um temporizador com defeito nao enche o disco
        try:
            path=Path(folder)/'falhas.log';path.parent.mkdir(parents=True,exist_ok=True)
            if path.exists() and path.stat().st_size>LIMIT:path.replace(path.with_suffix('.1.log'))
            # So tipo e local: a mensagem de uma excecao pode citar conteudo da pessoa.
            with path.open('a',encoding='utf-8') as stream:stream.write(f'{datetime.now().isoformat(timespec="seconds")} {kind.__name__} em {trail}\n')
        except OSError:pass
    if count==1 and notify:
        try:notify(f'SYS: Uma parte do painel falhou ({kind.__name__} em {where}). O restante continua; o registro ficou em falhas.log.')
        except Exception:pass


def install(folder,notify=None):
    def hook(kind,error,tb):
        if issubclass(kind,KeyboardInterrupt):return sys.__excepthook__(kind,error,tb)
        record(folder,kind,error,tb,notify)
        if sys.stderr:sys.__excepthook__(kind,error,tb)
    sys.excepthook=hook
    threading.excepthook=lambda args:args.exc_type is SystemExit or hook(args.exc_type,args.exc_value,args.exc_traceback)
