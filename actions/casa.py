"""Casa inteligente: todos os aparelhos ligados."""
import json


def casa(parameters,player=None,**_):
    from core.central import casa as run
    return json.dumps(run(parameters,player),ensure_ascii=False,default=str)


TOOL={'name':'casa','description':'Casa inteligente: luzes, tomadas, ar, cortinas, TV e sensores. "apaga a luz da sala", "deixa o quarto azul", "tem alguma luz acesa?", "ar em 22". procurar acha aparelhos na rede.',
    'parameters':{'type':'OBJECT','properties':{
        'acao':{'type':'STRING','enum':['ver','ligar','desligar','brilho','cor','temperatura','procurar']},
        'nome':{'type':'STRING','description':'Aparelho, cômodo ou "todas as luzes".'},
        'valor':{'type':'STRING','description':'Brilho de 1 a 100, cor pelo nome ou temperatura.'}},'required':['acao']},'handler':casa}
