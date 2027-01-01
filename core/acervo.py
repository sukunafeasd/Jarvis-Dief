"""O acervo de coisas que podem ficar fixadas alem do comum: lua, sol, planta, metas, listas, QR...

Cada item diz como e pedido, de onde vem o dado e o que a peca mostra. O que nao existe aqui
ainda pode ser fixado: vira figura em 3D, foto, busca viva ou texto. So nao se fixa o que a
pessoa nao disse.
"""
import math
import re
from datetime import date,datetime,timedelta,timezone
from core.poder import plain

MESES=('janeiro','fevereiro','março','abril','maio','junho','julho','agosto','setembro','outubro','novembro','dezembro')
SEMANA=('segunda','terça','quarta','quinta','sexta','sábado','domingo')
ACERVO={}


def _a(key,nome,icone,palavras,exemplo,**extra):ACERVO[key]={'id':key,'nome':nome,'icone':icone,'palavras':palavras,'exemplo':exemplo,**extra}


_a('lembretes','Lembretes','bell-ring',r'lembretes?|avisos? marcados?','meus lembretes',vivo=True)
_a('lista','Lista de marcar','list-checks',r'(?:lista|checklist)\b.*','lista: leite, pão, café')
_a('meta','Meta','target',r'(?:meta|cofrinho|objetivo|juntar)\b.*','meta viagem 1200 de 5000')
_a('contador','Contador','glass-water',r'(?:contador|contagem de copos|copos? d.? ?agua|agua|habito)\b.*','contador de copos de água de 8')
_a('foco','Foco','timer',r'(?:foco|pomodoro|concentracao)\b.*','foco de 25 minutos')
_a('marco','Contagem para um dia','calendar-heart',r'(?:quanto falta|quantos dias|faltam?|dias para|contagem (?:regressiva )?(?:para|pro|pra|ate)|countdown)\b.*','quanto falta para o Natal')
_a('mundo','Hora no mundo','globe',r'(?:horas?|relogio|fuso)\s+(?:em|no|na|de|do|da)\s+(?!casa|computador|pc).+|relogio mundial','hora em Tóquio')
_a('lua','Lua','moon',r'(?:fase da )?lua|luar','lua de hoje',vivo=True)
_a('sol','Sol','sunrise',r'(?:nascer|por) do sol|sol|amanhecer|anoitecer','nascer do sol',vivo=True)
_a('ano','Ano em pontos','circle-dot',r'(?:progresso d?o? ?)?ano|quanto (?:falta|ja foi) d?o? ano|dias do ano','progresso do ano',vivo=True)
_a('musica','Tocando agora','music',r'musica(?: tocando)?|o que (?:esta|ta) tocando|tocando agora|player','música tocando',vivo=True)
_a('rede','Internet','wifi',r'internet|rede|velocidade da internet|wi ?fi','velocidade da internet',vivo=True)
_a('bateria','Bateria','battery-charging',r'bateria|carga do notebook','bateria',vivo=True)
_a('disco','Espaço em disco','hard-drive',r'(?:espaco (?:em|no|do) )?(?:disco|hd|ssd)|armazenamento','espaço em disco',vivo=True)
_a('painel','Painel Dief','message-square',r'painel(?: dief)?|mensagens do (?:painel|site)','mensagens do Painel',vivo=True)
_a('frase','Frase do dia','quote',r'frase(?: do dia)?|citacao|motivacao|inspiracao','frase do dia',vivo=True)
_a('qr','Código QR','qr-code',r'(?:codigo )?qr(?: ?code)?\b.*','QR do meu site dief.com.br')
_a('dado','Dado','dices',r'dado|dados? (?:de|para) (?:jogar|rolar|sortear|\d+ lados)|dadinho|d\d+','um dado de 6 lados')
_a('planta','Planta que cresce','sprout',r'planta|plantinha|arvore|bonsai|mudinha','uma planta')
_a('lareira','Lareira','flame',r'lareira|fogueira|fogo|vela','lareira')
_a('aquario','Aquário','fish',r'aquario|peixes?|peixinhos?','aquário')
_a('galaxia','Galáxia','orbit',r'galaxia|via lactea|universo','galáxia')
_a('figura','Qualquer figura em 3D','box',r'(?:figura|icone|objeto|modelo|holograma|forma)\s+(?:3d\s+)?(?:de|do|da|d.)?\s*.+','dragão em 3D')
_a('quadro','Foto de qualquer coisa','image',r'(?:fotos?|imagem|imagens|retrato|quadro)\s+(?:de|do|da|dos|das)\s+.+','foto da torre Eiffel')

