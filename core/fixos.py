"""O que cada peca fixada mostra: os numeros e as frases, tirados dos dados reais de cada assunto.

O palco desenha; aqui so se decide o que dizer. Tudo que nao veio da fonte fica de fora.
"""
import re
from datetime import date,datetime,timedelta

NOMES={'weather':'Clima','system':'Computador','tasks':'Tarefas','calendar':'Agenda','news':'Notícias','gmail':'E-mail','whatsapp':'WhatsApp','market':'Cotação','score':'Placar','home':'Casa','clock':'Relógio','timer':'Contagem',
       'files':'Arquivos','memory':'Memória','search':'Busca','data':'Informações','note':'Nota','photo':'Foto','peca':'Peça'}
SEMANA=('segunda','terça','quarta','quinta','sexta','sábado','domingo')
# Assuntos que se atualizam sozinhos, sem precisar de uma consulta antes.
DIRETOS={'weather':{'provider':'weather','parameters':{}},'tasks':{'provider':'organizer','parameters':{'domain':'tasks','action':'list'}},'calendar':{'provider':'agenda','parameters':{}},
         'news':{'provider':'news','parameters':{}},'gmail':{'provider':'caixa','parameters':{}},'whatsapp':{'provider':'whatsapp','parameters':{'action':'unread','limit':10}},'home':{'provider':'casa','parameters':{}},
         'market':{'provider':'cotacao','parameters':{'busca':'dólar'}},'score':{'provider':'placar','parameters':{'busca':''}},'system':None,'clock':None}


def _n(value):return isinstance(value,(int,float)) and not isinstance(value,bool)
def _br(value,places=0):return f'{value:,.{places}f}'.replace(',','@').replace('.',',').replace('@','.')
def _curto(text,limit=60):text=' '.join(str(text or '').split());return text if len(text)<=limit else text[:limit-1].rstrip(' ,.;:')+'…'


def quando(value,now=None):
    """(momento, dia inteiro) de um prazo em ISO; None quando nao ha data."""
    text=str(value or '').strip()
    if not text:return None,False
    try:
        if re.fullmatch(r'\d{4}-\d\d-\d\d',text):return datetime.fromisoformat(text).astimezone(),True
        return datetime.fromisoformat(text.replace('Z','+00:00')).astimezone(),False
    except ValueError:return None,False


def dia(moment,now):
    gap=(moment.date()-now.date()).days
    return 'ontem' if gap==-1 else 'hoje' if gap==0 else 'amanhã' if gap==1 else SEMANA[moment.weekday()] if 1<gap<7 else f'{moment:%d/%m}'


def falta(moment,now):
    minutes=round((moment-now).total_seconds()/60)
    if minutes<=0:return 'Agora'
    if minutes<60:return f'Em {minutes} min'
    if minutes<60*8:hours,rest=divmod(minutes,60);return f'Em {hours}h'+(f'{rest:02d}' if rest else '')
    return ''


def _clima(data,now):
    temp=data.get('temperature');today=next(iter(data.get('forecast') or ()),{})
    if data.get('period')=='tomorrow':today=(data.get('forecast') or [{},{}])[1:2] or [{}];today=today[0]
    high,low=today.get('max'),today.get('min');seen,_=quando(data.get('observed'));rows=[]
    if _n(data.get('rain')):rows.append(['Chuva',f"{data['rain']:.0f}%"])
    if _n(high) and _n(low):rows.append(['Hoje' if data.get('period')!='tomorrow' else 'Amanhã',f'{low:.0f}° a {high:.0f}°'])
    if _n(data.get('wind')):rows.append(['Vento',f"{data['wind']:.0f} km/h"])
    if _n(data.get('humidity')):rows.append(['Umidade',f"{data['humidity']:.0f}%"])
    return {'titulo':data.get('city') or 'Clima','numero':f'{temp:.0f}°' if _n(temp) else '','forte':data.get('condition') or '','fraco':'Amanhã' if data.get('period')=='tomorrow' else '','linhas':rows,
            'dados':{'codigo':data.get('code'),'dia':bool(data.get('is_day',1)),'chuva':data.get('rain') or 0,'vento':data.get('wind') or 0,'hora':seen.hour+seen.minute/60 if seen else now.hour}}


