"""PowerShell completo, com administrador quando for preciso."""
import json


def comando(parameters,player=None,**_):
    from core.pc import comando as run
    return json.dumps(run(parameters,player),ensure_ascii=False)


TOOL={'name':'comando','description':'Controle total do Windows por PowerShell: qualquer coisa que as outras ferramentas não façam. Serviços, rede, registro, tarefas agendadas, usuários, energia, limpeza, diagnóstico, automação, scripts longos. Escreva o script você mesmo e leia a saída. admin=true quando exigir administrador: o Windows pede um "Sim" na primeira vez.',
    'parameters':{'type':'OBJECT','properties':{
        'script':{'type':'STRING','description':'Script PowerShell completo.'},
        'admin':{'type':'BOOLEAN'},
        'segundos':{'type':'INTEGER','description':'Tempo máximo, até 600.'},
        'confirmar':{'type':'BOOLEAN','description':'Só depois de a pessoa responder sim a um aviso desta ferramenta.'}},'required':['script']},'handler':comando}
