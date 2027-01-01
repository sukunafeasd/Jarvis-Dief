"""Nomes de assuntos que o usuario pode pedir para fixar."""
import re
import unicodedata

ALIASES={
    'clima':'weather','tempo':'weather','previsao':'weather',
    'agenda':'calendar','compromissos':'calendar','tarefas':'tasks','tarefa':'tasks',
    'noticias':'news','noticia':'news','gmail':'gmail','email':'gmail','emails':'gmail',
    'e-mail':'gmail','e-mails':'gmail','whatsapp':'whatsapp','wtts':'whatsapp',
    'sistema':'system','pc':'system','memoria':'memory','arquivos':'files','arquivo':'files',
    'computador':'system','relogio':'clock','hora':'clock','horas':'clock','calendario':'calendar','zap':'whatsapp','casa':'home','luzes':'home','cotacao':'market','dolar':'market','placar':'score','jogo':'score','futebol':'score',
    'cronometro':'timer','timer':'timer','contagem':'timer','nota':'note','foto':'photo',
    'busca':'search','pesquisa':'search','resultado':'search','dados':'data','resposta':'data',
}


def pin_target(value):
    name=unicodedata.normalize('NFKD',str(value or '').strip().lower())
    name=''.join(c for c in name if not unicodedata.combining(c))
    name=re.sub(r'^(?:(?:o|a|os|as)\s+)?(?:meus?|minhas?)\s+','',' '.join(name.split()));name=name[2:] if name[:2] in ('o ','a ') else name[3:] if name[:3] in ('os ','as ') else name
    if name in ('','atual','isso','esta informacao','este conteudo'):return ''
    return ALIASES.get(name,name)
