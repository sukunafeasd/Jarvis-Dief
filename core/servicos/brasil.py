"""Consultas do dia a dia no Brasil, sem conta: CEP, CNPJ, feriados, dolar, cripto, FIPE, juros, futebol e loteria."""
import re
from datetime import date,datetime,timedelta
from core.poder import plain
from core.servicos import pedir

BR='https://brasilapi.com.br/api'


def _so(value):return re.sub(r'\D','',str(value or ''))


def cep(p):
    code=_so(p.get('busca'))
    if len(code)!=8:raise ValueError('O CEP tem 8 números.')
    try:data=pedir('GET',f'{BR}/cep/v2/{code}');return {'cep':code[:5]+'-'+code[5:],'rua':data.get('street'),'bairro':data.get('neighborhood'),'cidade':data['city'],'estado':data['state']}
    except ValueError:
        data=pedir('GET',f'https://viacep.com.br/ws/{code}/json/')
        if data.get('erro'):raise ValueError('Esse CEP não existe.') from None
        return {'cep':data['cep'],'rua':data.get('logradouro'),'bairro':data.get('bairro'),'cidade':data['localidade'],'estado':data['uf']}


def _digito(numbers,weights):rest=sum(int(a)*b for a,b in zip(numbers,weights))%11;return 0 if rest<2 else 11-rest
def cnpj_valido(code):return len(code)==14 and len(set(code))>1 and int(code[12])==_digito(code,(5,4,3,2,9,8,7,6,5,4,3,2)) and int(code[13])==_digito(code,(6,5,4,3,2,9,8,7,6,5,4,3,2))


def cnpj(p):
    code=_so(p.get('busca'))
    if not cnpj_valido(code):raise ValueError('Esse CNPJ não é válido: confira os números.')
    data=pedir('GET',f'{BR}/cnpj/v1/{code}');return {'empresa':data.get('razao_social'),'nome_fantasia':data.get('nome_fantasia'),'situacao':data.get('descricao_situacao_cadastral'),'aberta_em':data.get('data_inicio_atividade'),'atividade':data.get('cnae_fiscal_descricao'),'cidade':f"{data.get('municipio')}, {data.get('uf')}",'telefone':data.get('ddd_telefone_1'),'socios':[item.get('nome_socio') for item in data.get('qsa') or []][:6]}


def feriados(p):
    year=int((re.search(r'20\d\d',str(p.get('busca') or '')) or [date.today().year])[0]);rows=pedir('GET',f'{BR}/feriados/v1/{year}');today=date.today().isoformat();days=('segunda','terça','quarta','quinta','sexta','sábado','domingo');shape=lambda item:{'feriado':item['name'],'data':f"{item['date'][8:]}/{item['date'][5:7]}",'dia':days[date.fromisoformat(item['date']).weekday()]}
    coming=[item for item in rows if item['date']>=today] if year==date.today().year else rows;return {'proximo':shape(coming[0]) if coming else None,'seguintes':[shape(item) for item in coming[1:8]]}


MOEDAS={'dolar':'USD','dolares':'USD','euro':'EUR','euros':'EUR','libra':'GBP','peso argentino':'ARS','peso':'ARS','iene':'JPY','franco':'CHF','dolar canadense':'CAD','guarani':'PYG','peso uruguaio':'UYU','yuan':'CNY','real':'BRL'}
CRIPTO={'bitcoin':'bitcoin','btc':'bitcoin','ethereum':'ethereum','eth':'ethereum','solana':'solana','sol':'solana','dogecoin':'dogecoin','doge':'dogecoin','cardano':'cardano','xrp':'ripple','ripple':'ripple','bnb':'binancecoin','litecoin':'litecoin','tether':'tether','usdt':'tether'}


def _reais(value):return f'R$ {value:,.2f}'.replace(',','@').replace('.',',').replace('@','.')