FRASES=('Feito é melhor que perfeito guardado na gaveta.','Um passo pequeno hoje vale mais que um plano enorme amanhã.','Quem começa já saiu do lugar.','Descansar também é parte do trabalho.','O difícil fica simples quando vira o próximo passo.','Água mole em pedra dura tanto bate até que fura.','Quem tem boca vai a Roma.','Devagar se vai ao longe.','Nada muda se nada muda.','Faça uma coisa de cada vez, inteira.','A pressa é inimiga da perfeição.','O que você repete é o que você vira.','Coragem é ir com medo mesmo.','Hoje conta.','Menos coisas, mais bem feitas.','Errar rápido ensina rápido.','Peça ajuda antes de travar.','O melhor momento era ontem. O segundo melhor é agora.','Cuide do básico e o básico cuida de você.','Grandes ideias começam como rascunho.','Um dia ruim não é uma vida ruim.','Constância ganha de empolgação.','Quem planta, colhe.','Diga não para dizer sim ao que importa.','Termine algo hoje, mesmo que pequeno.','Mais vale um pássaro na mão do que dois voando.','Curiosidade abre portas que o talento não viu.','Respire. Depois decida.','Seja gentil com quem você era ontem.','O caminho aparece para quem anda.','Organize a mesa, clareie a cabeça.')
CIDADES={'toquio':('Tóquio','Asia/Tokyo',35.7,139.7),'japao':('Tóquio','Asia/Tokyo',35.7,139.7),'nova york':('Nova York','America/New_York',40.7,-74),'nova iorque':('Nova York','America/New_York',40.7,-74),'new york':('Nova York','America/New_York',40.7,-74),'miami':('Miami','America/New_York',25.8,-80.2),'orlando':('Orlando','America/New_York',28.5,-81.4),'los angeles':('Los Angeles','America/Los_Angeles',34,-118.2),'california':('Los Angeles','America/Los_Angeles',34,-118.2),'chicago':('Chicago','America/Chicago',41.9,-87.6),'toronto':('Toronto','America/Toronto',43.7,-79.4),'mexico':('Cidade do México','America/Mexico_City',19.4,-99.1),
    'londres':('Londres','Europe/London',51.5,-.1),'inglaterra':('Londres','Europe/London',51.5,-.1),'lisboa':('Lisboa','Europe/Lisbon',38.7,-9.1),'portugal':('Lisboa','Europe/Lisbon',38.7,-9.1),'porto':('Porto','Europe/Lisbon',41.1,-8.6),'madri':('Madri','Europe/Madrid',40.4,-3.7),'espanha':('Madri','Europe/Madrid',40.4,-3.7),'barcelona':('Barcelona','Europe/Madrid',41.4,2.2),'paris':('Paris','Europe/Paris',48.9,2.4),'franca':('Paris','Europe/Paris',48.9,2.4),'berlim':('Berlim','Europe/Berlin',52.5,13.4),'alemanha':('Berlim','Europe/Berlin',52.5,13.4),'roma':('Roma','Europe/Rome',41.9,12.5),'italia':('Roma','Europe/Rome',41.9,12.5),'moscou':('Moscou','Europe/Moscow',55.8,37.6),
    'dubai':('Dubai','Asia/Dubai',25.2,55.3),'india':('Nova Délhi','Asia/Kolkata',28.6,77.2),'nova delhi':('Nova Délhi','Asia/Kolkata',28.6,77.2),'pequim':('Pequim','Asia/Shanghai',39.9,116.4),'china':('Pequim','Asia/Shanghai',39.9,116.4),'hong kong':('Hong Kong','Asia/Hong_Kong',22.3,114.2),'seul':('Seul','Asia/Seoul',37.6,127),'coreia':('Seul','Asia/Seoul',37.6,127),'singapura':('Singapura','Asia/Singapore',1.35,103.8),'sydney':('Sydney','Australia/Sydney',-33.9,151.2),'australia':('Sydney','Australia/Sydney',-33.9,151.2),
    'buenos aires':('Buenos Aires','America/Argentina/Buenos_Aires',-34.6,-58.4),'argentina':('Buenos Aires','America/Argentina/Buenos_Aires',-34.6,-58.4),'santiago':('Santiago','America/Santiago',-33.4,-70.7),'chile':('Santiago','America/Santiago',-33.4,-70.7),'montevideu':('Montevidéu','America/Montevideo',-34.9,-56.2),'brasilia':('Brasília','America/Sao_Paulo',-15.8,-47.9),'sao paulo':('São Paulo','America/Sao_Paulo',-23.5,-46.6),'rio de janeiro':('Rio de Janeiro','America/Sao_Paulo',-22.9,-43.2),'porto alegre':('Porto Alegre','America/Sao_Paulo',-30,-51.2),'manaus':('Manaus','America/Manaus',-3.1,-60),'cuiaba':('Cuiabá','America/Cuiaba',-15.6,-56.1),'rio branco':('Rio Branco','America/Rio_Branco',-10,-67.8),'fernando de noronha':('Fernando de Noronha','America/Noronha',-3.9,-32.4),'angola':('Luanda','Africa/Luanda',-8.8,13.2),'africa do sul':('Joanesburgo','Africa/Johannesburg',-26.2,28),'egito':('Cairo','Africa/Cairo',30,31.2)}