def _sistema(data,now):
    cpu,ram,gpu,heat=(data.get(key) for key in ('cpu_percent','ram_percent','gpu_percent','cpu_temp_c'));rows=[]
    if _n(ram):rows.append(['Memória',f'{ram:.0f}%'])
    if _n(gpu):rows.append(['Vídeo',f'{gpu:.0f}%'])
    if _n(heat):rows.append(['Temperatura',f'{heat:.0f}°'])
    if data.get('uptime'):rows.append(['Ligado há',str(data['uptime'])])
    return {'titulo':'Computador','numero':f'{cpu:.0f}%' if _n(cpu) else '','forte':'Processador','fraco':'','linhas':rows,'quente':_n(cpu) and cpu>=85,'dados':{'cpu':cpu,'ram':ram,'gpu':gpu}}


def _tarefas(data,now):
    items=data.get('items') or [];total=data.get('count') if _n(data.get('count')) else len(items);rows=[]
    for item in items:
        moment,whole=quando(item.get('due'));late=bool(moment and (moment.date()<now.date() if whole else moment<now));rows.append((item.get('title') or '',moment,late))
    def note(moment,late):return '' if not moment else ('Atrasada, era '+dia(moment,now)) if late else dia(moment,now).capitalize()
    first=rows[0] if rows else None
    return {'titulo':'Tarefas','numero':str(total),'forte':first[0] if first else 'Tudo em dia','fraco':note(*first[1:]) if first else 'Nenhuma pendência','linhas':[[title,'atrasada' if late else dia(moment,now) if moment else ''] for title,moment,late in rows[1:4]],
            'quente':any(late for *_,late in rows),'dados':{'total':total,'itens':[{'atrasada':late} for *_,late in rows[:14]]}}


def _agenda(data,now):
    rows=[]
    for item in data.get('items') or []:
        moment,whole=quando(item.get('due') or item.get('date'))
        if moment is None:continue
        end,_=quando(item.get('end'));rows.append((moment,end or moment+timedelta(hours=1),whole,item.get('title') or 'Compromisso'))
    rows.sort(key=lambda row:row[0]);ahead=[row for row in rows if row[1]>now and not (row[2] and row[0].date()<now.date())];next_=next((row for row in ahead if not row[2]),None) or (ahead[0] if ahead else None)
    today=[row for row in rows if row[0].date()==now.date() and not row[2]];hour=lambda moment:moment.hour+moment.minute/60
    out={'titulo':'Agenda','numero':'','forte':'Nada marcado' if not rows else 'Nada mais por hoje','fraco':'','linhas':[],'dados':{'dia_mes':now.day,'eventos':[{'ini':hour(a),'fim':hour(b) if b.date()==a.date() else 24,'proximo':bool(next_ and (a,t)==(next_[0],next_[3]))} for a,b,_,t in today[:8]]}}
    if next_:
        begin,_,whole,title=next_;soon=falta(begin,now) if not whole else ''
        out.update(titulo='Próximo compromisso',numero='' if whole else f'{begin:%H:%M}',forte=title,fraco=soon or (dia(begin,now).capitalize()+(', dia todo' if whole else '')),linhas=[[row[3],('' if row[0].date()==now.date() else dia(row[0],now)+' ')+('dia todo' if row[2] else f'{row[0]:%H:%M}')] for row in ahead if row is not next_][:3],quente=soon=='Agora')
    return out


def _correio(data,now):
    items=data.get('items') or [];total=data.get('count') if _n(data.get('count')) else len(items);who=lambda item:re.sub(r'\s*<[^>]*>','',str(item.get('detail') or '')).strip(' "')
    first=items[0] if items else None
    return {'titulo':'E-mail','numero':str(total),'forte':_curto(first.get('title'),70) if first else 'Caixa em dia','fraco':who(first) if first else 'Nenhum e-mail novo','linhas':[[who(item) or 'Sem nome',_curto(item.get('title'),22)] for item in items[1:4]],'dados':{'total':total}}


def _zap(data,now):
    items=data.get('items') or [];count=lambda item:int(found[0]) if (found:=re.search(r'\d+',str(item.get('value') or ''))) else 1
    total=sum(map(count,items));first=items[0] if items else None
    return {'titulo':'WhatsApp','numero':str(total),'forte':f"{first.get('title','')}: {_curto(first.get('detail'),60)}" if first else 'Tudo lido','fraco':f'Em {len(items)} conversas' if len(items)>1 else '' if first else 'Nenhuma mensagem nova','linhas':[[item.get('title') or '',str(count(item))] for item in items[1:4]],'dados':{'total':total,'conversas':len(items)}}