def dinheiro(p):
    """Cotacao e conta pronta: '150 dolares', 'bitcoin', 'euro'."""
    text=plain(p.get('busca') or 'dolar');raw=re.search(r'\d+(?:[.,]\d+)*',str(p.get('busca') or ''));amount=1.
    if raw:number=raw[0];amount=float(number.replace('.','').replace(',','.') if ',' in number else number.replace('.','') if re.fullmatch(r'\d{1,3}(?:\.\d{3})+',number) else number)
    coin=next((key for name,key in CRIPTO.items() if name in text.split()),None)
    if coin:data=pedir('GET','https://api.coingecko.com/api/v3/simple/price',params={'ids':coin,'vs_currencies':'brl,usd','include_24hr_change':'true'})[coin];return {'moeda':coin,'vale':_reais(data['brl']),'em_dolar':round(data['usd'],2),'mudou_em_24h':f"{data.get('brl_24h_change') or 0:+.1f}%".replace('.',','),**({'quantia':f'{amount:g}'.replace('.',','),'da':_reais(data['brl']*amount)} if amount!=1 else {})}
    code=next((key for name,key in sorted(MOEDAS.items(),key=lambda row:-len(row[0])) if name in text),None) or (re.search(r'\b(usd|eur|gbp|ars|jpy|chf|cad|cny|uyu|pyg)\b',text) or ['usd'])[0].upper();back=bool(re.search(r'\breais\b|\breal\b',text)) and code!='BRL'
    data=next(iter(pedir('GET',f'https://economia.awesomeapi.com.br/json/last/{code}-BRL').values()));price=float(data['bid']);out={'moeda':data['name'].split('/')[0],'vale':_reais(price),'mudou_hoje':f"{float(data['pctChange']):+.2f}%".replace('.',','),'maxima':_reais(float(data['high'])),'minima':_reais(float(data['low'])),'hora':data.get('create_date')}
    if amount!=1:out['conta']=f'{_reais(amount)} = {amount/price:,.2f} {code}' if back and re.search(r'\d[\d.,]*\s*(?:mil\s*)?(?:reais|real)',text) else f'{amount:g} {code} = {_reais(amount*price)}'
    return out