# -- datas que todo mundo conhece --------------------------------------------------------------------
def _pascoa(y):
    a,b,c=y%19,y//100,y%100;d,e=divmod(b,4);f=(b+8)//25;g=(b-f+1)//3;h=(19*a+b-d-g+15)%30;i,k=divmod(c,4);l=(32+2*e+2*i-h-k)%7;m=(a+11*h+22*l)//451;month,day=divmod(h+l-7*m+114,31);return date(y,month,day+1)
def _domingo(y,month,n):first=date(y,month,1);return first+timedelta(days=(6-first.weekday())%7+7*(n-1))


FESTAS={'natal':('Natal',lambda y:date(y,12,25)),'ano novo':('Ano Novo',lambda y:date(y,1,1)),'reveillon':('Réveillon',lambda y:date(y,12,31)),'virada':('Réveillon',lambda y:date(y,12,31)),'carnaval':('Carnaval',lambda y:_pascoa(y)-timedelta(days=47)),'pascoa':('Páscoa',_pascoa),'dia das maes':('Dia das Mães',lambda y:_domingo(y,5,2)),'dia dos pais':('Dia dos Pais',lambda y:_domingo(y,8,2)),'dia dos namorados':('Dia dos Namorados',lambda y:date(y,6,12)),'dia das criancas':('Dia das Crianças',lambda y:date(y,10,12)),'sao joao':('São João',lambda y:date(y,6,24)),'halloween':('Halloween',lambda y:date(y,10,31)),'black friday':('Black Friday',lambda y:date(y,11,1)+timedelta(days=(3-date(y,11,1).weekday())%7+22)),'fim do ano':('Fim do ano',lambda y:date(y,12,31))}


def dia_de(said,today=None):
    """(nome, data) de 'o Natal', 'meu aniversário 12/05', 'as férias dia 20 de dezembro'."""
    today=today or date.today();text=plain(said)
    for key,(name,make) in FESTAS.items():
        if key in text:moment=make(today.year);return name,moment if moment>=today else make(today.year+1)
    found=re.search(r'(\d{1,2})\s*/\s*(\d{1,2})(?:\s*/\s*(\d{2,4}))?',said);month=None
    if found:day,month,year=int(found[1]),int(found[2]),int(found[3] or 0)
    else:
        found=re.search(r'(\d{1,2})\s*(?:º|o)?\s+de\s+('+'|'.join(plain(name) for name in MESES)+r')(?:\s+de\s+(\d{4}))?',text)
        if found:day,month,year=int(found[1]),[plain(name) for name in MESES].index(found[2])+1,int(found[3] or 0)
    if not month:raise ValueError('Diga também o dia: "quanto falta para minha viagem dia 20/12".')
    try:moment=date((year+2000 if 0<year<100 else year) or today.year,month,day)
    except ValueError:raise ValueError('Essa data não existe.') from None
    if moment<today and not year:moment=moment.replace(year=today.year+1)
    name=re.sub(r'(?i)^(?:quanto(?:s dias)?\s+falta[m]?|faltam?|dias|contagem(?: regressiva)?|countdown)?\s*(?:para|pra|pro|até|ate)?\s*(?:o|a|os|as)?\s*','',said);name=re.sub(r'(?i)(?:[,\s]+(?:que é|é|no|em))?[,\s]+(?:dia\s+)?\d{1,2}\s*(?:/|º|de\b).*$','',name).strip(' ,.');name=re.sub(r'(?i)^(?:meus?|minhas?)\s+','',name)
    return (name[:1].upper()+name[1:])[:40] or 'O dia',moment


def _numeros(text):
    out=[]
    for raw in re.findall(r'\d[\d.]*(?:,\d+)?',str(text)):
        value=raw.replace('.','') if re.fullmatch(r'\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+,\d+|\d+',raw) else raw
        try:out.append(float(value.replace(',','.').rstrip('.')))
        except ValueError:continue
    return out


def _partes(text):return [part.strip(' .') for part in re.split(r'\s*[,;\n|]\s*|\s+e\s+(?=\S+$)',text) if part.strip(' .')][:12]
def _nome(text,drop):return ' '.join(re.sub(drop,' ',text,flags=re.I).split()).strip(' :,-.')


# -- entender o pedido --------------------------------------------------------------------------------
def pedido(said,text=''):
    """O modelo pronto para fixar, ou None quando nao e nada deste acervo."""
    raw=' '.join(str(said or '').split());name=plain(raw);name=re.sub(r'^(?:(?:um|uma|o|a|os|as|meu|minha|meus|minhas)\s+)+','',name)
    if not name:return None
    key=next((key for key,item in ACERVO.items() if re.fullmatch(item['palavras'],name)),None)
    return montar(key,raw,text) if key else None


