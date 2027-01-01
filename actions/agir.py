"""As maos: mouse e teclado em qualquer janela, por numero ou pelo texto que aparece."""
import json


def agir(parameters,player=None,**_):
    from core.maos import comando
    return json.dumps(comando(parameters,player),ensure_ascii=False)


TOOL={'name':'agir','description':'Suas mãos no computador: clica, digita, aperta teclas, rola e arrasta em QUALQUER janela, site ou ícone, dentro ou fora do modo Astral. O alvo é o número dado por olhar ou o texto que aparece ("Baixar", "Lixeira"). Devolve o que mudou na tela depois da ação.',
    'parameters':{'type':'OBJECT','properties':{
        'acao':{'type':'STRING','enum':['clicar','duplo_clique','clique_direito','escrever','tecla','rolar','arrastar','passar_mouse','esperar']},
        'alvo':{'type':'STRING','description':'Número do último olhar, ou o texto do botão, ícone, campo ou link. Também "x,y" de 0 a 1.'},
        'texto':{'type':'STRING','description':'escrever: o que digitar no alvo. tecla: "enter", "ctrl+c", "alt+tab", "win+d". rolar: "baixo 5" ou "cima 3". esperar: segundos ou o texto que deve aparecer.'},
        'destino':{'type':'STRING','description':'arrastar: onde soltar (número, texto ou "x,y").'},
        'enter':{'type':'BOOLEAN','description':'escrever: apertar Enter no fim.'}},'required':['acao']},'handler':agir}
