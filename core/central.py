"""Uma porta so para os servicos ligados, a casa, as consultas e o navegador do Jarvis.

O modelo ve apenas o que a pessoa ligou, com as acoes de cada um. Quem recusa vira cartao
vermelho em Conexoes; quem nao esta ligado vira convite para ligar, com um clique.
"""
import json
import re
from importlib import import_module
from core import conexoes,poder
from core.poder import plain
from core.servicos import Falta,Recusou

# servico: (modulo, conexao que precisa estar ligada, nome para mostrar)
SERVICOS={'todoist':('todoist','todoist','Todoist'),'notion':('notion','notion','Notion'),'github':('github','github','GitHub'),'drive':('drive','google','Google Drive'),'celular':('celular','celular','avisos no celular'),'telegram':('telegram','telegram','Telegram da pessoa'),'gancho':('ganchos','gancho','ganchos'),'obs':('obs','obs','OBS Studio'),'notas':('notas','pastas','Obsidian')}
CAMPOS=('busca','titulo','texto','nome','quando','ligar','repo','arquivo','link')
_IGUAIS={'busca':('filtro','pagina','tarefa','nome'),'titulo':('tarefa','nome'),'nome':('tarefa','pagina','busca'),'texto':('mensagem',)}


def disponiveis():
    out={}
    for name,(module,needs,title) in SERVICOS.items():
        if name=='notas':
            from core import locais
            if locais.cofres():out[name]=(module,title)
        elif name=='obs':
            if 'obs' in conexoes._auto['achados']:out[name]=(module,title)
        elif conexoes.ligada(needs):out[name]=(module,title)
    return out


def _acoes(module):return import_module('core.servicos.'+module).ACOES


def descricao():
    """O texto da ferramenta, com o que esta ligado agora."""
    rows=[f"{name} ({', '.join(action+(': '+about if about else '') for action,(_,about,_) in _acoes(module).items())})" for name,(module,_) in disponiveis().items()]
    return 'Serviços que a pessoa ligou. '+('Ligados agora: '+'; '.join(rows)+'.' if rows else 'Nenhum ligado ainda: para ligar Notion, Todoist, GitHub, OBS, ganchos ou avisos no celular, use conexao.')


def _executar(key,module,action,p,title=''):
    actions=_acoes(module);chosen=plain(action).replace(' ','_')
    if chosen not in actions:raise ValueError(f"Ações de {title or key}: "+', '.join(f'{name}'+(f' ({about})' if about else '') for name,(_,about,_) in actions.items())+'.')
    run,about,writes=actions[chosen];wanted=re.findall(r'[a-z_]+(?=\??(?:,| ·|:|$| ou ))',about.split('·')[0]) if about else [];given=dict(p)
    # O modelo troca um nome de campo por outro parecido; aqui ele cai no certo.
    for field in wanted:
        if not given.get(field):
            for other in _IGUAIS:
                if field in _IGUAIS[other] and given.get(other):given[field]=given[other];break
    for field in re.findall(r'(?:^|, )([a-z_]+)(?=,|$| ·|:)',about.split('·')[0]):
        if not given.get(field) and field+'?' not in about and ' ou ' not in about:raise ValueError(f'Falta {field}.')
    if writes:poder.check('enviar:'+key+':'+chosen+json.dumps(given,ensure_ascii=False,sort_keys=True,default=str)[:300],f"{chosen.replace('_',' ')} em {title or key}: {given.get('titulo') or given.get('tarefa') or given.get('texto') or given.get('nome') or ''}"[:200].rstrip(': '))
    try:result=run(given)
    except KeyError as error:raise ValueError(f'Falta {error.args[0]}.') from None
    if module in ('github','notion','todoist','drive'):poder.read_outside(module,force=True)
    bad=isinstance(result,dict) and (result.get('nao_mudou') or result.get('entregue') is False);return {'ok':not bad,'conferido':True,'resultado':result,**({'error':'; '.join(result['nao_mudou'])} if isinstance(result,dict) and result.get('nao_mudou') else {})}


def _seguro(work,key=''):
    """Toda recusa vira frase, estado e proximo passo."""
    try:return work()
    except poder.Confirm as need:return {'ok':False,'precisa_confirmar':True,'pergunte':str(need),'depois':'Se a pessoa disser sim, repita a mesma chamada.'}
    except Falta as error:return {'ok':False,'nao_ligado':True,'error':str(error)}
    except Recusou as error:
        if key in conexoes.CATALOGO:conexoes.expirou(key,error)
        return {'ok':False,'nao_ligado':True,'error':str(error)}
    except ValueError as error:
        if type(error).__name__=='Ligar':
            conexoes.expirou('google',error);return {'ok':False,'nao_ligado':True,'error':str(error)}
        return {'ok':False,'error':str(error)}