def montar(key,raw='',text=''):
    """Os parametros de cada um. Levanta com a frase que falta dizer."""
    both=' '.join(part for part in (raw,text) if part).strip();p={};mark=''
    if key=='lista':
        body=re.sub(r'(?i)^.*?\b(?:lista|checklist)\b','',raw,count=1);title,colon,rest=body.partition(':')
        rows=_partes(rest if colon else '') or _partes(text) or (_partes(re.sub(r'(?i)^\s*(?:de|com)\s+','',body)) if ',' in body else [])
        if not rows:raise ValueError('Diga os itens da lista: "lista: leite, pão, café".')
        name=_nome(title if colon or text else '',r'^\s*(?:de|do|da|com)\b');p={'nome':(name[:1].upper()+name[1:])[:40] or 'Lista','itens':[[row[:60],0] for row in rows]};mark=plain(name)[:24]
    elif key=='meta':
        numbers=_numeros(both)
        if not numbers:raise ValueError('Diga quanto é a meta: "meta viagem 1200 de 5000".')
        target=max(numbers) if len(numbers)>1 else numbers[0];have=min(numbers) if len(numbers)>1 else 0;name=_nome(both,r'\b(?:meta|cofrinho|objetivo|juntar|guardar|de|da|do|para|pra|tenho|já|ja|reais|r\$|uma?|a|o|e)\b|r\$|[\d.,]+|[:%]')
        p={'nome':(name[:1].upper()+name[1:])[:40] or 'Meta','alvo':target,'valor':have,'dinheiro':bool(re.search(r'r\$|rea(?:is|l)|juntar|cofrinho|guardar|dinheiro',both,re.I)),'porcento':'%' in both};mark=plain(name)[:24]
    elif key=='contador':
        numbers=_numeros(both);name=_nome(both,r'\b(?:contador|contagem|hábito|habito|de|meta|um|uma)\b|[\d.,]+|[:]');water=not name or 'gua' in plain(name) or 'copo' in plain(name)
        p={'nome':'Copos de água' if water else (name[:1].upper()+name[1:])[:40],'alvo':numbers[-1] if numbers else 8 if water else 0,'valor':0,'agua':water,'dia':date.today().isoformat() if water else ''};mark='' if water else plain(name)[:24]
    elif key=='foco':numbers=_numeros(both);p={'inicio':datetime.now().timestamp(),'foco':max(1,min(180,int(numbers[0]))) if numbers else 25,'pausa':max(1,min(60,int(numbers[1]))) if len(numbers)>1 else 5}
    elif key=='marco':name,moment=dia_de(both);p={'nome':name,'dia':moment.isoformat(),'desde':date.today().isoformat()};mark=plain(name)[:24]
    elif key=='mundo':
        city=next((value for word,value in sorted(CIDADES.items(),key=lambda row:-len(row[0])) if word in plain(both)),None)
        if not city:raise ValueError('Ainda não tenho essa cidade. Tenho Tóquio, Londres, Lisboa, Nova York, Paris, Dubai, Sydney e outras.')
        p=dict(zip(('nome','fuso','lat','lon'),city));mark=plain(city[0])[:24]
    elif key=='qr':
        body=text or re.sub(r'(?i)^.*?\bqr(?:\s?code)?\b\s*(?:do|da|de|com|para|pra|pro)?\s*(?:o|a|meu|minha)?\s*(?:site|link|endereço|texto|whatsapp|zap|número|numero)?\s*[:]?\s*','',raw)
        if not body.strip():raise ValueError('Diga o link ou o texto do código QR.')
        phone=re.sub(r'\D','',body);link='https://wa.me/'+(phone if len(phone)>11 else '55'+phone) if re.search(r'(?i)whats|zap',raw) and len(phone)>=10 else body.strip()
        if re.fullmatch(r'[\w-]+(?:\.[\w-]+)+(?:/\S*)?',link):link='https://'+link
        p={'texto':link[:300],'nome':body.strip()[:40]};mark=plain(body)[:24]
    elif key=='dado':numbers=_numeros(both) or [float(n) for n in re.findall(r'(?i)\bd(\d+)',both)];p={'lados':max(2,min(100,int(numbers[0]))) if numbers else 6,'valor':1,'vez':0}
    elif key=='planta':p={'desde':date.today().isoformat()}
    elif key=='figura':
        name=_nome(raw,r'^(?:uma?\s+)?(?:figura|ícone|icone|objeto|modelo|holograma|forma)\s+(?:3d\s+)?(?:de|do|da)?|\b(?:em\s+)?3d\b') or text;found=figura(name)
        if not found:return None
        p=found;mark=plain(name)[:24]
    elif key=='quadro':return foto(_nome(raw,r'^(?:uma?\s+)?(?:fotos?|imagem|imagens|retrato|quadro)\s+(?:de|do|da|dos|das)') or text)
    return modelo(key,p,mark)


