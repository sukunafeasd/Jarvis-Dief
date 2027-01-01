"""Uma agenda so: Google, iCloud, qualquer link de calendario e os compromissos daqui.

Ler junta tudo por ordem. Criar vai para a agenda que a pessoa usa e so vale depois de
aparecer la. O que nao respondeu e dito pelo nome.
"""
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import date,datetime,time as hora,timedelta,timezone
from urllib.parse import urljoin
from xml.etree import ElementTree
from core import ics
from core.poder import plain

DIAS=('segunda','terça','quarta','quinta','sexta','sábado','domingo');SEMANA={plain(name):n for n,name in enumerate(DIAS)}
CALDAV={'icloud':('iCloud','https://caldav.icloud.com'),'fastmail':('Fastmail','https://caldav.fastmail.com'),'zoho':('Zoho','https://calendar.zoho.com')}


# -- CalDAV -----------------------------------------------------------------------
def _dav(method,url,auth,body='',depth='0',tipo='application/xml; charset=utf-8',**extra):
    import requests
    for _ in range(5):
        try:response=requests.request(method,url,data=body.encode('utf-8'),auth=auth,headers={'Depth':depth,'Content-Type':tipo,'User-Agent':'DIEF-Jarvis',**extra},timeout=(6,20),allow_redirects=False)
        except requests.RequestException:raise ValueError('O calendário não respondeu. Confira a internet.') from None
        if response.status_code in (301,302,307,308) and response.headers.get('Location'):
            fresh=urljoin(url,response.headers['Location'])
            if not fresh.startswith('https://') and not fresh.startswith('http://127.0.0.1'):raise ValueError('O calendário mandou para um endereço inseguro.')
            url=fresh;continue
        if response.status_code in (401,403):
            from core.servicos import Recusou
            raise Recusou('O calendário recusou a senha de app.')
        if response.status_code>=400:raise ValueError(f'O calendário respondeu {response.status_code}.')
        return url,response
    raise ValueError('O calendário redirecionou demais.')


def _xml(response):
    root=ElementTree.fromstring(response.content)
    for node in root.iter():node.tag=node.tag.rpartition('}')[2]
    return root


def caldav_testar(dados):
    """Acha os calendarios da conta a partir so do e-mail e da senha de app."""
    auth=(dados['email'],dados['senha']);base=dados.get('url') or CALDAV['icloud'][1]
    ask=lambda name,space='DAV:':f'<?xml version="1.0"?><d:propfind xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav"><d:prop><{name}/></d:prop></d:propfind>'
    url,answer=_dav('PROPFIND',base.rstrip('/')+'/',auth,ask('d:current-user-principal'));found=_xml(answer).find('.//current-user-principal/href')
    if found is None:raise ValueError('O servidor não informou a conta do calendário.')
    url,answer=_dav('PROPFIND',urljoin(url,found.text),auth,ask('c:calendar-home-set'));found=_xml(answer).find('.//calendar-home-set/href')
    if found is None:raise ValueError('O servidor não informou onde ficam os calendários.')
    url,answer=_dav('PROPFIND',urljoin(url,found.text),auth,'<?xml version="1.0"?><d:propfind xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav"><d:prop><d:displayname/><d:resourcetype/><c:supported-calendar-component-set/><d:current-user-privilege-set/></d:prop></d:propfind>','1');rows=[]
    for item in _xml(answer).iter('response'):
        if item.find('.//resourcetype/calendar') is None:continue
        kinds=[node.get('name') for node in item.iter('comp')]
        if kinds and 'VEVENT' not in kinds:continue
        rights={child.tag for node in item.iter('privilege') for child in node};rows.append({'nome':item.findtext('.//displayname') or 'Calendário','url':urljoin(url,item.findtext('href')),'escreve':not rights or bool(rights&{'write','all','write-content','bind'})})
    if not rows:raise ValueError('A conta abriu, mas não tem calendários.')
    dados['calendarios']=rows;return dados['email']


def _caldav_ler(dados,begin,end):
    stamp=lambda moment:moment.astimezone(timezone.utc).strftime('%Y%m%dT%H%M%SZ');body=f'<?xml version="1.0"?><c:calendar-query xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav"><d:prop><c:calendar-data/></d:prop><c:filter><c:comp-filter name="VCALENDAR"><c:comp-filter name="VEVENT"><c:time-range start="{stamp(begin)}" end="{stamp(end)}"/></c:comp-filter></c:comp-filter></c:filter></c:calendar-query>';rows=[]
    for item in dados['calendarios']:
        _,answer=_dav('REPORT',item['url'],(dados['email'],dados['senha']),body,'1')
        for node in _xml(answer).iter('calendar-data'):rows+=[{**row,'calendario':item['nome']} for row in ics.entre(ics.ler(node.text or ''),begin,end)]
    return rows


