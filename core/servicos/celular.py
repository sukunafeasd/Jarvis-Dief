"""Avisos no celular pelo ntfy: sem conta, so ler o QR uma vez."""
import secrets
from core.servicos import chave,pedir

API='https://ntfy.sh'


def novo():return {'topico':'jarvis-'+secrets.token_urlsafe(16).replace('_','x').replace('-','y')}
def link(dados):return f"{API}/{dados['topico']}"


def _mandar(dados,title,text,priority=3,click=''):
    return pedir('POST',API,body={'topic':dados['topico'],'title':title[:120],'message':text[:3500],'priority':priority,**({'click':click} if click.startswith('https://') else {})})


def testar(dados):_mandar(dados,'Jarvis','Pronto! Os avisos do seu Jarvis chegam aqui.');return 'seu celular'
def mandar(p):return {'entregue':bool(_mandar(chave('celular'),p.get('titulo') or 'Jarvis',str(p['texto']),5 if p.get('urgente') else 3,str(p.get('link') or '')).get('id'))}


def avisar(title,text,urgent=False):
    """Usado por lembretes, tarefas longas e mensagens; silencioso quando nao ha celular ligado."""
    from core import conexoes
    if not conexoes.ligada('celular'):return False
    try:return mandar({'titulo':title,'texto':text,'urgente':urgent})['entregue']
    except (ValueError,KeyError) as error:print('[Celular] aviso:',str(error)[:80]);return False


ACOES={'mandar':(mandar,'texto, titulo?, link?, urgente? · manda um aviso para o celular',True)}
