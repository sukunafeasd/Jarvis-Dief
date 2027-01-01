"""Repoe acentos em mensagens fixas escritas sem eles, na hora de mostrar.

Parte do projeto foi escrita so com ASCII. Trocar cada texto na origem quebraria
comparacoes internas; aqui a correcao vale apenas para o que a pessoa le ou ouve.
Palavras ambiguas (e/é, esta/está, publica/pública) ficam como estao.
"""
from functools import lru_cache
import re

WORDS=dict(pair.split(':') for pair in '''nao:não voce:você voces:vocês ate:até ja:já so:só tambem:também sera:será serao:serão sao:são estao:estão entao:então
alem:além atraves:através ha:há la:lá ai:aí apos:após tres:três mes:mês pais:país possivel:possível area:área areas:áreas audio:áudio video:vídeo videos:vídeos midia:mídia
codigo:código codigos:códigos pagina:página paginas:páginas numero:número numeros:números ultimo:último ultima:última ultimos:últimos ultimas:últimas proximo:próximo proxima:próxima
unico:único unica:única maximo:máximo maxima:máxima minimo:mínimo minima:mínima historico:histórico historicos:históricos diagnostico:diagnóstico diagnosticos:diagnósticos
memoria:memória memorias:memórias servico:serviço servicos:serviços endereco:endereço enderecos:endereços espaco:espaço lembranca:lembrança lembrancas:lembranças seguranca:segurança
mudanca:mudança mudancas:mudanças comeco:começo preco:preço precos:preços analise:análise analises:análises previa:prévia previas:prévias conteudo:conteúdo conteudos:conteúdos
invalido:inválido invalida:inválida invalidos:inválidos invalidas:inválidas valido:válido valida:válida validos:válidos titulo:título titulos:títulos periodo:período icone:ícone icones:ícones
musica:música musicas:músicas noticia:notícia noticias:notícias agencia:agência grafico:gráfico grafica:gráfica tecnico:técnico tecnica:técnica automatico:automático automatica:automática
rapido:rápido rapida:rápida temporario:temporário temporaria:temporária necessaria:necessária proprio:próprio propria:própria proprios:próprios proprias:próprias especifico:específico
especifica:específica maquina:máquina relatorio:relatório relatorios:relatórios publico:público comodo:cômodo facil:fácil dificil:difícil util:útil nivel:nível niveis:níveis disco:disco
aniversario:aniversário reuniao:reunião reunioes:reuniões opcao:opção opcoes:opções padrao:padrão padroes:padrões botao:botão botoes:botões orgao:órgão mao:mão maos:mãos amanha:amanhã manha:manhã
parametro:parâmetro parametros:parâmetros eletronico:eletrônico telefonico:telefônico inicio:início raciocinio:raciocínio criterio:critério territorio:território obrigatorio:obrigatório
obrigatoria:obrigatória provisorio:provisório duvida:dúvida duvidas:dúvidas sincronia:sincronia copia:cópia copias:cópias estrategia:estratégia energia:energia porem:porém alguem:alguém
ninguem:ninguém parabens:parabéns gemeo:gêmeo orbita:órbita orbitas:órbitas atomo:átomo esferico:esférico cenario:cenário cenarios:cenários tambem:também virus:vírus indice:índice
indices:índices camera:câmera cameras:câmeras portugues:português ingles:inglês Sincronizacao:Sincronização excecao:exceção acessivel:acessível reversivel:reversível jargao:jargão vao:vão
irao:irão poderao:poderão deverao:deverão terao:terão foram:foram farao:farão estara:estará podera:poderá devera:deverá tera:terá havera:haverá continuara:continuará voltara:voltará'''.split())
RULES=((re.compile(r'(..)cao$'),r'\1ção'),(re.compile(r'(..)coes$'),r'\1ções'),(re.compile(r'(..)xao$'),r'\1xão'),(re.compile(r'(..)xoes$'),r'\1xões'),(re.compile(r'(...)sao$'),r'\1são'),(re.compile(r'(...)soes$'),r'\1sões'),
    (re.compile(r'(..)avel$'),r'\1ável'),(re.compile(r'(..)ivel$'),r'\1ível'),(re.compile(r'(..)aveis$'),r'\1áveis'),(re.compile(r'(..)iveis$'),r'\1íveis'),
    (re.compile(r'(..)encia(s?)$'),r'\1ência\2'),(re.compile(r'(..)ancia(s?)$'),r'\1ância\2'),(re.compile(r'(...)ario(s?)$'),r'\1ário\2'))
TOKEN=re.compile(r'(?<![\w./\\@:#-])[A-Za-z]{2,}(?![\w/\\@]|\.\w|-\w|:\w)')


@lru_cache(maxsize=4096)
def word(value):
    lower=value.lower();found=WORDS.get(lower)
    if found is None:
        for pattern,replacement in RULES:
            if pattern.search(lower):found=pattern.sub(replacement,lower);break
    if not found or found==lower:return value
    return found.upper() if value.isupper() and len(value)>1 else found[0].upper()+found[1:] if value[0].isupper() else found


PHRASES=((re.compile(r'\b([Vv]erificada|[Vv]ersão|[Pp]rojeto|[Ss]istema|[Cc]onexão|IA|não|já|[Ii]nteligência|[Aa]rquivo|[Tt]rabalho|[Nn]ão) esta\b'),r'\1 está'),)


def accent(text):
    """Caminhos, enderecos, identificadores e palavras ja acentuadas nao mudam."""
    text=str(text)
    if not text:return text
    text=TOKEN.sub(lambda match:word(match.group()),text)
    for pattern,replacement in PHRASES:text=pattern.sub(replacement,text)
    return text
