"""A tela livre do Jarvis: tudo o que ele poe ao lado do holograma.

Aqui fica o que esta exposto, em ordem e com nome. O palco so desenha. No painel os itens
aparecem no proprio palco; no Astral, em uma camada transparente por cima do Windows, que
deixa os cliques passarem. A mesma lista serve aos dois, entao nada se perde na troca.
"""
import copy
import json
import re
import threading
import time
from pathlib import Path
from core import biblioteca,poder
from core.poder import plain

TIPOS=('texto','lista','cartoes','tabela','grafico','fluxo','linha_do_tempo','icone3d','forma3d','desenho','imagem','contagem','codigo','aovivo','mascote','cena')
TAMANHOS={'pequeno':.62,'medio':1.,'grande':1.45,'gigante':2.2,'menor':.7,'maior':1.4}
LUGARES={'centro':(.5,.5),'meio':(.5,.5),'esquerda':(.17,.5),'direita':(.83,.5),'cima':(.5,.18),'topo':(.5,.18),'baixo':(.5,.82),'embaixo':(.5,.82),'esquerdo':(.17,.5),'direito':(.83,.5),'superior':(.5,.18),'inferior':(.5,.82)}
LIMITE=24
_lock=threading.RLock()
_itens={}
_antes=[]
_estado={'serie':0,'enviado':None,'lugares':{}}


def separar(row):return [part.strip() for part in str(row).split('|')]


def numero(value):
    """'R$ 1.234,56', '12,5%', '3 mil' para numero; None se nao houver."""
    text=str(value).lower();found=re.search(r'-?\d[\d.,]*',text)
    if not found:return None
    raw=found[0].rstrip('.,')
    if ',' in raw and '.' in raw:raw=raw.replace('.','').replace(',','.') if raw.rfind(',')>raw.rfind('.') else raw.replace(',','')
    elif ',' in raw:raw=raw.replace(',','.')
    elif re.fullmatch(r'-?\d{1,3}(?:\.\d{3})+',raw):raw=raw.replace('.','')
    try:out=float(raw)
    except ValueError:return None
    return out*next((times for word,times in (('trilh',1e12),('bilh',1e9),('milh',1e6),('mil',1e3)) if re.search(r'\d\s*'+word,text)),1)


def duracao(text):
    """'10 minutos', '1h30', '90s', '1:30' em segundos."""
    text=str(text or '').lower().replace(',','.')
    if match:=re.fullmatch(r'\s*(\d+):(\d{2})(?::(\d{2}))?\s*',text):a,b,c=match.groups();return int(a)*3600+int(b)*60+int(c) if c else int(a)*60+int(b)
    total=0.;last=None
    for value,unit in re.findall(r'(\d+(?:\.\d+)?)\s*(h|m|s)?',text):
        unit=unit or ('m' if last=='h' or last is None else 's');last=unit;total+=float(value)*{'h':3600,'m':60,'s':1}[unit]
    return round(total) or None


def lugar(text):
    raw=str(text or '').strip()
    if not raw or plain(raw) in ('auto','automatico'):return None
    if match:=re.fullmatch(r'\s*(\d*\.?\d+)\s*[,;]\s*(\d*\.?\d+)\s*',raw):
        x,y=map(float,match.groups());x,y=(x/100,y/100) if x>1 or y>1 else (x,y);return [round(min(1,x),3),round(min(1,y),3)]
    x=y=None;said=plain(raw)
    for word,(a,b) in LUGARES.items():
        if word in said.split():
            if a!=.5:x=a
            if b!=.5:y=b
    if x is None and y is None and not any(word in said for word in ('centro','meio')):return None
    return [x if x is not None else .5,y if y is not None else .5]


PRIMITIVAS={'circulo':(3,3),'elipse':(4,4),'linha':(4,4),'seta':(4,4),'retangulo':(4,4),'arco':(5,5),'poligono':(6,120),'curva':(4,120),'texto':(2,2),'ponto':(2,2)}


def desenho(rows):
    """'circulo 50 50 20 vermelho cheio' em pecas que o palco traca."""
    out=[]
    for row in [part for row in rows for part in re.split(r'[;\n]',str(row)) if part.strip()][:200]:
        words=row.replace(',',' ').split();kind=plain(words[0]) if words else '';kind={'reta':'linha','quadrado':'retangulo','triangulo':'poligono','caminho':'curva','flecha':'seta','bola':'circulo','oval':'elipse'}.get(kind,kind)
        if kind not in PRIMITIVAS:continue
        numbers=[];index=1
        while index<len(words) and re.fullmatch(r'-?\d+(?:\.\d+)?',words[index]):numbers.append(max(-20.,min(120.,float(words[index]))));index+=1
        low,high=PRIMITIVAS[kind];rest=words[index:]
        if kind=='retangulo' and len(numbers)==3:numbers.append(numbers[2])
        if kind=='circulo' and len(numbers)==2:numbers.append(10.)
        if len(numbers)<low:continue
        piece={'tipo':kind,'n':numbers[:high]}
        if kind=='texto':
            color=biblioteca.cor(rest[-1]) if len(rest)>1 else None;piece['texto']=' '.join(rest[:-1] if color else rest)[:80]
        else:
            color=biblioteca.cor(' '.join(rest));said=[plain(word) for word in rest]
            if any(word in ('cheio','cheia','preenchido','preenchida','solido') for word in said):piece['cheio']=True
        if color:piece['cor']=color
        out.append(piece)
    return out


