"""Habilidades: o que o Jarvis sabe fazer do comeco ao fim, com um nome.

Cada uma tem um jeito de rodar:
- reunir: consulta varias fontes ao mesmo tempo e conta o que achou;
- feita: um trabalho programado, sem modelo no meio, com resultado conferido;
- ajudante: uma tarefa longa, feita ao lado enquanto a conversa segue;
- conversa: um roteiro que ele conduz com a pessoa, usando as ferramentas certas.
Todas vem ligadas. A pessoa cria as dela falando, e elas seguem a conta.
"""
import json
import re
import threading
from concurrent.futures import ThreadPoolExecutor
from core import local_data
from core.poder import plain

ARQUIVO='habilidades.json'
PRONTAS={}


def _h(key,nome,icone,grupo,para,exemplo,jeito,passos,falas=(),usa=()):PRONTAS[key]={'id':key,'nome':nome,'icone':icone,'grupo':grupo,'para':para,'exemplo':exemplo,'jeito':jeito,'passos':passos,'falas':falas,'usa':usa}


HOJE=(('weather_report',{}),('agenda',{'acao':'ver','quando':'hoje'}),('mensagens',{'acao':'verificar'}),('organizer',{'domain':'tasks','action':'list','limit':12}),('reminder',{'action':'list'}))
# -- dia a dia
_h('meu_dia','Meu dia','sunrise','Dia a dia','Clima, agenda, mensagens, tarefas e lembretes de hoje, de uma vez.','"como está meu dia?"','reunir',{'chamadas':HOJE,'contar':'Conte o dia em 4 a 6 frases faladas: o mais urgente primeiro, depois agenda com horários, clima e quem escreveu. Cite só o que veio. Termine com a primeira coisa a fazer.'},('resumo do meu dia','como esta meu dia','bom dia completo'))
_h('amanha','Preparar amanhã','moon','Dia a dia','O que tem amanhã, o clima e o que ficou aberto hoje.','"prepara meu amanhã"','reunir',{'chamadas':(('agenda',{'acao':'ver','quando':'amanhã'}),('weather_report',{}),('organizer',{'domain':'tasks','action':'list','limit':12})),'contar':'Diga a que horas começa o dia de amanhã, o que levar por causa do clima e as duas pendências mais importantes. Ofereça um lembrete para a primeira.'},('encerrar o dia','fechar o dia','como esta amanha'))
_h('gastos','Meus gastos','banknote','Dia a dia','Anota o que você gastou e mostra o total do mês por categoria.','"gastei 42 no mercado", "quanto gastei esse mês?"','feita','gastos',('gastei','quanto gastei','anota um gasto','meus gastos'))
_h('habitos','Meus hábitos','flame','Dia a dia','Marca o que você fez e conta a sequência de dias.','"marca que eu treinei", "como estão meus hábitos?"','feita','habitos',('marca que eu','meus habitos','sequencia'))
_h('compras','Lista de compras','shopping-cart','Dia a dia','Guarda, risca e manda a lista para o celular.','"põe leite e café na lista"','feita','compras',('lista de compras','poe na lista','tira da lista'))
_h('receita','Cozinhar comigo','utensils','Dia a dia','Receita com o que você tem, passo a passo e com os tempos na tela.','"o que dá pra fazer com frango e batata?"','conversa','Pergunte o que há na cozinha se a pessoa não disse. Escolha uma receita simples. Mostre os ingredientes com tela (tipo lista). Depois conduza um passo por vez, esperando a pessoa dizer "pronto". Quando um passo tiver tempo, crie uma contagem com tela.',('receita com','cozinhar','o que da pra fazer com'))
_h('viagem','Planejar viagem','plane','Dia a dia','Clima do destino, voos, roteiro e mala em um painel.','"vou pro Rio dia 20, me ajuda"','conversa','Junte destino, datas e quem vai; pergunte só o que faltar. Consulte weather_report com a cidade, mais_ferramentas flight_finder se for de avião, agenda para conflitos. Monte com tela um roteiro (linha_do_tempo) e a mala (lista) de acordo com o clima real. Ofereça marcar na agenda e um lembrete na véspera.',('vou viajar','planejar viagem','roteiro de viagem'))
# -- foco e modos
_h('foco','Modo foco','gauge','Modos','Silencia avisos, começa a contagem na tela e avisa na pausa.','"modo foco por 50 minutos"','feita','foco',('modo foco','pomodoro','me concentrar'))
_h('jogo','Modo jogo','gamepad-2','Modos','Energia no máximo, avisos quietos e mostra o que está pesando. Volta tudo ao sair.','"modo jogo"','feita','jogo',('modo jogo','vou jogar','modo gamer'))
_h('reuniao','Modo reunião','mic-off','Modos','Pausa a música, cala os avisos e para de ouvir até você voltar.','"vou entrar em reunião"','feita','reuniao',('modo reuniao','entrar em reuniao','vou gravar'))
_h('normal','Voltar ao normal','rotate-ccw','Modos','Desfaz qualquer modo e devolve tudo como estava.','"sai do modo foco"','feita','sair_do_modo',('sair do modo','sai do modo','voltar ao normal','acabou a reuniao'))
# -- computador
_h('pc_lento','Meu PC está lento','gauge','Computador','Acha o que está pesando agora e o que abre sozinho, e propõe o conserto.','"por que meu PC está lento?"','reunir',{'chamadas':(('exame',{'acao':'saude'}),('exame',{'acao':'processos'}),('exame',{'acao':'inicializacao'}),('exame',{'acao':'analisar_limpeza'})),'contar':'Diga a causa mais provável pelos números medidos, em duas frases. Liste no máximo três consertos, do que mais ajuda para o que menos ajuda, e ofereça fazer o primeiro. Não feche nem desligue nada sem ela querer.'},('pc lento','computador lento','travando'))
_h('faxina','Faxina do PC','trash-2','Computador','Limpa o que é seguro, mostra o que ocupa espaço e acha repetidos.','"faz uma faxina no PC"','reunir',{'chamadas':(('exame',{'acao':'limpar'}),('exame',{'acao':'grandes'}),('exame',{'acao':'duplicados'})),'contar':'Diga quanto liberou de verdade. Depois cite os três maiores arquivos e os repetidos, e pergunte quais ela quer apagar.'},('faxina','limpa o pc','limpeza geral'))
_h('downloads','Arrumar Downloads','folder-open','Computador','Separa tudo em pastas por tipo. Dá para desfazer.','"organiza meus downloads"','feita','downloads',('organiza meus downloads','arrumar downloads','organiza a area de trabalho'))
_h('erro','Que erro é esse?','triangle-alert','Computador','Olha a tela, explica o erro e tenta consertar.','"que erro é esse?"','conversa','Chame olhar. Leia o texto exato do erro, explique em uma frase simples o que significa e o que causou. Se souber consertar com as ferramentas, diga o que vai fazer e faça; senão, pesquise o código do erro com web_search. Confira depois com olhar se sumiu.',('que erro e esse','deu erro','aparece um erro'))
_h('backup','Cópia de segurança','save','Computador','Compacta uma pasta e guarda na nuvem ou em outro disco, conferindo no fim.','"faz backup da pasta Projetos"','feita','backup',('backup','copia de seguranca'))
# -- internet
_h('precos','Comparar preços','shopping-cart','Internet','Procura em várias lojas e mostra uma tabela, do menor preço para o maior.','"acha o menor preço do Galaxy S26"','ajudante','Compare o preço de {pedido}. Consulte com navegar: Mercado Livre (lista.mercadolivre.com.br), Amazon (www.amazon.com.br/s?k=) e mais uma loja conhecida, e confirme com web_search. Ignore usados, capas e acessórios, a não ser que peçam. Mostre com tela (tipo tabela, id "precos") as 5 melhores, do menor preço para o maior: produto, loja, preço. Termine dizendo o menor preço, a loja e se o frete aparece. Não compre nada.',('menor preco','comparar preco','onde e mais barato'))
_h('vigiar_preco','Vigiar preço','bell-ring','Internet','Olha o preço de um produto todo dia e avisa quando baixar.','"me avisa quando esse link baixar de 2 mil"','feita','vigiar_preco',('avisa quando baixar','vigia o preco','acompanha esse preco'))
_h('resumir','Resumir link ou vídeo','file-text','Internet','Página, notícia, PDF ou vídeo do YouTube em poucos pontos.','"resume esse link"','conversa','Descubra o que resumir: um link dito, a página aberta (olhar) ou um arquivo. Vídeo do YouTube: youtube_video com a ação de resumo. PDF ou documento: document_reader até o fim. Página: navegar abrir e ler com inteiro=true. Dê a ideia central em uma frase e até cinco pontos com tela (lista). Não invente o que não leu.',('resume esse','resumir o video','resume o link'))
_h('pesquisa','Pesquisa completa','telescope','Internet','Cruza várias fontes e deixa um texto pronto em Documentos, com os links.','"faz uma pesquisa sobre energia solar"','ajudante','Pesquise a fundo: {pedido}. Faça de 4 a 6 buscas diferentes com web_search, compare as fontes e descarte o que só uma diz. Escreva um texto claro em português, com introdução, seções, conclusão e a lista de links. Salve com arquivos (criar_arquivo) em Documentos como .md e mostre com tela (lista) os cinco pontos principais. Termine dizendo onde salvou.',('pesquisa completa','pesquisa a fundo','faz um trabalho sobre'))
_h('redes','Minhas redes','users','Internet','Vê as mensagens e notificações das redes que você ligou.','"o que tem de novo nas minhas redes?"','ajudante','Veja o que há de novo nas redes ligadas: {redes}. Para cada uma, use navegar abrir com "mensagens do ..." e "notificações do ...", leia e anote só o que é novo: quem e sobre o quê. Não responda nada, não curta, não abra conversa por conta própria. Termine com um resumo por rede, do mais importante para o menos.',('minhas redes','novidades das redes'))
# -- escrever e aprender
_h('escrever','Escreve por mim','pencil','Escrever e aprender','Mensagem, e-mail, legenda ou texto no seu jeito de falar.','"escreve um e-mail pedindo desconto"','conversa','Entenda para quem é, o objetivo e o tom; pergunte só o essencial. Escreva curto e natural, como a pessoa fala, sem frases de robô. Mostre com tela (texto). Ofereça copiar, mandar (mensagens) ou salvar. Não mande sem ela dizer.',('escreve um','me ajuda a escrever','faz uma legenda'))
_h('copiado','Arrumar o que copiei','clipboard-paste','Escrever e aprender','Corrige, traduz, resume ou responde o texto copiado e devolve pronto para colar.','"corrige o que eu copiei", "traduz isso que copiei"','feita','copiado',('o que eu copiei','texto copiado','corrige isso','area de transferencia'))
_h('estudar','Estudar comigo','graduation-cap','Escrever e aprender','Explica, mostra na tela e faz perguntas até você acertar.','"me ensina fotossíntese"','conversa','Pergunte o nível e o objetivo só se não der para deduzir. Explique em blocos curtos, com um exemplo do dia a dia e um desenho ou fluxo com tela. Depois de cada bloco, faça uma pergunta e espere. Errou: explique de outro jeito. No fim, mostre um resumo com tela (lista) e ofereça revisar amanhã com reminder.',('me ensina','estudar comigo','me explica a materia'))
_h('simulado','Simulado e prova','list-checks','Escrever e aprender','Faz perguntas de um assunto ou arquivo, corrige e mostra a nota.','"faz um simulado de história"','conversa','Use o assunto dito ou leia o arquivo com document_reader. Faça dez perguntas, uma por vez, variando a dificuldade, e espere a resposta. Diga na hora se acertou e o porquê. Guarde acertos e erros. No fim mostre a nota com tela (grafico) e os pontos para revisar.',('simulado','faz perguntas sobre','me testa'))
_h('ensaio','Treinar conversa difícil','message-circle','Escrever e aprender','Ensaia entrevista, apresentação ou negociação com você.','"treina uma entrevista comigo"','conversa','Combine a situação e o papel de cada um. Aja como a outra pessoa, com perguntas realistas, uma por vez. A cada resposta dê um retorno curto: o que ficou bom e uma melhora. No fim, três dicas concretas.',('treinar entrevista','ensaiar apresentacao','simular conversa'))
_h('tradutor','Intérprete','languages','Escrever e aprender','Traduz na hora uma conversa entre duas pessoas.','"seja meu intérprete de inglês"','conversa','Confirme os dois idiomas. A partir daqui, repita tudo o que ouvir no outro idioma, só a tradução, sem comentar nem responder. Saia quando a pessoa disser "pode parar de traduzir".',('interprete','traduz a conversa'))
_h('ideias','Tirar do papel','lightbulb','Escrever e aprender','Transforma uma ideia em plano com primeiras ações e datas.','"tive uma ideia de negócio"','conversa','Faça até três perguntas certeiras, uma por vez: para quem é, o que já existe, o que impede. Diga com franqueza o ponto mais fraco. Monte com tela (fluxo) um plano de até seis passos e ofereça criar as tarefas com organizer e datas na agenda.',('tive uma ideia','planejar um projeto'))
# -- casa e midia
_h('chegar','Cheguei em casa','house','Casa e mídia','Acende as luzes e conta o que chegou enquanto você estava fora.','"cheguei"','reunir',{'chamadas':(('casa',{'acao':'ligar','nome':'todas as luzes'}),('mensagens',{'acao':'verificar'}),('agenda',{'acao':'ver','quando':'hoje'})),'contar':'Receba a pessoa em uma frase e diga só o que importa: mensagens novas e o que ainda tem hoje. Se a casa não estiver ligada, não fale dela.'},('cheguei em casa','cheguei'))
_h('dormir','Boa noite','moon','Casa e mídia','Apaga as luzes, pausa a música, diz a primeira coisa de amanhã e silencia.','"boa noite, vou dormir"','feita','dormir',('vou dormir','boa noite jarvis'))
_h('assistir','O que eu assisto?','film','Casa e mídia','Sugere pelo seu gosto e abre no serviço que você tem.','"o que tem pra assistir hoje?"','conversa','Use o que sabe do gosto da pessoa. Sugira três opções com uma frase cada e mostre com tela (cartoes, com foto). Quando ela escolher, abra com programas no serviço certo; se a Netflix estiver ligada em conexao, procure lá com navegar.',('o que assistir','sugere um filme'))


