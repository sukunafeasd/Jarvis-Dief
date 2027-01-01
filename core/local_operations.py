"""Operacoes locais registradas no TaskService e o texto que as aciona."""
from datetime import datetime
import json
import threading
import time

from core.local_data import ROOT
from core.local_tasks import Operation,TaskRequest,TaskRefused,TaskService

_service=None
_lock=threading.Lock()


def _ask(ui):
    """Aprovacao so na tela do Jarvis; quem pediu nao consegue responder por ela."""
    from core import confirm
    def ask(task,answer):
        # confirm chama 'run' apenas se a pessoa clicar em confirmar.
        result=confirm.request('task:'+task['id'],task['title'],' · '.join(str(v) for v in task['parameters'].values())[:200],lambda:'Autorizado.',on_resolve=answer)
        if not result.startswith('[CONFIRMATION_PENDING]'):raise RuntimeError(result)
    return ask


def service(ui=None):
    global _service
    with _lock:
        if _service is None:_service=TaskService(ROOT/'local_tasks.json')
        # Atividade pode consultar o historico antes de o painel existir por completo.
        if ui is not None and not _service.operations():_service.ask=_ask(ui);register(_service,ui)
        return _service


def _interface(ui,action,value='',setting=''):
    result=ui.control_interface(action,value,setting)
    if not result.get('ok'):raise ValueError(result.get('error','A interface não confirmou a ação.'))
    return result


def register(tasks,ui):
    def pin_note(context,text):
        context.step('Preparando a nota')
        context.step('Fixando no painel')
        result=_interface(ui,'pin_note',text)
        context.step('Conferindo na tela')
        shown=any(item.get('kind')=='note' for item in result.get('screen',{}).get('pinned_previews',[]))
        return {'verified':shown,'previous':result.get('previous'),'message':'Nota fixada no painel.'}
    def undo_note(result):
        _interface(ui,'pin_note',result['previous']) if result.get('previous') else _interface(ui,'unpin','note')
    tasks.register(Operation('pin_note','Fixar uma nota',pin_note,{'text':{'required':True,'label':'o texto da nota','max':500}},reversible=True,undo=undo_note,remote_candidate=True))

    def create_task(context,title):
        from actions.organizer import organizer_action
        context.step('Salvando a tarefa')
        before={item['id'] for item in json.loads(organizer_action({'domain':'tasks','action':'list','limit':100}))['data']['items']}
        value=json.loads(organizer_action({'domain':'tasks','action':'create','title':title},player=ui))
        if not value.get('ok'):raise ValueError(value.get('error','A tarefa não foi salva.'))
        created=[item for item in value['data']['items'] if item['id'] not in before and item['title']==title[:250]]
        return {'verified':bool(created),'id':created[0]['id'] if created else None,'message':'Tarefa criada: '+title+'.'}
    def undo_task(result):
        from actions.organizer import organizer_action
        value=json.loads(organizer_action({'domain':'tasks','action':'delete','id':result['id']}))
        if not value.get('ok'):raise ValueError('A tarefa já não existe.')
    tasks.register(Operation('create_task','Criar tarefa',create_task,{'title':{'required':True,'label':'o título','max':250}},reversible=True,undo=undo_task,remote_candidate=True))

    def create_event(context,title,date):
        from core import reminders
        context.step('Conferindo data e horário')
        item=reminders.create(title,datetime.fromisoformat(date))
        context.step('Confirmando o registro')
        return {'verified':any(entry['id']==item['id'] for entry in reminders.upcoming()),'id':item['id'],
            'message':('Esse lembrete já existia: ' if item.get('duplicate') else 'Lembrete criado: ')+item['message']+', '+reminders.describe(datetime.fromisoformat(item['at']))+'.'}
    def undo_event(result):
        from core import reminders
        if not reminders.cancel(result['id']):raise ValueError('Esse lembrete já não está pendente.')
    tasks.register(Operation('create_event','Criar lembrete',create_event,{'title':{'required':True,'label':'o lembrete','max':200},'date':{'required':True,'label':'a data','max':40}},reversible=True,undo=undo_event,remote_candidate=True))

    def open_app(context,name):
        from actions.open_app import open_app as launch
        context.step('Abrindo '+name)
        raw=launch({'app_name':name},player=None)
        try:value=json.loads(raw)
        except ValueError:value={'ok':raw.startswith('Aberto'),'note':raw}
        if value.get('ok'):return {'verified':bool(value.get('windows')) or raw.startswith('Aberto'),'message':name+' aberto.'}
        if value.get('launch_requested'):return {'verified':False,'message':'Pedi a abertura de '+name+', mas a janela não apareceu.'}
        raise ValueError('Não encontrei '+name+' neste computador.')
    tasks.register(Operation('open_app','Abrir aplicativo',open_app,{'name':{'required':True,'label':'o aplicativo','max':60}},scope='aplicativos'))


def run_text(ui,text,origin='text'):
    """Resposta para mostrar, ou None quando a frase nao e um comando local."""
    from core.local_commands import parse
    parsed=parse(text)
    if parsed is None:return None
    name,values=parsed
    if name=='unclear':return values['message']
    if name=='clock':
        now=datetime.now();return f'São {now.hour}h{now.minute:02d} de {now.day:02d}/{now.month:02d}/{now.year}.'
    if name=='open_settings':ui.open_settings(values['page']);return 'Configurações abertas.'
    if name=='system_status':
        from actions.system_monitor import get_system_status
        value=get_system_status();ui.show_manifestation({'kind':'system','title':'SISTEMA','source':'Telemetria deste computador',**value})
        return 'Estado do computador na tela.'
    if name in ('list_tasks','list_events'):
        from actions.organizer import organizer_action
        value=json.loads(organizer_action({'domain':'tasks' if name=='list_tasks' else 'calendar','action':'list'},player=ui))
        count=value.get('data',{}).get('count',0)
        return (f'Você tem {count} '+('tarefa' if count==1 else 'tarefas') if name=='list_tasks' else f'Você tem {count} '+('compromisso' if count==1 else 'compromissos'))+' na lista local.'
    try:
        # A mesma frase repetida em seguida nao executa duas vezes.
        key=f'{name}:{json.dumps(values,sort_keys=True,ensure_ascii=False)}:{int(time.time()//8)}'
        tasks=service(ui);task=tasks.submit(TaskRequest(name,values,origin,key));task=tasks.wait(task['id'],20)
    except TaskRefused as error:return str(error)
    if task['state']=='succeeded':return task['result'].get('message','Concluído.')
    if task['state']=='uncertain':return task['result'].get('message') or task['error']['message']
    if task['state']=='running':return 'Ainda estou trabalhando nisso; o andamento está em Atividade.'
    return (task.get('error') or {}).get('message','Não foi possível concluir.')