def modelo(key,p=None,mark='',**extra):
    p=p or {};item=ACERVO[key];out={'kind':'peca','peca':key,'pin_key':'peca:'+key+('-'+mark if mark else ''),'title':p.get('nome') or item['nome'],'params':p,'items':[],**extra}
    if item.get('vivo'):out.update(loading=True,refresh={'provider':'peca_viva' if key in ('rede','musica') else 'peca','parameters':{'nome':key}})
    return out


def figura(name):
    from core import biblioteca
    found=biblioteca.figura(name);solid=None if found else biblioteca.forma(name)
    return {'nome':name[:1].upper()+name[1:],'figura':found} if found else {'nome':name[:1].upper()+name[1:],'forma':solid} if solid else None


def foto(name):
    """Uma foto de verdade, buscada agora. Roda fora da interface."""
    from core import biblioteca
    found=biblioteca.foto(name)
    if not found:raise ValueError(f'Não achei foto de {name}.')
    return modelo('quadro',{'nome':name[:1].upper()+name[1:],'fonte':found[2]},plain(name)[:24],imagem=found[0])


def qualquer(said,text=''):
    """Nunca recusa: figura em 3D, busca que se atualiza, ou o proprio texto."""
    raw=' '.join(str(said or text or '').split());bare=re.sub(r'(?i)^(?:um|uma|o|a|os|as)\s+','',raw)
    if not raw:raise ValueError('Diga o que devo fixar.')
    if re.search(r'(?i)\b(?:preço|preco|quanto custa|valor d|resultado|ranking|cotação|lançamento|estreia|quem ganhou|tabela do|trânsito|horário d)',raw):return {'kind':'search','pin_key':'search:'+plain(bare)[:40],'title':bare[:1].upper()+bare[1:60],'loading':True,'items':[],'refresh':{'provider':'search','parameters':{'query':raw[:300],'mode':'search'}}}
    if len(bare.split())<=3 and not text and (found:=figura(bare)):return modelo('figura',found,plain(bare)[:24])
    if text and said and plain(said)!=plain(text):return {'kind':'data','pin_key':'data:'+plain(said)[:40],'title':str(said)[:60],'text':str(text)[:400],'items':[{'title':row[:120]} for row in str(text).split('\n') if row.strip()][:6]}
    return {'kind':'note','title':'NOTA','text':str(text or said)[:500],'items':[],'source':'Nota local'}


# -- dados de agora --------------------------------------------------------------------------------------
def lua(now):
    """(nome, fracao iluminada, idade 0 a 1, dias ate a cheia) pelo ciclo medio; erra no maximo meio dia."""
    age=((now.timestamp()-datetime(2000,1,6,18,14,tzinfo=timezone.utc).timestamp())/86400/29.530588853)%1;lit=(1-math.cos(2*math.pi*age))/2
    names=('Nova','Crescente','Quarto crescente','Crescente cheia','Cheia','Minguante cheia','Quarto minguante','Minguante');return names[int(age*8+.5)%8],lit,age,((.5-age)%1)*29.53


def _sol():
    import requests
    from core.lugares import find
    from core.profile import read_profile
    city=read_profile()['city']
    if not city:raise ValueError('Diga sua cidade uma vez: "minha cidade é Porto Alegre".')
    place=find(city)
    if not place:raise ValueError('Não achei a sua cidade.')
    day=requests.get('https://api.open-meteo.com/v1/forecast',params={'latitude':place['latitude'],'longitude':place['longitude'],'daily':'sunrise,sunset','timezone':'auto','forecast_days':2},timeout=9).json()['daily'];return {'cidade':place['name'],'nasce':day['sunrise'],'poe':day['sunset']}


def tocando():
    """O que o computador esta tocando, pelo titulo da janela do tocador."""
    import os
    if os.name!='nt':return {}
    import psutil
    import win32gui
    import win32process
    found=[]
    def see(handle,_):
        title=win32gui.GetWindowText(handle)
        if title and win32gui.IsWindowVisible(handle):
            try:app=psutil.Process(win32process.GetWindowThreadProcessId(handle)[1]).name().casefold()
            except (psutil.Error,OSError):return True
            if app=='spotify.exe' and ' - ' in title:found.insert(0,{'titulo':title.split(' - ',1)[1],'artista':title.split(' - ',1)[0],'onde':'Spotify'})
            elif (hit:=re.match(r'(?:\(\d+\)\s*)?(.+?) - YouTube(?: Music)?(?: [-—e].*)?$',title)):found.append({'titulo':hit[1],'artista':'','onde':'YouTube'})
        return True
    win32gui.EnumWindows(see,None);return found[0] if found else {}


