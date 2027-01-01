"""Navegador proprio e invisivel, com as contas que a pessoa ligou."""
import json


def navegar(parameters,player=None,**_):
    from core.central import navegar as run
    return json.dumps(run(parameters,player),ensure_ascii=False,default=str)


TOOL={'name':'navegar','description':'SEU navegador, invisível e já logado nas contas que a pessoa ligou (Instagram, Facebook, X, LinkedIn, Mercado Livre, Amazon, iFood, Netflix, Google...). Use para ver e fazer coisas DENTRO de um site sem mexer na tela: "meu pedido do Mercado Livre chegou?", "procura esse produto na Amazon", "quem me mandou solicitação no LinkedIn". Cada resposta traz o texto e os itens numerados da página; clique e escreva pelo número. A pessoa não vê essas páginas: "abre o site X" para ela é programas, e o site do Painel Dief é painel. Conversas de qualquer rede, WhatsApp e e-mail são com mensagens.',
    'parameters':{'type':'OBJECT','properties':{
        'acao':{'type':'STRING','enum':['abrir','ler','clicar','escrever','tecla','rolar','voltar','mostrar'],'description':'mostrar: abre a página atual no navegador da pessoa.'},
        'onde':{'type':'STRING','description':'abrir: site, endereço ou lugar conhecido ("mensagens do Instagram", "pedidos do Mercado Livre", "notificações do X") ou o que pesquisar.'},
        'item':{'type':'STRING','description':'Número ou nome do item da última leitura.'},
        'texto':{'type':'STRING','description':'escrever: o texto. tecla: enter, esc, tab, baixo.'},
        'enter':{'type':'BOOLEAN','description':'escrever: aperta Enter no fim.'},
        'inteiro':{'type':'BOOLEAN','description':'ler: a página toda.'}},'required':['acao']},'handler':navegar}
