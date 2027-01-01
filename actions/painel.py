"""Tudo sobre o Painel Dief: site, EXE, conta, mascote, loja, jogos e avisos."""
import json


def painel(parameters,player=None,**_):
    from core.painel_info import comando
    return json.dumps(comando(parameters,player),ensure_ascii=False)


TOOL={'name':'painel','description':'Painel Dief, o site e o EXE da pessoa: dados AO VIVO da conta dela e tudo o que o Painel tem. Use para "qual o nome do meu mascote", "como ele está", "quantas moedas eu tenho", "tem aviso no site", "quem está online", "o que tem na loja", "como funciona o cofre", "qual a versão do EXE", "abre a loja do site", "chama meu mascote". Nunca responda de cabeça sobre conta ou mascote: consulte.',
    'parameters':{'type':'OBJECT','properties':{
        'acao':{'type':'STRING','enum':['conta','mascote','chamar_mascote','missoes','avisos','hoje','jogos','exe','loja','explicar','abrir'],'description':'conta: perfil, nível, moedas. mascote: nome, forma, humor, roupa, onde está. chamar_mascote: o mascote dela aparece em 3D na sua tela. hoje: quem está online e o chat geral. loja: procura itens e preços. explicar: como algo do site ou do EXE funciona. abrir: abre uma página do SITE no navegador. "Configurações do painel" ou "suas configurações" são as do Jarvis: use eu, não esta.'},
        'assunto':{'type':'STRING','description':'loja: nome, tipo ou preço ("temas até 600"). explicar: o tema da dúvida ("cofre", "overlay do EXE", "como ganhar moedas", "Nox"). abrir: a página ("loja", "mascote", "suporte"). chamar_mascote: o que ele faz ("dança", "acena").'},
    },'required':['acao']},'handler':painel}
