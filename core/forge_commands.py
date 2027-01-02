"""Conversational controls; all remaining work stays in the current project."""
import re
from pathlib import Path
from core.protocol_commands import normalize


def command_for(text):
    value=normalize(text)
    value=re.sub(r'^(?:dief\s+)?jarvis\s+','',value)
    if value in ('o que esta fazendo','o que voce esta fazendo','qual o estado','como esta o projeto','status','o que esta fazendo agora',
                 'como esta indo','como esta ficando','como ta ficando','qual o progresso','em que etapa esta','quanto falta',
                 'como esta o processo','como ta o processo','deu certo','terminou','ja terminou','esta pronto','o que aconteceu','o que falta'):
        return {'action':'status'}
    # Conversation is not a work order, even when it mentions creation verbs.
    if re.match(r'^(?:nao\b|por que\b|porque\b|como\b|o que\b|que horas?\b|que dia\b|quantas?\b|voce\b|vc\b|sera que\b|se\b|e se\b|me explique\b|explique\b|me diga\b)',value):
        if value not in ('nao','nao faca','nao execute'):return None
    request=re.sub(r'^(?:por favor\s+)?(?:(?:pode|poderia|quero que voce|quero que vc|quero|gostaria de)\s+)?','',value)
    if value in ('nao','nao faca','nao execute'):
        return {'action':'approve','decision':False}
    # Conditions and multi-step requests need interpretation, not a single shortcut.
    if re.search(r'\b(?:se|caso|somente quando|so quando|apenas quando|depois que|apos confirmar)\b',request):
        return None
    if re.search(r'\b(?:e|depois|em seguida)\s+(?:crie|salve|exporte|cancele|desfaca|abra|feche|remova|envie)\b',request):
        return None
    # Let the conversational model resolve questions, corrections and host actions.
    # A creation verb does not necessarily refer to the open Forge project.
    if re.match(r'^(?:crie|criar|faca|fazer|de|dar|monte|gere)\s+(?:(?:um|uma|o|a)\s+)?(?:pergunta|comentario|piada|sugestao|conselho|opiniao|resumo|analise|backup|varredura|diagnostico)\b',request):
        return None
    if re.match(r'^(?:salve|salvar|guarde|guardar)\s+(?:(?:isso|isto)\s+)?(?:na memoria|nas lembrancas|essa preferencia|minha preferencia)\b',request):
        return None
    if re.search(r'\b(?:quer dizer|na verdade|pensando melhor|deixa pra la|deixe para la|nao faca|nao execute|nao crie|antes de (?:fazer|criar|executar)|o que (?:voce|vc) acha)\b',request):
        return None
    if re.match(r'^(?:crie|criar|faca|fazer|altere|alterar|mude|mudar|remova|remover|salve|salvar)\s+(?:isso|isto|aquilo)(?:\s+(?:por favor|pra mim|para mim))?$',request):
        return None
    if re.match(r'^(?:mude|troque|ajuste|aumente|diminua|use|altere)\s+(?:(?:a|o)\s+)?(?:sua voz|sua memoria|seu microfone|seu volume|volume|microfone|voz nativa)\b',request):
        return None
    if re.match(r'^(?:crie|criar|inicie|iniciar|comece)\s+(?:(?:um|uma)\s+)?(?:(?:outro|outra|novo|nova)\s+(?:projeto|criacao|simulador|cena)|(?:projeto|criacao|simulador|cena)\s+(?:novo|nova))\b',request):
        name=re.search(r'\b(?:chamado|chamada|com o nome|como)\s+(.+)',text,re.I)
        return {'action':'create','prompt':str(text).strip()[:8000],
                'name':name.group(1).strip(' .!?"')[:120] if name else 'Projeto FORJA'}
    if value in ('para','pare','parar'):return {'action':'stop_speech'}
    if re.match(r'(cancelar|cancele|cancela|pare|parar)\b.*\b(criacao|trabalho|execucao|projeto)\b',request):
        return {'action':'cancel'}
    if re.match(r'(desfaca|desfazer|volte|voltar)\b.*\b(versao|alteracao|anterior)\b',request):return {'action':'undo'}
    if value in ('refazer','refaca','proxima versao'):return {'action':'redo'}
    if re.match(r'(salve|salvar|guarde)\b.*\bbiblioteca\b',request):
        name=re.search(r'\bcomo\s+(.+)',text,re.I)
        return {'action':'save_library','name':name.group(1).strip(' .!?"')[:120] if name else ''}
    if re.match(r'(salve|salvar|exporte|exportar)\b',request):
        if 'area de trabalho' in value:
            return {'action':'export','destination':str(Path.home()/'Desktop')}
        path=re.search(r'([A-Za-z]:[\\/].+)',text)
        if path:return {'action':'export','destination':path.group(1).strip(' "')}
        return {'action':'save'}
    if value in ('continue','continua','continuar','continue o projeto','continue o trabalho','continua o projeto','segue','segue assim','pode continuar'):
        return {'action':'steer','prompt':'Continue o projeto atual a partir do estado real dos arquivos. Verifique a previa e os testes antes de concluir.'}
    if value in ('sim','confirmo','pode executar','pode fazer'):
        return {'action':'approve','decision':True}
    # Tentar de novo depois de um erro nao pode ser um beco sem saida.
    if re.search(r'\b(?:tenta|tente|tentar)\b.*\b(?:de novo|dnv|outra vez|novamente|mais uma vez)\b',value) or value in (
            'de novo','dnv','mais uma vez','refaz','refaca','refazer','tenta de novo','tente de novo','faz de novo','faca de novo','recomeca','recomece','recomecar','tenta dnv','continua tentando'):
        return {'action':'steer','prompt':'Tente concluir de novo o ultimo pedido, a partir do estado real dos arquivos. Verifique a previa e os testes antes de concluir.'}
    # Qualquer verbo de criar/ajustar, inclusive as formas curtas da fala (cria, faz, bota, poe...).
    if re.match(r'^(?:cri[ae]\w*|criar|fa[czs]\w*|fazer|faz|monta\w*|montar|constr[oó]i\w*|construir|desenvolv\w+|ger[ae]\w*|gerar|implement\w+|programa\w*|programar|desenh[ae]\w*|desenhar|pint[ae]\w*|pintar|ajust[ae]\w*|ajustar|alter[ae]\w*|alterar|mud[ae]\w*|mudar|troc[ae]\w*|trocar|adicion[ae]\w*|adicionar|inclu[ai]\w*|incluir|remov[ae]\w*|remover|retir[ae]\w*|retirar|tir[ae]\w*|diminu[ai]\w*|diminuir|aument[ae]\w*|aumentar|melhor[ae]\w*|melhorar|corrig\w+|corrija|arrum[ae]\w*|arrumar|consert\w+|conserta\w*|coloc[ae]\w*|colocar|bot[ae]\w*|botar|p[oõ]e\w*|por|deix[ae]\w*|deixar|us[ae]\w*|usar|aplic[ae]\w*|aplicar|otimiz\w+|organiz\w+|centraliz\w+|mand[ae]\w*|mandar|escrev[ae]\w*|escrever|termin[ae]\w*|finaliz\w+|public\w+|recri[ae]\w*|recriar|transform\w+|insere\w*|inserir)\b',request):
        return {'action':'steer','prompt':str(text).strip()[:8000]}
    if re.match(r'^(?:quero|queria|gostaria de)\s+(?:criar|fazer|montar|construir|gerar|desenvolver|programar|desenhar|um novo|uma nova)\b',value):
        return {'action':'steer','prompt':str(text).strip()[:8000]}
    if re.match(r'^quero (?:um|uma)\s+(?:(?:novo|nova)\s+)?(?:site|app|aplicativo|jogo|simulador|planeta|cena|imagem|interface|painel|sistema|arquivo|programa|projeto|modelo|documento|video|animacao|landing|pagina|formulario|dashboard|loja|portfolio|blog|calculadora|bot)\b',value):
        return {'action':'steer','prompt':str(text).strip()[:8000]}
    return None
