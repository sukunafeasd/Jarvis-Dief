"""GitHub: avisos, issues, pull requests, repositorios e automacoes."""
from core.servicos import chave,pedir

API='https://api.github.com'


def _ir(method,path,body=None,token=None,**params):return pedir(method,API+path,{'Authorization':'Bearer '+(token or chave('github')['token']),'X-GitHub-Api-Version':'2022-11-28','Accept':'application/vnd.github+json'},body,params)


def testar(dados):return _ir('GET','/user',token=dados['token'])['login']


def _repo(name):
    """'jarvis' vira 'dono/jarvis' pelos repositorios da propria pessoa."""
    name=str(name or '').strip().removeprefix('https://github.com/').strip('/')
    if name.count('/')==1:return name
    mine=_ir('GET','/user/repos',per_page=100,sort='pushed');found=[item['full_name'] for item in mine if item['name'].lower()==name.lower()] or [item['full_name'] for item in mine if name.lower() in item['name'].lower()]
    if not found:raise ValueError(f'Não achei o repositório {name}.')
    return found[0]


def avisos(p):return [{'repositorio':item['repository']['full_name'],'assunto':item['subject']['title'],'tipo':item['subject']['type'],'motivo':item['reason'],'quando':item['updated_at']} for item in _ir('GET','/notifications',per_page=20)]
def repositorios(p):return [{'nome':item['full_name'],'privado':item['private'],'linguagem':item['language'],'issues':item['open_issues_count'],'mudou':item['pushed_at']} for item in _ir('GET','/user/repos',per_page=20,sort='pushed')]
def issues(p):
    rows=_ir('GET',f"/repos/{_repo(p['repo'])}/issues",per_page=20,state='open') if p.get('repo') else _ir('GET','/issues',per_page=20);return [{'numero':item['number'],'titulo':item['title'],'repositorio':(item.get('repository') or {}).get('full_name') or _repo(p.get('repo')),'pull_request':'pull_request' in item,'link':item['html_url']} for item in rows]
def criar_issue(p):item=_ir('POST',f"/repos/{_repo(p['repo'])}/issues",{'title':p['titulo'],'body':p.get('texto','')});return {'numero':item['number'],'link':item['html_url']}
def prs(p):return [{'numero':item['number'],'titulo':item['title'],'de':item['user']['login'],'rascunho':item['draft'],'link':item['html_url']} for item in _ir('GET',f"/repos/{_repo(p['repo'])}/pulls",per_page=20)]
def automacoes(p):return [{'nome':item['name'],'ramo':item['head_branch'],'estado':item['conclusion'] or item['status'],'quando':item['created_at'],'link':item['html_url']} for item in _ir('GET',f"/repos/{_repo(p['repo'])}/actions/runs",per_page=8)['workflow_runs']]
def procurar(p):return [{'nome':item['full_name'],'estrelas':item['stargazers_count'],'sobre':item['description'],'link':item['html_url']} for item in _ir('GET','/search/repositories',q=p['busca'],per_page=8)['items']]


ACOES={'avisos':(avisos,'notificações novas',False),'repositorios':(repositorios,'seus repositórios',False),'issues':(issues,'repo? · issues abertas',False),'prs':(prs,'repo · pull requests',False),'automacoes':(automacoes,'repo · últimas execuções',False),'procurar':(procurar,'busca · repositórios públicos',False),'criar_issue':(criar_issue,'repo, titulo, texto?',True)}
