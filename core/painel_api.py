"""Cliente do site do Painel Dief: a mesma conta, o mesmo perfil e o mesmo tema.

So fala com o endereco oficial, nao segue redirecionamentos e nao escreve o
token em registro. A senha so passa por aqui no modo leve, que nao tem como
mostrar a pagina do site, e segue direto para o login oficial.
"""
import base64
import json
import os
import ssl
import threading
from http.cookiejar import DefaultCookiePolicy
from urllib.parse import urlsplit

OFFICIAL='https://paineldief.vercel.app'
HOSTS=('paineldief.vercel.app','painel-dief.vercel.app')
COOKIE='access_token'


def site():
    """Endereco do site; um ensaio pode apontar para uma copia neste computador."""
    other=os.environ.get('DIEF_PAINEL_URL','').rstrip('/')
    if other and not os.environ.get('DIEF_MANAGED_ROOT'):
        parts=urlsplit(other)
        if parts.scheme=='http' and parts.hostname in ('127.0.0.1','localhost'):return other
    return OFFICIAL


def allowed(url):
    parts=urlsplit(str(url));home=urlsplit(site())
    if (parts.scheme,parts.netloc)==(home.scheme,home.netloc):return True
    return home.scheme=='https' and parts.scheme=='https' and parts.netloc in HOSTS


class PanelError(Exception):
    """Mensagem pronta para a pessoa ler."""


class Offline(PanelError):
    def __init__(self):super().__init__('Não consegui falar com o site do Painel. Confira a internet.')


class SessionEnded(PanelError):
    def __init__(self,message='Sua sessão terminou.'):super().__init__(message)


class Blocked(PanelError):pass
class Refused(PanelError):pass


def token_expiry(token):
    """Validade escrita no proprio token; quem confere a assinatura e o site."""
    try:
        body=token.split('.')[1];return float(json.loads(base64.urlsafe_b64decode(body+'='*(-len(body)%4)))['exp'])
    except (IndexError,ValueError,KeyError,TypeError,AttributeError):return 0.


def _agent():
    from core.release_identity import VERSION
    return 'DIEF-Jarvis/'+VERSION


class _NoCookies(DefaultCookiePolicy):
    """O token vai so no cabecalho escolhido; a biblioteca nao guarda copia."""
    def set_ok(self,cookie,request):return False
    def return_ok(self,cookie,request):return False