_lock=threading.RLock()


def _ler():
    try:value=json.loads(local_data.data_file(ARQUIVO).read_text(encoding='utf-8'));value=value if isinstance(value,dict) else {}
    except (OSError,ValueError):value={}
    return {'minhas':[item for item in value.get('minhas',[]) if isinstance(item,dict) and item.get('id') and item.get('nome')],'desligadas':[key for key in value.get('desligadas',[]) if isinstance(key,str)],'usos':value.get('usos') if isinstance(value.get('usos'),dict) else {}}


def _gravar(value):local_data.atomic_write(local_data.data_file(ARQUIVO),json.dumps(value,ensure_ascii=False,indent=1).encode('utf-8'))


def todas():
    """Prontas e da pessoa, com o estado de agora. A dela vem primeiro."""
    value=_ler();return [{**item,'minha':True,'ativa':item['id'] not in value['desligadas'],'usos':value['usos'].get(item['id'],0)} for item in value['minhas']]+[{**item,'minha':False,'ativa':key not in value['desligadas'],'usos':value['usos'].get(key,0)} for key,item in PRONTAS.items()]


def achar(said,rows=None):
    text=plain(said);rows=rows if rows is not None else todas()
    if not text:return None
    for row in rows:
        if text in (row['id'],plain(row['id']),plain(row['nome'])):return row
    hits=[(max((len(name) for name in (plain(row['nome']),*map(plain,row.get('falas') or ())) if name and (name in text or len(text)>4 and text in name)),default=0),index) for index,row in enumerate(rows)];best=max(hits,key=lambda item:(item[0],-item[1]));return rows[best[1]] if best[0] else None


