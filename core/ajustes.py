"""Ajuste fino: cada opcao muda algo que da para perceber, na tela ou falando.

Ficam na configuracao da conta, com o nome `aj_...`, e seguem a pessoa para outro
computador. Um perfil pronto muda varias de uma vez e guarda o que havia antes.
"""
import re
import time
from datetime import datetime
from core.poder import plain

GRUPOS=('Conversa','Cérebro','Autonomia','Avisos','Holograma e Astral','Ferramentas')
AJUSTES={}


def _a(key,titulo,grupo,icone,para,opcoes,padrao,falas=(),tipo='escolha',conversa=False):AJUSTES[key]={'id':key,'titulo':titulo,'grupo':grupo,'icone':icone,'para':para,'opcoes':opcoes,'padrao':padrao,'falas':falas,'tipo':tipo,'conversa':conversa}


_a('resposta','Tamanho das respostas','Conversa','message-circle','Quanto ele fala por vez.',(('curta','Curtas'),('normal','Na medida'),('longa','Detalhadas')),'normal',('resposta','respostas','fala menos','fala mais'),conversa=True)
_a('tom','Jeito de falar','Conversa','user-round','Muda na próxima frase.',(('natural','Natural'),('direto','Direto ao ponto'),('divertido','Divertido'),('formal','Formal'),('carinhoso','Carinhoso')),'natural',('tom','jeito'),conversa=True)
_a('iniciativa','Iniciativa','Conversa','lightbulb','Se ele puxa assunto e sugere o próximo passo.',(('quieto','Só quando eu chamar'),('normal','Equilibrada'),('parceiro','Parceiro: sugere e lembra')),'normal',('iniciativa','sugestoes','puxar assunto'),conversa=True)
_a('paciencia','Paciência para ouvir','Conversa','mic','Quanto silêncio ele espera antes de responder.',(('rapida','Responde logo'),('normal','Automática'),('paciente','Espera eu terminar')),'normal',('paciencia','pausa','esperar eu terminar'),conversa=True)
_a('ritmo','Velocidade da voz','Conversa','volume-2','Vale para a voz DIEF JARVIS.',(('lenta','Mais calma'),('normal','Normal'),('rapida','Mais rápida'),('muito_rapida','Bem rápida')),'normal',('velocidade','ritmo','fala devagar','fala rapido'))
_a('cerebro','Cérebro das tarefas longas','Cérebro','brain','Quem executa tarefas de vários passos e o Telegram. A conversa por voz segue no Gemini.',(('gemini','Gemini'),),'gemini',('cerebro','modelo das tarefas'))
_a('folego','Fôlego nas tarefas','Cérebro','repeat','Quantos passos ele tenta antes de parar.',(('curto','Curto: 20 passos'),('normal','Normal: 40 passos'),('longo','Longo: 90 passos')),'normal',('folego','passos'))
_a('mensagem','Antes de mandar mensagem','Autonomia','send','WhatsApp, e-mail e Painel.',(('ditada','Manda na hora o que eu ditar'),('sempre','Sempre mostra e pergunta')),'ditada',('confirmar mensagem','mandar mensagem','antes de mandar'))
_a('apagar','Antes de apagar arquivos','Autonomia','trash-2','Vai para a Lixeira de qualquer jeito.',(('direto','Apaga quando eu pedir'),('sempre','Sempre pergunta')),'direto',('confirmar apagar','antes de apagar'))
_a('instalar','Antes de instalar ou remover programas','Autonomia','download','',(('direto','Faz quando eu pedir'),('sempre','Sempre pergunta')),'direto',('confirmar instalar','antes de instalar'))
_a('longe','Pedidos de longe','Autonomia','smartphone','O que o Telegram e o celular podem fazer.',(('sim','Tudo, com um sim no que é perigoso'),('consulta','Só consultar')),'sim',('telegram','de longe','remoto'))
_a('silencio','Não perturbe','Avisos','moon','Nesse horário ele não fala sozinho nem faz som. Se você chamar, ele responde.',(('nao','Desligado'),('22-07','Das 22h às 7h'),('23-08','Das 23h às 8h'),('00-09','Da meia-noite às 9h'),('agora','Ligado agora')),'nao',('nao perturbe','silencio','horario de silencio'))
_a('fim','Quando uma tarefa termina','Avisos','circle-check','',(('voz','Conta em voz alta'),('tela','Só mostra na tela')),'voz',('fim da tarefa','quando terminar'))
_a('no_celular','Mandar avisos ao celular','Avisos','smartphone','Precisa da conexão Avisos no celular.',(('longe','Quando eu não estiver no computador'),('sempre','Sempre'),('nao','Nunca')),'longe',('avisos no celular',))
_a('pc','Cuidar do computador','Avisos','heart-pulse','Avisa bateria baixa, disco cheio e calor demais.',(('sim','Avisar'),('nao','Não avisar')),'sim',('cuidar do computador','aviso de bateria','aviso de disco'))
_a('bom_dia','Resumo do dia no horário','Avisos','sunrise','Fala agenda, clima e mensagens, com o Jarvis aberto.',(('nao','Não'),('06:30','6h30'),('07:00','7h'),('08:00','8h'),('09:00','9h')),'nao',('resumo do dia','bom dia'))
_a('entrada','Abertura','Holograma e Astral','play','A chegada da sua conta, o nascimento dele e a trilha. Um clique pula.',(('completa','Inteira, sempre'),('primeira','Inteira na primeira do dia'),('curta','Curta')),'completa',('abertura','entrada','animacao de abertura'))
_a('vida','Vida no Astral','Holograma e Astral','orbit','O quanto ele se mexe sozinho.',(('calma','Calmo'),('normal','Normal'),('agitada','Animado')),'normal',('vida','astral calmo','astral animado'))
_a('jogo','Em jogo ou vídeo em tela cheia','Holograma e Astral','gamepad-2','',(('some','Some e fica ouvindo'),('canto','Vai para um canto'),('fica','Fica onde está')),'canto',('tela cheia','jogando'))
_a('icones','Ícones 3D na conversa','Holograma e Astral','sparkles','Um símbolo flutua quando o assunto pede.',(('sim','Mostrar'),('nao','Não mostrar')),'sim',('icones','icones 3d'))
_a('astral_fixos','Fixados no modo Astral','Holograma e Astral','box','As peças 3D acompanham você por cima do Windows.',(('sim','Levar junto'),('nao','Só no painel')),'nao',('fixados no astral','pecas no astral'))
_a('navegador','Abrir sites em','Ferramentas','globe','',(('padrao','Navegador do Windows'),('chrome','Chrome'),('edge','Edge'),('firefox','Firefox'),('brave','Brave'),('opera','Opera')),'padrao',('navegador','abrir sites'))
_a('musica','Música em','Ferramentas','music','Quando eu pedir uma música pelo nome.',(('spotify','Spotify'),('youtube','YouTube')),'spotify',('app de musica','musica em','tocar musica em'))
_a('descanso','Fechar o navegador invisível','Ferramentas','clock','Depois de quanto tempo sem uso. Menos tempo, menos memória.',(('2','2 minutos'),('7','7 minutos'),('20','20 minutos')),'7',('navegador invisivel',))
_a('agenda','Marcar compromissos em','Ferramentas','calendar-days','Quando eu não disser onde.',(('auto','A primeira que estiver ligada'),('google','Google'),('icloud','iCloud'),('jarvis','Só aqui no Jarvis')),'auto',('agenda padrao','marcar compromissos'))