def _caldav_criar(dados,**event):
    target=next((item for item in dados['calendarios'] if item['escreve']),None)
    if not target:raise ValueError('Esse calendário é só de leitura.')
    uid,text=ics.evento(**event);_dav('PUT',target['url'].rstrip('/')+'/'+uid.split('@')[0]+'.ics',(dados['email'],dados['senha']),text,tipo='text/calendar; charset=utf-8',**{'If-None-Match':'*'});return any(row.get('uid')==uid for row in _caldav_ler({**dados,'calendarios':[target]},event['inicio']-timedelta(hours=1),event['fim']+timedelta(hours=1)))


# -- links .ics ---------------------------------------------------------------------
_links={}


def link_testar(dados):
    url=str(dados.get('url') or '').strip().replace('webcal://','https://')
    if not url.startswith('https://') and not url.startswith('http://127.0.0.1'):raise ValueError('Cole o link do calendário, que começa com https ou webcal.')
    from core.servicos import pedir
    response=pedir('GET',url,cru=True,timeout=25)
    if response.status_code!=200 or b'BEGIN:VCALENDAR' not in response.content[:3000]:raise ValueError('Esse link não é de um calendário (.ics).')
    data=ics.ler(response.content.decode('utf-8','replace'));dados['url']=url;_links[url]=(datetime.now(),data);return data['nome'] or dados.get('nome') or 'Calendário'


def _link(dados):
    kept=_links.get(dados['url'])
    if not kept or datetime.now()-kept[0]>timedelta(minutes=10):link_testar(dados);kept=_links[dados['url']]
    return kept[1]


# -- fontes --------------------------------------------------------------------------
def _locais(begin,end):
    import sqlite3
    from contextlib import closing
    from actions.organizer import DATABASE
    if not DATABASE.is_file():return []
    with closing(sqlite3.connect(DATABASE,timeout=4)) as db:
        try:rows=db.execute("select title,due from entries where domain='calendar' and done=0 and due<>''").fetchall()
        except sqlite3.Error:return []
    out=[]
    for title,due in rows:
        try:moment=datetime.fromisoformat(due).astimezone()
        except ValueError:continue
        if begin<=moment<end:out.append({'titulo':title,'inicio':moment,'fim':moment+timedelta(hours=1),'dia':False,'calendario':'Jarvis'})
    return out


def fontes():
    """nome -> leitura, de tudo o que esta ligado."""
    from core import conexoes
    out={'Jarvis':_locais}
    if conexoes.ligada('google'):
        from core import google_web
        out['Google']=google_web.eventos
    if conexoes.ligada('icloud'):data=conexoes.dados('icloud');out['iCloud']=lambda a,b:_caldav_ler(data,a,b)
    for name,item in conexoes.varias('calendario').items():out[name]=lambda a,b,item=item,name=name:[{**row,'calendario':name} for row in ics.entre(_link(item),a,b)]
    return out


def ler(begin,end):
    """(compromissos em ordem, fontes que falharam)."""
    sources=fontes();rows=[];bad={}
    with ThreadPoolExecutor(max(1,len(sources))) as pool:
        jobs={name:pool.submit(read,begin,end) for name,read in sources.items()}
        for name,job in jobs.items():
            try:rows+=[{**row,'fonte':name} for row in job.result(70)]
            except Exception as error:bad[name]=str(error)[:200] or type(error).__name__
    seen=set();out=[]
    for row in sorted(rows,key=lambda row:(row['inicio'],row['titulo'])):
        mark=(row['titulo'],row['inicio'])
        if mark not in seen:seen.add(mark);out.append(row)
    return out,bad


# -- datas ditas ------------------------------------------------------------------------
MESES={name:n for n,name in enumerate(('janeiro','fevereiro','marco','abril','maio','junho','julho','agosto','setembro','outubro','novembro','dezembro'),1)}


