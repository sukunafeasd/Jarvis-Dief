"""Ate onde o Jarvis age sozinho neste computador.

A pessoa deu controle total: pedido dela, por voz ou texto, roda direto. Restam tres
freios, que nao atrapalham o uso normal:

1. ordem que nao veio dela: se neste turno ele leu site, e-mail, mensagem ou documento,
   comando e exclusao pedem um "sim" falado, porque o texto lido pode ter pedido aquilo;
2. pedido pelo celular ou pela rede continua com confirmacao na tela;
3. o que destroi o Windows ou apaga um disco inteiro pede um "sim" falado, sempre.
"""
import re
import threading
import time
import unicodedata
from contextlib import contextmanager
from contextvars import ContextVar

EXTERNAL=frozenset(('navegar','mensagens','web_search','deep_research','browser_control','structured_browser','playwright_mcp','gmail_control','outlook_service','whatsapp_web','document_reader','file_processor','google_drive','google_calendar','notion_service','markitdown','news_briefing','youtube_video','github_mcp','context7','mcp_bridge'))
YES=re.compile(r'^(?:sim|pode|pode sim|pode fazer|pode mandar|confirmo|confirmado|autorizo|autorizado|isso|isso mesmo|claro|com certeza|certeza|vai|manda|manda ver|faz|faca|faz isso|ok|beleza|positivo|afirmativo|bora|uhum|aham)\b(?!.*\b(?:nao|para|cancela|espera)\b)')
_state={'text':'','serial':0,'remote':False,'external':'','asked':None}
_longe={'text':'','serial':0,'remote':True,'external':'','asked':None}
_caso=ContextVar('pedido',default=_state)   # de quem e o pedido que este trabalho atende
_lock=threading.RLock()


def plain(text):
    text=unicodedata.normalize('NFD',str(text or '').lower());return ' '.join(''.join(c if c.isalnum() else ' ' for c in text if unicodedata.category(c)!='Mn').split())


def total():
    from memory.config_manager import load_api_keys
    return load_api_keys().get('controle_total',True) is not False


# O que cada acao perigosa precisa ter ouvido da pessoa para dispensar a pergunta.
VERBOS={'apagar':'apagar isso','instalar':'instalar ou remover esse programa','encerrar':'encerrar esse programa','comando':'executar esse comando','enviar':'enviar ou publicar isso'}
_PEDIU={'enviar':r'\b(?:mand|envi|respond|public|post[ae]|coment|curt|segu|sig[ao]|avis|diz|dig[ao]|fal[ae]|escrev|confirm|cri[ae]|marc|agend|anot|adicion|coloc|bot[ae]|conclu|termin|lig[ae]|deslig|apag|acend|grav|transmit|abr|aceit|salv)','apagar':r'\b(?:apag|exclu|delet|remov|limp|tir[ae]|esvazi|joga)','instalar':r'\b(?:instal|desinstal|baix|remov|atualiz)','encerrar':r'\b(?:encerr|fech|mat[ae]|finaliz|derrub|par[ae])',
    'comando':r'\b(?:rod[ae]|execut|comando|script|powershell|instal|configur|consert|arrum|corrig|resolv|ativ[ae]|desativ|habilit|desabilit|limp[ae]|otimiz|repar|reinici|deslig|organiz|cri[ae])'}


def kind(tool,args):
    """Que tipo de acao perigosa e esta, ou None."""
    action=str((args or {}).get('acao') or '')
    if tool=='arquivos' and action in ('apagar','apagar_de_vez'):return 'apagar'
    if tool=='programas' and action in ('instalar','desinstalar','atualizar'):return 'instalar'
    if tool=='programas' and action=='encerrar':return 'encerrar'
    if tool=='comando':
        from core.powershell_service import reads_only
        return None if reads_only(str((args or {}).get('script') or '')) else 'comando'
    return None


def wanted(text,name):
    """A propria pessoa pediu este tipo de acao?"""
    return bool(re.search(_PEDIU[name],plain(text)))


def heard(text,remote=False):
    """A pessoa falou: comeca um turno novo."""
    with _lock:_state.update(text=str(text or ''),serial=_state['serial']+1,remote=bool(remote),external='')


