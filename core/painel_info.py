"""Responde sobre o Painel Dief: o que e fixo vem do proprio codigo do site, o resto ao vivo."""
import re
from core import painel_vivo as vivo
from core.painel_vivo import plain

VAZIAS=set('o a os as um uma de do da dos das no na nos nas em e que como qual quais sobre para pra por com meu minha seu sua eu tem ter funciona funcionam faz fazer serve quero saber me explica painel dief site'.split())
# Jeitos comuns de perguntar -> assunto do saber.
SINAIS={'login':'login senha entrar sessao email usuario reconectar','cargos':'cargo cargos permissao admin moderador supremo membro hierarquia','moedas':'moeda moedas ganhar dinheiro coins xp nivel','mascote':'mascote mascotes companheiro quarto visita cartinha presente diefinho missao missoes pet','temas':'tema temas cor visual aparencia matrix',
    'exe':'exe aplicativo programa overlay fps limpeza diagnostico dependencias bandeja instalador conquistas atalho atualizar','nego drama':'nego drama ia gaucho','cofre':'cofre pin segredo secreto','suporte':'suporte ticket chamado problema bug ajuda','jogos':'jogo jogos arena forca memoria minado paradoxo velha','jarvis':'jarvis assistente','conta':'conta perfil foto banner aparelho dispositivo','painel':'painel site endereco convite'}


def _palavras(text):return [word for word in plain(text).split() if word not in VAZIAS and len(word)>1]


def _toca(word,have):return word==have or len(word)>3 and (have.startswith(word) or word.startswith(have) and len(have)>3)


def explicar(subject):
    """Os trechos que respondem a pergunta, do mais certo para o menos."""
    data=vivo.saber();words=_palavras(subject)
    if not words:return {'ok':True,'assuntos':list(data['assuntos']),'paginas':list(data['paginas']),**{'painel':data['assuntos']['painel']}}
    found={};scores=[]
    for item in data['mascotes']:
        if any(plain(item['nome'])==word or item['forma']==word for word in words):found.setdefault('mascotes',[]).append({key:value for key,value in item.items() if key not in ('forma','cor')})
    for item in data['jogos']:
        if sum(any(_toca(word,have) for have in _palavras(item['nome'])) for word in words)>=min(2,len(_palavras(item['nome']))):found.setdefault('jogos',[]).append(item)
    for name,text in data['assuntos'].items():
        title=sum(any(_toca(word,have) for have in plain(name).split()+SINAIS.get(name,'').split()) for word in words);body=sum(f' {word}' in ' '+plain(text) for word in words);scores.append((title*3+body,name,text))
    scores.sort(key=lambda row:-row[0]);top=[row for row in scores if row[0]>0 and row[0]>=scores[0][0]*.6][:2]
    if top:found['como_funciona']={name:text for _,name,text in top}
    pages={name:{'pagina':value['caminho'],'sobre':value['sobre']} for name,value in data['paginas'].items() if any(_toca(word,have) for word in words for have in plain(name).split())}
    if pages:found['paginas']=dict(list(pages.items())[:3])
    if not found:return {'ok':False,'error':'Não tenho isso sobre o Painel. Diga que não sabe; posso abrir o suporte do site.','assuntos':list(data['assuntos'])}
    return {'ok':True,**found}


def loja(subject):
    """Itens por nome, tipo e preco maximo, com o que a pessoa ja tem."""
    data=vivo.saber();text=plain(subject);limit=re.search(r'(?:ate|menos de|abaixo de|por)\s+(\d+)',text);words=[word for word in _palavras(re.sub(r'(?:ate|menos de|abaixo de|por)\s+\d+( moedas)?','',text)) if word not in ('loja','item','itens','moedas','barato','barata','baratos','preco','custa','comprar','compro','posso')]
    rows=[{**item,'onde':'loja'} for item in data['loja']]+[{'id':item['id'],'nome':item['nome'],'tipo':'mascote: '+item['parte'],'preco':item['preco'],'raridade':item['raridade'],'onde':'mascote'} for item in data['pecas_do_mascote'] if item['preco']]+[{'id':'body_form_'+item['forma'],'nome':item['nome'],'tipo':'mascote: forma','preco':None,'raridade':item['raridade'],'onde':item['como_conseguir']} for item in data['mascotes'] if item['forma']!='original']
    def score(item):have=plain(item['nome']+' '+item['tipo']+' '+item['raridade']).split();return sum(any(_toca(word.rstrip('s'),value.rstrip('s')) for value in have) for word in words)
    chosen=[(score(item),item) for item in rows if not limit or item['preco'] is not None and item['preco']<=int(limit[1])]
    best=max((value for value,_ in chosen),default=0);chosen=[item for value,item in chosen if value==best and (value or not words)]
    if words and not best or not chosen:return {'ok':False,'error':'Nada com esse nome na loja do Painel.','tipos':list(data['tipos_da_loja'])}
    chosen.sort(key=lambda item:(item['preco'] is None,item['preco'] or 0));out={'ok':True,'achei':len(chosen),'itens':[{key:value for key,value in item.items() if key!='id' and value is not None} for item in chosen[:14]]}
    from core.conta_painel import account
    if account().connected:
        out['suas_moedas']=(account().person or {}).get('coins')
        mine=[item['nome'] for item in chosen if item['tipo']=='temas' and account().owns(item['nome'].removeprefix('Tema '))]
        if mine:out['ja_sao_seus']=mine[:12]
    return {**out,'nota':'Comprar e equipar é no site; posso abrir a página.'}


