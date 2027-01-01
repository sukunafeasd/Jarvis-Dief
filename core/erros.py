"""Os ultimos problemas do proprio Jarvis, em linguagem de gente, so nesta sessao."""
from collections import deque
import re
import threading
import time

_lista=deque(maxlen=40)
_lock=threading.Lock()


def anotar(source,text):
    text=' '.join(str(text or '').split())[:260]
    if not text:return
    text=re.sub(r'(?:sk-[\w-]{12,}|AIza[\w-]{16,}|eyJ[\w-]{10,}\.[\w.-]+)','[credencial]',text)
    with _lock:
        if _lista and _lista[-1]['texto']==text and _lista[-1]['onde']==source:_lista[-1].update(em=time.time(),vezes=_lista[-1]['vezes']+1);return
        _lista.append({'onde':str(source)[:60],'texto':text,'em':time.time(),'vezes':1})


def ultimos(count=8):
    with _lock:rows=[dict(item) for item in _lista][-count:]
    return [{'quando':time.strftime('%H:%M',time.localtime(item['em'])),'onde':item['onde'],'problema':item['texto'],**({'vezes':item['vezes']} if item['vezes']>1 else {})} for item in reversed(rows)]


def limpar():
    with _lock:_lista.clear()
