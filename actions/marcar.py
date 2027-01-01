"""Marcacoes desenhadas por cima do Windows."""
import json


def marcar(parameters,player=None,**_):
    from core.marcas import comando
    return json.dumps(comando(parameters,player),ensure_ascii=False)


TOOL={'name':'marcar','description':'Desenha por cima do que está na tela do computador para MOSTRAR algo à pessoa: contorno, círculo, seta, sublinhado, foco de luz ou número em botões, ícones, textos e janelas. Não clica. Se você estiver cobrindo a tela, sai da frente sozinho.',
    'parameters':{'type':'OBJECT','properties':{
        'alvo':{'type':'STRING','description':'Número do último olhar, texto que aparece na tela, ou "x,y" ou "x,y,largura,altura" de 0 a 1. Vários separados por ;'},
        'forma':{'type':'STRING','enum':['contorno','circulo','seta','sublinhado','foco','numero','limpar'],'description':'limpar apaga as marcações.'},
        'legenda':{'type':'STRING','description':'Texto curto ao lado da marca.'},'cor':{'type':'STRING'},
        'segundos':{'type':'INTEGER','description':'Quanto tempo fica; 0 deixa até limpar.'}},'required':['forma']},'handler':marcar}
