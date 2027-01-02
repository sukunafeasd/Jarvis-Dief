"""As IAs do Jarvis: as gratuitas somadas em um estoque so, as pagas de quem quiser, e as
que rodam neste computador.

A conversa por voz continua no Gemini ao vivo. Aqui quem fala o mesmo formato entra na fila:
a escolhida primeiro, depois todas as ligadas. Quando uma fica sem cota, a proxima assume no
mesmo pedido e ela descansa o tempo certo. Os modelos vem da propria conta, nunca de uma
lista que envelhece.
"""
import re
import threading
import time
from core.servicos import Limite,Recusou,SemCredito,pedir

GEMINI='https://generativelanguage.googleapis.com/v1beta/openai'
NUVEM_CF='https://api.cloudflare.com/client/v4/accounts/'


def _p(nome,url,pagina,chave,*quer,gratis='',so=None,sempre=(),passos=()):return {'nome':nome,'url':url,'pagina':pagina,'chave':chave,'quer':quer,'gratis':gratis,'so':so,'sempre':sempre,'passos':passos}


# `quer`: preferencia de modelo, do melhor para a reserva. `so`: nas gratuitas, o que nao cobra.
# `sempre`: modelos gratuitos que a listagem da conta nem sempre mostra.
PROVEDORES={
    'groq':_p('Groq','https://api.groq.com/openai/v1','https://console.groq.com/keys',r'gsk_[A-Za-z0-9]{20,}',r'gpt-oss-120b',r'qwen',r'llama.*70b',r'gpt-oss-20b',r'llama',gratis='Grátis, sem cartão. A mais rápida; cada modelo tem a própria cota do dia.'),
    'openrouter':_p('OpenRouter','https://openrouter.ai/api/v1','https://openrouter.ai/settings/keys',r'sk-or-[A-Za-z0-9_-]{20,}',r'glm-[\d.]+:free$',r'nemotron-3-ultra.*:free$',r'intellect.*:free$',r'gemma-4-31b.*:free$',r'nemotron.*super.*:free$',r'^openrouter/free$',gratis='Grátis, sem cartão. Uma chave abre vários modelos gratuitos.',so=r':free$|^openrouter/free$',sempre=('openrouter/free',)),
    'nvidia':_p('NVIDIA','https://integrate.api.nvidia.com/v1','https://build.nvidia.com/settings/api-keys',r'nvapi-[A-Za-z0-9_-]{30,}',r'glm-[\d.]+-flash$',r'qwen\d.*35b',r'nemotron.*super',r'minimax',r'nemotron-3-ultra',r'kimi',r'nemotron.*lightning',gratis='Grátis para testar, sem cartão. Modelos grandes, muitos pedidos por minuto.'),
    'mistral':_p('Mistral','https://api.mistral.ai/v1','https://console.mistral.ai/api-keys',r'[A-Za-z0-9]{32}',r'^mistral-medium-latest$',r'^mistral-large-latest$',r'^mistral-small-latest$',r'^mistral-',gratis='Grátis no plano Experiment: escolha esse plano e confirme o celular.'),
    'zai':_p('Z.ai (GLM)','https://api.z.ai/api/paas/v4','https://z.ai/manage-apikey/apikey-list',r'[a-f0-9]{32}\.[A-Za-z0-9]{12,}',r'^glm-[\d.]+-flash$',r'^glm-[\d.]+v-flash$',gratis='Grátis nos modelos Flash, sem cartão. Um deles enxerga imagem.',so=r'^glm-[\d.]+v?-flash$',sempre=('glm-4.7-flash','glm-4.5-flash','glm-4.6v-flash')),
    'sambanova':_p('SambaNova','https://api.sambanova.ai/v1','https://cloud.sambanova.ai/apis',r'[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}',r'gpt-oss-120b',r'(?i)glm',r'(?i)minimax',r'(?i)gemma',gratis='Grátis, sem cartão. Poucos pedidos por dia: boa reserva.'),
    'cohere':_p('Cohere','https://api.cohere.ai/compatibility/v1','https://dashboard.cohere.com/api-keys',r'[A-Za-z0-9]{40}',r'^command-a(?!.*(?:translate|vision))',r'^command-r',r'^command',gratis='Grátis com a chave de teste: cerca de mil pedidos por mês, para uso pessoal.',sempre=('command-a-03-2025',)),
    'huggingface':_p('Hugging Face','https://router.huggingface.co/v1','https://huggingface.co/settings/tokens/new?ownUserPermissions=inference.serverless.write&tokenType=fineGrained',r'hf_[A-Za-z0-9]{30,}',r'gpt-oss-120b',r'(?i)glm-[\d.]+-flash',r'Qwen\d.*35B',r'gemma-4-31',gratis='Um pouco de crédito grátis todo mês, sem cartão.'),
    'cloudflare':_p('Cloudflare','','https://dash.cloudflare.com/profile/api-tokens',r'[A-Za-z0-9_-]{40}',r'gpt-oss-120b',r'llama-3\.3-70b',r'glm',r'qwen',gratis='Grátis, sem cartão: uma cota que renova todo dia.'),
    'cerebras':_p('Cerebras','https://api.cerebras.ai/v1','https://cloud.cerebras.ai/',r'csk-[a-z0-9]{30,}',r'gpt-oss-120b',r'qwen',r'glm',r'.'),
    'openai':_p('OpenAI','https://api.openai.com/v1','https://platform.openai.com/api-keys',r'sk-(?!ant-|or-)[A-Za-z0-9_-]{20,}',r'^gpt-[\d.]+(?:-mini)?$'),
    'anthropic':_p('Claude','https://api.anthropic.com/v1','https://platform.claude.com/settings/keys',r'sk-ant-[A-Za-z0-9_-]{20,}',r'^claude-(?:sonnet|haiku)'),
    'deepseek':_p('DeepSeek','https://api.deepseek.com/v1','https://platform.deepseek.com/api_keys',r'sk-[a-f0-9]{32}',r'flash',r'chat',r'.'),
    'xai':_p('Grok','https://api.x.ai/v1','https://console.x.ai',r'xai-[A-Za-z0-9]{20,}',r'^grok-\d'),
    'outra_ia':_p('Outra IA','','https://github.com/topics/openai-compatible-api',r'',r'.'),
}
LOCAIS={'ollama':('Ollama','http://127.0.0.1:11434/v1'),'lmstudio':('LM Studio','http://127.0.0.1:1234/v1')}
FORA=re.compile(r'embed|whisper|tts|audio|image|dall|moderation|realtime|transcri|guard|safety|vision-preview|search|codex|instruct$|ocr|speech|rerank|lyria|detector|translate|nvclip|arctic|-pii|decider|decision|starcoder|toolcall|bolt|calibration|cosmos|sora|veo|aya|bge-|flux',re.I)
VE=re.compile(r'gemini|gpt-(?:4o|4\.1|5|6)|claude|gemma-?[34]|llama-4|pixtral|[-_]vl\b|\bvl-|glm-[\d.]+v|qwen4-35b|mistral-(?:medium|small)|grok|nemotron.*(?:omni|vl)|openrouter/free',re.I)
MARCA=re.compile(r'gsk_|sk-or-|nvapi-|hf_|csk-|sk-ant-|xai-|AIza')
# Com chave de formato proprio da para saber de quem ela e.
DONOS={'gsk_':'groq','sk-or-':'openrouter','nvapi-':'nvidia','hf_':'huggingface','csk-':'cerebras','sk-ant-':'anthropic','xai-':'xai','AIza':'gemini'}


