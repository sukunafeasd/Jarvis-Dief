"""Confere uma chave do Gemini sem gastar cota e sem registrar o valor."""
import json
import urllib.error
import urllib.request

ENDPOINT='https://generativelanguage.googleapis.com/v1beta/models?pageSize=1'
CREATE_URL='https://aistudio.google.com/apikey'


def verify(key,timeout=12,opener=urllib.request.urlopen):
    """('ok'|'invalid'|'blocked'|'quota'|'offline'|'error', mensagem)"""
    key=str(key or '').strip()
    if len(key)<16 or any(c.isspace() for c in key) or not key.isascii():return 'invalid','Isso não parece uma chave completa. Copie-a novamente do Google AI Studio.'
    # A chave segue no cabecalho: em um endereco ela poderia parar em registros.
    request=urllib.request.Request(ENDPOINT,headers={'x-goog-api-key':key,'User-Agent':'DIEF-JARVIS'})
    try:
        with opener(request,timeout=timeout) as response:json.loads(response.read(200000))
        return 'ok','Chave confirmada pelo Google.'
    except urllib.error.HTTPError as error:
        if error.code in (400,401):return 'invalid','O Google não reconheceu esta chave.'
        if error.code==403:return 'blocked','A chave existe, mas não tem acesso à API Gemini. Confira as restrições dela no Google.'
        if error.code==429:return 'quota','A chave é válida, mas a cota acabou por enquanto.'
        return 'error',f'O serviço respondeu com o código {error.code}. Tente em alguns minutos.'
    except (urllib.error.URLError,TimeoutError,OSError):return 'offline','Sem conexão para conferir a chave agora.'
    except ValueError:return 'error','O serviço devolveu uma resposta inesperada.'