def fluxo(rows):
    """'Carrinho -> Pagamento: aprovado' em caixas por nivel e ligacoes."""
    names=[];links=[]
    def add(name):
        name=name.strip(' .[]()"')[:60]
        if name and name not in names:names.append(name)
        return name
    for row in rows:
        parts=[part for part in re.split(r'\s*(?:->|→|=>|»|>)\s*',str(row).replace('|','->')) if part.strip()]
        for a,b in zip(parts,parts[1:]):
            target,_,label=b.partition(':');links.append([add(a.partition(':')[0]),add(target),label.strip()[:30]])
        if len(parts)==1:add(parts[0])
    if not links:links=[[a,b,''] for a,b in zip(names,names[1:])]
    # Ligacao que volta para tras (tentar de novo) nao empurra ninguem de nivel.
    after={name:[] for name in names}
    for a,b,_ in links:after[a].append(b)
    order=[];state={};back=set()
    def visit(name):
        state[name]=1
        for other in after[name]:
            if state.get(other)==1:back.add((name,other))
            elif not state.get(other):visit(other)
        state[name]=2;order.append(name)
    for name in names[:60]:
        if not state.get(name):visit(name)
    level={name:0 for name in names}
    for name in reversed(order):
        for other in after[name]:
            if (name,other) not in back:level[other]=max(level[other],level[name]+1)
    return {'caixas':[{'nome':name,'nivel':level[name]} for name in names[:30]],'ligacoes':[link for link in links if link[0] in names[:30] and link[1] in names[:30]]}


def adivinhar(rows,name=''):
    """O tipo que combina com o conteudo, quando o modelo esquece de dizer."""
    if len(rows)<2:return 'icone3d' if name and not rows else 'lista' if rows else 'texto'
    most=lambda test:sum(1 for row in rows if test(row))>=max(2,len(rows)*.7)
    if most(lambda row:re.search(r'->|→',row)):return 'fluxo'
    if most(lambda row:re.match(r'\s*(?:\d{3,4}|\d{1,2}/\d{2,4})\b.*(?:\||:)',row)):return 'linha_do_tempo'
    if most(lambda row:len(separar(row))==2 and re.fullmatch(r'[R$€%\s\d.,+-]*\d[%\s\w]{0,8}',separar(row)[1]) is not None):return 'grafico'
    if len(separar(rows[0]))>2 and len({len(separar(row)) for row in rows})==1:return 'tabela'
    return 'lista'