# Perfil: nome, icone, o que muda, frase.
PERFIS={
    'equilibrado':('Equilibrado','sliders-horizontal','Como ele vem de fábrica.',{}),
    'turbo':('Turbo','zap','Responde curto, logo e vai mais longe nas tarefas.',{'resposta':'curta','tom':'direto','paciencia':'rapida','ritmo':'rapida','folego':'longo','descanso':'20'}),
    'parceiro':('Parceiro','users','Conversa mais, sugere e lembra das coisas.',{'resposta':'normal','tom':'divertido','iniciativa':'parceiro','vida':'agitada','bom_dia':'08:00'}),
    'trabalho':('Trabalho','briefcase','Direto, discreto e sem avisos em voz alta.',{'resposta':'curta','tom':'formal','iniciativa':'quieto','fim':'tela','vida':'calma','icones':'nao'}),
    'gamer':('Gamer','gamepad-2','Some em tela cheia, fala pouco e não interrompe.',{'resposta':'curta','tom':'direto','iniciativa':'quieto','jogo':'some','fim':'tela','paciencia':'rapida','descanso':'2'}),
    'silencioso':('Silencioso','moon','Não fala sozinho. Tudo aparece na tela.',{'iniciativa':'quieto','silencio':'agora','fim':'tela','vida':'calma'}),
    'economico':('Econômico','leaf','Menos memória e movimento, bom para PC simples.',{'vida':'calma','icones':'nao','descanso':'2','folego':'curto','iniciativa':'quieto'}),
}
_ouvintes=[]


def ao_mudar(listener):_ouvintes.append(listener)


def _config():
    from memory.config_manager import load_api_keys
    return load_api_keys()


def valor(key):
    """O valor em uso; qualquer coisa estranha volta ao padrao."""
    item=AJUSTES[key];kept=_config().get('aj_'+key)
    return kept if isinstance(kept,str) and (kept in dict(opcoes(key)) or key=='silencio' and re.fullmatch(r'\d\d-\d\d',kept) or key=='bom_dia' and re.fullmatch(r'\d\d:\d\d',kept)) else item['padrao']