def _noticias(data,now):
    rows=[[_curto(item.get('title'),110),_curto(item.get('source') or item.get('publisher') or '',40)] for item in (data.get('items') or [])[:8] if item.get('title')]
    return {'titulo':'Notícias','numero':f'1/{len(rows)}' if rows else '','forte':rows[0][0] if rows else 'Sem manchetes agora','fraco':rows[0][1] if rows else '','dados':{'n':len(rows),'foco':0,'manchetes':rows}}


def _lista(name):
    def work(data,now):
        items=[item for item in data.get('items') or [] if item.get('title')];total=data.get('count') if _n(data.get('count')) else len(items);first=items[0] if items else {};numbered=name in ('Arquivos','Memória') and items
        text=data.get('text') or '';title=data.get('title') or name;title=title.capitalize() if title.isupper() else title
        return {'titulo':title,'numero':str(total) if numbered else '','forte':_curto(first.get('title') or text or data.get('emptyText') or 'Nada por aqui',120),'fraco':_curto(first.get('detail') or first.get('source') or ('' if not first else text),90),'linhas':[[_curto(item.get('title'),40),''] for item in items[1:4]],'dados':{'n':min(6,len(items))}}
    return work


def _nota(data,now):return {'titulo':'','texto':str(data.get('text') or '')[:500],'dados':{}}


def _cotacao(data,now):
    value,change=data.get('value'),data.get('change');places=0 if _n(value) and value>=1000 else 2 if _n(value) and value>=1 else 4;high,low=data.get('high'),data.get('low')
    return {'titulo':data.get('name') or 'Cotação','numero':_br(value,places) if _n(value) else '','forte':('Sem variação hoje' if abs(change)<.005 else f"{'Subiu' if change>0 else 'Caiu'} {_br(abs(change),2)}% "+(data.get('window') or 'hoje')) if _n(change) else 'Em reais','fraco':f'Máxima {_br(high,places)}, mínima {_br(low,places)}' if _n(high) and _n(low) else '','dados':{'variacao':change or 0,'serie':data.get('series') or []}}


def _placar(data,now):
    a,b=data.get('home') or {},data.get('away') or {};state=data.get('state');moment,_=quando(data.get('date'));out={'titulo':data.get('league') or 'Futebol','numero':'','forte':data.get('text') or 'Nenhum jogo por perto','fraco':'','dados':{'aovivo':state=='in','cor_a':a.get('color'),'cor_b':b.get('color')}}
    if a.get('name'):
        out['forte']=f"{a['name']} e {b.get('name','')}"
        if state=='pre':out.update(numero=f'{moment:%H:%M}' if moment else '',fraco=dia(moment,now).capitalize() if moment else '')
        else:out.update(numero=f"{a.get('score',0)}×{b.get('score',0)}",fraco='Ao vivo'+(f", {data['clock']}" if data.get('clock') else '') if state=='in' else 'Encerrado'+(f', {dia(moment,now)}' if moment else ''),quente=state=='in');out['dados'].update(a=a.get('score'),b=b.get('score'))
    return out


def _casa(data,now):
    rows=data.get('items') or [];lights=[row for row in rows if row.get('type')=='luz'];on=[row for row in lights if row.get('on')];others=[row for row in rows if row.get('type')!='luz']
    return {'titulo':'Casa','numero':str(len(on)),'forte':'luz acesa' if len(on)==1 else 'luzes acesas','fraco':_curto(', '.join(row['title'] for row in on),60) if on else 'Tudo apagado','linhas':[[_curto(row['title'],28),_curto(row.get('detail'),16)] for row in others[:3]],'dados':{'acesas':len(on),'total':len(lights)}}


def _relogio(data,now):return {'titulo':SEMANA[now.weekday()].capitalize()+('-feira' if now.weekday()<5 else ''),'numero':f'{now:%H:%M}','forte':f'{now.day} de {("janeiro","fevereiro","março","abril","maio","junho","julho","agosto","setembro","outubro","novembro","dezembro")[now.month-1]}','fraco':'','dados':{}}


def _resta(data,now):
    left=max(0,int(float(data.get('ends') or 0)-now.timestamp()));hours,rest=divmod(left,3600);return f'{hours}:{rest//60:02d}:{rest%60:02d}' if hours else f'{rest//60:02d}:{rest%60:02d}'


def _contagem(data,now):return {'titulo':data.get('title') or 'Contagem','numero':_resta(data,now),'forte':'Acabou' if float(data.get('ends') or 0)<=now.timestamp() else '','fraco':'','dados':{'fim':data.get('ends') or 0,'total':data.get('total') or 60}}


