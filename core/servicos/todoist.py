"""Todoist: ver, criar, concluir e apagar tarefas."""
from core.servicos import chave,pedir

API='https://api.todoist.com/api/v1'


def _ir(method,path,body=None,token=None,**params):return pedir(method,API+path,{'Authorization':'Bearer '+(token or chave('todoist')['token'])},body,params)


def testar(dados):user=_ir('GET','/user',token=dados['token']);return user.get('full_name') or user.get('email') or 'Todoist'


def _linhas(data):return data.get('results',[]) if isinstance(data,dict) else data
def _forma(item):return {'id':item['id'],'tarefa':item['content'],'quando':(item.get('due') or {}).get('string') or (item.get('due') or {}).get('date'),'prioridade':{4:'urgente',3:'alta',2:'média'}.get(item.get('priority'))}


def tarefas(p):
    query=str(p.get('filtro') or '').strip();data=_ir('GET','/tasks/filter',query=query,lang='pt',limit=50) if query else _ir('GET','/tasks',limit=50);return [{key:value for key,value in _forma(item).items() if value} for item in _linhas(data)]


def criar(p):
    item=_ir('POST','/tasks',{'content':p['tarefa'],**({'due_string':p['quando'],'due_lang':'pt'} if p.get('quando') else {}),**({'description':p['texto']} if p.get('texto') else {}),**({'priority':4} if str(p.get('prioridade','')).lower() in ('urgente','alta') else {})});return _forma(item)


def _achar(p):
    from core.poder import plain
    wanted=plain(p.get('tarefa') or p.get('id'));rows=_linhas(_ir('GET','/tasks',limit=200));found=[item for item in rows if item['id']==p.get('id') or plain(item['content'])==wanted] or [item for item in rows if wanted and wanted in plain(item['content'])]
    if not found:raise ValueError('Não achei essa tarefa no Todoist.')
    if len(found)>1:raise ValueError('Há mais de uma parecida: '+'; '.join(item['content'] for item in found[:5])+'. Pergunte qual.')
    return found[0]


def concluir(p):item=_achar(p);_ir('POST',f"/tasks/{item['id']}/close");return {'concluida':item['content'],'saiu_da_lista':item['id'] not in [row['id'] for row in _linhas(_ir('GET','/tasks',limit=200))]}
def apagar(p):item=_achar(p);_ir('DELETE',f"/tasks/{item['id']}");return {'apagada':item['content']}


ACOES={'tarefas':(tarefas,'filtro? ("hoje", "atrasadas")',False),'criar':(criar,'tarefa, quando? ("amanhã às 9"), texto?, prioridade?',True),'concluir':(concluir,'tarefa',True),'apagar':(apagar,'tarefa',True)}
