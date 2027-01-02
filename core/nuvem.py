"""Tudo do Jarvis segue a conta: entrou em outro computador, esta tudo la.

Guarda um cartão privado na conta do Painel. As credenciais vão cifradas com
uma chave disponível somente na sessão do Jarvis. O PIN antigo só é usado
para importar credenciais gravadas no formato anterior.

Cada ajuste tem a propria hora; dois computadores abertos nao apagam um ao outro.
"""
import base64
import hashlib
import io
import json
import os
import re
import sqlite3
from contextlib import closing
import struct
import threading
import time
import zlib
from pathlib import Path
from core import local_data

TITULO='Jarvis · minha nuvem'
NOTA='Guarda os ajustes do seu Jarvis para qualquer computador. Não apague.'
LIMITE=3_600_000
ESPERA=150        # segundos entre envios: o site aceita dez arquivos a cada dez minutos
CONFERE=240
TAREFA=b'jrVs'    # pedaco proprio do PNG, ignorado por qualquer visualizador
ARQUIVOS=('atalhos_de_voz.json','telas_guardadas.json','habilidades.json','conexoes.json','local_tasks.json','reminders.json','gastos.json','habitos.json','compras.json','precos.json','task-plans.json','memory/long_term.json','memory/personality.json')
BANCOS=('memory/organizer.sqlite3','memory/resources.sqlite3','memory/routines.sqlite3','memory/conversations.sqlite3')
# Pertence a este computador, nao a pessoa.
DAQUI={'painel_remote_chat','astral_vidro','input_device','output_device','camera_index','os_system','qualidade_3d','video_compativel','video_modo','graphics_mode','spectro_recovery','voz_padrao_aplicada','last_check','last_hash','auto_download_updates','nuvem_desligada'}
SEGREDO=re.compile(r'key$|_key_|token|secret|senha|password|api_keys',re.I)


def _agora():return round(time.time(),3)


def _marca(value):return hashlib.sha256(value if isinstance(value,bytes) else json.dumps(value,sort_keys=True,ensure_ascii=False).encode()).hexdigest()[:24]


def _marca_de(name,value):
    """Banco: as mesmas paginas contam como iguais, mesmo com outro contador no cabecalho."""
    if name.startswith('banco:') and isinstance(value,str):
        data=bytearray(_sqlite_snapshot(base64.b64decode(value)));data[24:28]=bytes(4);data[92:100]=bytes(8);return _marca(bytes(data))
    return _marca(value)


def _sqlite_snapshot(data):
    if len(data)<100 or not data.startswith(b'SQLite format 3\x00'):
        raise ValueError('O backup contém um banco de dados inválido.')
    # SQLite cannot deserialize a WAL-mode header, even after backup() copied its committed pages.
    if data[18:20]==b'\x02\x02':return data[:18]+b'\x01\x01'+data[20:]
    return data


# -- cartao -------------------------------------------------------------------------
def _chunk(kind,data):return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data)&0xffffffff)


def embrulhar(png,data):
    """Poe os dados dentro da imagem, antes do fim dela."""
    end=png.rindex(b'IEND')-4;return png[:end]+_chunk(TAREFA,data)+png[end:]


def desembrulhar(png):
    if not png.startswith(b'\x89PNG\r\n\x1a\n'):raise ValueError('O arquivo da nuvem não é o cartão do Jarvis.')
    at=8
    while at+12<=len(png):
        size,kind=struct.unpack('>I4s',png[at:at+8]);data=png[at+8:at+8+size]
        if kind==TAREFA:
            if struct.unpack('>I',png[at+8+size:at+12+size])[0]!=zlib.crc32(kind+data)&0xffffffff:raise ValueError('O cartão da nuvem chegou danificado.')
            return data
        at+=12+size
    raise ValueError('O cartão da nuvem está sem dados.')