def servicos(p,player=None):
    p={key:value for key,value in (p or {}).items() if value not in (None,'',[])};name=plain(p.get('servico')).replace(' ','_');have=disponiveis()
    if not name or plain(p.get('acao'))=='listar' and name not in have:return {'ok':True,'ligados':{key:[action for action in _acoes(module)] for key,(module,_) in have.items()}}
    if name not in have:
        known=conexoes.achar(name) or (name if name in conexoes.CATALOGO else None);return {'ok':False,'nao_ligado':True,'error':(conexoes.CATALOGO[known]['nome'] if known else name)+' não está ligado.','nota':'Ofereça ligar agora com conexao.' if known else 'Ligados: '+', '.join(have)}
    module,title=have[name];return _seguro(lambda:_executar(name,module,p.get('acao') or 'listar',p,title),SERVICOS[name][1])


def casa(p,player=None):
    def work():
        out=_executar('casa','casa',p.get('acao') or 'ver',{key:value for key,value in p.items() if value not in (None,'')},'casa')
        if player is not None and isinstance(out['resultado'],dict):
            from core import tela
            from core.servicos import casa as home
            rows=[row for row in home.itens(False) if row['tipo']!='sensor'][:12]
            if rows:tela.passageira('casa',{'itens':[{key:row[key] for key in ('nome','tipo','ligado','estado','brilho') if key in row} for row in rows]},player,'Casa',12)
        return out
    return _seguro(work,'home_assistant' if conexoes.ligada('home_assistant') else 'hue')


def consulta(p,player=None):
    def work():
        out=_executar('consulta','brasil',p.get('assunto') or 'dinheiro',p,'consultas');value=out['resultado'];kind=plain(p.get('assunto'))
        if player is not None and kind in ('futebol','dinheiro','loteria'):
            from core import tela
            tela.passageira('placar' if kind=='futebol' else 'cotacao' if kind=='dinheiro' else 'loteria',value,player,{'futebol':str(value.get('campeonato') or 'Futebol'),'dinheiro':'Cotação','loteria':str(value.get('loteria') or 'Loteria')}[kind],14)
        return out
    return _seguro(work)


def musica(p,player=None):
    from core import locais
    return _seguro(lambda:{'ok':True,**locais.musica(p.get('acao') or 'tocar',str(p.get('nome') or ''))})


# -- navegador -------------------------------------------------------------------------
COMPRA=re.compile(r'\b(?:compr(?:ar|e) (?:agora|ja)|finalizar|fechar pedido|fazer (?:o )?pedido|confirmar (?:compra|pedido|pagamento|e pagar)|concluir (?:compra|pedido)|pagar|pagamento|assinar|contratar|doar|transferir|pix|buy now|place (?:your )?order|checkout|continuar para o pagamento)\b')
PUBLICA=re.compile(r'\b(?:publicar|postar|post|enviar|send|tweet|responder|reply|comentar|compartilhar|seguir|follow|deixar de seguir|convidar|aceitar|recusar|candidatar|inscrever)\b')
APAGA=re.compile(r'\b(?:excluir|apagar|delete|remover|cancelar (?:assinatura|conta|pedido)|desativar)\b')


def guarda(name):
    """Antes de clicar: dinheiro sempre pergunta; publicar e apagar so quando a pessoa pediu."""
    text=plain(name)
    if COMPRA.search(text):poder.check('compra:'+text,f'clicar em "{name}", que gasta dinheiro ou fecha um pedido',danger=True)
    elif APAGA.search(text):poder.check('apagar:web:'+text,f'clicar em "{name}"')
    elif PUBLICA.search(text):poder.check('enviar:web:'+text,f'clicar em "{name}"')


