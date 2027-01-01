"""Cerebros extras para as tarefas longas, o Telegram e os textos: nuvem ou neste computador.

A conversa por voz continua no Gemini ao vivo. Aqui quem fala o mesmo formato entra na
fila: o escolhido primeiro, o Gemini de reserva. Modelos vem da propria conta, nunca de
uma lista que envelhece.
"""
import re
import time
from core.servicos import Recusou,pedir

GEMINI='https://generativelanguage.googleapis.com/v1beta/openai'
# id: (nome, endereco, pagina da chave, formato da chave, preferencia de modelo)
PROVEDORES={
    'openai':('OpenAI','https://api.openai.com/v1','https://platform.openai.com/api-keys',r'sk-(?!ant-|or-)[A-Za-z0-9_-]{20,}',r'^gpt-[\d.]+(?:-mini)?$'),
    'anthropic':('Claude','https://api.anthropic.com/v1','https://platform.claude.com/settings/keys',r'sk-ant-[A-Za-z0-9_-]{20,}',r'^claude-(?:sonnet|haiku)'),
    'groq':('Groq','https://api.groq.com/openai/v1','https://console.groq.com/keys',r'gsk_[A-Za-z0-9]{20,}',r'gpt-oss-120b|llama.*70b|kimi|qwen'),
    'openrouter':('OpenRouter','https://openrouter.ai/api/v1','https://openrouter.ai/settings/keys',r'sk-or-[A-Za-z0-9_-]{20,}',r'^openrouter/auto$'),
    'deepseek':('DeepSeek','https://api.deepseek.com/v1','https://platform.deepseek.com/api_keys',r'sk-[a-f0-9]{32}',r'chat'),
    'mistral':('Mistral','https://api.mistral.ai/v1','https://console.mistral.ai/api-keys',r'[A-Za-z0-9]{32}',r'^mistral-(?:medium|large)-latest$'),
    'xai':('Grok','https://api.x.ai/v1','https://console.x.ai',r'xai-[A-Za-z0-9]{20,}',r'^grok-\d'),
}
LOCAIS={'ollama':('Ollama','http://127.0.0.1:11434/v1'),'lmstudio':('LM Studio','http://127.0.0.1:1234/v1')}
FORA=re.compile(r'embed|whisper|tts|audio|image|dall|moderation|realtime|transcri|guard|vision-preview|search|codex|instruct$|ocr|speech|rerank',re.I)


def _numero(name):return tuple(int(part) for part in re.findall(r'\d+',name)[:3])


def modelos(provider,token='',base=''):
    """Os que esta conta pode usar para conversar, do preferido para os outros."""
    _,url,_,_,wanted=PROVEDORES.get(provider,('',base or LOCAIS.get(provider,('',''))[1],'','',r'.'));data=pedir('GET',url+'/models',{'Authorization':'Bearer '+token,**({'x-api-key':token,'anthropic-version':'2023-06-01'} if provider=='anthropic' else {})} if token else {},timeout=12)
    names=[str(item.get('id')) for item in data.get('data',[]) if item.get('id') and not FORA.search(str(item['id']))];first=sorted((name for name in names if re.search(wanted,name)),key=_numero,reverse=True);return first+[name for name in names if name not in first]


def testar(dados):
    provider=dados['provedor'];names=modelos(provider,dados.get('token',''),dados.get('url',''))
    if not names:raise ValueError('A conta respondeu, mas sem nenhum modelo de conversa liberado.')
    dados['modelo']=dados.get('modelo') if dados.get('modelo') in names else names[0];url=_base(provider,dados);answer=pedir('POST',url+'/chat/completions',{'Authorization':'Bearer '+dados.get('token','')},{'model':dados['modelo'],'messages':[{'role':'user','content':'Responda só: ok'}]},timeout=40)
    if not (answer.get('choices') or [{}])[0].get('message'):raise ValueError('O modelo não respondeu ao teste.')
    return dados['modelo']


def _base(provider,dados):return dados.get('url') or PROVEDORES.get(provider,LOCAIS.get(provider,('','')))[1]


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
    value=load_api_keys().get('cerebro_tarefas');return value if value in PROVEDORES or value in LOCAIS or value=='proprio' else 'gemini'


def rotas():
    """Por onde perguntar, em ordem: (endereco, cabecalhos, modelo, extras)."""
    from core import conexoes
    from core.ajudante import MODELOS
    from core.gemini import api_key
    out=[];first=escolhido()
    if first!='gemini':
        data=conexoes.dados(first) or {}
        if first in LOCAIS and not data.get('modelo'):found=achar_locais().get(first);data={'modelo':found['modelos'][0]} if found else {}
        if data.get('modelo'):out.append((_base(first,data)+'/chat/completions',{'Authorization':'Bearer '+data.get('token','local')},data['modelo'],{}))
    try:key=api_key()
    except Exception:key=''
    if key:out+=[(GEMINI+'/chat/completions',{'Authorization':'Bearer '+str(key)},model,{} if 'lite' in model else {'reasoning_effort':'low'}) for model in MODELOS]
    return out
