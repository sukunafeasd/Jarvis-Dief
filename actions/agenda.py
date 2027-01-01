"""Agenda: Google, iCloud, links e compromissos daqui, juntos."""
import json


def agenda(parameters,player=None,**_):
    from core import central,agendas
    return json.dumps(central._seguro(lambda:agendas.comando(parameters,player),'google'),ensure_ascii=False,default=str)


TOOL={'name':'agenda','description':'Agenda da pessoa em um lugar só: Google, iCloud, calendários por link e compromissos daqui. "o que eu tenho amanhã", "marca dentista sexta às 15h", "tenho horário livre na terça?", "quando é a prova?". Lembrete com aviso sonoro é reminder; tarefa sem hora é organizer.',
    'parameters':{'type':'OBJECT','properties':{
        'acao':{'type':'STRING','enum':['ver','criar','livre','procurar']},
        'quando':{'type':'STRING','description':'Como a pessoa falou: "amanhã às 15h", "sexta", "esta semana", "dia 20 às 9 e meia".'},
        'titulo':{'type':'STRING','description':'Nome do compromisso, ou o que procurar.'},
        'minutos':{'type':'INTEGER','description':'Duração. Sem dizer, 60.'},
        'onde':{'type':'STRING'},'notas':{'type':'STRING'},
        'agenda':{'type':'STRING','description':'Só se a pessoa escolher: Google, iCloud ou Jarvis.'}},'required':['acao']},'handler':agenda}