def _numero(name):return tuple(int(part) for part in re.findall(r'\d+',name)[:3])


def _base(provider,dados):
    if provider=='cloudflare':return NUVEM_CF+str(dados.get('conta') or '').strip()+'/ai/v1'
    if dados.get('url'):
        url=str(dados['url']).strip().rstrip('/');return re.sub(r'/(?:chat/completions|models)$','',url)
    return PROVEDORES[provider]['url'] if provider in PROVEDORES else LOCAIS.get(provider,('',''))[1]


def _cabecalhos(provider,token):
    """Claude lista com a chave num cabecalho proprio e conversa com o outro; os dois juntos servem."""
    if not token:return {}
    return {'Authorization':'Bearer '+token,**({'x-api-key':token,'anthropic-version':'2023-06-01'} if provider=='anthropic' else {})}


def modelos(provider,token='',base='',dados=None):
    """Os que esta conta pode usar para conversar, do preferido para os outros."""
    info=PROVEDORES.get(provider,{'quer':('.',),'so':None,'sempre':()});data={**(dados or {}),**({'url':base} if base else {})};url=_base(provider,data);names=[]
    try:
        if provider=='cloudflare':names=[str(item.get('name')) for item in (pedir('GET',NUVEM_CF+data['conta']+'/ai/models/search',_cabecalhos(provider,token),params={'per_page':100,'task':'Text Generation'},timeout=12).get('result') or []) if item.get('name')]
        else:
            answer=pedir('GET',url+'/models',_cabecalhos(provider,token),timeout=12);rows=answer if isinstance(answer,list) else answer.get('data') or answer.get('models') or []
            names=[str(item.get('id') or item.get('name')) for item in rows if isinstance(item,dict) and (item.get('id') or item.get('name'))]
    except Recusou:raise
    except ValueError:
        if not info['sempre']:raise
    names=[name for name in dict.fromkeys([*names,*info['sempre']]) if not FORA.search(name) and (not info['so'] or re.search(info['so'],name))];first=[]
    for wanted in info['quer']:first+=sorted((name for name in names if name not in first and re.search(wanted,name)),key=_numero,reverse=True)
    return first+[name for name in names if name not in first]


