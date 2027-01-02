"""Servicos ligados pelas Conexoes. Cada um sabe testar a chave e fazer coisas de verdade.

`ACOES` de um modulo: nome -> (funcao, 'campos e para que serve', muda algo fora daqui?).
A funcao recebe os campos pedidos pelo modelo e devolve dados, nunca um 'feito' sem prova.
"""
import json
import re
from urllib.parse import urlencode

# 'billing' sozinho nao serve: o aviso de limite comum tambem manda olhar o plano.
SALDO=re.compile(r'insufficient.{0,12}(?:quota|credit|balance|funds)|(?:no|any|out of) credits?|credit balance|payment required|saldo',re.I)
AGENTE={'User-Agent':'DIEF-Jarvis','Accept':'application/json'}


class Recusou(ValueError):
    """A chave nao vale mais: o cartao da conexao precisa mostrar isso."""
    codigo=401


class Limite(ValueError):
    """A cota de agora acabou; a chave continua boa."""


class SemCredito(ValueError):
    """A chave e boa, mas a conta nao tem saldo."""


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
    detail=data.get('message') or data.get('error') or data.get('detail') or data.get('description') or data.get('errors') if isinstance(data,dict) else ''
    if isinstance(detail,list):detail=detail[0] if detail else ''
    if isinstance(detail,dict):detail=detail.get('message') or json.dumps(detail,ensure_ascii=False)
    detail=str(detail or '')
    # Conta sem saldo chega como 402, como 429 e ate como 400 ou 403: e o texto que diz.
    if response.status_code==402 or response.status_code in (400,403,429) and SALDO.search(detail+' '+str(data)[:600]):raise SemCredito('A chave é válida, mas a conta está sem crédito nesse serviço.')
    if response.status_code in (401,403):
        error=Recusou('O serviço recusou a chave. Copie de novo, inteira, e tente outra vez.' if response.status_code==401 else 'O serviço não permite isso com essa chave.'+(' Ele disse: '+detail[:160] if detail else ''));error.codigo=response.status_code;raise error
    if response.status_code==404:raise ValueError('O serviço não achou isso.')
    if response.status_code==429:raise Limite('A cota desse serviço encheu por agora. Ela renova sozinha em alguns minutos.')
    if response.status_code>=400 or data is None:
        raise ValueError(f'O serviço respondeu {response.status_code}'+(': '+detail[:200] if detail else '.'))
    return data


def chave(name):
    """Os dados secretos de uma conexao."""
    from core import conexoes
    data=conexoes.dados(name) if conexoes.ligada(name) else {}
    if not data:raise Falta(f"{conexoes.CATALOGO[name]['nome']} não está ligado. Posso abrir a conexão agora: use a ferramenta conexao.")
    return data
