"""Marcacoes desenhadas por cima do Windows."""
import json


def marcar(parameters,player=None,**_):
    from core.marcas import comando
    return json.dumps(comando(parameters,player),ensure_ascii=False)


TOOL={'name':'marcar','description':'Desenha por cima da tela do computador para MOSTRAR algo: onde clicar, um botão, um texto. Não clica. Olha sozinho: chame direto.',
    'parameters':{'type':'OBJECT','properties':{
        'alvo':{'type':'STRING','description':'Número do último olhar, texto que aparece na tela, ou "x,y" ou "x,y,largura,altura" de 0 a 1. Vários separados por ;'},
        'para':{'type':'STRING','description':'O que o lugar faz: "tocar essa música".'},
        'forma':{'type':'STRING','enum':['contorno','circulo','seta','sublinhado','foco','numero','limpar'],'description':'limpar apaga as marcações.'},
        'legenda':{'type':'STRING','description':'Texto curto ao lado da marca.'},'cor':{'type':'STRING'},
        'segundos':{'type':'INTEGER','description':'Quanto tempo fica; 0 deixa até limpar.'}},'required':['forma']},'handler':marcar}
