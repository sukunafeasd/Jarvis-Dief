"""WhatsApp, e-mail e mensagens do Painel: verificar, ler uma a uma e responder."""
import json


def mensagens(parameters,player=None,**_):
    from core.mensagens import comando
    return json.dumps(comando(parameters,player),ensure_ascii=False)


TOOL={'name':'mensagens','description':'TODAS as mensagens da pessoa: WhatsApp, e-mail, Painel e as redes que ela ligou (Instagram, Messenger, Telegram, Discord, X, LinkedIn, TikTok). "vê minhas mensagens", "lê tudo", "lê o zap da Ana", "mais pra trás", "o que ela falou da praia?", "próxima", "responde o João no insta que eu vou". verificar numera o que é novo; ler abre uma, inteira (qual "todas": todas as novas de uma vez). O que a pessoa ditou sai na hora; o que você escreveu, ou para várias, pede um sim. Só diga enviado quando vier em enviadas.',
    'parameters':{'type':'OBJECT','properties':{
        'acao':{'type':'STRING','enum':['verificar','ler','proxima','mais_antigas','conversas','procurar','ouvir','responder','escrever','enviar_rascunhos','descartar','marcar_lida','arquivar','apagar','avisar'],'description':'conversas: lista todas, com novas ou não. mais_antigas: sobe na conversa aberta. procurar: uma palavra em todas as conversas e e-mails, ou só em qual. ouvir: o áudio ou a foto da conversa. escrever: mensagem nova. avisar: como contar que chegou (em texto: voz, tela ou não).'},
        'fonte':{'type':'STRING','description':'zap, email, painel, instagram, messenger, telegram, discord, x, linkedin ou tiktok. Vazio: todas.'},
        'qual':{'type':'STRING','description':'Número da fila, nome da pessoa ou grupo, e-mail ou telefone. Vazio: a última lida. Em apagar e marcar_lida aceita "todos" ou "automaticos" (propagandas).'},
        'texto':{'type':'STRING','description':'O que dizer, no jeito da pessoa. Em procurar, a palavra.'},
        'respostas':{'type':'ARRAY','items':{'type':'STRING'},'description':'Várias de uma vez: "1 | texto", "3 | texto".'},
        'assunto':{'type':'STRING'},
        'anexos':{'type':'ARRAY','items':{'type':'STRING'},'description':'Arquivos, pelo caminho ou nome.'},
        'quantidade':{'type':'INTEGER','description':'Quantas mensagens ou conversas, até 500.'},
    },'required':['acao']},'handler':mensagens}
