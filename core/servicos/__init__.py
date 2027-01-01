"""Servicos ligados pelas Conexoes. Cada um sabe testar a chave e fazer coisas de verdade.

`ACOES` de um modulo: nome -> (funcao, 'campos e para que serve', muda algo fora daqui?).
A funcao recebe os campos pedidos pelo modelo e devolve dados, nunca um 'feito' sem prova.
"""
import json
from urllib.parse import urlencode

AGENTE={'User-Agent':'DIEF-Jarvis','Accept':'application/json'}


class Recusou(ValueError):
    """A chave nao vale mais: o cartao da conexao precisa mostrar isso."""


class Falta(ValueError):
    """Ainda nao foi ligado."""


def pedir(method,url,headers=None,body=None,params=None,timeout=15,cru=False,form=None,arquivos=None):
    """JSON de uma API, com erros que a pessoa entende."""
    import requests
    if params:url+=('&' if '?' in url else '?')+urlencode({key:value for key,value in params.items() if value not in (None,'')})
    try:response=requests.request(method,url,headers={**AGENTE,**(headers or {})},json=body,data=form,files=arquivos,timeout=(6,timeout),allow_redirects=method=='GET')
    except requests.Timeout:raise ValueError('O serviço demorou demais para responder.') from None
    except requests.RequestException:raise ValueError('Não consegui falar com o serviço. Confira a internet.') from None
    if cru:return response
    try:data=response.json() if response.content else {}
    except ValueError:data=None
    if response.status_code in (401,403):raise Recusou('O serviço recusou a chave. Refaça a conexão.' if response.status_code==401 else 'O serviço não permite isso com essa chave.')
    if response.status_code==404:raise ValueError('O serviço não achou isso.')
    if response.status_code==429:raise ValueError('Muitos pedidos seguidos nesse serviço. Espere um pouco.')
    if response.status_code>=400 or data is None:
        detail=data.get('message') or data.get('error') or data.get('detail') or data.get('description') if isinstance(data,dict) else '';detail=detail if isinstance(detail,str) else json.dumps(detail,ensure_ascii=False)
        raise ValueError(f'O serviço respondeu {response.status_code}'+(': '+detail[:200] if detail else '.'))
    return data


def chave(name):
    """Os dados secretos de uma conexao."""
    from core import conexoes
    data=conexoes.dados(name) if conexoes.ligada(name) else {}
    if not data:raise Falta(f"{conexoes.CATALOGO[name]['nome']} não está ligado. Posso abrir a conexão agora: use a ferramenta conexao.")
    return data