def opcoes(key):
    """As escolhas de agora: cerebro mostra so o que a pessoa ligou."""
    if key!='cerebro':return AJUSTES[key]['opcoes']
    from core import conexoes
    return (('gemini','Gemini, e as outras cobrem'),)+tuple((name,item['nome']) for name,item in conexoes.CATALOGO.items() if item.get('cerebro') and conexoes.estado(name)['estado']=='ligada')   # so o que ja se sabe: a tela nao espera a rede


def rotulo(key,value=None):
    value=valor(key) if value is None else value;return dict(opcoes(key)).get(value) or (value.replace('-','h às ')+'h' if key=='silencio' else value)


def mudar(**values):
    """Grava e avisa quem depende. Devolve o que mudou de fato."""
    for key,value in values.items():
        if key not in AJUSTES:raise ValueError('Ajuste desconhecido: '+key)
        if value not in dict(opcoes(key)) and not (key=='silencio' and re.fullmatch(r'\d\d-\d\d',value) or key=='bom_dia' and re.fullmatch(r'\d\d:\d\d',value)):raise ValueError(f"{AJUSTES[key]['titulo']}: "+', '.join(label for _,label in opcoes(key))+'.')
    changed={key:value for key,value in values.items() if valor(key)!=value}
    if changed:
        from memory.config_manager import mutate_config
        mutate_config(lambda data:data.update({**{'aj_'+key:value for key,value in changed.items()},**({'cerebro_tarefas':changed['cerebro']} if 'cerebro' in changed else {})}))
        for listener in list(_ouvintes):
            try:listener(changed)
            except Exception as error:print('[Ajustes] aviso:',type(error).__name__)
    return changed


def perfil(name):
    """Aplica um perfil inteiro; o que ele nao cita volta ao padrao, menos o que e escolha de conta."""
    if name not in PERFIS:raise ValueError('Perfis: '+', '.join(item[0] for item in PERFIS.values())+'.')
    keep={'cerebro','longe','navegador','musica','agenda','mensagem','apagar','instalar','no_celular','pc'};return mudar(**{**{key:item['padrao'] for key,item in AJUSTES.items() if key not in keep},**PERFIS[name][3]})


def perfil_atual():
    for name,(_,_,_,values) in PERFIS.items():
        if all(valor(key)==values.get(key,item['padrao']) for key,item in AJUSTES.items() if key not in ('cerebro','longe','navegador','musica','agenda','mensagem','apagar','instalar','no_celular','pc')):return name
    return ''


# -- efeitos que outras partes consultam ------------------------------------------------------
def silencio(now=None):
    """Hora de nao falar sozinho?"""
    value=valor('silencio')
    if value=='nao':return False
    if value=='agora':return True
    begin,end=(int(part) for part in value.split('-'));hour=(now or datetime.now()).hour;return begin<=hour<end if begin<end else hour>=begin or hour<end


def texto():
    """As preferencias de fala, para o modelo."""
    rows=[]
    rows+={'curta':['Responda em uma frase curta; só passe disso se a pessoa pedir detalhes.'],'longa':['Explique com mais detalhe: contexto, motivo e exemplo, sem enrolar.']}.get(valor('resposta'),[])
    rows+={'direto':['Vá direto ao ponto, sem rodeios nem gracinhas.'],'divertido':['Fale solto e bem-humorado, com brincadeiras leves.'],'formal':['Fale de modo formal e profissional.'],'carinhoso':['Fale com carinho e proximidade.']}.get(valor('tom'),[])
    rows+={'quieto':['Não ofereça sugestões nem puxe assunto: faça o que foi pedido e pare.'],'parceiro':['Seja parceiro: depois de atender, sugira o próximo passo útil quando houver um, em poucas palavras.']}.get(valor('iniciativa'),[])
    return '[AJUSTES DA PESSOA]\n'+' '.join(rows) if rows else ''


def turno(base):
    """Quanto silencio encerra a vez da pessoa."""
    value=valor('paciencia')
    if value=='rapida':return {**base,'enabled':True,'silence_ms':380,'end_sensitivity':'high'}
    if value=='paciente':return {**base,'enabled':True,'silence_ms':1500,'end_sensitivity':'low'}
    return base


def velocidade():return {'lenta':.9,'rapida':1.1,'muito_rapida':1.22}.get(valor('ritmo'),1.)
def passos():return {'curto':20,'longo':90}.get(valor('folego'),40)


# -- por voz ------------------------------------------------------------------------------------
NUMEROS={'uma':1,'duas':2,'tres':3,'quatro':4,'cinco':5,'seis':6,'sete':7,'oito':8,'nove':9,'dez':10,'onze':11,'meia noite':0,'meia-noite':0}