def abrir(subject,player=None):
    from core import pc,poder
    from core.painel_api import site
    words=_palavras(subject);pages=vivo.saber()['paginas'];score=lambda name:sum(any(_toca(word,have) for have in plain(name).split()) for word in words)
    name=max(pages,key=score) if words else 'inicio'
    if words and not score(name):
        found=next((key for key,signs in SINAIS.items() if any(_toca(word,have) for word in words for have in signs.split()) and key in pages),None);name=found or ('mascote' if 'quarto' in words else None)
        if not name:return {'ok':False,'error':'Não sei qual página é essa. Tenho: '+', '.join(pages)+'.'}
    if name=='configuracoes' and player is not None and not re.search(r'\b(?:site|navegador|pagina|chrome|edge)\b',plain(poder.texto()+' '+subject)):
        # 'Configuracoes do painel', dito ao Jarvis, sao as dele.
        from core import eu
        return eu.comando({'acao':'abrir','valor':'configuracoes'},player)
    pc._start(site()+pages[name]['caminho']);return {'ok':True,'abri':name,'pagina':pages[name]['caminho'],'nota':'Aberta no navegador.'}


GESTOS={'danc':'dance','acen':'wave','oi':'wave','come':'cheer','feliz':'cheer','pul':'cheer','dorm':'sleep','cafun':'pet','carinh':'pet','ri':'giggle','fal':'talk','pens':'thinking','especial':'special','foto':'photo_pose','senta':'sit'}


def chamar(subject,player):
    """O mascote da conta, com a roupa dele, ao lado do holograma."""
    from core import tela
    art=vivo.arte();text=plain(subject);gesture=next((value for key,value in GESTOS.items() if any(word.startswith(key) for word in text.split())),'wave')
    shown=tela.comando({'acao':'mostrar','tipo':'mascote','id':'mascote','titulo':art['nome'],'mascote':{**art,'gesto':gesture},'tamanho':'grande'},player)
    if not shown.get('ok'):return shown
    try:about=vivo.mascote()
    except ValueError:about={}
    return {'ok':True,'na_tela':'mascote','nome':art['nome'],**{key:about[key] for key in ('forma','humor','jeito','onde_esta') if key in about},'nota':'Apresente-o em uma frase, sem falar por ele.'}


def comando(p,player=None):
    action=str((p or {}).get('acao') or '').strip();subject=str((p or {}).get('assunto') or '').strip()
    try:
        if action=='conta':return {'ok':True,'ao_vivo':True,**vivo.conta()}
        if action=='mascote':return {'ok':True,'ao_vivo':True,**vivo.mascote(8)}
        if action=='chamar_mascote':return chamar(subject,player)
        if action=='missoes':return {'ok':True,'missoes_de_hoje':vivo.missoes(),'nota':'Os prêmios se resgatam na página do mascote.'}
        if action=='avisos':return {'ok':True,'ao_vivo':True,**vivo.avisos()}
        if action=='hoje':return {'ok':True,'ao_vivo':True,**vivo.painel_hoje()}
        if action=='jogos':return {'ok':True,'ao_vivo':True,**vivo.jogos(),**({'sobre':found.get('jogos')} if subject and (found:=explicar(subject)).get('jogos') else {})}
        if action=='exe':return {'ok':True,**vivo.exe(),'sobre':vivo.saber()['assuntos']['exe']}
        if action=='loja':return loja(subject)
        if action=='explicar':return explicar(subject)
        if action=='abrir':return abrir(subject,player)
        raise ValueError('Ação desconhecida.')
    except ValueError as error:return {'ok':False,'error':str(error)}