def montar(p,player=None,before=None):
    """Do pedido do modelo para o item exposto. Erros explicam o que faltou."""
    before=before or {};kind=p.get('tipo') or before.get('tipo');rows=p.get('itens') if p.get('itens') is not None else before.get('_itens');rows=[rows] if isinstance(rows,str) else list(rows or [])
    rows=[str(row).strip() for row in rows if str(row).strip()][:60];text=str(p.get('texto') if p.get('texto') is not None else before.get('texto') or '').strip();name=str(p.get('nome') or before.get('_nome') or '').strip()
    if not kind:kind=adivinhar(rows,name)
    kind={'cartao':'cartoes','cards':'cartoes','icone':'icone3d','forma':'forma3d','foto':'imagem','timer':'contagem','cronometro':'contagem','tempo':'contagem','fluxograma':'fluxo','timeline':'linha_do_tempo','diagrama':'fluxo','ao_vivo':'aovivo','medidor':'aovivo','monitor':'aovivo','relogio':'aovivo'}.get(plain(kind).replace(' ','_'),plain(kind).replace(' ','_'))
    if kind not in TIPOS:raise ValueError('Tipo desconhecido. Use: '+', '.join(TIPOS)+'.')
    item={'tipo':kind,'titulo':str(p.get('titulo') if p.get('titulo') is not None else before.get('titulo') or '')[:120],'_itens':rows,'_nome':name,'texto':text[:6000],'escala':TAMANHOS.get(plain(p.get('tamanho') or '').split(' ')[0],before.get('escala',1.)),'estilo':plain(p.get('estilo') or before.get('estilo') or '')}
    if color:=biblioteca.cor(p.get('cor'),before.get('cor')):item['cor']=color
    if p.get('posicao') is not None:item['lugar']=lugar(p['posicao'])
    elif before.get('lugar'):item['lugar']=before['lugar']
    if kind=='texto':
        if not text:item['texto']=text='\n'.join(rows) or name or item['titulo']
        if item['texto']==item['titulo']:item['titulo']=''
        if not text:raise ValueError('Escreva o conteúdo em texto.')
    elif kind=='codigo':
        if not text:item['texto']=text='\n'.join(rows)
        if not text:raise ValueError('Escreva o código em texto.')
    elif kind in ('lista','linha_do_tempo'):
        if not rows:rows=[line.strip(' -•*') for line in text.split('\n') if line.strip()];item['_itens']=rows
        if not rows:raise ValueError('Mande os itens, um texto por linha.')
        item['linhas']=[separar(row)[:3] for row in rows]
        if kind=='linha_do_tempo':item['linhas']=[line if len(line)>1 else [*re.split(r'\s*[:–-]\s+',line[0],maxsplit=1),''][:2] for line in item['linhas']]
    elif kind=='cartoes':
        if not rows:raise ValueError('Mande os cartões: "nome | detalhe | foto de quem ou ícone".')
        cards=[(separar(row)+['',''])[:3] for row in rows[:24]];item['cartoes']=[{'titulo':a[:80],'detalhe':b[:160],'pede':c} for a,b,c in cards]
        for card in item['cartoes']:
            said=re.sub(r'^(?:foto|imagem|retrato|icone|ícone)\s+(?:d[eoa]s?\s+)?','',card['pede'],flags=re.I).strip()
            if re.match(r'^(?:icone|ícone)\b',card['pede'],re.I) or said and not re.match(r'^(?:foto|imagem|retrato)\b',card['pede'],re.I) and plain(said) in biblioteca._indice():card['figura']=biblioteca.figura(said)
            elif card['pede']:card['foto_de']=card['titulo'] if plain(said) in ('','foto','sim','dele','dela') else said
            card.pop('pede')
    elif kind=='tabela':
        table=[separar(row) for row in rows]
        if len(table)<2:raise ValueError('Mande a primeira linha com os nomes das colunas e depois os dados.')
        width=max(len(row) for row in table);item['tabela']=[(row+['']*width)[:min(8,width)] for row in table[:40]]
    elif kind=='grafico':
        data=[separar(row) for row in rows];points=[[row[0][:40],value,row[1] if len(row)>1 else row[0]] for row in data if (value:=numero(row[1] if len(row)>1 else re.sub(r'^\D+','',row[0]))) is not None]
        if len(points)<1:raise ValueError('Mande os dados assim: "Janeiro | 10".')
        style=item['estilo'];item['grafico']={'forma':'pizza' if any(word in style for word in ('pizza','rosca','donut','pie')) else 'linhas' if 'linha' in style or 'line' in style or 'area' in style else 'barras','pontos':points[:40]}
    elif kind=='fluxo':
        item['fluxo']=fluxo(rows or text.split('\n'))
        if len(item['fluxo']['caixas'])<2:raise ValueError('Mande as ligações: "Carrinho -> Pagamento".')
    elif kind in ('icone3d','forma3d'):
        name=name or text or (rows[0] if rows else '') or item['titulo']
        if not name:raise ValueError('Diga o nome do que mostrar.')
        solid=biblioteca.forma(name);figure=biblioteca.figura(name)
        if kind=='forma3d' and solid or not figure and solid:item['forma']=solid;item['tipo']='forma3d'
        elif figure:item['figura']=figure;item['tipo']='icone3d'
        else:
            picture=biblioteca.foto(name)
            if not picture:raise ValueError(f'Não tenho "{name}" em 3D nem achei imagem. Tente outra palavra, em inglês simples, ou faça com desenho.')
            item.update(tipo='imagem',imagem=picture[0],proporcao=round(picture[1][0]/max(1,picture[1][1]),3),fonte=picture[2])
        item.setdefault('_nome',name);item['titulo']=item['titulo'] or ''
    elif kind=='desenho':
        item['pecas']=desenho(rows or [text])
        if not item['pecas']:raise ValueError('Mande as peças: "circulo 50 50 20 vermelho cheio", "linha 10 10 90 90", "poligono 50 10 90 90 10 90".')
    elif kind=='imagem':
        name=name or text or (rows[0] if rows else '') or item['titulo'];path=None
        if not name:raise ValueError('Diga o que mostrar ou o caminho do arquivo.')
        if before.get('_nome')==name and before.get('imagem'):item.update({key:before[key] for key in ('imagem','proporcao','fonte') if key in before});return item
        if re.search(r'[\\/]|\.(?:png|jpe?g|webp|gif|bmp)$',name,re.I):
            from core.pc import existing
            path=existing(name)
        elif plain(name) in ('minha tela','captura','print','tela'):
            from core import olhos
            scene=olhos.observe(text=False);item.update(imagem=biblioteca._data_url(olhos.jpeg(scene.image,(1400,900)))[0],proporcao=round(scene.image.width/scene.image.height,3));return item
        picture=(*biblioteca.foto_local(path),path.name) if path else biblioteca.foto(name)
        if not picture:raise ValueError(f'Não achei imagem de "{name}". Confira a internet ou tente outro nome.')
        item.update(imagem=picture[0],proporcao=round(picture[1][0]/max(1,picture[1][1]),3),fonte=picture[2] if not path else '')
    elif kind=='mascote':
        item['mascote']=p.get('mascote') or before.get('mascote')
        if not item['mascote']:raise ValueError('O mascote vem da conta: use a ferramenta painel, chamar_mascote.')
    elif kind=='aovivo':
        from core import medidores
        item['medidores']=medidores.escolher(name+' '+text+' '+' '.join(rows)+' '+item['titulo']+' '+str(p.get('tipo') or ''));item['titulo']='' if item['medidores']==['relogio'] else item['titulo']
    elif kind=='contagem':
        seconds=duracao(text or name or (rows[0] if rows else ''))
        if before.get('fim') and p.get('texto') is None:item['fim'],item['total']=before['fim'],before['total']
        elif not seconds or seconds>86400*2:raise ValueError('Diga o tempo, como "10 minutos".')
        else:item['fim'],item['total']=time.time()+seconds,seconds
    return item


def buscar_fotos(item):
    """Completa os cartoes que pedem foto; o que nao chegar vira iniciais."""
    wanted=[card['foto_de'] for card in item.get('cartoes',[]) if card.get('foto_de') and not card.get('foto')]
    if not wanted:return 0
    found=biblioteca.fotos(wanted);count=0
    for card in item['cartoes']:
        if card.get('foto_de') in found:
            card['foto']=_retrato(found[card['foto_de']][0]);count+=1
    return count


