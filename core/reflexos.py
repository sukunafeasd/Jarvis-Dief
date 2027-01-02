"""Reflexos: o basico que ele cumpre na hora, sem depender de o modelo entender.

So frases curtas e sem duvida, ditas certas ou tortas. Qualquer coisa com outro alvo
('encerra o Chrome', 'desliga o computador') segue para a conversa normal.
"""
import re
import time
from core.parecido import perto,tem
from core.poder import plain

ENCHE=frozenset(('jarvis','jarves','jarbis','por','favor','pode','podes','poderia','ai','agora','entao','cara','mano','bb','pra','para','mim','ja','ok','ta','bom','beleza','blz','de','vez','logo','so','um','pouco','eu','quero','quer','que','voce','vc','favorzinho','obrigado','valeu','e'))
ENCERRA=('encerrar','encerra','encerre','encessar','encessa','finalizar','finaliza','finalize')
SAI=('fecha','fechar','feche','desliga','desligar','desligue','sai','sair','saia','termina','terminar','acaba','para')
EU=('jarvis','jarves','jarbis','assistente')
SESSAO=('sessao','secao','cessao','programa','aplicativo','app')
OUTRO=re.compile(r'\b(?:windows|computador|pc|notebook|chrome|edge|navegador|aba|abas|janela|janelas|jogo|luz|luzes|monitor|som|musica|video|spotify|discord|whats\w*|arquivo|pasta|pagina|site|conta|tarefa|lembrete|contagem|timer|astral|forja|tela|microfone|tudo|conversa|configur\w+)\b')
MENOR=('diminui','diminuir','diminua','reduz','reduzir','reduza','encolhe','encolher','menor','menores','menorzinho','aperta')
MAIOR=('aumenta','aumentar','aumente','maior','maiores','cresce','amplia','ampliar')
GRANDE=re.compile(r'\b(?:muito|mto|mt|tao|bem|meio|ta|esta|estao|ficou)\s+(?:muito\s+)?(?:grande|grandes|enorme|enormes|gigante)|ocupando (?:muito|mto|mt)')
PEQUENO=re.compile(r'\b(?:muito|mto|mt|tao|bem|meio)\s+(?:pequen|minuscul)')
MODOS={'astral':('astral','stral','astrau','austral','astrall','astrao','astro','estral','spectro','espectro'),'forja':('forja','forje','forga','forgia')}
_ultimo={'em':0.,'alvo':'','jeito':''}


def consertar(text):
    """'modo stral' -> 'modo astral': so o nome do modo, o resto da frase fica como veio."""
    def fix(found):
        word=found[2];key=next((key for key,names in MODOS.items() if plain(word) in names or len(word)>4 and perto(word,key)>=.8),None);return found[1]+key if key else found[0]
    return re.sub(r'(?i)\b(modo\s+)([^\W\d_]+)',fix,str(text or ''))


def _solto(said):return [word for word in said.split() if word not in ENCHE]


def despedida(text):
    """A pessoa quer encerrar o Jarvis, e nada mais?"""
    said=plain(text);words=_solto(said);every=said.split()
    if not words and not any(word in EU for word in every) or len(every)>9 or OUTRO.search(said) or re.search(r'\b(?:nao|nunca|quando|se eu|depois que|como)\b',said):return False
    me=tem(every,EU,.84) is not None;session=tem(words,SESSAO,.8);strong=tem(words,ENCERRA,.78);soft=tem(words,SAI,.9)
    rest=[word for word in words if word not in ('a','o','essa','esse','minha','nossa','se','da','do','na','no','nessa','tudinho') and word not in (session,strong,soft) and word not in EU]
    if rest and not (strong or soft):return me and bool(re.search(r'\b(?:tchau|adeus|ate (?:mais|logo|amanha|depois)|falou|fui)\b',said))
    if rest:return False
    if strong:return True
    # 'fecha' sozinho pode ser qualquer janela: precisa dizer quem, ou se referir a ele.
    return bool(soft and (session or me or re.search(r'\b(?:se (?:fecha|fechar|desliga|desligar|encerra)|(?:fecha|desliga)(?:r|ue)?-? ?se)\b',said))) or me and bool(re.search(r'\b(?:tchau|adeus|ate (?:mais|logo|amanha|depois))\b',said))


def _pecas(window,said):
    """(alvo, fala) das pecas de que a pessoa falou: '' sao todas, None nenhuma."""
    if re.search(r'\bfixad|\bpecas?\b|\bcoisas?\b(?!.*\b(?:compra|lista)\b)|\b(?:tudo|todos|todas)\b.*\b(?:tela|painel)\b',said) and not (named:=_nome(window,said)):return ''
    return _nome(window,said) or None


def _nome(window,said):
    rest=' '.join(word for word in said.split() if word not in ENCHE and not tem((word,),(*MENOR,*MAIOR,'grande','pequeno','tamanho','deixa','deixar','muito','ocupando','espaco','fixado','fixada','fixados','fixadas','coisas','desafixa','desfixa','tira','tirar','tela'),.86));rest=re.sub(r'^(?:(?:o|a|os|as|do|da|dos|das|esse|essa|ta|esta|estao|ai)\s+)+|(?:\s+(?:o|a|ta|esta|estao|ai|e|da|do|na|no))+$','',rest).strip()
    if not rest:return ''
    for name in (rest,*[part for part in re.split(r'\s+e\s+|\s*,\s*',rest) if part]):
        try:key=window._pin_key_of(name)
        except Exception:key=''
        if key:return name
    return ''


