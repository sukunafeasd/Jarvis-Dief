"""Tira das bibliotecas instaladas o que o Jarvis nunca le: uns 300 MB.

Sao pecas de desenvolvimento que vem junto nos pacotes: testes deles, inspetor do navegador,
idiomas que nao usamos e o catalogo de centenas de servicos do Google. Roda com tudo ja instalado,
em segundo plano, e vale tambem para a guarda de pacotes, para o espaco voltar de verdade.
A conferencia de integridade conhece esta lista e nao confunde a limpeza com um arquivo perdido.
"""
import os
from pathlib import Path
import re

# Servicos do Google que o Jarvis usa de fato.
GOOGLE=('gmail.v1','calendar.v3','drive.v3','docs.v1','sheets.v4','slides.v1','tasks.v1','people.v1','oauth2.v2','oauth2.v1')
TESTES=('scipy','sklearn','pandas','sympy','lxml','networkx','matplotlib','narwhals','win32','win32comext','win32com','pythonwin','psutil','comtypes','cffi','greenlet','pyasn1')
REGRAS=(
    re.compile(r'googleapiclient/discovery_cache/documents/(?!(?:'+'|'.join(map(re.escape,GOOGLE))+r')\.json$|index\.json$)[^/]+\.json$'),
    re.compile(r'PyQt6/Qt6/resources/(?:[^/]*\.debug\.(?:pak|bin)|qtwebengine_devtools_resources\.pak)$'),
    re.compile(r'PyQt6/Qt6/translations/qtwebengine_locales/(?!(?:pt-BR|pt-PT|en-US|en-GB|es|es-419)\.pak$)[^/]+\.pak$'),
    re.compile(r'PyQt6/Qt6/translations/(?!qt(?:base|multimedia)?_(?:pt|en|es))[^/]+\.qm$'),
    re.compile(r'(?:'+'|'.join(TESTES)+r')/(?:.+/)?tests/.+$'),
)


def dispensavel(path):
    """`path` relativo a site-packages, com barras normais."""
    text=str(path).replace('\\','/');return any(rule.match(text) for rule in REGRAS)


def _pastas(site):
    """So onde as regras podem achar algo; varrer tudo custaria caro."""
    site=Path(site);yield site/'googleapiclient/discovery_cache/documents';yield site/'PyQt6/Qt6/resources';yield site/'PyQt6/Qt6/translations'
    for name in TESTES:
        if (site/name).is_dir():yield from (Path(root)/'tests' for root,folders,_ in os.walk(site/name) if 'tests' in folders)


def _tirar(site,parar):
    gone=size=0
    for folder in _pastas(site):
        for root,_,files in os.walk(folder):
            for name in files:
                if parar():return gone,size
                path=Path(root)/name
                if not dispensavel(path.relative_to(site)):continue
                try:weight=path.stat().st_size;path.unlink();gone+=1;size+=weight
                except OSError:continue
    return gone,size


def enxugar(raiz,ambiente,parar=lambda:False):
    """(arquivos, bytes) retirados. Nada aqui falha a abertura: arquivo em uso fica para a proxima."""
    sites=[path for path in (Path(ambiente)/'Lib/site-packages',*Path(ambiente).glob('lib/python*/site-packages')) if path.is_dir()][:1];store=Path(raiz)/'packages/uv/archive-v0';total=[0,0]
    if store.is_dir():sites+=[item for item in store.iterdir() if item.is_dir()]
    for site in sites:
        try:gone,size=_tirar(site,parar)
        except OSError:continue
        total[0]+=gone
        # Na guarda sao os mesmos arquivos, ligados: o espaco conta uma vez so.
        if site==sites[0]:total[1]=size
    return tuple(total)


MARCA='enxuto.json';VERSAO=1


def uma_vez(raiz,ambiente,parar=lambda:False):
    """Uma limpeza por ambiente; quem atualiza de uma versao antiga ganha o espaco na primeira abertura."""
    import json
    mark=Path(ambiente)/MARCA
    try:
        if json.loads(mark.read_text(encoding='utf-8')).get('versao')==VERSAO:return False
    except (OSError,ValueError,AttributeError):pass
    gone,size=enxugar(raiz,ambiente,parar)
    if parar():return False
    try:mark.write_text(json.dumps({'versao':VERSAO,'arquivos':gone,'bytes':size}),encoding='utf-8')
    except OSError:return False
    return True
