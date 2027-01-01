"""Ganchos: Discord, Slack, IFTTT, Make, Zapier, n8n ou qualquer endereco que recebe um aviso."""
import re
from core.servicos import pedir

TIPOS=(('discord',r'https://(?:ptb\.|canary\.)?discord(?:app)?\.com/api/webhooks/\d+/[\w-]+'),('slack',r'https://hooks\.slack\.com/(?:services|workflows|triggers)/\S+'),('ifttt',r'https://maker\.ifttt\.com/trigger/\S+'),('teams',r'https://\S+\.(?:webhook\.office\.com|logic\.azure\.com|powerplatform\.com)\S*'),('make',r'https://hook\.\w+\d*\.make\.com/\S+'),('zapier',r'https://hooks\.zapier\.com/hooks/\S+'))


def tipo(url):return next((kind for kind,sign in TIPOS if re.match(sign,url)),'outro')


def testar(dados):
    url=str(dados.get('url') or '').strip()
    if not re.match(r'https://[\w.-]+/',url) and not re.match(r'http://(?:localhost|127\.0\.0\.1|192\.168\.|10\.)',url):raise ValueError('O gancho precisa ser um endereço https.')
    kind=tipo(url)
    if kind=='discord':data=pedir('GET',url);return f"Discord, {data.get('name') or 'canal'}"
    _mandar(url,kind,'Jarvis conectado. Este é o teste da conexão.',{});return {'slack':'Slack','ifttt':'IFTTT','teams':'Teams','make':'Make','zapier':'Zapier'}.get(kind,url.split('/')[2])


def _mandar(url,kind,text,data):
    body={'discord':{'content':text[:1990]},'slack':{'text':text},'teams':{'text':text},'ifttt':{'value1':text,**{f'value{n}':value for n,value in enumerate(data.values(),2) if n<4}}}.get(kind,{'mensagem':text,'de':'Jarvis',**data});response=pedir('POST',url,body=body,cru=True)
    if response.status_code>=400:raise ValueError(f'O gancho respondeu {response.status_code}. Confira o endereço.')


def _todos():
    from core import conexoes
    return conexoes.varias('gancho')


def listar(p):return [{'nome':name,'tipo':tipo(data['url'])} for name,data in _todos().items()]


def mandar(p):
    from core.poder import plain
    rows=_todos();wanted=plain(p.get('nome'));found=next((name for name in rows if plain(name)==wanted),None) or next((name for name in rows if wanted and (wanted in plain(name) or wanted==tipo(rows[name]['url']))),None) or (next(iter(rows)) if len(rows)==1 else None)
    if not found:raise ValueError('Qual gancho? Tenho: '+', '.join(rows)+'.')
    extra=p.get('dados') if isinstance(p.get('dados'),dict) else {};_mandar(rows[found]['url'],tipo(rows[found]['url']),str(p.get('texto') or p.get('mensagem') or ''),extra);return {'entregue_em':found}


ACOES={'listar':(listar,'seus ganchos',False),'mandar':(mandar,'nome, texto',True)}