def dia(said,today=None):
    """'amanha', 'sexta', 'dia 20', '12/03', '5 de maio', ISO. None quando nao ha data."""
    today=today or date.today();raw=str(said or '');text=plain(raw)
    if found:=re.search(r'(20\d\d)-(\d\d)-(\d\d)',raw):return date(*map(int,found.groups()))
    if found:=re.search(r'\b(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?\b',raw):
        d,m,y=found.groups();year=int(y)+(2000 if y and len(y)==2 else 0) if y else today.year;out=date(year,int(m),int(d));return out if y or out>=today else date(year+1,int(m),int(d))
    if 'depois de amanha' in text:return today+timedelta(days=2)
    if 'amanha' in text:return today+timedelta(days=1)
    if 'ontem' in text:return today-timedelta(days=1)
    if 'hoje' in text or 'agora' in text:return today
    if found:=re.search(r'\b(\d{1,2})(?:º|o)? de ('+'|'.join(MESES)+r')\b',text):out=date(today.year,MESES[found[2]],int(found[1]));return out if out>=today else out.replace(year=today.year+1)
    for name,n in SEMANA.items():
        if re.search(r'\b'+name+r'\b',text):return today+timedelta(days=(n-today.weekday())%7 or 7)
    if found:=re.search(r'\bdia (\d{1,2})\b',text):
        d=int(found[1]);year,month=today.year,today.month
        for _ in range(13):
            try:out=date(year,month,d)
            except ValueError:out=None
            if out and out>=today:return out
            month+=1
            if month>12:month,year=1,year+1
    if found:=re.search(r'\bem (\d+) (dias?|semanas?)\b',text):return today+timedelta(days=int(found[1])*(7 if 'sem' in found[2] else 1))
    return None


def horario(said):
    """'15h', '9:30', '3 da tarde', 'meio dia'. None sem horario."""
    raw=str(said or '').lower();text=plain(raw)
    if 'meio dia' in text:return hora(12,30 if 'meia' in text.split('meio dia')[1] else 0)
    if 'meia noite' in text:return hora(0,0)
    found=re.search(r'T(\d\d):(\d\d)',str(said or '')) or re.search(r'\b(\d{1,2}):(\d{2})\b',raw) or re.search(r'\b(\d{1,2})\s*h(?:oras?)?\s*(?:e\s*)?(\d{2}|meia)?\b',raw) or re.search(r'\b(?:as|às|pras|para as|umas)\s+(\d{1,2})(?:\s*e\s*(\d{2}|meia))?\b',raw) or re.search(r'\b(\d{1,2})()\s*(?:da|de)\s+(?:manh|tarde|noite|madrugada)',raw)
    if not found:return None
    h=int(found[1]);m=30 if found[2]=='meia' else int(found[2] or 0)
    if h<12 and re.search(r'da tarde|da noite|de tarde|de noite',raw):h+=12
    return hora(h%24,m) if 0<=h<=24 and m<60 else None


def periodo(said):
    """O intervalo que a pessoa quer ver."""
    text=plain(said);today=date.today();at=lambda d:datetime.combine(d,hora()).astimezone()
    if re.search(r'\bproxim\w+ semana\b|\bsemana que vem\b',text):monday=today+timedelta(days=7-today.weekday());return at(monday),at(monday+timedelta(days=7)),'semana que vem'
    if 'fim de semana' in text or 'final de semana' in text:saturday=today+timedelta(days=(5-today.weekday())%7);return at(saturday),at(saturday+timedelta(days=2)),'fim de semana'
    if 'semana' in text:return at(today),at(today+timedelta(days=7)),'próximos 7 dias'
    if re.search(r'\bmes\b',text):return at(today),at(today+timedelta(days=31)),'próximos 30 dias'
    day=dia(said) or today;return at(day),at(day+timedelta(days=1)),'hoje' if day==today else 'amanhã' if day==today+timedelta(days=1) else f'{DIAS[day.weekday()]}, {day:%d/%m}'


def _forma(row):
    start,end=row['inicio'].astimezone(),row['fim'].astimezone();return {'titulo':row['titulo'],'dia':f"{DIAS[(row['inicio'] if row['dia'] else start).weekday()]} {(row['inicio'] if row['dia'] else start):%d/%m}",'hora':'dia todo' if row['dia'] else f'{start:%H:%M} às {end:%H:%M}',**({'onde':row['local'][:160]} if row.get('local') else {}),**({'agenda':row['calendario']} if row.get('calendario') else {})}


def livres(rows,begin,end,minutos=60,de=8,ate=20):
    """Intervalos vagos no horario comum."""
    out=[];day=begin
    while day<end:
        now=max(day.replace(hour=de),datetime.now().astimezone()+timedelta(minutes=5) if day.date()==date.today() else day.replace(hour=de));stop=day.replace(hour=ate);busy=sorted((max(row['inicio'],day),row['fim']) for row in rows if not row['dia'] and row['fim']>day and row['inicio']<stop)
        for start,finish in [*busy,(stop,stop)]:
            if start-now>=timedelta(minutes=minutos):out.append({'dia':f'{DIAS[day.weekday()]} {day:%d/%m}','de':f'{now.astimezone():%H:%M}','ate':f'{min(start,stop).astimezone():%H:%M}'})
            now=max(now,finish)
        day+=timedelta(days=1)
    return out[:20]


