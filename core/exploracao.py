"""A exploracao do Sistema Solar por voz: entender o destino, saber o que contar e sair de verdade."""
import json
import re
from pathlib import Path
from core.parecido import perto
from core.poder import plain

ASTROS={'sol':'sun','mercurio':'mercury','venus':'venus','terra':'earth','lua':'moon','marte':'mars','jupiter':'jupiter','saturno':'saturn','urano':'uranus','netuno':'neptune'}
ORDEM=('sun','mercury','venus','earth','moon','mars','jupiter','saturn','uranus','neptune')
SAIR=re.compile(r'\b(?:sai|sair|saia|saindo|fecha|fechar|encerra|encerrar|termina|terminar|acaba|volta|voltar|volte|base|chega|cansei|para|parar|desliga|desligar|tira|tirar)\b')
GERAL=re.compile(r'\b(?:todos|tudo|geral|inteiro|afasta|afastar|sistema solar|outros planetas|de longe)\b')
QUER=re.compile(r'\b(?:mostra|mostrar|mostre|abre|abrir|explora|explorar|explore|vai|ir|vamos|leva|levar|me leva|quero ver|ver|visita|visitar|conhecer|viaja|viajar|aproxima|chega perto)\b')
LUGAR=re.compile(r'\b(?:explora(?:r|cao|ndo)?|explore|sistema solar|planetas?|espaco|universo)\b')
_fatos=None


def fatos(identifier=None):
    global _fatos
    if _fatos is None:_fatos=json.loads((Path(__file__).parent/'spatial/planet-facts.json').read_text(encoding='utf-8'))
    return _fatos if identifier is None else _fatos.get(identifier)


def astro(text):
    """O astro de que a pessoa falou, mesmo dito torto; None se nenhum."""
    words=plain(text).split();exact=next((ASTROS[word] for word in words if word in ASTROS),None)
    return exact or next((ASTROS[name] for word in words if len(word)>4 for name in ASTROS if len(name)>4 and perto(word,name)>=.82),None)


def destino(text,dentro=False,agora=None):
    """'sair', 'sistema', um astro, ou None quando a frase nao e sobre isso.

    `dentro`: ja esta explorando, entao 'marte' sozinho, 'proximo' ou 'volta' bastam.
    Sair vem primeiro: 'sair da exploracao' tambem tem a palavra exploracao.
    """
    said=plain(text);words=said.split()
    if not words or len(words)>14 or re.search(r'\bnao\b',said):return None
    where,named=bool(LUGAR.search(said)),astro(said)
    if dentro:
        if SAIR.search(said) and not named and len(words)<=8 and (where or len(words)<=4 or re.search(r'\b(?:base|normal|painel|daqui|disso)\b',said)):return 'sistema' if agora and re.search(r'\b(?:sistema solar|planetas)\b',said) and re.search(r'\bvolt',said) else 'sair'
        if re.search(r'\b(?:proximo|proxima|seguinte|avanca)\b',said) and len(words)<=6:return ORDEM[(ORDEM.index(agora)+1 if agora in ORDEM else 0)%len(ORDEM)]
        if re.search(r'\b(?:anterior|volta um|antes)\b',said) and len(words)<=5:return ORDEM[(ORDEM.index(agora)-1 if agora in ORDEM else -1)%len(ORDEM)]
        if GERAL.search(said) and len(words)<=8:return 'sistema'
        if named and (len(words)<=5 or QUER.search(said)):return named
        return None
    if where and SAIR.search(said) and not QUER.search(said):return 'sair'
    # A lua e o sol tambem sao fixados e assunto de tempo: fora da exploracao, so com o lugar dito.
    if named and QUER.search(said) and (where or re.search(r'\bplaneta\b',said) or named not in ('moon','sun','earth') and len(words)<=6):return named
    if where and (QUER.search(said) or re.search(r'\bmodo\b',said)) and len(words)<=9:return 'sistema'
    return None


def contar(identifier,vez=0):
    """O que ele tem para dizer do astro: a ficha curta e uma curiosidade por vez."""
    data=fatos(identifier)
    if not data:return {}
    notes=data['curiosidades'];return {'astro':data['name'],'sobre':data['frase'],'curiosidade':notes[vez%len(notes)],'outras':[note for index,note in enumerate(notes) if index!=vez%len(notes)]}


def frase(target,vez=0):
    """Resposta curta do reflexo, pronta para a voz."""
    if target=='sair':return 'De volta à base.'
    if target=='sistema':return 'O Sistema Solar inteiro. Escolhe um.'
    data=fatos(target);return data['name']+'. '+data['curiosidades'][vez%len(data['curiosidades'])]


def ir(player,target):
    """Leva a cena e confere na tela; 'sair' so e dito depois que saiu."""
    from core import estado_real
    if target=='sair':
        player.control_interface('environment','normal');ok,_=estado_real.esperar(player,lambda state:not state['exploracao'],5);return {'ok':True,'conferido':True,'saiu':True} if ok else {'ok':False,'error':'A exploração ainda está na tela.'}
    player.control_interface('environment','exploration' if target=='sistema' else target);ok,_=estado_real.esperar(player,lambda state:state['exploracao'] and (target=='sistema' or state.get('planeta')==target),5)
    if not ok:return {'ok':False,'error':'A exploração não abriu.'}
    return {'ok':True,'conferido':True,'na_tela':'o Sistema Solar inteiro' if target=='sistema' else fatos(target)['name'],**(contar(target) if target!='sistema' else {'nota':'A pessoa pode clicar num astro ou dizer o nome.'}),**({'nota':'Os números já estão na tela. Conte a curiosidade em uma frase, sem ler a ficha.'} if target!='sistema' else {})}