def _retrato(url):
    """Recorte quadrado pequeno, com o rosto: cartao nao precisa de foto grande."""
    import base64,io
    from PIL import Image
    image=Image.open(io.BytesIO(base64.b64decode(url.partition(',')[2]))).convert('RGB');side=min(image.size);left=(image.width-side)//2;top=round((image.height-side)*.12);image=image.crop((left,top,left+side,top+side));image.thumbnail((360,360));out=io.BytesIO();image.save(out,'JPEG',quality=84);return 'data:image/jpeg;base64,'+base64.b64encode(out.getvalue()).decode()


def cena(nome,dados,player=None,id=None,titulo='',tamanho='medio'):
    """Painel vivo de uma ferramenta (mensagens, limpeza, exame). Atualizar nao recria: a cena anda."""
    key=id or nome
    with _lock:
        before=_itens.get(key) or {}
        if not before:lembrar()
        _itens[key]={'tipo':'cena','cena':nome,'titulo':titulo or before.get('titulo',''),'_itens':[],'_nome':nome,'texto':'','escala':TAMANHOS.get(tamanho,1.),'estilo':'','lugar':before.get('lugar'),'dados':dados,'_dono':'ferramenta','_em':time.monotonic()}
        while len(_itens)>LIMITE:_itens.pop(next(iter(_itens)))
    return enviar(player)


# Dono e prazo ------------------------------------------------------------------------
# A pessoa mandou por: fica ate ela tirar. O resto sai sozinho.
PEDIU=re.compile(r'\b(?:mostr\w*|coloc\w*|poe|ponha|bot[ae]\w*|deix[ae]\w*|desenh\w*|escrev\w*|anot\w*|cri[ae]\w*|mont[ae]\w*|abr[aei]\w*|exib\w*|projet\w*|guard\w*|fix\w*|na tela|no canto|icones?|graficos?|tabela|lista|contagem|cronometro|timer|relogio|quero ver|fotos?|imagem|imagens|compar\w*)\b')
REFERE=re.compile(r'\b(?:isso|nisso|ess[ae]s?|dess[ae]s?|ness[ae]s?|estes?|estas|deste|aquel[ae]s?|el[ae]s?|del[ae]s?|nel[ae]s?|tela|maior|menor|aument\w*|diminu\w*|mud[ae]\w*|troc\w*|tir[ae]\w*|remov\w*|apag\w*|limp\w*|mov[ae]\w*|fix\w*|(?:fal|cont|diz|dig|sab)\w* mais|mais (?:um|uma|detalhes?|sobre|fundo)|outr[oa]s?|proxim[oa]s?|anterior|continu\w*|explic\w*|detalh\w*|primeir[oa]|segund[oa]|terceir[oa]|ultim[oa]|respond\w*|le|leia|ouvir|abr[ae]\w*)\b')
VIVOS=('contagem','aovivo')
PRAZO={'resposta':26.,'ferramenta':45.};DEMORADAS={'mensagens':150.,'agenda':75.}


def passou(motivo,dito='',quieto=0.,agora=None):
    """Quem perdeu a vez. 'interrompido' tira na hora, 'assunto' da uns segundos, 'tempo' cobra o prazo."""
    now=time.monotonic() if agora is None else agora;gone=[];keep=motivo=='assunto' and bool(REFERE.search(plain(dito)))
    with _lock:
        for key,item in list(_itens.items()):
            owner=item.get('_dono','pessoa')
            if owner=='pessoa':continue
            if motivo=='interrompido':
                # A cena de mensagens continua util para a proxima ordem; a ilustracao da fala cortada, nao.
                if owner=='resposta' or now-item.get('_em',now)>1.5 and key not in DEMORADAS:gone.append(key)
                else:item['_vence']=min(item.get('_vence',1e18),now+20)
            elif motivo=='assunto':
                if not keep:item['_vence']=min(item.get('_vence',1e18),now+(4 if owner=='resposta' else 14))
                else:item.pop('_vence',None);item['_em']=now
            elif now>=item.get('_vence',1e18) or min(quieto,now-item.get('_em',now))>(item.get('_prazo') or DEMORADAS.get(key,PRAZO[owner])):gone.append(key)
        for key in gone:_itens.pop(key,None)
    return gone


def passageira(nome,dados,player=None,titulo='',segundos=6,id=None,tamanho='medio'):
    """Cena que conta algo que acabou de acontecer e sai sozinha, se ninguem a trocou."""
    key=id or nome;cena(nome,dados,player,key,titulo,tamanho)
    with _lock:mine=_itens.get(key);mine.update(titulo=titulo,_prazo=segundos+8)
    def leave():
        with _lock:
            if _itens.get(key) is not mine:return
            _itens.pop(key)
        enviar(player)
    timer=threading.Timer(segundos,leave);timer.daemon=True;timer.start();return key


def trocar(keys):
    """Tira cenas que deram lugar a outra, sem entrar no desfazer."""
    with _lock:
        for key in keys:
            if (_itens.get(key) or {}).get('tipo')=='cena':_itens.pop(key)


def tem(key):
    with _lock:return key in _itens


# -- estado ---------------------------------------------------------------------
def publico(item):
    """O que o palco recebe: sem os rascunhos internos."""
    return {key:value for key,value in item.items() if not key.startswith('_')}


def itens():
    with _lock:return copy.deepcopy(_itens)