def _pelo_dito(said):
    """'respostas curtas', 'não perturbe das 22 às 7', 'fala mais devagar' -> {ajuste: valor}."""
    text=plain(said)
    if found:=re.search(r'(\d{1,2})(?:h|:\d\d| horas?)?\s*(?:as|a|ate|e)\s*(?:as\s*)?(\d{1,2})',text):
        if 'perturb' in text or 'silencio' in text or 'quieto' in text:return {'silencio':f'{int(found[1])%24:02d}-{int(found[2])%24:02d}'}
    if 'perturb' in text:return {'silencio':'nao' if re.search(r'\b(?:desliga\w*|tira\w*|sai\w*|para\w*|pode perturbar)\b',text) else 'agora'}
    if found:=re.search(r'(?:resumo|bom dia)\D*(\d{1,2})(?:\s*(?:h|:|e)\s*(\d{2}|meia))?',text):return {'bom_dia':f"{int(found[1])%24:02d}:{30 if found[2]=='meia' else int(found[2] or 0):02d}"}
    for pattern,change in ((r'(?:fal\w*|respond\w*|resposta\w*).*\b(?:menos|curt\w*|resumid\w*)|seja breve',{'resposta':'curta'}),(r'(?:fal\w*|respond\w*|explic\w*|resposta\w*).*\b(?:mais detalh\w*|longa\w*|detalhad\w*|completa\w*)',{'resposta':'longa'}),(r'(?:fal\w*|voz).*\b(?:devagar|lent\w*|calma)',{'ritmo':'lenta'}),(r'(?:fal\w*|voz).*\b(?:muito rapid\w*|bem rapid\w*)',{'ritmo':'muito_rapida'}),(r'(?:fal\w*|voz).*\b(?:rapid\w*|acelerad\w*)',{'ritmo':'rapida'}),(r'(?:espera|deixa) (?:eu )?(?:terminar|acabar)|mais paci\w*|nao me (?:corta|interrompe)',{'paciencia':'paciente'}),(r'respond\w* (?:mais )?(?:logo|rapido)',{'paciencia':'rapida'}),
        (r'(?:nao|para de) (?:fal\w* sozinho|pux\w* assunto|suger\w*|dar? (?:dica|palpite))',{'iniciativa':'quieto'}),(r'mais (?:parceiro|proativo|iniciativa)',{'iniciativa':'parceiro'}),(r'(?:nao|sem|tira\w*|para de|desliga\w*) .*icones',{'icones':'nao'}),(r'icones',{'icones':'sim'}),(r'sempre (?:me )?(?:pergunt\w*|mostr\w*|confirm\w*).*(?:mand\w*|mensag\w*|envi\w*)',{'mensagem':'sempre'}),(r'sempre (?:me )?(?:pergunt\w*|confirm\w*).*apag\w*',{'apagar':'sempre'}),(r'sempre (?:me )?(?:pergunt\w*|confirm\w*).*instal\w*',{'instalar':'sempre'})):
        if re.search(pattern,text):return change
    best=None
    for key,item in AJUSTES.items():
        names=[plain(item['titulo']),*item['falas']];hit=max((len(name) for name in names if name in text),default=0)
        for value,label in opcoes(key):
            words=[word for word in plain(label).split() if len(word)>3] or plain(label).split();score=hit*2+sum(3 for word in words if word[:5] in text)
            if (hit or len(words)==1 and re.search(r'\b'+re.escape(words[0][:6]),text)) and any(word[:5] in text for word in (*words,value)) and (best is None or score>best[0]):best=(score,{key:value})
    return best[1] if best else {}


def por_voz(said):
    """Muda pelo que a pessoa falou e conta como ficou. Vazio lista tudo."""
    text=plain(said)
    if not text or text in ('listar','ver','quais','ajustes'):return {'ok':True,'perfil':perfil_atual() or 'personalizado','ajustes':{item['titulo']:rotulo(key) for key,item in AJUSTES.items()},'perfis':[item[0] for item in PERFIS.values()]}
    name=next((name for name,item in PERFIS.items() if re.search(r'\b(?:modo|perfil|ajuste)?\s*'+plain(item[0])+r'\b',text) and len(text.split())<=4),None)
    if name:perfil(name);return {'ok':True,'conferido':perfil_atual()==name,'perfil':PERFIS[name][0],'como_fica':PERFIS[name][2]}
    change=_pelo_dito(said)
    if not change:raise ValueError('Não entendi qual ajuste. Posso mudar: '+', '.join(item['titulo'].lower() for item in AJUSTES.values())+'; ou um perfil: '+', '.join(item[0] for item in PERFIS.values())+'.')
    changed=mudar(**change);return {'ok':True,'conferido':all(valor(key)==value for key,value in change.items()),'agora':{AJUSTES[key]['titulo']:rotulo(key) for key in change},**({} if changed else {'ja_estava':True})}