def ativar(key,on):
    with _lock:
        value=_ler();value['desligadas']=[item for item in value['desligadas'] if item!=key]+([] if on else [key]);_gravar(value)


def criar(nome,passos,para='',falas=()):
    """Nova, ou por cima de uma da pessoa com o mesmo nome."""
    nome=' '.join(str(nome or '').split())[:60];passos=str(passos or '').strip()[:4000]
    if not nome or len(passos)<8:raise ValueError('Diga o nome da habilidade e o que ela deve fazer, na ordem.')
    with _lock:
        value=_ler();key='minha_'+re.sub(r'\W+','_',plain(nome)).strip('_')[:40]
        if plain(nome) in (plain(item['nome']) for item in PRONTAS.values()):raise ValueError('Já tenho uma habilidade com esse nome. Escolha outro.')
        if len(value['minhas'])>=60 and key not in (item['id'] for item in value['minhas']):raise ValueError('São até 60 habilidades suas. Apague uma antes.')
        item={'id':key,'nome':nome,'icone':'wand-sparkles','grupo':'Suas','para':str(para or passos)[:160],'exemplo':'"'+nome.lower()+'"','jeito':'conversa','passos':passos,'falas':[plain(text)[:60] for text in falas if plain(text)][:8]}
        value['minhas']=[old for old in value['minhas'] if old['id']!=key]+[item];value['desligadas']=[old for old in value['desligadas'] if old!=key];_gravar(value)
    return item