def _perguntar(url,headers,model):
    answer=pedir('POST',url+'/chat/completions',headers,{'model':model,'messages':[{'role':'user','content':'Responda só: ok'}]},timeout=25)
    return bool((answer.get('choices') or [{}])[0].get('message'))


def testar(dados):
    """Procura um modelo que responda de verdade, em vez de desistir no primeiro."""
    provider=dados['provedor'];token=dados.get('token','');info=PROVEDORES.get(provider);name=info['nome'] if info else LOCAIS.get(provider,(provider,''))[0]
    owner=next((DONOS[mark] for mark in DONOS if token.startswith(mark)),None)
    if info and owner and owner!=provider and provider!='outra_ia':raise ValueError(f"Essa chave é da {PROVEDORES[owner]['nome'] if owner in PROVEDORES else 'Gemini'}, não da {name}. Cole no cartão certo.")
    if provider in ('outra_ia',) and not re.match(r'https?://',str(dados.get('url') or '')):raise ValueError('Coloque o endereço completo da IA, começando com https://')
    names=modelos(provider,token,'',dados);url=_base(provider,dados);headers=_cabecalhos(provider,token);asked=str(dados.get('modelo') or '').strip()
    if asked and (asked in names or provider=='outra_ia'):names=[asked]+[item for item in names if item!=asked]
    if not names:raise ValueError('A conta respondeu, mas sem nenhum modelo de conversa liberado.')
    good=[];busy=poor=None;last=None;until=time.monotonic()+55
    for model in names[:8]:
        if time.monotonic()>until:break
        try:
            if _perguntar(url,headers,model):good.append(model)
        except Recusou as error:
            # Chave errada recusa tudo; modelo fechado recusa so ele.
            last=error
            if error.codigo==401:raise
        except SemCredito as error:poor=error
        except Limite as error:busy=error
        except ValueError as error:last=error
        if good:break
    if not good:
        if busy:good=[names[0]];dados['cansada']=True           # a chave vale: so a cota de agora acabou
        elif poor:raise SemCredito(f'A chave da {name} é válida, mas a conta está sem crédito.'+(' Essa IA é paga: coloque crédito nela ou ligue uma das grátis, como Groq, OpenRouter ou NVIDIA.' if not (info or {}).get('gratis') else ' A cota grátis acabou por enquanto.'))
        else:raise last or ValueError(f'A {name} não respondeu ao teste.')
    dados['modelo']=good[0];dados['reservas']=[item for item in names if item!=good[0]][:3];return good[0]+(' · cota cheia agora, entra quando renovar' if dados.pop('cansada',None) else '')