def achar(said):
    """Ids que combinam com o que foi dito: id, titulo, tipo, nome ou parte do conteudo."""
    wanted=plain(said)
    with _lock:
        if not _itens:return []
        if not wanted or wanted in ('tudo','todos','todas','tela'):return list(_itens)
        if said in _itens:return [said]
        exact=[key for key,item in _itens.items() if wanted in (plain(key),plain(item['titulo']),plain(item.get('_nome')))]
        if exact:return exact
        kinds={'icone':'icone3d','icones':'icone3d','forma':'forma3d','formas':'forma3d','cartao':'cartoes','cartoes':'cartoes','nomes':'cartoes','foto':'imagem','fotos':'imagem','imagens':'imagem','grafico':'grafico','graficos':'grafico','textos':'texto','listas':'lista','tabelas':'tabela','timer':'contagem','cronometro':'contagem','desenhos':'desenho'}
        kind=kinds.get(wanted,wanted.replace(' ','_'));same=[key for key,item in _itens.items() if item['tipo']==kind]
        if same:return same
        if wanted in ('ultimo','ultima','isso','esse','essa','este','esta'):return [next(reversed(_itens))]
        return [key for key,item in _itens.items() if wanted in plain(key+' '+item['titulo']+' '+str(item.get('_nome'))+' '+' '.join(item.get('_itens',[]))+' '+item['texto'][:400])]


def _nome_livre(p,item):
    base=plain(p.get('id') or item['titulo'] or item.get('_nome') or item['tipo']).replace(' ','-')[:28].strip('-') or item['tipo']
    if p.get('id') or base not in _itens:return base
    # O mesmo assunto de novo substitui; assunto diferente ganha outro nome.
    if _itens[base]['tipo']==item['tipo'] and item['titulo']:return base
    return next(f'{base}-{n}' for n in range(2,99) if f'{base}-{n}' not in _itens)


def resumo(key,item):
    text=item['titulo'] or item.get('_nome') or (item['texto'][:50] if item['texto'] else '') or ', '.join(separar(row)[0] for row in item.get('_itens',[])[:4])
    out={'id':key,'tipo':item['tipo'],'mostra':text[:90]}
    if place:=_estado['lugares'].get(key):out['onde']=place
    return out


def enviar(player,only=None):
    """Manda a lista inteira para a superficie em uso. Repetir nao faz mal."""
    call=getattr(getattr(player,'_win',None),'_tela_sync',None)
    if not callable(call):return False
    with _lock:_estado['serie']+=1;rows=[{'id':key,**publico(item)} for key,item in _itens.items()]
    try:player.on_gui(lambda:call(rows),4);return True
    except ValueError:return True   # a interface esta ocupada; a lista chega assim que ela respirar


def lugares(value):
    """O palco conta onde cada item ficou."""
    if isinstance(value,dict):_estado['lugares']=value


def colocar(key,x,y):
    """A pessoa arrastou o item com o mouse."""
    with _lock:
        if key in _itens:_itens[key]['lugar']=[round(max(0,min(1,x)),3),round(max(0,min(1,y)),3)]


def lembrar():
    """Guarda como a tela estava, para o desfazer."""
    with _lock:
        if _itens and (not _antes or list(_antes[-1])!=list(_itens)):_antes.append(copy.deepcopy(_itens));del _antes[:-12]


def retirar(keys):
    lembrar()
    with _lock:
        for key in keys:_itens.pop(key,None)


# -- guardar para depois -----------------------------------------------------------
def _arquivo():
    from memory.config_manager import CONFIG_FILE
    return Path(CONFIG_FILE).with_name('telas_guardadas.json')


def guardadas():
    try:return json.loads(_arquivo().read_text(encoding='utf-8'))
    except (OSError,ValueError):return {}


def guardar(name):
    data=guardadas();name=str(name or '').strip()[:60] or 'última'
    with _lock:data[name]=[{'id':key,**{k:v for k,v in item.items() if k!='fim'}} for key,item in _itens.items() if item['tipo']!='contagem']
    if not data[name]:raise ValueError('Não há nada na tela para guardar.')
    data=dict(list(data.items())[-40:]);path=_arquivo();path.parent.mkdir(parents=True,exist_ok=True);draft=path.with_suffix('.novo');draft.write_text(json.dumps(data,ensure_ascii=False),encoding='utf-8');draft.replace(path);return name


def abrir(name):
    data=guardadas();wanted=plain(name);key=next((key for key in data if plain(key)==wanted),None) or next((key for key in data if wanted and wanted in plain(key)),None) or (list(data)[-1] if data and not wanted else None)
    if key is None:raise ValueError('Não há tela guardada com esse nome.'+(' Guardadas: '+', '.join(data) if data else ' Ainda não guardei nenhuma.'))
    lembrar()
    with _lock:
        _itens.clear()
        for item in data[key]:_itens[item['id']]={k:v for k,v in item.items() if k!='id'}
    return key


def varias(p):
    """'dragão | castelo', ou um item por figura, vira um pedido para cada uma."""
    kind=plain(p.get('tipo') or '').replace(' ','_')
    if kind not in ('icone3d','forma3d','imagem','icone','forma','foto'):return []
    rows=p.get('itens') or [];rows=[rows] if isinstance(rows,str) else list(rows);names=[separar(row)[0] for row in rows if str(row).strip()] if len(rows)>1 else []
    if not names:names=[part.strip() for part in re.split(r'\s*[|;\n]\s*',str(p.get('nome') or (rows[0] if rows else ''))) if part.strip()]
    if len(names)<2 or re.search(r'[\\/]',names[0]):return []
    base={key:value for key,value in p.items() if key not in ('itens','nome','id','titulo','posicao')};return [{**base,'nome':name,'titulo':name[:1].upper()+name[1:]} for name in names[:12]]


