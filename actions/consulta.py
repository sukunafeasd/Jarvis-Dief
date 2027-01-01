"""Consultas rapidas do dia a dia no Brasil."""
import json


def consulta(parameters,player=None,**_):
    from core.central import consulta as run
    return json.dumps(run(parameters,player),ensure_ascii=False,default=str)


TOOL={'name':'consulta','description':'Dados certos e na hora, sem pesquisar na web: dólar, euro, bitcoin e conversão; jogos, placar ao vivo e tabela de futebol; feriados; CEP; CNPJ; tabela FIPE; Selic e CDI; loterias; DDD; banco.',
    'parameters':{'type':'OBJECT','properties':{
        'assunto':{'type':'STRING','enum':['dinheiro','futebol','feriados','cep','cnpj','fipe','juros','loteria','ddd','banco']},
        'busca':{'type':'STRING','description':'dinheiro: "150 dólares", "bitcoin", "500 reais em euro". futebol: time, campeonato ou "tabela do brasileirão". fipe: marca, modelo e ano. Nos outros, o número ou o nome.'}},'required':['assunto']},'handler':consulta}