def ler(name):
    """Consulta de um item vivo. Roda fora da interface e devolve so os dados."""
    if name=='lembretes':
        from core import reminders
        return {'avisos':[{'texto':item['message'],'em':item['at']} for item in reminders.upcoming()[:12]]}
    if name=='sol':return _sol()
    if name in ('rede','bateria','disco'):
        from core import medidores
        text,level,detail=medidores.ler([name])[name];return {'valor':text,'nivel':level,'detalhe':detail}
    if name=='musica':return {'tocando':tocando()}
    if name=='painel':
        from core import painel_vivo
        rows=painel_vivo.conversas(20);return {'conversas':[{'nome':row['nome'],'novas':row['novas'],'ultima':row['ultima']} for row in rows]}
    return {}


def buscar(params):
    name=str(params.get('nome') or '')
    if name not in ACERVO:raise ValueError('Não conheço essa peça.')
    return {'kind':'peca','peca':name,'pin_key':'peca:'+name,'title':ACERVO[name]['nome'],'items':[],'params':{},'vivos':ler(name)}


# -- o que a peca diz ----------------------------------------------------------------------------------------
def _n(value,money=False,percent=False):
    from core.fixos import _br
    return ('R$ ' if money else '')+_br(value,0 if abs(value-round(value))<.005 else 2)+('%' if percent else '')