# -- pecas fixadas: vivas, no mesmo espaco do holograma ------------------------------------------
def fixados(player):
    """Nomes do que esta fixado agora, como a pessoa chamaria."""
    from core import fixos
    window=getattr(player,'_win',None);pins=getattr(window,'_pin_previews',None)
    return [item['data'].get('title') or 'Peça' if item['data'].get('kind')=='peca' else fixos.NOMES.get(item['data'].get('kind'),key)+(f" ({key.partition(':')[2]})" if ':' in key and not key.startswith(('photo:','forge:')) else '') for key,item in pins.items()] if isinstance(pins,dict) else []


def _fixado(p,player):
    window=getattr(player,'_win',None);find=getattr(window,'_pin_key_of',None);said=p.get('id') or p.get('titulo') or p.get('nome') or ''
    return bool(said and callable(find) and isinstance(getattr(window,'_pin_previews',None),dict) and find(str(said)))


def _vira_peca(p,player):
    """Relogio, computador e contagem no painel sao pecas 3D; no Astral continuam leves, sobre o Windows."""
    from core import medidores,presenca
    kind=plain(p.get('tipo')).replace(' ','_');window=getattr(player,'_win',None);pins=getattr(window,'_pin_previews',None)
    if kind not in ('contagem','timer','cronometro','aovivo','ao_vivo') or not isinstance(pins,dict) or len(pins)>=8 or getattr(window,'_pins_3d',bool)() is not True or presenca.astral(player) or p.get('posicao') or p.get('tamanho'):return None
    text=' '.join(str(part) for part in (p.get('texto'),p.get('nome'),p.get('titulo')) if part)
    if 'vivo' in kind:
        found=medidores.escolher(text);name='relógio' if found==['relogio'] else 'computador' if {'cpu','memoria'}<=set(found) else ''
    else:seconds=duracao(str(p.get('texto') or p.get('nome') or (p.get('itens') or [''])[0]));name=f"timer de {int(seconds)} segundos: {p.get('titulo') or ''}" if seconds and seconds<=86400 else ''
    return fixar({'nome':name},'fixar',player) if name else None


def _nota(text,player):
    """Cada nota e uma peca; a mesma nota de novo so atualiza."""
    pins=getattr(getattr(player,'_win',None),'_pin_previews',None) or {};old=(pins.get('note') or {}).get('data',{}).get('text') if isinstance(pins,dict) else None
    if not old or plain(old)==plain(text):return _mudou(player,'pin_note',text)
    return _mudou(player,'pin_model',json.dumps({'kind':'note','pin_key':'note:'+(plain(text)[:40].strip() or 'nota'),'title':'NOTA','text':str(text)[:500],'items':[]},ensure_ascii=False))


def _do_que_esta_na_tela(player):
    """'Fixa isso': o que ja esta aberto, ou a ultima coisa que ele pos na tela livre."""
    if (getattr(getattr(player,'_win',None),'_presentation',None) or {}).get('model') or not _itens:return None
    from core import acervo
    with _lock:item=copy.deepcopy(next((row for row in reversed(list(_itens.values())) if row['tipo']!='cena'),None))
    if not item:return None
    name=item.get('titulo') or item.get('_nome') or 'Da tela';mark=plain(name)[:24]
    if item.get('imagem'):return acervo.modelo('quadro',{'nome':name[:40]},mark,imagem=item['imagem'])
    if item.get('figura') or item.get('forma'):return acervo.modelo('figura',{'nome':name[:40],**{key:item[key] for key in ('figura','forma') if item.get(key)}},mark)
    rows=[separar(row) for row in item.get('_itens') or []];return {'kind':'data','pin_key':'data:'+(plain(name)[:40] or 'tela'),'title':name[:60],'text':item.get('texto','')[:400],'items':[{'title':row[0][:120],'detail':(row[1] if len(row)>1 else '')[:120]} for row in rows[:8]]}


def _mexer_peca(p,player):
    """Soma um copo, risca um item, guarda mais dinheiro: muda a peca sem trocar por outra."""
    from core import acervo
    window=player._win;said=str(p.get('texto') or '');name=str(p.get('nome') or p.get('titulo') or p.get('id') or '');key=window._pin_key_of(name) if name else ''
    data=window._pin_previews[key]['data'] if key else None
    if not data or data.get('kind')!='peca':raise ValueError('Essa peça não tem o que mudar.' if key else f'"{name}" não está fixado.')
    params=acervo.mexer(data,said)
    if params is None:raise ValueError('Diga o que mudou: "mais um copo", "guardei 200", "comprei o pão".')
    _mudou(player,'pin_model',json.dumps({**data,'params':params,'pin_key':key},ensure_ascii=False));from datetime import datetime;row=acervo.linha({**data,'params':params},datetime.now().astimezone());return {'ok':True,'peca':row.get('titulo'),'agora':' '.join(part for part in (row.get('numero'),row.get('forte'),row.get('fraco')) if part)}


def _mudou(player,act,value,setting=''):
    result=player.control_interface(act,value,setting)
    if not result.get('ok'):raise ValueError(str(result.get('error') or 'Não consegui.'))
    return result