def apagar(key):
    with _lock:
        value=_ler();left=[item for item in value['minhas'] if item['id']!=key]
        if len(left)==len(value['minhas']):return False
        value['minhas']=left;value['usos'].pop(key,None);_gravar(value);return True


def _contar_uso(key):
    with _lock:value=_ler();value['usos'][key]=int(value['usos'].get(key,0))+1;_gravar(value)


def descricao():
    """Nomes das ligadas, para o modelo escolher pela descricao da ferramenta."""
    return '; '.join(row['nome']+(' ('+row['exemplo'].strip('"').split('"')[0]+')' if row['jeito']=='feita' or row['minha'] else '') for row in todas() if row['ativa'])


# -- usar ---------------------------------------------------------------------------------------
def _unir(calls,execute):
    """Consultas independentes ao mesmo tempo; a que falhar e dita pelo nome, nao derruba as outras."""
    def one(call):
        name,args=call
        try:value=execute(name,dict(args))
        except Exception as error:return name,{'ok':False,'error':type(error).__name__}
        value=value.get('result',value) if isinstance(value,dict) else value
        if isinstance(value,str):
            try:value=json.loads(value)
            except ValueError:pass
        return name,value
    with ThreadPoolExecutor(min(5,len(calls))) as pool:rows=list(pool.map(one,calls))
    good,bad={},{}
    for name,value in rows:
        place=good
        if isinstance(value,dict) and value.get('ok') is False:place=bad;value=value.get('error') or 'não respondeu'
        key=name if name not in place else name+' '+str(sum(1 for item in place if item.startswith(name))+1);place[key]=value
    return good,bad


