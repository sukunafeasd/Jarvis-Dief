"""Ciclo unico de uma tarefa local, separado de quem a pediu.

    entrada (texto, voz, interface)  ->  TaskRequest
    TaskService.submit               ->  valida operacao, escopo e repeticao
    aprovacao na tela, se exigida    ->  nunca vem da propria entrada
    execucao                         ->  etapas reais, cancelavel
    eventos                          ->  quem mostra o estado apenas escuta

Uma origem remota autorizada entraria como outro TaskRequest. Ela nao existe
nesta versao: 'remote' e reconhecida e recusada. Ver docs/CONTRATOS-TAREFAS.md.
"""
from __future__ import annotations
from dataclasses import dataclass,field,asdict
from datetime import datetime,timezone
import json
from pathlib import Path
import re
import threading
import uuid
from typing import Callable

SCHEMA=1
STATES=('proposed','awaiting_approval','running','succeeded','failed','cancelled','uncertain','interrupted')
FINAL=('succeeded','failed','cancelled','uncertain','interrupted')
LOCAL_ORIGINS=('text','voice','interface')
KNOWN_ORIGINS=(*LOCAL_ORIGINS,'remote')
MAX_HISTORY=200


class TaskRefused(ValueError):
    """Recusa com codigo estavel; o texto pode ser mostrado a pessoa."""
    def __init__(self,code,message):super().__init__(message);self.code=code


@dataclass(frozen=True)
class Operation:
    """Uma acao registrada. Nao existe operacao generica de shell ou script."""
    name:str
    title:str
    run:Callable
    parameters:dict=field(default_factory=dict)
    scope:str='local'
    approval:str='none'          # none | screen
    reversible:bool=False
    undo:Callable|None=None
    remote_candidate:bool=False  # poderia ser oferecida a uma origem remota no futuro

    def clean(self,values):
        """So os parametros declarados, no tipo e tamanho declarados."""
        values=dict(values or {});unknown=set(values)-set(self.parameters)
        if unknown:raise TaskRefused('invalid_parameters','Campos desconhecidos: '+', '.join(sorted(unknown)))
        result={}
        for name,rule in self.parameters.items():
            value=values.get(name)
            if value in (None,''):
                if rule.get('required'):raise TaskRefused('invalid_parameters','Informe '+rule.get('label',name)+'.')
                continue
            if not isinstance(value,rule.get('type',str)) or isinstance(value,bool) and rule.get('type',str) is not bool:
                raise TaskRefused('invalid_parameters','Valor inválido em '+rule.get('label',name)+'.')
            if isinstance(value,str):
                value=value.strip()
                if len(value)>rule.get('max',500):raise TaskRefused('invalid_parameters',rule.get('label',name).capitalize()+' muito longo.')
            result[name]=value
        return result


@dataclass(frozen=True)
class TaskRequest:
    operation:str
    parameters:dict=field(default_factory=dict)
    origin:str='interface'
    idempotency_key:str=''


@dataclass
class Task:
    id:str
    operation:str
    title:str
    origin:str
    parameters:dict
    state:str='proposed'
    steps:list=field(default_factory=list)
    result:dict=field(default_factory=dict)
    error:dict|None=None
    reversible:bool=False
    undone:bool=False
    idempotency_key:str=''
    created:str=''
    updated:str=''
    schema:int=SCHEMA


class TaskContext:
    """O que a execucao pode fazer: informar etapas e respeitar cancelamento."""
    def __init__(self,service,task,cancelled):self._service=service;self.task_id=task;self._cancelled=cancelled
    @property
    def cancelled(self):return self._cancelled.is_set()
    def step(self,text):
        if self.cancelled:raise InterruptedError('Tarefa cancelada.')
        self._service._step(self.task_id,str(text)[:200])


def now():return datetime.now(timezone.utc).isoformat(timespec='seconds')


