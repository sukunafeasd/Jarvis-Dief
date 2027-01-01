"""O que esta no Painel agora: conta, mascote, avisos, conversas, jogos e versao do EXE.

Tudo sai da sessao que a pessoa ja abriu, com leituras comuns do site. Nada marca como
lido, resgata premio ou muda a conta. As conversas privadas so sao abertas a pedido, e
so uma mensagem que a pessoa mandou enviar e escrita.
"""
import json
import threading
import time
import unicodedata
import uuid
from datetime import datetime,timezone
from functools import lru_cache
from pathlib import Path
from core.conta_painel import account
from core.painel_api import Blocked,Offline,PanelClient,PanelError,SessionEnded

CAMINHO=Path(__file__).with_name('painel_saber.json')
DIAS=45
_client=PanelClient();_cache={};_lock=threading.Lock()


def plain(text):return ' '.join(''.join(c if c.isalnum() else ' ' for c in unicodedata.normalize('NFKD',str(text or '').casefold()) if not unicodedata.combining(c)).split())


@lru_cache(1)
def saber():return json.loads(CAMINHO.read_text(encoding='utf-8'))


def ler(path,fresh=DIAS):
    """GET pela sessao da pessoa, guardado so na memoria por alguns segundos."""
    person=account()
    if not person.connected:raise ValueError('A conta do Painel não está conectada. Entre de novo em Configurações, Perfil.')
    key=(person.identifier,path)
    with _lock:kept=_cache.get(key)
    if kept and time.monotonic()-kept[0]<fresh:return kept[1]
    try:data=_client.call('GET',path,person.token)[0]
    except SessionEnded:raise ValueError('A sessão do Painel terminou. Reconecte a conta em Configurações, Perfil.') from None
    except Blocked as error:raise ValueError(f'Sua conta não tem acesso a essa parte do Painel: {error}') from None
    except Offline:
        if kept:return kept[1]
        raise ValueError('Não consegui falar com o site do Painel agora. Confira a internet.') from None
    except PanelError as error:raise ValueError(str(error)) from None
    with _lock:
        for old in [item for item in _cache if item[0]!=person.identifier]:_cache.pop(old)
        _cache[key]=(time.monotonic(),data)
    return data


def quando(stamp):
    """'ha 5 minutos', no fuso do computador."""
    try:moment=datetime.fromisoformat(str(stamp).replace('Z','+00:00'))
    except ValueError:return ''
    if moment.tzinfo is None:moment=moment.replace(tzinfo=timezone.utc)
    seconds=(datetime.now(timezone.utc)-moment).total_seconds()
    if seconds<-60:return moment.astimezone().strftime('%d/%m às %H:%M')
    if seconds<60:return 'agora'
    if seconds<3600:return f'há {int(seconds//60)} min'
    if seconds<86400:return f'há {int(seconds//3600)} h'
    return moment.astimezone().strftime('%d/%m às %H:%M')


def _text(value,size=400):return ' '.join(str(value or '').split())[:size]


def forma(companion):
    body=str(((companion or {}).get('loadout') or {}).get('body') or '');return body.removeprefix('body_form_') if body.startswith('body_form_') else 'original'


_HUMOR={'sereno':'sereno','curioso':'curioso','animado':'animado','sonolento':'com sono','carinhoso':'carinhoso','focado':'focado','surpreso':'surpreso'}


def mascote(fresh=DIAS):
    """Nome, forma, humor, nivel, o que veste e onde esta."""
    raw=ler('/companion/me',fresh);identity=raw.get('identity') or {};status=raw.get('status') or {};progress=raw.get('progression') or {};loadout=raw.get('loadout') or {};which=forma(raw);known=next((item for item in saber()['mascotes'] if item['forma']==which),{})
    parts={item['id']:item for item in saber()['pecas_do_mascote']};wearing=[f"{parts[value]['nome']} ({parts[value]['parte']})" for key,value in loadout.items() if value in parts and not value.endswith('_none') and not value.startswith(('body_','animation_')) and not key.startswith('room_')]
    presence=raw.get('presence') or {};home=presence.get('kind','home')=='home'
    out={'nome':_text(identity.get('name'),60) or known.get('nome'),'forma':known.get('nome'),'raridade':known.get('raridade'),'quem_e':known.get('quem_e'),'jeito':known.get('jeito'),'personalidade':_text(identity.get('personality'),40).replace('_',' '),
        'humor':f"{_HUMOR.get(status.get('emotion'),status.get('emotion') or 'tranquilo')}, {int(status.get('mood') or 0)}%",'energia':f"{int(status.get('energy') or 0)}%",'nivel':progress.get('level'),'xp':progress.get('xp'),'vinculo':progress.get('bond'),'sequencia_de_dias':progress.get('streak'),
        'vestindo':wearing,'no_quarto':[parts[value]['nome'] for value in ((raw.get('room') or {}).get('furniture') or []) if value in parts],'onde_esta':'em casa, no quarto' if home else 'passeando em '+_text(presence.get('destination') or known.get('passeia_em'),80)+(', volta '+quando(presence['returns_at']) if presence.get('returns_at') else ''),
        'adotado_em':_text(identity.get('adopted_at'),10),'formas_que_tem':[item['nome'] for item in saber()['mascotes'] if item['forma']=='original' or 'body_form_'+item['forma'] in (raw.get('inventory') or [])]}
    return {key:value for key,value in out.items() if value not in (None,'',[])}


