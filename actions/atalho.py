"""Atalhos de voz criados pela pessoa."""
import json


def atalho(parameters,player=None,**_):
    from core.atalhos_voz import comando
    return json.dumps(comando(parameters),ensure_ascii=False)


TOOL={'name':'atalho','description':'Atalhos de voz da pessoa: um nome que dispara vários passos. Use quando ela disser "quando eu falar X, faça Y", "cria um atalho", "quais atalhos eu tenho" ou "apaga o atalho X".',
    'parameters':{'type':'OBJECT','properties':{'acao':{'type':'STRING','enum':['criar','listar','apagar','executar']},'frase':{'type':'STRING','description':'O nome que a pessoa vai falar.'},'passos':{'type':'STRING','description':'criar: tudo o que deve acontecer, na ordem, com os detalhes que ela deu.'}},'required':['acao']},'handler':atalho}