def usar(row,said,execute=None,helper=None,player=None):
    """Roda uma habilidade. `execute(nome,args)` chama uma ferramenta; `helper(objetivo)` comeca uma tarefa ao lado."""
    if not row['ativa']:raise ValueError(f"A habilidade {row['nome']} está desligada. Posso ligar.")
    _contar_uso(row['id']);said=str(said or '').strip()
    if row['jeito']=='feita':
        from core import habilidades_feitas
        return {'ok':True,'habilidade':row['nome'],**getattr(habilidades_feitas,row['passos'])(said,player=player,execute=execute)}
    if row['jeito']=='reunir':
        if execute is None:raise ValueError('As ferramentas não estão prontas ainda.')
        good,bad=_unir(row['passos']['chamadas'],execute);return {'ok':bool(good),'conferido':True,'habilidade':row['nome'],'achei':good,**({'nao_respondeu':bad} if bad else {}),'como_contar':row['passos']['contar'],**({} if good else {'error':'Nenhuma fonte respondeu agora.'})}
    if row['jeito']=='ajudante':
        goal=row['passos']
        if '{redes}' in goal:
            from core import conexoes
            nets=[item['nome'] for item in conexoes.ligadas() if item['categoria']=='Redes sociais' and item['estado']=='ligada']
            if not nets:raise ValueError('Nenhuma rede social ligada ainda. Ofereça ligar o Instagram, por exemplo, com conexao.')
            goal=goal.replace('{redes}',', '.join(nets))
        if '{pedido}' in goal:
            if not said:raise ValueError('Pergunte sobre o que é.')
            goal=goal.replace('{pedido}',said)
        return {'habilidade':row['nome'],**helper(goal)}
    return {'ok':True,'habilidade':row['nome'],'siga':row['passos'],**({'pedido':said} if said else {}),'nota':'Siga este roteiro agora, com as ferramentas, na conversa. Não leia o roteiro para a pessoa. Ele ainda não foi feito: só conte o que os resultados mostrarem.'}


