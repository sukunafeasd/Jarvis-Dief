"""Lembretes locais: um registro proprio, dois meios de avisar, um so aviso.

Com o Jarvis aberto, o proprio painel avisa. Fechado, o Agendador do Windows
chama 'DIEF JARVIS.exe --reminder <id>', cujo endereco nao muda entre versoes.
Quem chegar primeiro marca o lembrete como entregue; o outro nao repete.
"""
from datetime import datetime,timedelta
import json
import os
from pathlib import Path
import re
import subprocess
import threading
import uuid

from core.local_data import ROOT,atomic_write

STORE=ROOT/'reminders.json'
LOCK=threading.RLock()
GRACE=timedelta(days=30)


def _folder():return STORE.parent/'reminders'


def load():
    try:value=json.loads(STORE.read_text(encoding='utf-8'))
    except (OSError,ValueError):return []
    items=value.get('items') if isinstance(value,dict) else None
    return [item for item in items if isinstance(item,dict) and re.fullmatch(r'[a-f0-9]{12}',str(item.get('id',''))) and _moment(item)] if isinstance(items,list) else []


def _moment(item):
    try:return datetime.fromisoformat(item['at'])
    except (KeyError,ValueError,TypeError):return None


def _save(items):atomic_write(STORE,json.dumps({'schema':1,'items':items},ensure_ascii=False,indent=1).encode('utf-8'))


def describe(moment,now=None):
    """'hoje às 9h', 'amanhã às 14h30', 'segunda, 4 de janeiro, às 10h'."""
    now=now or datetime.now();days=(moment.date()-now.date()).days
    clock=f'{moment.hour}h'+(f'{moment.minute:02d}' if moment.minute else '')
    names=('segunda','terça','quarta','quinta','sexta','sábado','domingo')
    months=('janeiro','fevereiro','março','abril','maio','junho','julho','agosto','setembro','outubro','novembro','dezembro')
    day='hoje' if days==0 else 'amanhã' if days==1 else f'{names[moment.weekday()]}, {moment.day} de {months[moment.month-1]}'+(f' de {moment.year}' if moment.year!=now.year else '')+','
    return f'{day} às {clock}'


def create(message,moment,now=None,schedule=True):
    message=' '.join(str(message).split())[:200];now=now or datetime.now()
    if not message:raise ValueError('Diga do que devo lembrar.')
    if moment<=now:raise ValueError('Esse horário já passou. Não posso criar um lembrete no passado.')
    with LOCK:
        items=load()
        for item in items:
            if item['state']=='pending' and _moment(item)==moment and item['message'].casefold()==message.casefold():return {**item,'duplicate':True}
        item={'id':uuid.uuid4().hex[:12],'message':message,'at':moment.isoformat(timespec='minutes'),'state':'pending','created':now.isoformat(timespec='seconds')}
        items.append(item);_save(items)
    item['scheduled']=bool(schedule and _schedule(item))
    return item


def upcoming(now=None):
    return sorted((item for item in load() if item['state']=='pending'),key=lambda item:item['at'])


def cancel(identifier):
    with LOCK:
        items=load();found=next((item for item in items if item['id']==identifier and item['state']=='pending'),None)
        if not found:return None
        found['state']='cancelled';_save(items)
    _unschedule(identifier)
    return found


def snooze(identifier,minutes=10,now=None):
    with LOCK:
        items=load();found=next((item for item in items if item['id']==identifier),None)
        if not found:return None
        found['state']='done';_save(items)
    return create(found['message'],(now or datetime.now()).replace(second=0,microsecond=0)+timedelta(minutes=max(1,int(minutes))))


def due(now=None):
    """Vencidos ainda nao entregues, inclusive os que venceram com tudo fechado."""
    now=now or datetime.now()
    return [item for item in upcoming() if now-GRACE<=_moment(item)<=now]


def claim(identifier):
    """True para um unico processo; o marcador exclusivo impede aviso duplicado."""
    folder=_folder();folder.mkdir(parents=True,exist_ok=True)
    try:os.close(os.open(folder/(identifier+'.fired'),os.O_CREAT|os.O_EXCL|os.O_WRONLY))
    except FileExistsError:return False
    with LOCK:
        items=load();found=next((item for item in items if item['id']==identifier),None)
        if not found or found['state']!='pending':return False
        found['state']='done';found['delivered']=datetime.now().isoformat(timespec='seconds')
        # Historico curto: o registro guarda o necessario, nao um diario.
        finished=[item for item in items if item['state']!='pending'][-60:]
        _save([item for item in items if item['state']=='pending' or item in finished])
    _unschedule(identifier)
    for path in folder.glob('*.fired'):
        try:
            if datetime.now().timestamp()-path.stat().st_mtime>86400*2:path.unlink()
        except OSError:continue
    return found


# -- Windows --------------------------------------------------------------
def _task(identifier):return 'DIEF JARVIS\\Lembrete '+identifier


def _launcher():
    managed=os.environ.get('DIEF_MANAGED_ROOT')
    path=Path(managed)/'DIEF JARVIS.exe' if managed else None
    return path if path and path.is_file() else None


def _schedule(item):
    launcher=_launcher()
    if os.name!='nt' or launcher is None:return False
    from xml.sax.saxutils import escape
    xml=f'''<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
<RegistrationInfo><Description>Lembrete criado no DIEF JARVIS</Description></RegistrationInfo>
<Triggers><TimeTrigger><StartBoundary>{item['at']}:00</StartBoundary><EndBoundary>{(_moment(item)+timedelta(days=7)).isoformat(timespec='seconds')}</EndBoundary><Enabled>true</Enabled></TimeTrigger></Triggers>
<Principals><Principal id="Author"><LogonType>InteractiveToken</LogonType><RunLevel>LeastPrivilege</RunLevel></Principal></Principals>
<Settings><MultipleInstancesPolicy>Parallel</MultipleInstancesPolicy><DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries><StopIfGoingOnBatteries>false</StopIfGoingOnBatteries><StartWhenAvailable>true</StartWhenAvailable><ExecutionTimeLimit>PT1H</ExecutionTimeLimit><DeleteExpiredTaskAfter>PT0S</DeleteExpiredTaskAfter><Enabled>true</Enabled></Settings>
<Actions Context="Author"><Exec><Command>{escape(str(launcher))}</Command><Arguments>{escape(subprocess.list2cmdline(['--root',str(launcher.parent),'--reminder',item['id']]))}</Arguments></Exec></Actions>
</Task>'''
    folder=_folder();folder.mkdir(parents=True,exist_ok=True);path=folder/(item['id']+'.xml')
    try:
        path.write_text(xml,encoding='utf-16')
        result=subprocess.run(['schtasks.exe','/Create','/TN',_task(item['id']),'/XML',str(path),'/F'],capture_output=True,timeout=20,
            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        return result.returncode==0
    except (OSError,subprocess.SubprocessError):return False
    finally:path.unlink(missing_ok=True)


def _unschedule(identifier):
    if os.name!='nt' or _launcher() is None:return
    try:subprocess.run(['schtasks.exe','/Delete','/TN',_task(identifier),'/F'],capture_output=True,timeout=20,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    except (OSError,subprocess.SubprocessError):pass
