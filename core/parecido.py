"""Liga palavras ditas pela metade, erradas ou de ouvido a coisa certa.

Compara como se escreve e como soa em portugues. Serve para nomes de acoes, telas, conexoes
e pecas: o que esta perto o bastante vale; o que esta entre duas coisas continua em duvida.
"""
import difflib
import re
from functools import lru_cache
from core.poder import plain


@lru_cache(maxsize=4096)
def som(word):
    """'encessar' e 'encerrar' ficam perto; 'zap' e 'zapi' tambem."""
    text=plain(word)
    for old,new in ((r'ph','f'),(r'ch|sh','x'),(r'lh','li'),(r'nh','ni'),(r'qu(?=[ei])','k'),(r'gu(?=[ei])','g'),(r'c(?=[ei])|ss|sc(?=[ei])|xc(?=[ei])','s'),(r'[cq]','k'),(r'z','s'),(r'w|u\b|l\b','u'),(r'y','i'),(r'h',''),(r'(.)\1+',r'\1'),(r'e\b','i'),(r'o\b','u'),(r'm\b','n')):text=re.sub(old,new,text)
    return text


@lru_cache(maxsize=8192)
def perto(a,b):
    """0 a 1."""
    a,b=plain(a),plain(b)
    if not a or not b:return 0.
    if a==b:return 1.
    return max(difflib.SequenceMatcher(None,a,b).ratio(),difflib.SequenceMatcher(None,som(a),som(b)).ratio()*.98)


def tem(words,wanted,corte=.8):
    """Alguma palavra dita e (quase) uma das procuradas? Palavra curta precisa ser igual."""
    return next((word for word in words for name in wanted if word==name or len(word)>3 and len(name)>3 and abs(len(word)-len(name))<4 and perto(word,name)>=corte),None)


def melhor(said,options,corte=.74,folga=.06):
    """A chave mais perto do que foi dito, ou None. `options`: chave -> nomes que ela aceita."""
    text=plain(said);words=text.split()
    if not text:return None
    rows=[]
    for key,names in (options.items() if isinstance(options,dict) else ((name,(name,)) for name in options)):
        score=0.
        for name in (names if isinstance(names,(list,tuple,set,frozenset)) else (names,)):
            have=plain(str(name).replace('_',' '))
            if not have:continue
            if have==text:score=1.;break
            inside=.93 if len(have)>2 and f' {have} ' in f' {text} ' else .86 if len(text)>3 and f' {text} ' in f' {have} ' else 0
            whole=perto(text,have);each=max((perto(word,have) for word in words if len(word)>3 and len(have)>3),default=0)*.95
            score=max(score,inside,whole,each)
        rows.append((score,key))
    rows.sort(key=lambda row:-row[0])
    if not rows or rows[0][0]<corte or len(rows)>1 and rows[0][0]<.9 and rows[0][0]-rows[1][0]<folga:return None
    return rows[0][1]


def arrumar(args,schema):
    """Valor fora da lista de opcoes vira a opcao mais perto: 'diminui' -> 'menor', 'le' -> 'ler'."""
    fields=((schema or {}).get('parameters') or {}).get('properties') or {};out=dict(args or {})
    # O modelo as vezes troca 'acao' por 'action' e vice-versa.
    for wrong,right in (('action','acao'),('acao','action'),('name','nome'),('nome','name'),('text','texto'),('texto','text')):
        if wrong in out and wrong not in fields and right in fields and right not in out:out[right]=out.pop(wrong)
    for name,field in fields.items():
        allowed=field.get('enum') if isinstance(field,dict) else None;value=out.get(name)
        if not allowed or not isinstance(value,str) or not value or value in allowed:continue
        bare=plain(value).replace(' ','_');same=next((item for item in allowed if plain(item).replace(' ','_')==bare),None) or SINONIMOS.get((name,bare)) or melhor(value,{item:(item,*IGUAIS.get(item,())) for item in allowed},.7)
        if same in allowed:out[name]=same
    return out


SINONIMOS={('tamanho','diminuir'):'menor',('tamanho','diminui'):'menor',('tamanho','reduzir'):'menor',('tamanho','aumentar'):'maior',('tamanho','aumenta'):'maior',('tamanho','normal'):'medio',('tamanho','minimo'):'pequeno'}
IGUAIS={'ler':('le','leia','abrir','ver conversa'),'verificar':('checar','conferir','olhar','ver','listar novas'),'responder':('responde','reply'),'escrever':('enviar','mandar','nova'),'procurar':('buscar','pesquisar','achar','search'),'tirar':('remover','excluir','fechar','retirar'),'mostrar':('exibir','criar','adicionar','colocar','por','desenhar'),'fixar':('prender','pregar','pin'),'desafixar':('desfixar','soltar','unpin'),'mudar':('alterar','editar','atualizar','trocar'),'limpar':('apagar tudo','zerar'),'abrir':('iniciar','open','executar'),'fechar':('encerrar','close'),'encerrar':('desligar','sair','finalizar','fechar tudo'),'conversas':('listar','todas'),'mais_antigas':('antigas','anteriores','historico'),'criar':('novo','adicionar','marcar'),'listar':('ver','mostrar','consultar'),'concluir':('completar','feito','terminar')}