def cartao(name=''):
    """A imagem que a pessoa ve em Arquivos, no site."""
    from PIL import Image,ImageDraw,ImageFont
    from core import themes
    project=local_data.PROJECT
    try:colors=themes.current()['colors'];accent=colors['accent']
    except Exception:accent='#00ff41'
    picture=Image.new('RGB',(640,320),'#05090c');draw=ImageDraw.Draw(picture)
    try:
        theme=themes.current()['id'];found=next((path for path in (project/'resources/temas/previas').glob('*') if path.stem==theme),None)
        if found:scene=Image.open(found).convert('RGB');scale=max(640/scene.width,320/scene.height);scene=scene.resize((round(scene.width*scale),round(scene.height*scale)));picture.paste(scene.crop(((scene.width-640)//2,(scene.height-320)//2,(scene.width+640)//2,(scene.height+320)//2)));picture=Image.blend(picture,Image.new('RGB',(640,320),'#05090c'),.52);draw=ImageDraw.Draw(picture)
    except Exception:pass
    def font(size):
        for path in (*sorted((project/'resources/temas/fontes').rglob('*.ttf')),Path(r'C:\Windows\Fonts\segoeui.ttf')):
            try:return ImageFont.truetype(str(path),size)
            except OSError:continue
        return ImageFont.load_default()
    draw.text((36,40),'Jarvis',font=font(54),fill='#ffffff');draw.rectangle((38,112,98,116),fill=accent);draw.text((36,136),('Nuvem de '+name)[:34] if name else 'Minha nuvem',font=font(26),fill=accent);draw.text((36,238),'Seus ajustes em qualquer computador.',font=font(19),fill='#e4ecef');draw.text((36,266),'Não apague este arquivo.',font=font(19),fill='#a9b8bf')
    out=io.BytesIO();picture.quantize(128).save(out,'PNG',optimize=True);return out.getvalue()


# -- cifra ----------------------------------------------------------------------------
def _kek(pin,salt,params):
    return hashlib.scrypt(str(pin).strip().encode('utf-8'),salt=salt,n=int(params['n']),r=int(params['r']),p=int(params['p']),dklen=32,maxmem=256*1024*1024)


def _fechar(key,data,label):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    nonce=os.urandom(12);return base64.b64encode(nonce+AESGCM(key).encrypt(nonce,data,label.encode())).decode()


def _abrir(key,text,label):
    from cryptography.exceptions import InvalidTag
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    raw=base64.b64decode(text)
    try:return AESGCM(key).decrypt(raw[:12],raw[12:],label.encode())
    except InvalidTag:raise ValueError('PIN incorreto.') from None


class Nuvem:
    """Junta o que e da pessoa, compara com a conta e aplica o que e mais novo."""
    def __init__(self,account,client,root=None):
        self.account=account;self.client=client;self.root=Path(root or local_data.ROOT);self.path=self.root/'nuvem.json';self.key_path=self.root/'secrets/nuvem.bin';self.lock=threading.RLock()
        try:self.state=json.loads(self.path.read_text(encoding='utf-8'))
        except (OSError,ValueError):self.state={}
        self.state.setdefault('unidades',{});self._sent=0.;self._checked=0.;self.message='';self.novo=None
        self._owner=account.identifier;self._credential_key=None

    # -- o que e da pessoa --------------------------------------------------------
    def _key(self):
        from core import cofre
        try:return base64.b64decode(json.loads(cofre.read(self.key_path))['dek'])
        except Exception:return None

    def _config(self):return self.root/'api_keys.json'

    def coletar(self):
        """(comuns, secretas): nome -> conteudo. Nome ausente quer dizer apagado."""
        common,secret={},{}
        try:config=json.loads(self._config().read_text(encoding='utf-8'))
        except (OSError,ValueError):config={}
        for key,value in config.items():
            if key in DAQUI:continue
            if key=='plugin_config' and isinstance(value,dict):
                for name,item in value.items():(secret if any(SEGREDO.search(field) and item.get(field) for field in item) else common)[f'plugin:{name}']=item if isinstance(item,dict) else {}
            elif SEGREDO.search(key):
                if value:secret['config:'+key]=value
            else:common['config:'+key]=value
        for name in ARQUIVOS:
            try:common['arquivo:'+name]=base64.b64encode((self.root/name).read_bytes()).decode()
            except OSError:continue
        for name in BANCOS:
            data=self._banco(self.root/name)
            if data is not None:common['banco:'+name]=base64.b64encode(data).decode()
        from core import cofre
        folder=self.root/'secrets'
        for path in sorted(folder.glob('*.bin')) if folder.is_dir() else ():
            if path.name in ('conta_painel.bin','nuvem.bin','voz_padrao.bin'):continue
            try:data=self._segredo(path)
            except Exception:continue
            if data and data!=b'{}':secret['segredo:'+path.name]=base64.b64encode(data).decode()
        return common,secret

    @staticmethod
    def _segredo(path):
        from core import cofre
        data=path.read_bytes()
        if data.startswith(b'DPAPI1\n'):data=base64.b64decode(data.split(b'\n',1)[1].strip())
        return cofre.unseal(data)

    @staticmethod
    def _banco(path):
        if not path.is_file():return None
        try:
            with closing(sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True,timeout=4)) as source, closing(sqlite3.connect(':memory:')) as copy:
                source.backup(copy);data=_sqlite_snapshot(copy.serialize())
            return data if len(zlib.compress(data,6))<1_400_000 else None
        except (sqlite3.Error,OSError):return None

    def _carimbar(self,common,secret):
        """Anota a hora do que mudou aqui desde a ultima vez. Devolve se ha novidade."""
        units=self.state['unidades'];changed=False;now=_agora();seen=set();first=not self.state.get('visto')
        for name,value in (*common.items(),*secret.items()):
            seen.add(name);mark=_marca_de(name,value);old=units.get(name)
            if not old or old['m']!=mark:units[name]={'m':mark,'t':0. if first else max(now,(old or {}).get('t',0)+.001)};changed=True   # computador novo: o que ja esta na conta vale mais
        for name,old in units.items():
            if name not in seen and old['m'] and not name.startswith('banco:'):units[name]={'m':'','t':max(now,old['t']+.001)};changed=True
        if changed:self.state['pendente']=True
        return changed

    # -- pacote -------------------------------------------------------------------
    def empacotar(self,remoto,conta_key):
        common,secret=self.coletar();self._carimbar(common,secret);units=self.state['unidades'];old=remoto or {}
        legacy=old.get('cofre')
        protected=dict(old.get('cofre_conta') or {})
        secret_names=set(secret)|set((legacy or {}).get('itens',{}))|protected.keys()
        body={'v':1,'quando':_agora(),'de':_maquina(),'comum':{},'cofre':legacy,'cofre_conta':protected}
        for name,item in units.items():
            if name in secret_names or name.startswith('segredo:'):
                if name in secret or name in protected or (name.startswith('segredo:') and not item['m']):
                    previous=protected.get(name)
                    if previous is None or previous['t']<item['t']:
                        value=secret.get(name,common.get(name))
                        protected[name]={'t':item['t'],'c':_fechar(conta_key,json.dumps(value).encode(),'conta:'+name)}
                continue
            body['comum'][name]={'t':item['t'],'v':common.get(name)}
        # Unidades que so o outro computador conhece seguem como estavam.
        for name,item in (old.get('comum') or {}).items():
            if name not in units and name not in secret_names:body['comum'][name]=item
        return body

    def aplicar(self,body,conta_key=None):
        """Aplica os itens novos e conta os itens ainda presos no formato antigo."""
        common,secret=self.coletar();self._carimbar(common,secret);units=self.state['unidades'];done=[];locked=0;key=self._key();vault=body.get('cofre') or {};config={};plugins={}
        protected=body.get('cofre_conta') or {}
        credentials={}
        if protected:
            try:
                credentials={name:json.loads(_abrir(conta_key,item['c'],'conta:'+name)) for name,item in protected.items()}
            except (ValueError,TypeError) as error:
                raise ValueError('Não consegui abrir as conexões protegidas da conta.') from error
        fresh=[(name,item['t'],lambda item=item:item.get('v')) for name,item in (body.get('comum') or {}).items() if name not in protected]
        fresh.extend((name,item['t'],lambda name=name:credentials[name]) for name,item in protected.items())
        for name,item in (vault.get('itens') or {}).items():
            if name in protected:continue
            if key is None:locked+=1;continue
            fresh.append((name,item['t'],lambda item=item,name=name:json.loads(_abrir(key,item['c'],name))))
        for name,stamp,read in fresh:
            mine=units.get(name)
            if mine and (mine['t']>stamp or mine['t']==stamp and self.state.get('visto')):continue
            if not _conhecida(name):continue
            try:value=read()
            except ValueError:locked+=1;continue
            if mine and value is not None and mine['m']==_marca_de(name,value):units[name]={'m':mine['m'],'t':stamp};continue
            kind,_,rest=name.partition(':')
            if kind=='config':config[rest]=value
            elif kind=='plugin':plugins[rest]=value
            else:self._gravar(kind,rest,value)
            units[name]={'m':_marca_de(name,value) if value is not None else '','t':stamp};done.append(name)
        if config or plugins:
            from memory.config_manager import mutate_config
            def merge(data):
                for field,value in config.items():
                    if field in DAQUI:continue
                    data.pop(field,None) if value is None else data.update({field:value})
                if plugins:
                    store=data.get('plugin_config') if isinstance(data.get('plugin_config'),dict) else {}
                    for field,value in plugins.items():store.pop(field,None) if value is None else store.update({field:value})
                    data['plugin_config']=store
            mutate_config(merge,path=self._config())
        self.state.update(trancados=locked,visto=True);self._save();return done,locked

    def _gravar(self,kind,name,value):
        from core import cofre
        path=(self.root/'secrets'/name) if kind=='segredo' else self.root/name
        if value is None:
            if kind=='segredo':cofre.write(path,b'{}')
            elif kind=='arquivo' and path.is_file():path.replace(path.with_suffix(path.suffix+'.antes'))
            return
        data=base64.b64decode(value)
        if kind=='segredo':cofre.write(path,data)
        elif kind=='banco':
            path.parent.mkdir(parents=True,exist_ok=True);mine=self._banco(path)
            if mine:local_data.atomic_write(path.with_suffix('.antes'),mine)
            try:
                with closing(sqlite3.connect(':memory:')) as source:
                    source.deserialize(_sqlite_snapshot(data))
                    source.execute('SELECT name FROM sqlite_schema LIMIT 1').fetchall()
                    with closing(sqlite3.connect(path,timeout=8)) as target:source.backup(target)
            except sqlite3.Error as error:
                raise ValueError('Não consegui restaurar um banco da cópia. O backup anterior foi mantido.') from error
        else:
            if path.is_file():local_data.atomic_write(path.with_suffix(path.suffix+'.antes'),path.read_bytes())
            local_data.atomic_write(path,data)

    def _save(self):local_data.atomic_write(self.path,json.dumps(self.state,ensure_ascii=False).encode('utf-8'))

    # -- site ---------------------------------------------------------------------
    def _token(self):
        if not self.account.connected:raise ValueError('A conta do Painel não está conectada.')
        owner=self.account.identifier
        if self._owner and owner!=self._owner:raise ValueError('A conta mudou. Reabra o Jarvis para sincronizar.')
        self._owner=owner
        return self.account.token

    def _chave_da_conta(self):
        token=self._token()
        if self._credential_key is None:
            envelope,_=self.client.call('POST','/jarvis/backup/key',token,{})
            key=base64.b64decode(envelope['key'],validate=True)
            if len(key)!=32:raise ValueError('Não consegui abrir a proteção do backup na conta.')
            self._credential_key=key
        return self._credential_key

    def _achar(self):
        """O cartao desta conta no site: pelo id guardado ou, no computador novo, pelo nome."""
        from core.painel_api import Refused
        token=self._token();known=self.state.get('arquivo')
        if known:
            try:return self.client.call('GET','/files/'+known,token)[0]
            except Refused:self.state.pop('arquivo',None)
        found=[item for item in self.client.call('GET','/files?limit=100&q=Jarvis',token)[0].get('items',[]) if item.get('owner_id')==self.account.identifier and item.get('title')==TITULO and item.get('visibility')=='private']
        if not found:return None
        found.sort(key=lambda item:str(item.get('created_at')));self.state['arquivo']=found[0]['id'];return found[0]

    def baixar(self,item=None):
        item=item or self._achar()
        if not item:return None
        data=self.client.download(self._token(),'/files/raw/'+item['id'],LIMITE+400_000);body=json.loads(zlib.decompress(desembrulhar(data)))
        if body.get('v')!=1:raise ValueError('O cartão da nuvem é de uma versão mais nova do Jarvis. Atualize este aqui.')
        return body

    def sincronizar(self,enviar=True,*,origem="automatic"):
        """Uma volta completa: traz o que ha de novo, junta e, se algo mudou aqui, manda."""
        with self.lock:
            conta_key=self._chave_da_conta()
            item=self._achar();stamp=(item or {}).get('replaced_at') or (item or {}).get('created_at');body=None;done=[];locked=self.state.get('trancados',0)
            if item and (stamp!=self.state.get('versao') or not self.state.get('enviado')):
                body=self.baixar(item);done,locked=self.aplicar(body,conta_key)
                self.state.update(versao=stamp,credenciais='cofre_conta' in body)
            common,secret=self.coletar();changed=self._carimbar(common,secret) or self.state.get('pendente',True) or not self.state.get('credenciais')
            self.state['pendente']=changed;self._checked=time.monotonic();result={'trouxe':len(done),'nomes':done,'trancados':locked,'mandou':False}
            if enviar and changed and (not item or time.monotonic()-self._sent>ESPERA or not self._sent):
                if item and body is None:body=self.baixar(item)
                pack=zlib.compress(json.dumps(self.empacotar(body,conta_key),ensure_ascii=False,separators=(',',':')).encode('utf-8'),9);picture=embrulhar(cartao(self.account.name),pack)
                if len(picture)>LIMITE:raise ValueError('Os dados passaram do tamanho que o site aceita.')
                fields={'title':TITULO,'description':NOTA,'visibility':'private','jarvis_backup_origin':origem,'jarvis_backup_credentials':'true'}
                if item:fields['replace_file_id']=item['id']
                sent=self.client.upload(self._token(),fields,('jarvis-nuvem.png',picture,'image/png'))
                self.state.update(arquivo=sent['id'],enviado=_agora(),pendente=False,visto=True,credenciais=True);self._sent=time.monotonic();fresh=self.client.call('GET','/files/'+sent['id'],self._token())[0];self.state['versao']=fresh.get('replaced_at') or fresh.get('created_at');result['mandou']=True
            self._save();return result

    def precisa(self):
        """Vale a pena uma volta agora?"""
        if desligada() or not self.account.connected:return False
        if time.monotonic()-self._checked>CONFERE or not self._checked:return True
        return self.state.get('pendente') and time.monotonic()-self._sent>ESPERA or self._mudou()

    def salvar_agora(self):
        with self.lock:
            if desligada():raise ValueError('O backup está desativado no Jarvis.')
            self._sent=0.
            self.state['pendente']=True
            result=self.sincronizar(origem='manual')
            self.message=''
            return result

    def _mudou(self):
        """Olha so as datas dos arquivos: barato o bastante para rodar sempre."""
        mark=[]
        for name in ('api_keys.json',*ARQUIVOS,*BANCOS):
            try:info=(self.root/name).stat();mark.append((name,info.st_mtime_ns,info.st_size))
            except OSError:continue
        try:mark+=[(path.name,path.stat().st_mtime_ns) for path in sorted((self.root/'secrets').glob('*.bin'))]
        except OSError:pass
        old,self._datas=getattr(self,'_datas',None),mark;return old is not None and old!=mark and time.monotonic()-self._sent>ESPERA

    # -- PIN ----------------------------------------------------------------------
    def abrir_com_pin(self,pin):
        """No computador novo: o PIN abre o cofre e as conexoes voltam."""
        from core import cofre
        with self.lock:
            body=self.baixar();vault=(body or {}).get('cofre') or {}
            if not vault.get('chave'):raise ValueError('Ainda não há conexões guardadas nesta conta.')
            info=vault['kdf'];key=_abrir(_kek(pin,base64.b64decode(info['sal']),info),vault['chave'],'chave')
            cofre.write(self.key_path,json.dumps({'dek':base64.b64encode(key).decode()}).encode())
            done,_=self.aplicar(body,self._chave_da_conta());self.state['pendente']=True;self._sent=0.;self._save()
            return [name for name in done if name.startswith(('segredo:','config:','plugin:'))]

    def estado(self):
        return {'ligada':not desligada(),'arquivo':bool(self.state.get('arquivo')),'enviado':self.state.get('enviado'),'trancados':self.state.get('trancados',0),'pendente':bool(self.state.get('pendente')),'aviso':self.message}


def _conhecida(name):
    """So nomes desta lista entram no disco: o pacote nao escolhe caminhos."""
    kind,_,rest=name.partition(':')
    if kind=='arquivo':return rest in ARQUIVOS
    if kind=='banco':return rest in BANCOS
    if kind=='segredo':return bool(re.fullmatch(r'[A-Za-z0-9_]{1,80}\.bin',rest)) and rest not in ('conta_painel.bin','nuvem.bin','voz_padrao.bin')
    return kind in ('config','plugin') and bool(re.fullmatch(r'[A-Za-z0-9_.-]{1,80}',rest))


def _maquina():
    import platform
    return hashlib.sha256(platform.node().encode()).hexdigest()[:8]


def desligada():
    from memory.config_manager import load_api_keys
    return load_api_keys().get('nuvem_desligada') is True


_shared=None


def nuvem(client=None):
    global _shared
    if _shared is None:
        from core.conta_painel import account
        from core.painel_api import PanelClient
        _shared=Nuvem(account(),client or PanelClient())
    return _shared