def comando(p,player=None,execute=None,helper=None):
    from core import poder
    p={key:value for key,value in (p or {}).items() if value not in (None,'',[])};action=plain(p.get('acao') or 'usar');name=str(p.get('nome') or '').strip()
    try:
        if action=='listar':
            rows=todas();return {'ok':True,'ligadas':{group:[row['nome'] for row in rows if row['grupo']==group and row['ativa']] for group in dict.fromkeys(row['grupo'] for row in rows)},'desligadas':[row['nome'] for row in rows if not row['ativa']]}
        if action=='criar':item=criar(name,p.get('passos'),p.get('para') or '',[part for part in re.split(r'[;|]',str(p.get('falas') or '')) if part.strip()]);return {'ok':any(row['id']==item['id'] for row in todas()),'conferido':True,'criada':item['nome'],'nota':'Confirme em uma frase e diga como chamar.'}
        row=achar(name) or (achar(str(p.get('pedido') or '')) if action=='usar' else None)   # o modelo as vezes manda so a frase
        if row is None:raise ValueError(f'Não tenho a habilidade "{name or p.get("pedido","")}". Posso criar agora: diga o que ela faz, na ordem.')
        if action=='usar':return usar(row,p.get('pedido') or '',execute,helper,player)
        if action in ('ligar','desligar'):ativar(row['id'],action=='ligar');return {'ok':next(item['ativa'] for item in todas() if item['id']==row['id'])==(action=='ligar'),'conferido':True,'habilidade':row['nome'],'agora':'ligada' if action=='ligar' else 'desligada'}
        if action=='apagar':
            if not row['minha']:raise ValueError('Essa veio comigo: dá para desligar, não para apagar.')
            return {'ok':apagar(row['id']),'conferido':True,'apagada':row['nome']}
        if action=='ver':return {'ok':True,'habilidade':row['nome'],'para':row['para'],'como_pedir':row['exemplo'],**({'passos':row['passos']} if row['minha'] else {})}
        raise ValueError('Ações: usar, listar, criar, ver, ligar, desligar, apagar.')
    except poder.Confirm as need:return {'ok':False,'precisa_confirmar':True,'pergunte':str(need),'depois':'Se a pessoa disser sim, repita a mesma chamada.'}
    except ValueError as error:return {'ok':False,'error':str(error)}