def entender(text,window=None):
    """(ferramenta, argumentos) do que da para fazer ja, ou None."""
    said=plain(text);words=said.split()
    if not words or len(words)>26:return None
    if despedida(text):return 'encerrar',{}
    from core import exploracao
    scene=getattr(window,'_environment',None);there=getattr(scene,'override',None)=='exploration'
    if there and re.search(r'\b(?:outra|mais uma|conta mais|curiosidade|me conta|fala mais)\b',said) and len(words)<=8 and getattr(scene,'planet',None):return 'eu',{'acao':'curiosidade','valor':scene.planet}
    target=exploracao.destino(text,there,getattr(scene,'planet',None)) if scene is not None else None
    if target:return 'eu',{'acao':'modo','valor':target,'_explora':target}
    pins=getattr(window,'_pin_previews',None);pins=pins if isinstance(pins,dict) and pins else None
    if pins and not re.search(r'\bnao\b',said):
        less=bool(tem(words,MENOR,.86) or GRANDE.search(said));more=bool(tem(words,MAIOR,.86) or PEQUENO.search(said))
        if less!=more and len(words)<=16:
            target=_pecas(window,said)
            if target is None and time.monotonic()-_ultimo['em']<45 and len(_solto(said))<=3:target=_ultimo['alvo']
            if target is not None:_ultimo.update(em=time.monotonic(),alvo=target,jeito='menor' if less else 'maior');return 'tela',{'acao':'mudar','tamanho':'menor' if less else 'maior',**({'nome':target} if target else {})}
        # 'mais um pouco', 'ainda ta grande': continua o que acabou de mudar.
        if time.monotonic()-_ultimo['em']<45 and re.fullmatch(r'(?:mais|mais um pouco|mais um pouquinho|um pouco mais|continua|mais ainda|ainda mais|ainda (?:ta|esta) (?:grande|pequeno))',said):_ultimo['em']=time.monotonic();return 'tela',{'acao':'mudar','tamanho':_ultimo['jeito'],**({'nome':_ultimo['alvo']} if _ultimo['alvo'] else {})}
        if re.search(r'\b(?:desafix|desfix)\w+|\btir\w+\b.*\bfixad',said):
            target=_pecas(window,said)
            if target is not None or re.fullmatch(r'(?:jarvis )?(?:desafix|desfix)\w+(?: tudo)?',said):return 'tela',{'acao':'desafixar','nome':target or 'tudo'}
        kinds={item['data'].get('peca'):key for key,item in pins.items() if item['data'].get('kind')=='peca'}
        if 'contador' in kinds and re.search(r'\b(?:mais (?:um|dois|duas|\d+)(?: copos?)?|(?:bebi|tomei)\b.*\b(?:agua|copos?))$',said) and len(words)<=8:return 'tela',{'acao':'mudar','nome':pins[kinds['contador']]['data'].get('title') or 'contador','texto':text}
        if 'dado' in kinds and re.search(r'\b(?:joga|rola|lanca|gira)\w*\b.*\bdado\b|^(?:joga|rola) de novo$',said):return 'tela',{'acao':'mudar','nome':'dado','texto':'joga'}
        if 'lista' in kinds and (found:=re.match(r'(?:ja )?(?:comprei|peguei|fiz|risca|marca|terminei)\s+(.+)',said)):
            rows=(pins[kinds['lista']]['data'].get('params') or {}).get('itens') or []
            if any(plain(row[0]) in found[1] or found[1].split()[-1] in plain(row[0]).split() for row in rows):return 'tela',{'acao':'mudar','nome':pins[kinds['lista']]['data'].get('title') or 'lista','texto':text}
    if len(words)<=7 and re.search(r'^(?:jarvis )?(?:limp\w+ (?:a |essa |tudo d?a? ?)?tela|tir\w+ (?:tudo|isso tudo) d?a? ?tela|deix\w+ a tela limpa)(?: (?:toda|por favor|ai))?$',said):return 'tela',{'acao':'limpar'}
    from core import fixos
    if window is not None and len(words)<=22 and not re.search(r'\b(?:me lembra|lembrar de|quando)\b',said):
        names=fixos.falado(text)
        if names:return 'tela',{'acao':'fixar','itens':names}
    return None


def dizer(tool,args,result):
    """Uma frase com o que aconteceu de verdade."""
    if not isinstance(result,dict) or not result.get('ok'):return str((result or {}).get('error') or 'Não consegui fazer isso.')
    join=lambda rows:', '.join(rows[:-1])+' e '+rows[-1] if len(rows)>1 else ''.join(rows);action=args.get('acao')
    if args.get('_explora') or action=='curiosidade':
        from core import exploracao
        return result['curiosidade'] if action=='curiosidade' else exploracao.frase(args['_explora'])
    if action=='fixar':
        bad=result.get('faltou') or {};return 'Fixei '+join([re.sub(r'^(?:(?:o|a|os|as)\s+)','',str(name)) for name in result['fixei']])+'.'+(' '+next(iter(bad.values())) if bad else '')
    if action=='desafixar':return 'Tirei tudo o que estava fixado.' if args.get('nome')=='tudo' else 'Tirei.'
    if action=='limpar':return 'Tela limpa.'
    if args.get('tamanho'):
        less=args['tamanho']=='menor';return ('Diminuí' if less else 'Aumentei')+(' '+result['mudou'][0] if len(result.get('mudou') or [])==1 else ' tudo')+'.'
    if args.get('texto')=='joga':return 'Deu '+str(result.get('agora') or '').split(' ')[0]+'.'
    return str(result.get('agora') or 'Feito').split('  ')[0]+'.'