class TaskService:
    def __init__(self,store=None,ask=None):
        """ask(tarefa, responder) pede aprovacao na tela; sem ele, nada que exige roda."""
        self.store=Path(store) if store else None;self.ask=ask
        self._operations={};self._tasks={};self._cancel={};self._listeners=[]
        self._lock=threading.RLock();self._load()

    # -- registro ---------------------------------------------------------
    def register(self,operation):
        if not re.fullmatch(r'[a-z][a-z0-9_]{2,40}',operation.name):raise ValueError('Nome de operação inválido.')
        if operation.reversible!=bool(operation.undo):raise ValueError('Uma operação reversível precisa declarar como desfazer.')
        self._operations[operation.name]=operation

    def operations(self,remote_candidates=False):
        return [{'name':o.name,'title':o.title,'scope':o.scope,'approval':o.approval,'reversible':o.reversible,'remote_candidate':o.remote_candidate,
            'parameters':{k:{'type':v.get('type',str).__name__,'required':bool(v.get('required')),'max':v.get('max')} for k,v in o.parameters.items()}}
            for o in self._operations.values() if o.remote_candidate or not remote_candidates]

    def subscribe(self,listener):
        """listener(tarefa) recebe uma copia a cada mudanca de estado ou etapa."""
        self._listeners.append(listener)
        return lambda:self._listeners.remove(listener) if listener in self._listeners else None

    # -- ciclo ------------------------------------------------------------
    def submit(self,request):
        if request.origin not in KNOWN_ORIGINS:raise TaskRefused('unknown_origin','Origem desconhecida.')
        if request.origin not in LOCAL_ORIGINS:raise TaskRefused('origin_not_enabled','Pedidos remotos não estão habilitados nesta versão.')
        operation=self._operations.get(request.operation)
        if operation is None:raise TaskRefused('unknown_operation','Operação não registrada.')
        parameters=operation.clean(request.parameters)
        with self._lock:
            if request.idempotency_key:
                for task in self._tasks.values():
                    if task.idempotency_key==request.idempotency_key and task.operation==operation.name:return self._copy(task)
            task=Task(uuid.uuid4().hex,operation.name,operation.title,request.origin,parameters,reversible=operation.reversible,
                idempotency_key=request.idempotency_key[:120],created=now(),updated=now())
            self._tasks[task.id]=task;self._cancel[task.id]=threading.Event()
        self._changed(task)
        if operation.approval=='screen':
            if self.ask is None:return self._finish(task.id,'failed',error={'code':'approval_unavailable','message':'A confirmação na tela não está disponível. Nada foi executado.'})
            self._set(task.id,'awaiting_approval')
            answered=threading.Event()
            def answer(accepted):
                if answered.is_set():return
                answered.set()
                if self.get(task.id)['state']!='awaiting_approval':return
                if accepted:self._start(task.id)
                else:self._finish(task.id,'cancelled',error={'code':'denied','message':'Você não autorizou. Nada foi executado.'})
            try:self.ask(self.get(task.id),answer)
            except Exception:self._finish(task.id,'failed',error={'code':'approval_unavailable','message':'A confirmação não pôde ser exibida. Nada foi executado.'})
        else:self._start(task.id)
        return self.get(task.id)

    def _start(self,identifier):
        with self._lock:
            task=self._tasks[identifier]
            if task.state in FINAL or task.state=='running':return
        self._set(identifier,'running')
        threading.Thread(target=self._work,args=(identifier,),daemon=True,name='LocalTask').start()

    def _work(self,identifier):
        task=self._tasks[identifier];operation=self._operations[task.operation];cancelled=self._cancel[identifier]
        try:value=operation.run(TaskContext(self,identifier,cancelled),**task.parameters)
        except InterruptedError:self._finish(identifier,'cancelled',error={'code':'cancelled','message':'Cancelada antes de concluir.'})
        except TaskRefused as error:self._finish(identifier,'failed',error={'code':error.code,'message':str(error)})
        except Exception as error:
            # A mensagem tecnica pode ter dados pessoais; so o tipo fica gravado.
            self._finish(identifier,'failed',error={'code':type(error).__name__,'message':str(error)[:240] if isinstance(error,ValueError) else 'A etapa não foi concluída.'})
        else:
            value=dict(value or {})
            # Sucesso exige que a execucao diga como confirmou o resultado.
            verified=bool(value.get('verified'))
            self._finish(identifier,'succeeded' if verified else 'uncertain',result=value,
                error=None if verified else {'code':'unverified','message':'O comando terminou, mas o resultado não foi confirmado.'})

    def cancel(self,identifier):
        with self._lock:
            task=self._tasks.get(identifier)
            if task is None or task.state in FINAL:return False
            self._cancel.setdefault(identifier,threading.Event()).set()
            waiting=task.state in ('proposed','awaiting_approval')
        if waiting:self._finish(identifier,'cancelled',error={'code':'cancelled','message':'Cancelada. Nada foi executado.'})
        return True

    def undo(self,identifier):
        with self._lock:
            task=self._tasks.get(identifier)
            if task is None or task.state!='succeeded' or not task.reversible or task.undone:raise TaskRefused('not_reversible','Esta tarefa não pode ser desfeita.')
            operation=self._operations[task.operation]
        operation.undo(dict(task.result))
        with self._lock:task.undone=True;task.updated=now()
        self._changed(task);return self._copy(task)

    # -- consulta ---------------------------------------------------------
    def get(self,identifier):
        with self._lock:
            task=self._tasks.get(identifier)
            return self._copy(task) if task else None

    def recent(self,limit=20):
        with self._lock:return [self._copy(task) for task in list(self._tasks.values())[-limit:][::-1]]

    def wait(self,identifier,timeout=10):
        import time
        deadline=time.monotonic()+timeout
        while time.monotonic()<deadline:
            task=self.get(identifier)
            if task and task['state'] in FINAL:return task
            time.sleep(.01)
        return self.get(identifier)

    def clear_history(self):
        with self._lock:
            for key in [k for k,t in self._tasks.items() if t.state in FINAL]:del self._tasks[key];self._cancel.pop(key,None)
            self._save()

    # -- interno ----------------------------------------------------------
    @staticmethod
    def _copy(task):return json.loads(json.dumps(asdict(task)))

    def _set(self,identifier,state):
        with self._lock:task=self._tasks[identifier];task.state=state;task.updated=now()
        self._changed(task)

    def _step(self,identifier,text):
        with self._lock:task=self._tasks[identifier];task.steps.append({'text':text,'at':now()});task.steps=task.steps[-40:];task.updated=now()
        self._changed(task)

    def _finish(self,identifier,state,result=None,error=None):
        with self._lock:
            task=self._tasks[identifier]
            if task.state in FINAL:return self._copy(task)
            task.state=state;task.result=result or {};task.error=error;task.updated=now()
        self._changed(task);return self.get(identifier)

    def _changed(self,task):
        with self._lock:snapshot=self._copy(task);self._save()
        for listener in list(self._listeners):
            try:listener(snapshot)
            except Exception:continue

    def _save(self):
        if not self.store:return
        from core.local_data import atomic_write
        items=[self._copy(task) for task in list(self._tasks.values())[-MAX_HISTORY:]]
        try:atomic_write(self.store,json.dumps({'schema':SCHEMA,'tasks':items},ensure_ascii=False).encode('utf-8'))
        except OSError:pass

    def _load(self):
        if not self.store:return
        try:value=json.loads(self.store.read_text(encoding='utf-8'));items=value['tasks'] if value.get('schema')==SCHEMA else []
        except (OSError,ValueError,KeyError,AttributeError):return
        names=set(Task.__dataclass_fields__)
        for item in items:
            if not isinstance(item,dict) or not item.get('id') or item.get('state') not in STATES:continue
            task=Task(**{key:value for key,value in item.items() if key in names})
            if task.state not in FINAL:
                # O processo parou no meio: nunca repetir sozinho uma acao.
                task.state='interrupted';task.error={'code':'interrupted','message':'O Jarvis fechou durante esta tarefa. Confira antes de repetir.'}
            self._tasks[task.id]=task