def fixar(p,action,player):
    """'fixa o dolar e a agenda', 'tira o relogio', 'poe o clima em cima na direita'."""
    from core import fixos
    if not callable(getattr(player,'control_interface',None)):raise ValueError('A tela não está disponível.')
    if action=='tamanho':
        size=plain(p.get('tamanho') or '') or ('maior' if re.search(r'aument|maior|cresc',plain(p.get('texto'))) else 'menor');result=_mudou(player,'size_pin',str(p.get('nome') or p.get('titulo') or p.get('id') or ''),size);return {'ok':True,'mudou':result['mudou'],'antes':result['antes'],'agora':result['agora'],'medido':True}
    if action=='mexer':return _mexer_peca(p,player)
    names=[str(name).strip() for name in (p.get('itens') if isinstance(p.get('itens'),list) else [p['itens']] if p.get('itens') else []) if str(name).strip()] or [str(p.get('nome') or p.get('titulo') or p.get('id') or p.get('texto') or '').strip()]
    if action=='mover':
        spot=plain(p.get('posicao'));side='right' if 'direit' in spot else 'left';row='upper' if re.search(r'cima|alto|topo|superior',spot) else 'middle' if re.search(r'meio|centro',spot) else 'bottom'
        window=player._win;_mudou(player,'move_pin',window._pin_key_of(names[0]),f'{row}_{side}');return {'ok':True,'movido':names[0]}
    if action!='fixar':
        window=getattr(player,'_win',None);every=plain(names[0]) in ('','tudo','todos','todas','fixados','os fixados','tudo que esta fixado');targets=list(getattr(window,'_pin_previews',{})) if every else names
        if not targets:raise ValueError('Não há nada fixado.')
        for name in targets:_mudou(player,'unpin',name)
        return {'ok':True,'tirados':targets,'fixados':fixados(player)}
    done=[];bad={}
    from core import acervo
    if p.get('itens') and p.get('texto') is None and len(names)>1 and re.search(r'\blista\b|checklist',plain(p.get('nome') or p.get('titulo') or '')):names=[(p.get('nome') or p.get('titulo'))+': '+', '.join(names)]
    for name in names[:8]:
        note=re.match(r'(?:uma?\s+)?nota\b[:,]?\s*(.*)',name,re.I|re.S)
        try:
            if note or not name and p.get('texto'):
                text=(note[1] if note else '') or str(p.get('texto') or '')
                if not text.strip():raise ValueError('Diga o texto da nota.')
                _nota(text,player)
            else:
                model=None if not name or plain(name) in ('isso','essa tela','o que esta aberto','atual','isto') else fixos.pedido(name) if not p.get('texto') else acervo.pedido(name,str(p['texto'])) or fixos.pedido(name)
                if model is None and not name or plain(name) in ('isso','essa tela','atual','isto') and not model:model=_do_que_esta_na_tela(player)
                elif model is None:model=acervo.qualquer(name,str(p.get('texto') or ''))
                if model is None:_mudou(player,'pin',name)
                elif model['kind']=='note':_nota(model['text'],player)
                elif model['kind'] in ('peca','search','data'):_mudou(player,'pin_model',json.dumps(model,ensure_ascii=False))
                else:_mudou(player,'pin',name)
            done.append(name or 'o que estava aberto')
            if p.get('posicao') and len(names)==1 and plain(p['posicao'])!='auto' and name:
                try:fixar({'nome':'nota' if note else name,'posicao':p['posicao']},'mover',player)
                except (ValueError,AttributeError):pass
        except ValueError as error:bad[name]=str(error)
    if not done:raise ValueError(next(iter(bad.values())))
    return {'ok':True,'fixei':done,'fixados':fixados(player),'nota':'A peça busca os dados sozinha e se atualiza. Você ainda não sabe os valores: para dizer um, consulte.',**({'faltou':bad} if bad else {})}


def _conferida(player,result,wanted,tudo=False):
    """So diz que tirou depois que a cena confirma."""
    if player is None:return result
    from core import zelador
    if tudo and (rows:=[row for row in zelador.na_tela(player) or [] if row['onde'] not in ('quadro','solto') and not row.get('saindo')]):zelador.tirar(player,rows)
    left=zelador.saiu(player,wanted)
    if left is None:return result
    names=[row['titulo'] or row['id'] for row in left];return {**result,'ok':not left,'conferido':True,**({'error':'Ainda aparece na tela: '+', '.join(names[:4])+'. Diga a verdade e tente de novo.'} if left else {})}