def linha(data,now):
    from core.fixos import _curto,dia,falta,quando
    key=data.get('peca');p=data.get('params') or {};live=data.get('vivos') or {};out={'tipo':key,'titulo':ACERVO.get(key,{}).get('nome',''),'dados':{}}
    if key=='lembretes':
        rows=[(quando(item['em'])[0],item['texto']) for item in live.get('avisos') or []];rows=[row for row in rows if row[0]];first=rows[0] if rows else None
        out.update(numero=f'{first[0]:%H:%M}' if first else '',forte=first[1] if first else 'Nenhum lembrete',fraco=(falta(first[0],now) or dia(first[0],now).capitalize()) if first else 'Peça: me lembra de ligar às 15h',linhas=[[text,('' if moment.date()==now.date() else dia(moment,now)+' ')+f'{moment:%H:%M}'] for moment,text in rows[1:4]],quente=bool(first and (first[0]-now).total_seconds()<600),dados={'n':len(rows),'perto':max(0,1-(first[0]-now).total_seconds()/3600) if first else 0})
    elif key=='lista':
        rows=p.get('itens') or [];done=sum(1 for row in rows if row[1]);left=[row for row in rows if not row[1]];out.update(titulo=p.get('nome'),numero=f'{done}/{len(rows)}',forte=left[0][0] if left else 'Tudo pronto',fraco='' if left else 'Lista concluída',linhas=[[row[0],'feito' if row[1] else ''] for row in (left[1:]+[row for row in rows if row[1]])[:4]],dados={'itens':[bool(row[1]) for row in rows]})
    elif key=='meta':
        have,target=float(p.get('valor') or 0),float(p.get('alvo') or 1);share=max(0,min(1,have/target if target else 0));out.update(titulo=p.get('nome'),numero=f'{share*100:.0f}%',forte=_n(have,p.get('dinheiro'),p.get('porcento')),fraco=f"de {_n(target,p.get('dinheiro'),p.get('porcento'))}"+('' if have>=target else f", faltam {_n(target-have,p.get('dinheiro'),p.get('porcento'))}"),dados={'nivel':share})
        if have>=target:out['fraco']='Meta batida'
    elif key=='contador':
        value=0 if p.get('dia') and p['dia']!=now.date().isoformat() else int(p.get('valor') or 0);target=int(p.get('alvo') or 0);out.update(titulo=p.get('nome'),numero=str(value)+(f'/{target}' if target else ''),forte='Meta do dia batida' if target and value>=target else f'Faltam {target-value}' if target else 'Até agora',fraco='Diga: mais um'+(' copo' if p.get('agua') else ''),dados={'nivel':min(1,value/target) if target else .5,'valor':value,'alvo':target,'agua':bool(p.get('agua'))})
    elif key=='foco':
        size,rest=int(p.get('foco') or 25)*60,int(p.get('pausa') or 5)*60;spent=max(0,now.timestamp()-float(p.get('inicio') or now.timestamp()));cycle,at=divmod(spent,size+rest);focus=at<size;left=size-at if focus else size+rest-at;out.update(titulo='Foco' if focus else 'Pausa',numero=f'{int(left//60):02d}:{int(left%60):02d}',forte='Concentre' if focus else 'Respire um pouco',fraco=f'{int(cycle)+1}º ciclo',dados={'inicio':p.get('inicio'),'foco':size,'pausa':rest})
    elif key=='marco':
        target=date.fromisoformat(p['dia']);left=(target-now.date()).days;start=date.fromisoformat(p.get('desde') or p['dia']);whole=max(1,(target-start).days);out.update(titulo=p.get('nome'),numero=str(max(0,left)),forte='É hoje!' if left==0 else 'Já passou' if left<0 else 'dia' if left==1 else 'dias',fraco=f'{SEMANA[target.weekday()].capitalize()}, {target.day} de {MESES[target.month-1]}',quente=left==0,dados={'dias':max(0,left),'nivel':max(0,min(1,1-left/whole)) if whole>1 else .1})
    elif key=='mundo':
        from zoneinfo import ZoneInfo
        try:there=now.astimezone(ZoneInfo(p['fuso']))
        except Exception:there=now
        gap=round((there.utcoffset()-now.utcoffset()).total_seconds()/3600,1);out.update(titulo=p.get('nome'),numero=f'{there:%H:%M}',forte='Mesmo horário' if not gap else f"{abs(gap):g} h {'à frente' if gap>0 else 'atrás'}".replace('.',','),fraco=SEMANA[there.weekday()].capitalize()+(', já é noite' if there.hour>=19 or there.hour<5 else ''),dados={'fuso':p.get('fuso'),'lat':p.get('lat'),'lon':p.get('lon'),'hora':there.hour+there.minute/60})
    elif key=='lua':
        name,lit,age,full=lua(now);out.update(titulo='Lua',numero=f'{lit*100:.0f}%',forte=name,fraco='Cheia hoje' if full<.6 or full>29 else f'Cheia em {round(full)} dia'+('s' if round(full)!=1 else ''),dados={'idade':age})
    elif key=='sol':
        rise=[datetime.fromisoformat(text).astimezone() for text in live.get('nasce') or []];down=[datetime.fromisoformat(text).astimezone() for text in live.get('poe') or []]
        if rise and down:
            day=rise[0]<=now<down[0];next_,name=(down[0],'Pôr do sol') if day else (rise[0],'Nascer do sol') if now<rise[0] else (rise[-1],'Nascer do sol');out.update(titulo=live.get('cidade') or 'Sol',numero=f'{next_:%H:%M}',forte=name,fraco=falta(next_,now) or dia(next_,now).capitalize(),linhas=[['Nasce',f'{rise[0]:%H:%M}'],['Põe',f'{down[0]:%H:%M}']],dados={'arco':(now-rise[0]).total_seconds()/max(1,(down[0]-rise[0]).total_seconds())})
    elif key=='ano':
        day=now.timetuple().tm_yday;total=366 if date(now.year,12,31).timetuple().tm_yday==366 else 365;out.update(titulo=str(now.year),numero=f'{day/total*100:.0f}%',forte=f'Dia {day} de {total}',fraco=f'Faltam {total-day} dias' if total-day!=1 else 'Falta 1 dia',dados={'dia':day,'total':total})
    elif key in ('rede','bateria','disco'):
        detail=str(live.get('detalhe') or '');out.update(titulo={'rede':'Internet','bateria':'Bateria','disco':'Disco'}[key],numero=str(live.get('valor') or '').replace('--',''),forte={'rede':'Mbps agora','bateria':detail,'disco':'em uso'}[key],fraco={'rede':detail.replace('Mbps, ','').capitalize()+(' Mbps' if 'enviando' in detail else ''),'bateria':'','disco':detail}[key],quente=key=='bateria' and live.get('nivel') is not None and live['nivel']<.2 and detail!='Carregando' or key=='disco' and (live.get('nivel') or 0)>.92,dados={'nivel':live.get('nivel'),'carrega':detail=='Carregando'})
        if key=='bateria' and live.get('nivel') is None:out.update(numero='',forte='Ligado na tomada',fraco='Este computador não tem bateria')
    elif key=='musica':now_=live.get('tocando') or {};out.update(titulo=now_.get('onde') or 'Música',forte=_curto(now_.get('titulo') or 'Nada tocando',70),fraco=now_.get('artista') or ('' if now_ else 'Abra o Spotify ou o YouTube'),dados={'toca':bool(now_)})
    elif key=='painel':
        rows=live.get('conversas') or [];new=[row for row in rows if row['novas']];total=sum(row['novas'] for row in new);first=(new or rows or [None])[0];out.update(titulo='Painel Dief',numero=str(total),forte=f"{first['nome']}: {_curto(first['ultima'],60)}" if first else 'Nenhuma conversa',fraco='mensagens novas' if total>1 else 'mensagem nova' if total else 'Tudo lido',linhas=[[row['nome'],str(row['novas'])] for row in new[1:4]],dados={'total':total})
    elif key=='frase':out.update(titulo='Frase do dia',forte=FRASES[now.timetuple().tm_yday%len(FRASES)])
    elif key=='qr':out.update(titulo='Aponte a câmera',forte=p.get('nome') or '',dados={'matriz':_qr(p.get('texto') or '')})
    elif key=='dado':out.update(titulo=f"Dado de {p.get('lados') or 6}",numero=str(p.get('valor') or 1),forte='Diga: joga o dado' if not p.get('vez') else 'Saiu',dados={'valor':p.get('valor') or 1,'vez':p.get('vez') or 0,'lados':p.get('lados') or 6})
    elif key=='planta':days=(now.date()-date.fromisoformat(p.get('desde') or now.date().isoformat())).days;out.update(titulo='Planta',numero='',forte='Acabou de brotar' if days<1 else f'{days} dia'+('s' if days!=1 else '')+' crescendo',dados={'cresce':min(1,.18+days/30)})
    elif key in ('lareira','aquario','galaxia'):out.update(titulo='')
    elif key=='figura':out.update(titulo='',forte='',dados={name:p[name] for name in ('figura','forma') if p.get(name)})
    elif key=='quadro':out.update(tipo='photo',titulo=p.get('nome') or '',imagem=data.get('imagem') or '')
    return out