def criar(title,begin,end,whole=False,place='',notes='',where=''):
    """Na agenda pedida, ou na primeira que aceita escrever. Devolve (onde, conferido)."""
    from core import conexoes
    from core import ajustes
    chosen=ajustes.valor('agenda');wanted=plain(where) or ('' if chosen=='auto' or chosen!='jarvis' and not conexoes.ligada(chosen) else chosen)
    if (not wanted or 'google' in wanted) and conexoes.ligada('google'):
        from core import google_web
        return 'Google',google_web.criar_evento(title,begin,end,whole,place,notes)
    if (not wanted or 'icloud' in wanted or 'apple' in wanted) and conexoes.ligada('icloud'):return 'iCloud',_caldav_criar(conexoes.dados('icloud'),titulo=title,inicio=begin,fim=end,dia=whole,local=place,notas=notes,aviso=30)
    if wanted and not any(word in wanted for word in ('jarvis','local','computador')):raise ValueError(f'A agenda {where} não está ligada.')
    import json
    from actions.organizer import organizer_action
    result=json.loads(organizer_action({'domain':'calendar','action':'create','title':title+(f' ({place})' if place else ''),'date':begin.replace(tzinfo=None).isoformat(timespec='minutes')}));return 'Jarvis',bool(result.get('ok'))


def comando(p,player=None):
    action=plain(p.get('acao') or 'ver').replace(' ','_');said=str(p.get('quando') or '')
    try:
        if action in ('ver','livre','procurar'):
            if action=='procurar':begin,end,label=datetime.now().astimezone()-timedelta(days=30),datetime.now().astimezone()+timedelta(days=365),'último mês e próximo ano'
            else:begin,end,label=periodo(said)
            rows,bad=ler(begin,end);wanted=plain(p.get('titulo') or p.get('busca') or '')
            if action=='procurar':rows=[row for row in rows if wanted in plain(row['titulo']+' '+str(row.get('local') or ''))]
            if action=='livre':return {'ok':True,'periodo':label,'livre':livres(rows,begin,end,int(p.get('minutos') or 60)) or 'nenhum horário livre entre 8h e 20h',**({'nao_respondeu':bad} if bad else {})}
            shown=[_forma(row) for row in rows[:40]]
            if player is not None and shown:
                from core import tela
                tela.passageira('agenda',{'itens':shown,'periodo':label},player,'Agenda',45)
            return {'ok':True,'periodo':label,'compromissos':shown or 'nada marcado','agendas_ligadas':list(fontes()),**({'nao_respondeu':bad} if bad else {})}
        if action=='criar':
            title=str(p.get('titulo') or '').strip();day=dia(said);when=horario(said)
            if not title:raise ValueError('Diga o nome do compromisso.')
            if not day and not when:raise ValueError('Diga o dia e a hora.')
            whole=when is None;day=day or (date.today() if when>datetime.now().time() else date.today()+timedelta(days=1));begin=datetime.combine(day,when or hora()).astimezone();end=begin+(timedelta(days=1) if whole else timedelta(minutes=int(p.get('minutos') or 60)));rows,_=ler(begin,end);clash=[row['titulo'] for row in rows if not row['dia'] and not whole]
            if same:=next((row for row in rows if plain(row['titulo']).startswith(plain(title)) and row['inicio']==begin),None):return {'ok':True,'ja_estava':True,'marcado':_forma(same),'nota':'Esse compromisso já estava marcado; não criei outro.'}
            place,ok=criar(title,begin,end,whole,str(p.get('onde') or ''),str(p.get('notas') or ''),str(p.get('agenda') or ''));return {'ok':ok,'conferido':True,'marcado':{'titulo':title,'dia':f'{DIAS[begin.weekday()]} {begin:%d/%m}','hora':'dia todo' if whole else f'{begin:%H:%M} às {end:%H:%M}','agenda':place},**({'bate_com':clash} if clash else {}),**({} if ok else {'error':f'Mandei para {place}, mas não apareceu na agenda. Confira antes de repetir.'})}
        raise ValueError('Ações: ver, criar, livre ou procurar.')
    except ValueError as error:return {'ok':False,'error':str(error)}