FAZ={'weather':_clima,'system':_sistema,'tasks':_tarefas,'calendar':_agenda,'gmail':_correio,'whatsapp':_zap,'news':_noticias,'files':_lista('Arquivos'),'memory':_lista('Memória'),'search':_lista('Busca'),'data':_lista('Informações'),'note':_nota,'market':_cotacao,'score':_placar,'home':_casa,'clock':_relogio,'timer':_contagem}


def linha(key,data,box,now=None):
    """Uma peca pronta para o palco. `box`: x, y, largura e altura de 0 a 1."""
    now=now or datetime.now().astimezone();kind=data.get('kind') if data.get('kind') in FAZ or data.get('kind')=='peca' else 'data'
    try:
        if kind=='peca':
            from core import acervo
            row=acervo.linha(data,now);kind=row.pop('tipo')
        else:row=FAZ[kind](data,now)
    except (ValueError,TypeError,KeyError,IndexError,AttributeError):row={'titulo':NOMES.get(kind,''),'forte':'Não consegui ler estes dados','dados':{}}
    live=data.get('live') or {};empty=bool(data.get('loading'))
    if empty:row={'titulo':NOMES.get(kind) or data.get('title') or '','numero':'','forte':'Ainda sem dados' if live.get('stale') else 'Buscando…','fraco':('Não respondeu. Tento de novo sozinho.' if str(live.get('message') or '').startswith(('Fonte indisp','Consulta demorando')) else _curto(live.get('message'),90)) if live.get('stale') else '','linhas':[],'dados':row.get('dados') or {}}
    return {'id':key,'tipo':kind,'caixa':[round(value,4) for value in box],'titulo':'','numero':'','forte':'','fraco':'','linhas':[],**row,'velho':bool(live.get('stale')) and not empty and kind not in ('note','clock','timer'),'aviso':'Atualizando…' if data.get('restored_snapshot') and 'aguardando' in str(live.get('message','')) else 'Sem resposta da fonte agora'}


# -- pedir pelo nome -------------------------------------------------------------------------------
MOEDAS=r'd[oó]lar(?:es)?|euro|libra|peso argentino|iene|bitcoin|btc|ethereum|eth|solana|dogecoin|franco|yuan'


def pedido(said):
    """'clima do Rio', 'dolar', 'placar do Flamengo', 'timer de 10 min' -> modelo pronto para fixar, ou None."""
    from core import acervo
    from core.pin_targets import pin_target
    raw=' '.join(str(said or '').split());text=raw.casefold();kind=pin_target(raw)
    # 'hora em Toquio' nao e o relogio, e 'nota' nao e figura: o acervo so passa na frente no que e dele.
    if re.match(r'(?:a\s+|as\s+)?horas?\s+(?:em|no|na)\s',text) or re.match(r'(?:o\s+)?rel[oó]gio\s+(?:de|do|em)\s',text):
        try:
            if found:=acervo.pedido(raw):return found
        except ValueError:pass
    if found:=re.search(r'\b(?:timer|cron[oô]metro|contagem|ampulheta)\b.*?(\d+)\s*(h|hora|min|seg|s\b|m\b)',text) or re.fullmatch(r'()?(\d+)\s*(minutos?|horas?|segundos?)',text):
        amount,unit=int(found[1] or found[2]) if found.re.groups==2 else int(found[2]),found[found.re.groups];seconds=amount*(3600 if unit.startswith('h') else 1 if unit.startswith('s') else 60)
        name=raw.partition(':')[2].strip()[:40]
        if 0<seconds<=86400:return {'kind':'timer','title':name or 'Contagem','total':seconds,'ends':datetime.now().timestamp()+seconds,'items':[]}
    if found:=re.search(r'\b('+MOEDAS+r')\b',text):return {'kind':'market','loading':True,'items':[],'refresh':{'provider':'cotacao','parameters':{'busca':found[1]}}}
    if found:=re.match(r'(?:o\s+)?(?:placar|jogo|jogos)(?:\s+d[aoe]s?)?\s*(.*)',text):return {'kind':'score','loading':True,'items':[],'refresh':{'provider':'placar','parameters':{'busca':found[1].strip()}}}
    if found:=re.match(r'(?:o\s+)?(?:clima|tempo|previs[aã]o)(?:\s+d[aoe]s?|\s+em|\s+para)\s+(.+)',raw,re.I):return {'kind':'weather','loading':True,'items':[],'refresh':{'provider':'weather','parameters':{'city':found[1],'time':'today'}}}
    if found:=re.match(r'(?:as\s+)?not[ií]cias?\s+(?:de|do|da|sobre)\s+(.+)',raw,re.I):return {'kind':'news','loading':True,'items':[],'refresh':{'provider':'news','parameters':{'query':found[1]}}}
    if kind not in DIRETOS:
        from core import acervo
        if found:=acervo.pedido(raw):return found
        # 'noticas', 'calendario', 'wats': a palavra mais perto, se for uma so.
        from core.parecido import melhor
        from core.pin_targets import ALIASES
        near=melhor(kind,{name:(name,) for name in ALIASES if ALIASES[name] in DIRETOS},.84,0) if kind and len(kind)>4 and ' ' not in kind else None
        if not near:return None
        kind=ALIASES[near]
    return {'kind':kind,'loading':kind!='clock','items':[],**({'refresh':dict(DIRETOS[kind])} if DIRETOS[kind] else {})}