@contextmanager
def remoto(text):
    """Um pedido que chega de longe, com estado so dele: nem a conversa daqui vira remota,
    nem uma fala dita na sala libera o que veio do telefone."""
    _longe['serial']+=1;_longe.update(text=str(text or ''),remote=True,external='');token=_caso.set(_longe)
    try:yield _longe
    finally:_caso.reset(token)


def read_outside(tool,force=False):
    if force or tool in EXTERNAL:
        with _lock:_caso.get()['external']=tool


def texto():
    """O que a pessoa acabou de dizer."""
    with _lock:return _caso.get()['text']


def turno():
    with _lock:return _caso.get()['serial']


def is_remote():
    with _lock:return _caso.get()['remote']


def livre():
    """Pedido da propria pessoa, aqui, com controle total e sem texto de fora no meio."""
    with _lock:return total() and not _caso.get()['remote'] and not _caso.get()['external']


class Confirm(Exception):
    """Falta um sim da pessoa; `str` e a pergunta que ele deve fazer."""


def agreed(key):
    """A resposta mais recente da pessoa, depois da pergunta, foi um sim?"""
    with _lock:
        asked=_caso.get()['asked']
        return bool(asked and asked['key']==key and _caso.get()['serial']>asked['serial'] and time.monotonic()-asked['at']<180 and YES.match(plain(_caso.get()['text'])))


def ask(key,question):
    with _lock:_caso.get()['asked']={'key':key,'serial':_caso.get()['serial'],'at':time.monotonic()}
    raise Confirm(question)


DESTROY=re.compile(r'''(?ix)
    \b(?:format-volume|clear-disk|initialize-disk|remove-partition|diskpart|cipher\s+/w|bootrec|bcdedit|sysprep|reset-computermachinepassword)\b
    |(?<![\w-])format(?:\.com)?\s+[a-z]:
    |\bvssadmin\s+delete\b|\bwbadmin\s+delete\b
    |\bremove-(?:item|localuser)\b[^\n;|]*(?:["'\s](?:[a-z]:\\?|\\)["'\s*]|[a-z]:\\(?:windows|program\ files|programdata|users)\\?["'\s*]|\$env:(?:systemroot|windir|systemdrive|userprofile|programfiles)\\?["'\s*]*(?:-|$|;|\n))
    |\b(?:rd|rmdir|del|erase)\b[^\n;|]*\s["']?[a-z]:\\(?:windows|program\ files|users)?\\?["']?(?:\s|$)
    |\breg(?:\.exe)?\s+delete\s+["']?hk(?:lm|ey_local_machine)\\(?:system|sam|security|software)["']?(?:\s|$)
    |\bset-mppreference\b[^\n]*-disable|\buninstall-windowsfeature\b|\bdisable-computerrestore\b
''')
CORE_PATHS=('windows','program files','program files (x86)','programdata','system volume information','recovery','boot')


def destroys(script):return bool(DESTROY.search(str(script or '')))


def core_path(path):
    """Raiz de disco, pasta do sistema ou a pasta inteira do usuario."""
    from pathlib import Path
    path=Path(path);parts=[part.lower() for part in path.parts]
    if len(parts)<=1 or path==Path.home() or path in Path.home().parents:return True
    return len(parts)<=2 and parts[1].strip('\\') in CORE_PATHS or len(parts)>=2 and parts[1]=='windows'


def check(key,what,danger=False):
    """Libera a acao ou explica qual sim esta faltando."""
    with _lock:external,remote=_caso.get()['external'],_caso.get()['remote']
    if agreed(key):
        with _lock:_caso.get()['asked']=None
        return
    if danger:ask(key,f'Isso não tem volta: {what}. Quer mesmo que eu faça?')
    name={'apagar':'apagar','install':'instalar','uninstall':'instalar','upgrade':'instalar','encerrar':'encerrar','comando':'comando','enviar':'enviar'}.get(key.partition(':')[0])
    from core import ajustes
    if name in ('apagar','instalar') and ajustes.valor(name)=='sempre':ask(key,f'{what[:1].upper()+what[1:]}. Posso fazer?')
    if external and not (name and wanted(_caso.get()['text'],name)):ask(key,f'Li conteúdo de fora neste pedido, então confirmo com você antes: {what}. Posso?')
    if remote or not total():ask(key,f'{what[:1].upper()+what[1:]}. Posso fazer?')