def achar_locais():
    """Ollama e LM Studio abertos neste computador, com os modelos ja baixados."""
    import requests
    out={}
    for key,(name,url) in LOCAIS.items():
        try:names=[item['id'] for item in requests.get(url+'/models',timeout=.6).json().get('data',[]) if not FORA.search(item['id'])]
        except Exception:continue
        if names:out[key]={'nome':name,'modelos':names}
    return out


def escolhido():
    from memory.config_manager import load_api_keys
    value=load_api_keys().get('cerebro_tarefas');return value if value in PROVEDORES or value in LOCAIS else 'gemini'


# -- descanso: quem ficou sem cota espera o tempo certo ------------------------------------
_descanso={};_trava=threading.Lock()


def descansar(url,model,seconds):
    with _trava:_descanso[(url,model)]=time.monotonic()+seconds


def descansando(url,model):
    with _trava:return _descanso.get((url,model),0)>time.monotonic()


def quanto(answer):
    """Quantos segundos esperar depois de um 429, pelo que o servico disse."""
    text=str(getattr(answer,'text','') or '')[:600].casefold();head=getattr(answer,'headers',None) or {}
    try:told=float(head.get('retry-after') or head.get('Retry-After') or 0)
    except (TypeError,ValueError,AttributeError):told=0
    if not told and (found:=re.search(r'(?:try again|retry) in (?:(\d+)h)?\s*(?:(\d+)m(?!s))?\s*(?:([\d.]+)\s*s)?',text)):told=int(found[1] or 0)*3600+int(found[2] or 0)*60+float(found[3] or 0)
    if 'insufficient' in text:return 21600
    if re.search(r'per day|daily|rpd|per-day|tokens per day',text):return max(told,1800)
    return min(max(told,8),3600)


def _rota(url,headers,model):return (url+'/chat/completions',headers,model,{} if 'lite' in model or not url.startswith(GEMINI) else {'reasoning_effort':'low'})


def _da(identifier):
    """As rotas de uma IA ligada: o modelo que provou responder e as reservas dela."""
    from core import conexoes
    data=conexoes.dados(identifier) or {}
    if identifier in LOCAIS:
        if not data.get('modelo'):found=achar_locais().get(identifier);data={'modelo':found['modelos'][0]} if found else {}
        return [_rota(_base(identifier,data),{'Authorization':'Bearer local'},data['modelo'])] if data.get('modelo') else []
    if not data.get('token') or not data.get('modelo'):return []
    url=_base(identifier,data);headers=_cabecalhos(identifier,data['token']);return [_rota(url,headers,model) for model in dict.fromkeys([data['modelo'],*(data.get('reservas') or [])[:2]])]


def ligadas():
    """As IAs ligadas pela pessoa, gratuitas primeiro."""
    from core import conexoes
    return sorted((name for name in PROVEDORES if conexoes.ligada(name)),key=lambda name:(not PROVEDORES[name]['gratis'],list(PROVEDORES).index(name)))


def rotas(imagem=False):
    """Por onde perguntar, em ordem: (endereco, cabecalhos, modelo, extras).

    A escolhida vem primeiro; depois o Gemini e todas as outras ligadas. Com imagem, so quem
    enxerga. Quem esta descansando vai para o fim, para servir de ultima tentativa.
    """
    from core.ajudante import MODELOS
    from core.gemini import api_key
    try:key=api_key()
    except Exception:key=''
    gemini=[_rota(GEMINI,{'Authorization':'Bearer '+str(key)},model) for model in MODELOS] if key else [];first=escolhido();out=[]
    if first!='gemini':out+=_da(first)
    out+=gemini
    for name in ligadas():
        if name!=first:out+=_da(name)
    if imagem:out=[row for row in out if VE.search(row[2])] or gemini
    return sorted(out,key=lambda row:descansando(row[0],row[2]))


def resumo():
    """O estoque, para a tela: quantas IAs somam e quantas sao gratuitas."""
    rows=ligadas();free=[name for name in rows if PROVEDORES[name]['gratis']];return {'ligadas':[PROVEDORES[name]['nome'] for name in rows],'gratis':len(free),'faltam':[PROVEDORES[name]['nome'] for name in PROVEDORES if PROVEDORES[name]['gratis'] and name not in rows]}
