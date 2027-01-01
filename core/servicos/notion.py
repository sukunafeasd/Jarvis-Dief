"""Notion: procurar, ler, criar pagina e acrescentar texto."""
from core.servicos import chave,pedir

API='https://api.notion.com/v1'


def _ir(method,path,body=None,token=None,**params):return pedir(method,API+path,{'Authorization':'Bearer '+(token or chave('notion')['token']),'Notion-Version':'2022-06-28'},body,params)


def testar(dados):me=_ir('GET','/users/me',token=dados['token']);return (me.get('bot') or {}).get('workspace_name') or me.get('name') or 'Notion'


def _titulo(item):
    for value in (item.get('properties') or {}).values():
        if value.get('type')=='title':return ''.join(part['plain_text'] for part in value['title']) or 'Sem título'
    return ''.join(part['plain_text'] for part in item.get('title') or []) or 'Sem título'


def procurar(p):return [{'id':item['id'],'titulo':_titulo(item),'tipo':'página' if item['object']=='page' else 'banco','mudou':item['last_edited_time'][:10],'link':item['url']} for item in _ir('POST','/search',{'query':p.get('busca',''),'page_size':12,'sort':{'direction':'descending','timestamp':'last_edited_time'}})['results']]


def _pagina(p):
    if p.get('id'):return p['id']
    found=[item for item in procurar({'busca':p.get('pagina','')}) if item['tipo']=='página']
    if not found:raise ValueError('Não achei essa página. No Notion, abra a página, menu ···, Conexões, e escolha o Jarvis.')
    return found[0]['id']


def ler(p):
    key=_pagina(p);lines=[];cursor=None
    for _ in range(4):
        data=_ir('GET',f'/blocks/{key}/children',page_size=100,start_cursor=cursor)
        for block in data['results']:
            kind=block['type'];text=''.join(part['plain_text'] for part in (block.get(kind) or {}).get('rich_text',[]) if isinstance(block.get(kind),dict));mark={'heading_1':'# ','heading_2':'## ','heading_3':'### ','bulleted_list_item':'- ','numbered_list_item':'1. ','to_do':'[x] ' if (block.get('to_do') or {}).get('checked') else '[ ] ','quote':'> '}.get(kind,'')
            if text:lines.append(mark+text)
        cursor=data.get('next_cursor')
        if not cursor:break
    return {'id':key,'texto':'\n'.join(lines)[:12000] or '(página sem texto)'}


def _blocos(text):
    rich=lambda value:[{'type':'text','text':{'content':value[start:start+1900]}} for start in range(0,len(value),1900)];out=[]
    for line in str(text).split('\n'):
        line=line.rstrip()
        if not line:continue
        kind,body=next(((kind,line[len(mark):]) for mark,kind in (('### ','heading_3'),('## ','heading_2'),('# ','heading_1'),('- ','bulleted_list_item'),('* ','bulleted_list_item'),('[ ] ','to_do')) if line.startswith(mark)),('paragraph',line));out.append({'object':'block','type':kind,kind:{'rich_text':rich(body)}})
    return out[:95]


def criar(p):page=_ir('POST','/pages',{'parent':{'page_id':_pagina({'pagina':p.get('dentro_de',''),'id':p.get('id')})},'properties':{'title':{'title':[{'text':{'content':p['titulo']}}]}},'children':_blocos(p.get('texto',''))});return {'criada':p['titulo'],'link':page['url']}
def anotar(p):key=_pagina(p);done=_ir('PATCH',f'/blocks/{key}/children',{'children':_blocos(p['texto'])});return {'acrescentou':len(done['results']),'linhas':True}


ACOES={'procurar':(procurar,'busca',False),'ler':(ler,'pagina',False),'criar':(criar,'titulo, texto, dentro_de (página)',True),'anotar':(anotar,'pagina, texto',True)}