def comando(p,player=None):
    p={key:value for key,value in (p or {}).items() if value not in (None,'')};action=plain(p.get('acao') or 'mostrar').replace(' ','_')
    try:
        if action in ('mostrar','por','colocar','adicionar'):
            if (live:=_vira_peca(p,player)) is not None:return live
            if several:=varias(p):
                results=[comando(item,None) for item in several];enviar(player);bad=[f'{item["nome"]}: {result["error"]}' for item,result in zip(several,results) if not result['ok']]
                return {'ok':len(bad)<len(results),'ids':[result['id'] for result in results if result['ok']],'na_tela':[resumo(k,v)['mostra'] or k for k,v in _itens.items()],**({'faltou':bad} if bad else {})}
            item=montar(p,player)
            with _lock:
                key=_nome_livre(p,item)
                if len(_itens)>=LIMITE and key not in _itens:raise ValueError('A tela já tem muitos itens. Tire alguns antes.')
                again=_itens.pop(key,None)
                if again and again.get('lugar') and 'lugar' not in item:item['lugar']=again['lugar']
                item['_dono']='pessoa' if item['tipo'] in VIVOS or PEDIU.search(plain(poder.texto())) or not poder.texto() else 'resposta';item['_em']=time.monotonic()
                _itens[key]=item
            enviar(player);missing=''
            if any(card.get('foto_de') for card in item.get('cartoes',[])):
                got=buscar_fotos(item);want=sum(1 for card in item['cartoes'] if card.get('foto_de'));enviar(player)
                if got<want:missing=f'{want-got} de {want} fotos não chegaram; no lugar ficou um símbolo.'
            return {'ok':True,'id':key,'na_tela':[resumo(k,v)['mostra'] or k for k,v in _itens.items()],**({'nota':missing} if missing else {}),**({'usei':item['figura']['nome']} if item.get('figura') else {})}
        if action=='ver':
            with _lock:rows=[{**resumo(key,item),**({'conteudo':item['_itens'][:12]} if item.get('_itens') else {})} for key,item in _itens.items()]
            pins=fixados(player);return {'ok':True,'itens':rows,'guardadas':list(guardadas()),**({'fixados':pins} if pins else {}),**({} if rows or pins else {'nota':'Não há nada seu na tela.'})}
        if action in ('desfazer','voltar'):
            with _lock:
                past=None
                while _antes and (past is None or list(past)==list(_itens)):past=_antes.pop()
                if past is not None and list(past)==list(_itens):past=None
                if past is None:raise ValueError('Não há nada anterior para trazer de volta.')
                _itens.clear();_itens.update(past)
            enviar(player);return {'ok':True,'na_tela':[resumo(k,v)['mostra'] or k for k,v in _itens.items()]}
        if action in ('limpar','apagar'):
            lembrar()
            with _lock:count=len(_itens);_itens.clear()
            enviar(player);clear=getattr(player,'control_interface',None)
            if callable(clear):
                from core import marcas
                clear('clear');marcas.comando({'forma':'limpar'},player)
            return _conferida(player,{'ok':True,'tirados':count},lambda row:row['onde']!='prateleira' and row['onde']!='legenda',True)
        if action in ('fixar','desafixar') or action in ('tirar','remover','fechar','mover') and not achar(p.get('id') or p.get('titulo') or p.get('nome') or '') and _fixado(p,player):return fixar(p,action,player)
        if action in ('mudar','aumentar','diminuir','tamanho') and (_fixado(p,player) and not achar(p.get('id') or '') or not (p.get('id') or p.get('titulo') or p.get('nome')) and fixados(player) and (p.get('tamanho') or action!='mudar')):
            if action in ('aumentar','diminuir'):p={**p,'tamanho':'maior' if action=='aumentar' else 'menor'}
            return fixar(p,'tamanho' if p.get('tamanho') else 'mover' if p.get('posicao') else 'mexer',player)
        if action=='biblioteca':
            from core import acervo
            return {'ok':True,'posso_fixar':[f'{name}: "{example}"' for name,example in acervo.catalogo()],'nota':'Diga umas cinco mais curiosas, não a lista toda. Qualquer outra coisa também pode ser fixada.'}
        if action=='mostrar_fixado':action='ver'
        if action in ('guardar','salvar'):
            name=guardar(p.get('id') or p.get('nome') or p.get('titulo'));return {'ok':True,'guardada':name,'como_abrir':f'tela abrir nome="{name}"'}
        if action in ('abrir','recuperar'):
            key=abrir(p.get('nome') or p.get('id') or p.get('titulo') or '');enviar(player);return {'ok':True,'aberta':key,'na_tela':[resumo(k,v)['mostra'] or k for k,v in _itens.items()]}
        said=p.get('id') or p.get('titulo') or p.get('nome') or p.get('tipo') or '';keys=achar(said)
        if not keys and action in ('tirar','remover','fechar') and player is not None:
            # Nao e um item da tela livre: pode ser um icone de acao, um cartao ou a legenda.
            from core import zelador
            if rows:=zelador.citados(player,said):
                left=zelador.tirar(player,rows);return {'ok':not left,'conferido':left is not None,'tirados':[row['titulo'] or row['onde'] for row in rows],**({'error':'Ainda aparece: '+', '.join(row['titulo'] or row['onde'] for row in left)} if left else {})}
            if not _itens and zelador.na_tela(player)==[]:return {'ok':True,'conferido':True,'nota':'Conferi: não há nada meu na tela agora. Se a pessoa ainda vê algo, é de outro programa: use olhar.'}
        if not keys:
            with _lock:have=', '.join(_itens) or 'nada'
            return {'ok':False,'error':f'Não achei "{said}" na tela. Tenho: {have}.'}
        if action in ('tirar','remover','fechar'):
            retirar(keys);enviar(player);return _conferida(player,{'ok':True,'tirados':keys,'restam':list(_itens)},lambda row:row['onde']=='quadro' and row['id'] in keys)
        if action=='mover':
            place=lugar(p.get('posicao'))
            with _lock:
                for key in keys:_itens[key]['lugar']=place
            enviar(player);return {'ok':True,'movidos':keys,'para':p.get('posicao') or 'automático'}
        if action=='mudar':
            key=keys[0]
            with _lock:before=_itens[key]
            changes={k:v for k,v in p.items() if k not in ('acao','id')}
            if 'tipo' not in changes and before['tipo']=='imagem' and before.get('figura'):changes['tipo']='icone3d'
            item=montar(changes,player,before)
            with _lock:_itens[key]=item
            enviar(player)
            if buscar_fotos(item):enviar(player)
            return {'ok':True,'id':key,'mudei':resumo(key,item)['mostra']}
        raise ValueError('Ação desconhecida. Use mostrar, mudar, mover, tirar, limpar, ver, guardar ou abrir.')
    except (ValueError,OSError) as error:return {'ok':False,'error':str(error)}