# Ferramentas que consultam um assunto fixavel: se a pessoa disse "fixa", a peca nasce junto.
CONSULTAS=frozenset(('tela','weather_report','consulta','agenda','news_briefing','mensagens','system_status','casa','organizer','exame'))


def falado(said):
    """'fixa o clima e o dolar', 'deixa a agenda fixada' -> ['o clima', 'o dolar']. Vazio quando nao e um pedido de fixar."""
    text=' '.join(str(said or '').split());low=text.casefold()
    if re.search(r'\b(?:desfix|desafix|tir[ae]|remov|n[aã]o fix|o que (?:t[aá]|est[aá]) fix)',low):return []
    found=re.search(r'\b(?:fix(?:a|ar|e|em)|prega(?:r)?|gruda(?:r)?)\b\s+(.+)',text,re.I) or re.search(r'\b(?:deix\w+|quero|bot\w+|coloc\w+|p[oõ]e)\s+(.+?)\s+fixad[oa]s?\b',text,re.I)
    if not found:return []
    rest=re.sub(r'\b(?:a[ií]|ali|aqui|l[aá] em cima|na tela|no painel|pra mim|para mim|por favor|sempre|agora|tamb[eé]m|jarvis)\b','',found[1],flags=re.I);out=[]
    for part in re.split(r'\s*,\s*|\s+e\s+',rest):
        part=part.strip(' .!?')
        try:
            if part and pedido(part):out.append(part)
        except ValueError:out.append(part)      # entendeu o que e, falta um detalhe: a ferramenta pergunta
    return out[:6]


# -- fontes novas ----------------------------------------------------------------------------------
def buscar(provider,params):
    """Consulta de uma fonte que so os fixados usam. Roda fora da interface."""
    if provider=='cotacao':
        from core.servicos import brasil
        return {'kind':'market',**brasil.cotacao(params)}
    if provider in ('peca','peca_viva'):
        from core import acervo
        return acervo.buscar(params)
    if provider=='placar':
        from core.servicos import brasil
        return {'kind':'score',**brasil.placar(params)}
    if provider=='casa':
        from core.servicos import casa
        return {'kind':'home','items':[{'title':row['nome'],'type':row['tipo'],'on':bool(row.get('ligado')),'detail':str(row.get('estado') or '')} for row in casa.itens() if not row.get('grupo')]}
    if provider=='caixa':
        from core import caixa
        if not caixa.dados():raise ValueError('Nenhum e-mail ligado')
        found=caixa.listar('',6);return {'kind':'gmail','items':[{'title':row.get('assunto') or '(sem assunto)','detail':row.get('de') or ''} for row in found['mensagens']],'count':found['total']}
    if provider=='agenda':
        from core import agendas
        begin=datetime.combine(date.today(),datetime.min.time()).astimezone();rows,bad=agendas.ler(begin,begin+timedelta(days=7))
        if not rows and bad and len(bad)==len(agendas.fontes()):raise ValueError('Agenda sem resposta')
        return {'kind':'calendar','items':[{'title':row['titulo'],'due':row['inicio'].date().isoformat() if row['dia'] else row['inicio'].astimezone().isoformat(),'end':row['fim'].astimezone().isoformat(),'detail':row.get('fonte') or ''} for row in rows[:40]],'count':len(rows)}
    raise ValueError('Fonte desconhecida')