def arte(fresh=300):
    """So o que a cena precisa para mostrar o mascote verdadeiro."""
    raw=ler('/companion/me',fresh);return {'forma':forma(raw),'nome':_text((raw.get('identity') or {}).get('name'),40),'loadout':{key:str(value)[:40] for key,value in (raw.get('loadout') or {}).items()}}


def missoes():
    return [{'missao':item.get('title'),'feita':bool(item.get('complete')),'resgatada':bool(item.get('claimed')),'moedas':item.get('reward')} for item in ler('/companion/daily').get('items',[])]


def conta():
    out=dict(account().describe())
    if account().person.get('role')=='supreme_admin':out['observacao']='Conta do dono: nível e moedas aparecem sempre no máximo.'
    for name,work in (('avisos_novos',lambda:ler('/notifications').get('unread',0)),('mascote',lambda:{key:value for key,value in mascote().items() if key in ('nome','forma','humor','nivel','onde_esta')}),('mensagens_novas',lambda:sum(item['novas'] for item in conversas()))):
        try:out[name]=work()
        except ValueError:pass
    try:
        rows=ler('/auth/devices',120).get('items',[]);out['aparelhos_conectados']={'quantos':len(rows),'mais_recentes':[f"{_text(row.get('label'),30) or 'aparelho'}, desde {quando(row.get('created_at'))}" for row in sorted(rows,key=lambda row:str(row.get('created_at')),reverse=True)[:4]]}
    except ValueError:pass
    return out


def avisos(limit=12):
    page=ler('/notifications',10);rows=[{'titulo':_text(item.get('title'),120),'texto':_text(item.get('body') or item.get('message'),300),'quando':quando(item.get('created_at')),'novo':not item.get('read')} for item in page.get('items',[])[:limit]]
    out={'novos':page.get('unread',0),'avisos':rows}
    for key,path in (('recados_fixados','/announcements'),('eventos','/events')):
        try:out[key]=[{'titulo':_text(item.get('title'),120),'texto':_text(item.get('description') or item.get('content') or item.get('body'),240),'quando':quando(item.get('starts_at') or item.get('date') or item.get('created_at'))} for item in ler(path).get('items',[])[:5]]
        except ValueError:pass
    return {key:value for key,value in out.items() if value not in ([],None)}


def painel_hoje():
    raw=ler('/dashboard/stats',20);return {'pessoas':raw.get('total_users'),'online_agora':raw.get('online_now'),'mensagens_hoje':raw.get('msgs_today'),'avisos_novos':raw.get('unread_notifications'),
        'ultimas_do_chat':[{'de':_text((item.get('author') or {}).get('display_name'),60),'texto':_text(item.get('content'),240),'quando':quando(item.get('created_at'))} for item in raw.get('recent_chat',[])],'mais_falantes_hoje':[{'nome':_text((item.get('user') or {}).get('display_name'),60),'mensagens':item.get('count')} for item in raw.get('top_today',[])]}


def jogos():
    raw=ler('/games/profile');names={'math':0,'memory':1,'hangman':2,'mines':3,'arena':4,'ttt':5,'rick':6};known=saber()['jogos'];played=[]
    for key,stats in (raw.get('stats') or {}).items():
        if key in names and isinstance(stats,dict):played.append({'jogo':known[names[key]]['nome'],'partidas':stats.get('played',0),'vitorias':stats.get('wins',0),'horas':round((stats.get('seconds') or 0)/3600,1)})
    return {'moedas':raw.get('coins'),'mascotes_ganhos':raw.get('owned') or [],'seus_numeros':played or 'Nenhuma partida registrada ainda.','conquistas':[known[names[key]]['conquista'] for key in raw.get('achievements') or [] if key in names]}


