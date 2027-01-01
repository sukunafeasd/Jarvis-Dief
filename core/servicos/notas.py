"""Obsidian deste computador: procurar, ler e anotar."""
from core import locais


def procurar(p):return locais.notas(p.get('busca') or '')
def anotar(p):return locais.anotar(p.get('titulo') or '',p['texto'])


ACOES={'procurar':(procurar,'busca',False),'anotar':(anotar,'titulo, texto · cria ou acrescenta',False)}