def cotacao(p):
    """Numeros puros para a peca fixada: valor, variacao e a serie recente."""
    text=plain(p.get('busca') or 'dolar');coin=next((key for name,key in CRIPTO.items() if name in text.split()),None)
    if coin:
        data=pedir('GET',f'https://api.coingecko.com/api/v3/coins/{coin}/market_chart',params={'vs_currency':'brl','days':'1'});series=[row[1] for row in data['prices']]
        if not series:raise ValueError('Cotação sem dados agora.')
        return {'name':coin.replace('-',' ').title(),'value':series[-1],'change':(series[-1]/series[0]-1)*100 if series[0] else 0,'window':'em 24h','high':max(series),'low':min(series),'series':series[::max(1,len(series)//26)][-26:]}
    code=next((key for name,key in sorted(MOEDAS.items(),key=lambda row:-len(row[0])) if name in text),None) or 'USD';rows=pedir('GET',f'https://economia.awesomeapi.com.br/json/daily/{code}-BRL/30');now=rows[0]
    return {'name':str(now.get('name') or code).split('/')[0],'value':float(now['bid']),'change':float(now.get('pctChange') or 0),'high':float(now['high']),'low':float(now['low']),'series':[float(row['bid']) for row in reversed(rows)]}


def juros(p):return {item['nome']:f"{item['valor']}%".replace('.',',') for item in pedir('GET',f'{BR}/taxas/v1')}


def fipe(p):
    """Preco de tabela de carro, moto ou caminhao pelo nome."""
    text=plain(p.get('busca'));kind='motos' if 'moto' in text.split() else 'caminhoes' if 'caminhao' in text.split() else 'carros';words=[word for word in text.split() if word not in ('carro','moto','caminhao','de','do','da','o','a','fipe','tabela','preco','ano','valor')];year=next((word for word in words if re.fullmatch(r'(?:19|20)\d\d',word)),None);words=[word for word in words if word!=year];root='https://parallelum.com.br/fipe/api/v1/'+kind
    brands=pedir('GET',root+'/marcas');brand=next((item for item in brands if any(word==part for word in words for part in plain(item['nome']).split())),None)
    if not brand:raise ValueError('Diga a marca e o modelo, como "Fiat Uno 2015".')
    rest=[word for word in words if word not in plain(brand['nome']).split()];models=pedir('GET',f"{root}/marcas/{brand['codigo']}/modelos")['modelos'];found=[item for item in models if all(word in plain(item['nome']).split() or word in plain(item['nome']) for word in rest)]
    if not found:raise ValueError(f"Não achei esse modelo da {brand['nome']}.")
    for model in found[:6]:
        years=pedir('GET',f"{root}/marcas/{brand['codigo']}/modelos/{model['codigo']}/anos");pick=next((item for item in years if not year or item['codigo'].startswith(year)),None)
        if pick:data=pedir('GET',f"{root}/marcas/{brand['codigo']}/modelos/{model['codigo']}/anos/{pick['codigo']}");return {'modelo':data['Modelo'],'ano':data['AnoModelo'],'combustivel':data['Combustivel'],'preco':data['Valor'],'referencia':data['MesReferencia'],**({'outros_modelos':[item['nome'] for item in found[:8] if item is not model]} if len(found)>1 else {})}
    raise ValueError('Esse modelo não tem preço para o ano pedido.')


LIGAS={'brasileirao':'bra.1','serie a':'bra.1','brasileiro':'bra.1','serie b':'bra.2','libertadores':'conmebol.libertadores','sul americana':'conmebol.sudamericana','sulamericana':'conmebol.sudamericana','copa do brasil':'bra.copa_do_brazil','champions':'uefa.champions','premier':'eng.1','ingles':'eng.1','espanhol':'esp.1','la liga':'esp.1','italiano':'ita.1','alemao':'ger.1','frances':'fra.1','gaucho':'bra.camp.gaucho','paulista':'bra.camp.paulista','carioca':'bra.camp.carioca','mundial':'fifa.cwc','copa do mundo':'fifa.world'}


def futebol(p):
    """Jogos e placares de agora, ou a tabela de um campeonato."""
    text=plain(p.get('busca') or 'brasileirao');league=next((code for name,code in LIGAS.items() if name in text),'bra.1');root='https://site.api.espn.com/apis'
    if re.search(r'\b(?:tabela|classificacao|lider|colocacao|posicao)\b',text):
        data=pedir('GET',f'{root}/v2/sports/soccer/{league}/standings');rows=[]
        for entry in data['children'][0]['standings']['entries']:stats={item['name']:item.get('value') for item in entry['stats']};rows.append((stats.get('rank') or 99,entry['team']['displayName'],int(stats.get('points') or 0),int(stats.get('gamesPlayed') or 0)))
        rows.sort();return {'campeonato':data.get('name'),'tabela':[f'{int(rank)}º {name}, {points} pontos, {played} jogos' for rank,name,points,played in rows[:20]]}
    team=next((word for word in text.split() if word not in ('jogo','jogos','do','da','de','o','a','hoje','futebol','placar','quando','joga','quanto','ta','esta','foi') and not any(word in name for name in LIGAS)),None);day=date.today();data=pedir('GET',f'{root}/site/v2/sports/soccer/{league}/scoreboard',params={'dates':f'{day-timedelta(days=2):%Y%m%d}-{day+timedelta(days=8):%Y%m%d}','limit':80});rows=[]
    for event in data.get('events',[]):
        game=event['competitions'][0];sides=sorted(game['competitors'],key=lambda item:item['homeAway']!='home');names=[item['team']['displayName'] for item in sides];state=event['status']['type'];when=datetime.fromisoformat(event['date'].replace('Z','+00:00')).astimezone()
        if team and not any(team in plain(name) for name in names):continue
        rows.append({'jogo':f"{names[0]} {sides[0].get('score')} x {sides[1].get('score')} {names[1]}" if state['state']!='pre' else f'{names[0]} x {names[1]}','situacao':{'pre':when.strftime('%d/%m às %H:%M'),'in':'ao vivo, '+str(event['status'].get('displayClock') or ''),'post':'encerrado, '+when.strftime('%d/%m')}[state['state']]})
    return {'campeonato':(data.get('leagues') or [{}])[0].get('name'),'jogos':rows[:16] or 'nenhum jogo nesses dias'}


def placar(p):
    """O jogo que interessa agora de um time ou campeonato: ao vivo, o proximo ou o ultimo."""
    text=plain(p.get('busca') or '');league=next((code for name,code in LIGAS.items() if name in text),'');team=' '.join(word for word in text.split() if word not in ('jogo','jogos','do','da','de','o','a','hoje','futebol','placar','time') and not any(word in name for name in LIGAS if league));day=date.today();games=[]
    for code in ([league] if league else ['bra.1','conmebol.libertadores','bra.copa_do_brazil','bra.2'] if team else ['bra.1']):
        data=pedir('GET',f'https://site.api.espn.com/apis/site/v2/sports/soccer/{code}/scoreboard',params={'dates':f'{day-timedelta(days=4):%Y%m%d}-{day+timedelta(days=8):%Y%m%d}','limit':'60'})
        for event in data.get('events',[]):
            game=event['competitions'][0];sides=sorted(game['competitors'],key=lambda item:item['homeAway']!='home')
            if team and not any(team in plain(item['team']['displayName']) for item in sides):continue
            state=event['status']['type']['state'];moment=datetime.fromisoformat(event['date'].replace('Z','+00:00'));gap=abs((moment-datetime.now(moment.tzinfo)).total_seconds())
            side=lambda item:{'name':item['team'].get('shortDisplayName') or item['team']['displayName'],'score':int(item.get('score') or 0) if str(item.get('score') or '0').isdigit() else 0,'color':'#'+item['team']['color'] if re.fullmatch(r'[0-9a-fA-F]{6}',str(item['team'].get('color') or '')) else None}
            games.append(((0 if state=='in' else 1),gap if state!='post' else gap*1.6,{'league':(data.get('leagues') or [{}])[0].get('name') or 'Futebol','state':state,'date':event['date'],'clock':str(event['status'].get('displayClock') or '') if state=='in' else '','home':side(sides[0]),'away':side(sides[1])}))
        if games and min(games,key=lambda row:row[:2])[0]==0:break
    return min(games,key=lambda row:row[:2])[2] if games else {'league':'Futebol','text':'Nenhum jogo por perto'}


SORTES={'mega':'megasena','quina':'quina','lotofacil':'lotofacil','lotomania':'lotomania','dupla':'duplasena','timemania':'timemania','dia de sorte':'diadesorte','super sete':'supersete','milionaria':'maismilionaria'}


def loteria(p):
    text=plain(p.get('busca') or 'mega');name=next((code for word,code in SORTES.items() if word in text),'megasena');data=pedir('GET','https://servicebus2.caixa.gov.br/portaldeloterias/api/'+name);return {'loteria':data.get('tipoJogo'),'concurso':data.get('numero'),'data':data.get('dataApuracao'),'numeros':data.get('listaDezenas'),'acumulou':data.get('acumulado'),'proximo_em':data.get('dataProximoConcurso'),'premio_previsto':_reais(data.get('valorEstimadoProximoConcurso') or 0)}


def ddd(p):data=pedir('GET',f"{BR}/ddd/v1/{_so(p.get('busca'))[:2]}");return {'estado':data['state'],'cidades':[city.title() for city in data['cities'][:12]],'total':len(data['cities'])}
def banco(p):
    wanted=plain(p.get('busca'));rows=[item for item in pedir('GET',f'{BR}/banks/v1') if item.get('code') and (wanted==str(item['code']) or wanted in plain(item.get('fullName')))]
    if not rows:raise ValueError('Não achei esse banco.')
    return {'bancos':[f"{item['code']:03d} {item['name']}" for item in rows[:6]]}


ACOES={'cep':(cep,'busca: o CEP',False),'cnpj':(cnpj,'busca: o CNPJ',False),'feriados':(feriados,'busca?: ano',False),'dinheiro':(dinheiro,'busca: "150 dólares", "bitcoin", "500 reais em euro"',False),'juros':(juros,'',False),'fipe':(fipe,'busca: "Fiat Uno 2015"',False),'futebol':(futebol,'busca: time, campeonato ou "tabela do brasileirão"',False),'loteria':(loteria,'busca: mega, quina...',False),'ddd':(ddd,'busca: o DDD',False),'banco':(banco,'busca: nome ou número',False)}