def _qr(text):
    import qrcode
    code=qrcode.QRCode(border=0,error_correction=qrcode.constants.ERROR_CORRECT_M);code.add_data(text);code.make(fit=True);return [''.join('1' if cell else '0' for cell in row) for row in code.get_matrix()]


# -- mexer no que ja esta fixado -------------------------------------------------------------------------------
def mexer(data,said):
    """'mais um copo', '+200', 'comprei o pão', 'joga' -> parametros novos, ou None se nao se aplica."""
    import random
    key=data.get('peca');p=dict(data.get('params') or {});text=plain(said);numbers=_numeros(said);less=bool(re.search(r'\b(?:menos|tira|gastei|retira|diminui)\b|(?<!\w)-\s*\d',str(said).casefold()))
    if key=='contador':
        today=date.today().isoformat()
        if p.get('dia') and p['dia']!=today:p.update(dia=today,valor=0)
        if re.search(r'zera|recomeca|reinicia',text):p['valor']=0
        elif numbers and re.search(r'\b(?:meta|alvo)\b',text):p['alvo']=numbers[-1]
        elif numbers and re.search(r'\b(?:sao|esta em|estou em|ja (?:bebi|tomei|fiz)|total)\b',text):p['valor']=numbers[0]
        else:p['valor']=max(0,(p.get('valor') or 0)+(-1 if less else 1)*(numbers[0] if numbers else 2 if re.search(r'\bdois\b|\bduas\b',text) else 1))
    elif key=='meta':
        if not numbers:return None
        if re.search(r'\b(?:meta|alvo|objetivo)\b',text) and len(numbers)==1:p['alvo']=numbers[0]
        elif re.search(r'\+|\bmais\b|guardei|juntei|depositei|ganhei|adiciona|soma|coloquei',str(said).casefold()) or less:p['valor']=max(0,(p.get('valor') or 0)+(-1 if less else 1)*numbers[0])
        else:p['valor']=numbers[0]
    elif key=='lista':
        rows=[list(row) for row in p.get('itens') or []]
        if re.search(r'\b(?:adiciona|acrescenta|poe|coloca|inclui|bota|mais)\b',text):rows+=[[row[:60],0] for row in _partes(re.sub(r'(?i)^.*?\b(?:adiciona|acrescenta|põe|poe|coloca|inclui|bota|mais)\b\s*','',re.sub(r'(?i)\s+n[ao]\s+lista.*$','',str(said))))]
        else:
            hit=[row for row in rows if plain(row[0]) in text or any(word in plain(row[0]).split() for word in text.split() if len(word)>3)] or (rows if re.search(r'\b(?:tudo|todos|todas)\b',text) else [])
            if not hit:return None
            undo=bool(re.search(r'\b(?:desmarca|nao|falta)\b',text));drop=bool(re.search(r'\b(?:tira|remove|apaga)\b',text));rows=[row for row in rows if row not in hit] if drop else [[row[0],0 if undo else 1] if row in hit else row for row in rows]
        p['itens']=rows[:12]
    elif key=='dado':p.update(valor=random.SystemRandom().randint(1,int(p.get('lados') or 6)),vez=int(p.get('vez') or 0)+1)
    elif key=='foco':p['inicio']=datetime.now().timestamp();p['foco']=max(1,min(180,int(numbers[0]))) if numbers else p.get('foco') or 25
    elif key=='marco' and numbers:name,moment=dia_de(said);p.update(dia=moment.isoformat())
    else:return None
    return p


def catalogo():
    """Tudo o que da para fixar, com um jeito de pedir cada um."""
    common=[('Clima','clima do Rio'),('Agenda','minha agenda'),('Tarefas','tarefas'),('E-mail','e-mail'),('WhatsApp','WhatsApp'),('Notícias','notícias'),('Computador','computador'),('Relógio','relógio'),('Cotação','dólar'),('Placar','placar do Grêmio'),('Casa','luzes da casa'),('Contagem','timer de 10 minutos'),('Nota','nota: comprar pão')]
    return common+[(item['nome'],item['exemplo']) for item in ACERVO.values()]