def navegar(p,player=None):
    from core.navegador import navegador
    browser=navegador();action=plain(p.get('acao') or ('abrir' if p.get('onde') else 'ler')).replace(' ','_')
    def work():
        if action=='abrir':
            out=browser.abrir(str(p.get('onde') or ''))
            # O destino e o que a pessoa pediu; quem nao entrou ainda recebe o convite certo.
            if out.get('precisa_entrar'):
                known=conexoes.achar(p.get('onde'));out['nota']='Esse site pede login. '+(f"Ofereça ligar {conexoes.CATALOGO[known]['nome']} agora com conexao: abre uma janela e ela entra uma vez." if known and conexoes.CATALOGO[known]['jeito']=='janela' else 'Ofereça conexao, ação entrar, com o endereço do site.')
            return out
        if action=='ler':return browser.ler(bool(p.get('inteiro')))
        if action=='clicar':return browser.clicar(str(p.get('item') or ''),guarda)
        if action=='escrever':return browser.escrever(str(p.get('item') or ''),str(p.get('texto') or ''),bool(p.get('enter')),guarda)
        if action=='tecla':return browser.tecla(str(p.get('texto') or 'enter'))
        if action in ('rolar','descer','subir'):return browser.rolar(action!='subir' and 'cima' not in plain(p.get('texto')))
        if action=='voltar':return browser.tecla('voltar')
        if action=='mostrar':
            from core.pc import _start
            url=browser.onde();_start(url);return {'ok':True,'abri_na_tela':url}
        raise ValueError('Ações: abrir, ler, clicar, escrever, tecla, rolar, voltar, mostrar.')
    return _seguro(work)


# -- conexoes por voz ----------------------------------------------------------------------
def conexao(p,player=None):
    """Listar, ligar, testar e desligar falando. Chave nunca passa pela voz."""
    action=plain(p.get('acao') or 'listar');said=str(p.get('nome') or '').strip();key=conexoes.achar(said) if said else None
    def work():
        if action=='listar':
            rows=conexoes.lista();return {'ok':True,'ligadas':[row['nome']+(f" ({row['conta']})" if row['conta'] and len(row['conta'])<40 else '') for row in rows if row['estado']=='ligada'],'pedem_novo_login':[row['nome'] for row in rows if row['estado']=='expirou'],'pode_ligar':[row['nome'] for row in rows if row['estado']=='desligada']}
        if action=='entrar' or action=='ligar' and not key and re.search(r'\.\w{2,}',said):return _site(said,player)
        if not key:raise ValueError('Não conheço essa conexão. Posso ligar: '+', '.join(item['nome'] for item in conexoes.CATALOGO.values() if item['jeito']!='auto')+'.')
        item=conexoes.CATALOGO[key]
        if action=='ligar':
            if conexoes.estado(key)['estado']=='ligada' and not item.get('varias') and not p.get('de_novo'):return {'ok':True,'ja_estava':True,'conta':conexoes.estado(key)['conta'],'nota':'Já está ligada. Para trocar de conta, use de_novo.'}
            _abrir_pagina(player,key);return {'ok':True,'comecei':True,'como':{'janela':'Abriu uma janela de login. A pessoa entra com a conta dela e a janela fecha sozinha.','chave':'Abri a página certa e as Configurações. '+' '.join(item.get('passos',())),'senha':'Abri a página certa e as Configurações. '+' '.join(item.get('passos',())),'qr':' '.join(item.get('passos',())),'rede':'Estou procurando na rede. '+' '.join(item.get('passos',())[1:]),'link':' '.join(item.get('passos',())),'auto':'Estou conferindo neste computador.'}[item['jeito']],'nota':'Diga o primeiro passo em uma frase e espere. Aviso quando ligar. Nunca peça senha ou chave por voz.'}
        if action=='testar':return {'ok':True,'conferido':True,'conta':conexoes.testar(key),'nome':item['nome']}
        if action=='desligar':
            poder.check('desligar:'+key,f"desligar {item['nome']} e apagar o acesso guardado");conexoes.desligar(key);return {'ok':not conexoes.ligada(key),'conferido':True,'desligada':item['nome']}
        raise ValueError('Ações: listar, ligar, testar, desligar, entrar.')
    return _seguro(work,key or '')


def _abrir_pagina(player,key):
    """A tela de conexoes abre ja com o passo a passo desta."""
    opener=getattr(player,'connect_service',None)
    if callable(opener):opener(key);return
    import threading
    def run():
        try:conexoes.ligar(key)
        except ValueError as error:print('[Conexoes]',key,str(error)[:120])
    threading.Thread(target=run,daemon=True,name='Conexao').start()


def _site(said,player):
    """Qualquer outro site: janela comum no perfil do Jarvis, a pessoa entra e fecha."""
    import threading
    from core.navegador import endereco,navegador
    url=endereco(said);host=url.split('/')[2]
    def run():
        try:navegador().entrar('site:'+host,url=url);text=f'A janela de {host} fechou. Se a pessoa entrou, já consigo usar esse site com navegar.'
        except ValueError as error:text=f'Não deu para abrir {host}: {error}'
        speak=getattr(player,'on_connection_ready',None)
        if callable(speak):speak(text)
    threading.Thread(target=run,daemon=True,name='EntrarSite').start();return {'ok':True,'comecei':True,'como':f'Abri {host}. Entre na conta e feche a janela quando terminar.'}
