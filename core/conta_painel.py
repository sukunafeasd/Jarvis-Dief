"""Conta do Painel Dief neste computador: quem entrou, a sessao e o tema equipado.

O perfil publico fica em conta_painel.json; o token fica a parte, protegido
pelo usuario do Windows. A senha nunca e guardada.
"""
import json
import threading
import time
from pathlib import Path
from core import cofre,local_data
from core.painel_api import token_expiry

STATES=('sair','conectada','expirada')
FIELDS={'id':64,'username':80,'display_name':80,'role':40,'custom_status':160,'bio':600,'avatar_url':2000,'profile_color':20,'joined_at':40}
ROLES={'supreme_admin':'Admin Supremo','admin':'Administração','moderator':'Moderação','vip':'VIP','member':'Membro'}


def public(user):
    """So o que o Jarvis usa do perfil, com tamanho limitado."""
    text=lambda key,size:' '.join(str(user.get(key) or '').split())[:size]
    number=lambda key:max(0,min(10**9,int(user.get(key) or 0))) if str(user.get(key) or 0).lstrip('-').isdigit() else 0
    prefs=user.get('panel_prefs') if isinstance(user.get('panel_prefs'),dict) else {}
    profile={key:text(key,size) for key,size in FIELDS.items()}
    if len(str(user.get('avatar_url') or ''))>2000:profile['avatar_url']='embutida'
    profile.update({key:number(key) for key in ('level','xp','coins')})
    profile['tags']=[' '.join(str(tag.get('name') or '').split())[:40] for tag in (user.get('custom_tags') or [])[:6] if isinstance(tag,dict)]
    profile['theme']=str(prefs.get('theme') or 'matrix')[:60];profile['accent']=str(prefs.get('accent') or 'green')[:20]
    if isinstance(user.get('themes'),list):profile['themes']=[str(item)[:60] for item in user['themes'][:80]]
    return profile


class PanelAccount:
    def __init__(self,folder=None):
        self.folder=Path(folder or local_data.BASE);self.path=self.folder/'conta_painel.json';self.secret=self.folder/'secrets/conta_painel.bin';self.photo=self.folder/'conta_foto.png'
        self.lock=threading.RLock();self.state='sair';self.person=None;self.token='';self.reason=''
        try:
            saved=json.loads(self.path.read_text(encoding='utf-8'))
            if isinstance(saved,dict) and saved.get('versao')==2 and saved.get('estado') in STATES and isinstance(saved.get('perfil'),dict) and saved['perfil'].get('id'):
                self.person=saved['perfil'];self.state=saved['estado'];self.reason=str(saved.get('motivo') or '')
                if self.state=='conectada':
                    self.token=json.loads(cofre.read(self.secret))['token']
        except (OSError,ValueError,KeyError,TypeError,AttributeError):
            if self.state=='conectada':self.state='expirada'
        except Exception:
            # O Windows so abre o segredo para o mesmo usuario; fora disso, pede login outra vez.
            self.state='expirada' if self.person else 'sair'
        if self.state=='conectada' and token_expiry(self.token)<=time.time():self.state='expirada';self.reason='';self.token=''

    # -- leitura ----------------------------------------------------------
    @property
    def connected(self):return self.state=='conectada' and bool(self.token)

    @property
    def identifier(self):return (self.person or {}).get('id','')

    @property
    def name(self):return (self.person or {}).get('display_name') or (self.person or {}).get('username') or ''

    @property
    def role(self):
        role=(self.person or {}).get('role','');return ROLES.get(role,role.replace('_',' ').capitalize())

    @property
    def theme(self):
        """Tema equipado na conta, com a cor de destaque; vazio depois de sair."""
        from core import themes
        return themes.equipped(self.person.get('theme'),self.person.get('accent')) if self.person and self.state!='sair' else None

    def owns(self,theme):
        """O site manda a lista de temas liberados; sem ela, so os gratuitos sao conhecidos."""
        from core import themes
        owned=(self.person or {}).get('themes') or ['matrix','midnight','gaucho','minimal','purple','clear']
        found=themes.find(theme);return bool(found) and any((themes.find(item) or {}).get('id')==found['id'] for item in owned)

    # -- mudancas ---------------------------------------------------------
    def _save(self):
        local_data.atomic_write(self.path,json.dumps({'versao':2,'estado':self.state,'motivo':self.reason,'perfil':self.person or {}},ensure_ascii=False,indent=2).encode('utf-8'))

    def _keep(self,token):
        self.token=token
        if token:
            cofre.write(self.secret,json.dumps({'token':token}).encode('utf-8'))
        else:self.secret.unlink(missing_ok=True)

    def connect(self,token,user):
        """Conta confirmada pelo site. Devolve 'switch' quando os dados sao de outra pessoa."""
        with self.lock:
            person=public(user)
            if not person['id']:raise ValueError('Perfil sem identificacao.')
            result=local_data.claim_account(person['id'],self.folder)
            if self.identifier!=person['id']:self.photo.unlink(missing_ok=True)
            self.person=person;self.state='conectada';self.reason='';self._keep(token);self._save();return result

    def update(self,user):
        """Atualiza o perfil; devolve o que mudou."""
        with self.lock:
            person=public(user)
            if person['id']!=self.identifier:return set()
            if 'themes' not in person and self.person.get('themes'):person['themes']=self.person['themes']
            changed={key for key in person if person[key]!=self.person.get(key)}
            if changed:self.person=person;self._save()
            return changed

    def renew(self,token,*,expected_token=None):
        with self.lock:
            if not self.connected or (expected_token is not None and expected_token!=self.token):return False
            if token and token!=self.token:self._keep(token)
            return True

    def expire(self,reason='',*,expected_token=None):
        with self.lock:
            if self.state!='conectada' or (expected_token is not None and expected_token!=self.token):return False
            self.state='expirada';self.reason=str(reason)[:300];self._keep('');self._save();return True

    def leave(self):
        """Sair esquece a sessao e o perfil; os dados da pessoa seguem guardados para quando ela voltar."""
        with self.lock:
            token=self.token;self.state='sair';self.person=None;self.reason='';self._keep('');self.photo.unlink(missing_ok=True);self._save();return token

    def describe(self):
        """Contexto da conta para a conversa: dados do perfil, nunca instrucoes."""
        if not self.connected:return {}
        person=self.person;value={'nome':self.name,'usuario':person.get('username'),'cargo':self.role,'nivel':person.get('level'),'moedas':person.get('coins'),
            'desde':person.get('joined_at','')[:10],'etiquetas':person.get('tags'),'recado':person.get('custom_status'),'sobre':person.get('bio')}
        from core import themes
        value['tema_equipado']=(themes.find(person.get('theme')) or {}).get('name');return {key:item for key,item in value.items() if item not in (None,'',[])}


_shared=None


def account():
    """A conta em uso; a interface e a conversa leem o mesmo objeto."""
    global _shared
    if _shared is None:_shared=PanelAccount()
    return _shared