def exe():
    raw=ler('/exe/latest',600);out={'versao_nova':raw.get('version'),'instalador_mb':round((raw.get('installer_size') or 0)/1048576,1),'pacote_mb':round((raw.get('package_size') or 0)/1048576)};here=exe_instalado()
    if here is not None:
        out['neste_computador']=here or 'não instalado'
        if here:out['atualizado']=here.get('versao')==raw.get('version')
    return out


def exe_instalado():
    """Versao do EXE neste Windows; None quando nao da para saber."""
    try:from core.exame import programas;rows=programas()
    except (ImportError,OSError,ValueError):return None
    if rows is None:return None
    found=next((row for row in rows if plain(row['nome'])=='painel dief'),None);return {'versao':found.get('versao')} if found else {}


# -- conversas privadas do Painel ------------------------------------------------
def conversas(limit=20):
    rows=[]
    for item in ler('/dm/conversations',8).get('items',[])[:limit]:
        user=item.get('user') or {};last=item.get('last') or {};rows.append({'id':str(user.get('id') or ''),'nome':_text(user.get('display_name') or user.get('username'),80),'novas':int(item.get('unread') or 0),'ultima':_text(last.get('content'),240) or ('[anexo]' if last.get('attachments') else ''),'minha':last.get('from_user_id')==account().identifier,'quando':quando(last.get('created_at')),'ordem':str(last.get('created_at') or '')})
    return rows


def pessoa(name):
    """Quem recebe: primeiro as conversas, depois a lista de pessoas. Nome ambiguo volta como pergunta."""
    wanted=plain(name)
    if not wanted:raise ValueError('Diga com quem é a conversa.')
    people=[(row['id'],row['nome'],plain(row['nome'])) for row in conversas(100)]
    exact=[row for row in people if row[2]==wanted] or [row for row in people if wanted in row[2].split() or row[2].startswith(wanted)]
    if not exact:
        raw=ler('/users',120);rows=raw.get('items') or raw.get('users') or [];people=[(str(user.get('id')),_text(user.get('display_name') or user.get('username'),80),plain(user.get('display_name')),plain(user.get('username'))) for user in rows if isinstance(user,dict) and user.get('id')!=account().identifier]
        exact=[row for row in people if wanted in row[2:]] or [row for row in people if any(wanted in value.split() or value.startswith(wanted) for value in row[2:])]
    if not exact:raise ValueError(f'Não achei {name} no Painel.')
    if len({row[0] for row in exact})>1:raise ValueError('Há mais de uma pessoa com esse nome: '+', '.join(row[1] for row in exact[:5])+'. Pergunte qual.')
    return exact[0][0],exact[0][1]


def conversa(who,limit=20):
    key,name=pessoa(who);mine=account().identifier;raw=ler(f'/dm/with/{key}?limit={max(1,min(60,limit))}',0)
    return {'id':key,'nome':name,'mensagens':[{'de':'você' if item.get('from_user_id')==mine else name,'texto':_text(item.get('content'),2000) or ('[anexo]' if item.get('attachments') else '[apagada]' if item.get('deleted') else ''),'quando':quando(item.get('created_at')),**({'nova':True} if item.get('from_user_id')!=mine and not item.get('read') else {})} for item in raw.get('items',[])]}


def enviar(who,text):
    """Uma mensagem privada, com recibo proprio: repetir o mesmo envio nao duplica."""
    key,name=pessoa(who);body=str(text or '').strip()
    if not body:raise ValueError('A mensagem está vazia.')
    receipt=uuid.uuid4().hex;data={'to_user_id':key,'content':body[:4000],'client_message_id':receipt}
    for attempt in range(2):
        try:sent=_client.call('POST','/dm/send',account().token,data)[0];break
        except Offline:
            if attempt:raise ValueError('O site não confirmou o envio. Confira a conversa antes de mandar de novo.') from None
        except PanelError as error:raise ValueError(str(error)) from None
    with _lock:_cache.clear()
    seen=conversa(name,6)['mensagens'];return {'para':name,'confirmado':bool(sent.get('id')) and any(item['de']=='você' and item['texto']==_text(body,2000) for item in seen)}


def marcar_lida(who):
    key,name=pessoa(who);_client.call('POST',f'/dm/with/{key}/read-all',account().token,{})
    with _lock:_cache.clear()
    return name


def resumo():
    """O mascote em uma linha para o inicio da conversa. So o que ja foi lido: nunca espera a rede."""
    with _lock:kept=_cache.get((account().identifier,'/companion/me'))
    if not kept or time.monotonic()-kept[0]>1800:return {}
    try:pet=mascote(1800)
    except ValueError:return {}
    return {key:pet[key] for key in ('nome','forma','humor','nivel','onde_esta') if key in pet}
