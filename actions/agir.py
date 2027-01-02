"""As maos: mouse e teclado em qualquer janela, por numero ou pelo texto que aparece."""
import json


def agir(parameters,player=None,**_):
    from core.maos import comando
    return json.dumps(comando(parameters,player),ensure_ascii=False)


TOOL={'name':'agir','description':'Suas mãos: clica, digita, aperta teclas, rola e arrasta em QUALQUER janela, site ou ícone. Olha a tela sozinho: se a pessoa citou o alvo, chame direto, sem olhar antes. Com `para`, acha o controle que faz aquilo. Devolve o que mudou.',
    'parameters':{'type':'OBJECT','properties':{
        'acao':{'type':'STRING','enum':['clicar','duplo_clique','clique_direito','escrever','tecla','rolar','arrastar','passar_mouse','esperar']},
        'alvo':{'type':'STRING','description':'Número do último olhar, o texto do item, ou "x,y" de 0 a 1.'},
        'para':{'type':'STRING','description':'O que deve acontecer: "tocar essa música", "apagar esse arquivo".'},
        'texto':{'type':'STRING','description':'escrever: o que digitar. tecla: "enter", "ctrl+c", "alt+tab". rolar: "baixo 5". esperar: segundos ou o texto que deve aparecer.'},
        'destino':{'type':'STRING','description':'arrastar: onde soltar.'},
        'enter':{'type':'BOOLEAN','description':'escrever: apertar Enter no fim.'}},'required':['acao']},'handler':agir}
