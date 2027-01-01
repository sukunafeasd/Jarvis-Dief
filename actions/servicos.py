"""Servicos que a pessoa ligou."""
import json


def servicos(parameters,player=None,**_):
    from core.central import servicos as run
    return json.dumps(run(parameters,player),ensure_ascii=False,default=str)


TOOL={'name':'servicos','description':'Serviços que a pessoa ligou.',
    'parameters':{'type':'OBJECT','properties':{
        'servico':{'type':'STRING','description':'Um dos ligados.'},'acao':{'type':'STRING'},
        **{key:{'type':'STRING'} for key in ('busca','titulo','texto','nome','quando','ligar','repo','arquivo','link')}},'required':['servico','acao']},'handler':servicos}