class PanelClient:
    def __init__(self):
        self._session=None;self._lock=threading.Lock()

    def _http(self):
        if self._session is None:
            import requests
            from requests.adapters import HTTPAdapter
            context=ssl.create_default_context()
            try:
                # Certificados do Windows e os do pacote: antivirus que inspeciona HTTPS so aparece nos primeiros.
                import certifi
                context.load_verify_locations(certifi.where())
            except (ImportError,OSError):pass

            class Adapter(HTTPAdapter):
                def init_poolmanager(self,*args,**kwargs):return super().init_poolmanager(*args,ssl_context=context,**kwargs)
            session=requests.Session();session.mount('https://',Adapter());session.headers.update({'User-Agent':_agent(),'Accept':'application/json'})
            session.cookies.set_policy(_NoCookies());self._session=session
        return self._session

    def call(self,method,path,token=None,body=None,timeout=(8,20)):
        import requests
        headers={'Authorization':'Bearer '+token} if token else {}
        try:
            with self._lock:response=self._http().request(method,site()+'/api'+path,json=body,headers=headers,timeout=timeout,allow_redirects=False)
        except (requests.RequestException,OSError):raise Offline() from None
        try:data=response.json()
        except ValueError:data=None
        detail=data.get('detail') if isinstance(data,dict) else None
        message=str(detail)[:300] if isinstance(detail,str) else ''
        if response.status_code<300 and isinstance(data,dict):return data,response
        ended = response.headers.get('x-dief-error') in ('session_conflict','jarvis_session_conflict')
        if token and (response.status_code==401 or ended):
            if ended and message:raise SessionEnded(message)
            raise SessionEnded()
        if response.status_code>=500 or data is None or 300<=response.status_code<400:raise Offline()
        if response.status_code==429:raise Refused(message or 'Muitas tentativas seguidas. Espere alguns minutos.')
        raise (Blocked if response.status_code==403 else Refused)(message or 'O site recusou o pedido.')

    def upload(self,token,fields,file):
        """Um arquivo para a conta da propria pessoa."""
        import requests
        try:
            with self._lock:response=self._http().post(site()+'/api/files/upload',data=fields,files={'file':file},headers={'Authorization':'Bearer '+token},timeout=(8,60),allow_redirects=False)
        except (requests.RequestException,OSError):raise Offline() from None
        try:data=response.json()
        except ValueError:raise Offline() from None
        if response.status_code<300 and data.get('id'):return data
        if response.status_code==401:raise SessionEnded()
        raise (Blocked if response.status_code==403 else Refused)(str(data.get('detail') or 'O site não aceitou o arquivo.')[:300])

    def download(self,token,path,limit):
        import requests
        try:
            with self._lock:
                response=self._http().get(site()+'/api'+path,headers={'Authorization':'Bearer '+token},timeout=(8,60),allow_redirects=False,stream=True);data=b''
                if response.status_code!=200:raise Refused('O site não entregou o arquivo.')
                for chunk in response.iter_content(65536):
                    data+=chunk
                    if len(data)>limit:raise Refused('O arquivo é maior que o esperado.')
            return data
        except (requests.RequestException,OSError):raise Offline() from None

    @staticmethod
    def _fresh(response):
        token=next((part[len(COOKIE)+1:] for part in response.headers.get('Set-Cookie','').split(';') if part.strip().startswith(COOKIE+'=')),'').strip()
        return token.strip('"')

    def me(self,token):return self.call('GET','/auth/me',token)[0]['user']

    def profile(self,token,identifier):
        """Perfil sem marcar presenca: Jarvis aberto nao deixa ninguem online no site."""
        return self.call('GET','/users/'+identifier,token)[0]

    def refresh(self,token):
        data,response=self.call('POST','/auth/refresh',token,{'remember':True});return self._fresh(response) or token,data['user']

    def login(self,identifier,password):
        data,response=self.call('POST','/auth/login',None,{'identifier':identifier,'password':password,'remember':True});token=self._fresh(response)
        if not token:raise Offline()
        return token,data['user']

    def set_theme(self,token,identifier,theme):
        """Equipa no site. Tema que a conta nao tem volta como recusa, com o motivo do site."""
        try:return self.call('PATCH','/users/me/prefs',token,{'theme':theme,'expected_user_id':identifier})[0]
        except Blocked as error:raise Refused(str(error)) from None

    def logout(self,token):
        try:self.call('POST','/auth/logout',token,{},timeout=(4,6))
        except PanelError:pass

    def picture(self,token,address,limit=4_000_000):
        """Foto do perfil: embutida ou guardada no proprio site. Outros enderecos ficam de fora."""
        address=str(address or '')
        if address.startswith('data:image/') and ';base64,' in address[:80]:
            if len(address)>limit*4//3+100:return b''
            try:return base64.b64decode(address.split(',',1)[1],validate=True)
            except ValueError:return b''
        full=site()+address if address.startswith('/') and not address.startswith('//') else address
        if not allowed(full):return b''
        import requests
        try:
            with self._lock:
                response=self._http().get(full,headers={'Authorization':'Bearer '+token},timeout=(6,15),allow_redirects=False,stream=True)
                data=b''
                for chunk in response.iter_content(65536):
                    data+=chunk
                    if len(data)>limit:return b''
            return data if response.status_code==200 and response.headers.get('content-type','').startswith('image/') else b''
        except (requests.RequestException,OSError):return b''
