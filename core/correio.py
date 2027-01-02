"""E-mail de verdade: ler, responder, enviar, arquivar e apagar, pela senha de app.

Nao exige criar projeto no Google. A pessoa gera uma senha de app na propria conta, cola
em Conexoes, e ela fica guardada no cofre do Windows. Ler usa PEEK: nada vira lido ate a
pessoa mandar. Toda mudanca e conferida no servidor antes de ser dada como feita.
"""
import email
import email.policy
import html
import imaplib
import json
import re
import smtplib
import ssl
import threading
import time
from datetime import datetime,timezone
from email.message import EmailMessage
from email.utils import formatdate,getaddresses,make_msgid,parseaddr,parsedate_to_datetime
from core import cofre
from core.local_data import ROOT

ARQUIVO=ROOT/'secrets/correio.bin'
GMAIL=('imap.gmail.com',993,'smtp.gmail.com',465)
SERVIDORES={'gmail.com':GMAIL,'googlemail.com':GMAIL,'yahoo.com':('imap.mail.yahoo.com',993,'smtp.mail.yahoo.com',465),'yahoo.com.br':('imap.mail.yahoo.com',993,'smtp.mail.yahoo.com',465),'icloud.com':('imap.mail.me.com',993,'smtp.mail.me.com',587),'me.com':('imap.mail.me.com',993,'smtp.mail.me.com',587),
    'uol.com.br':('imap.uol.com.br',993,'smtps.uol.com.br',465),'bol.com.br':('imap.bol.com.br',993,'smtps.bol.com.br',465),'terra.com.br':('imap.terra.com.br',993,'smtp.terra.com.br',465),'zoho.com':('imap.zoho.com',993,'smtp.zoho.com',465)}
SENHA_DE_APP='https://myaccount.google.com/apppasswords'
PASSOS=('Na página que abri, entre na sua conta do Google.','Se ela pedir, ligue a verificação em duas etapas; sem ela o Google não mostra senhas de app.','Dê o nome Jarvis e clique em Criar.','Copie as 16 letras e cole em Configurações, Conexões, E-mail, junto do seu endereço.')
_lock=threading.RLock();_open={'imap':None,'at':0.,'box':None,'who':''}


class Falta(ValueError):
    """Ainda nao ha e-mail ligado."""


def dados():
    try:value=json.loads(cofre.read(ARQUIVO));return value if value.get('email') and value.get('senha') else None
    except Exception:return None


def status():
    value=dados();return {'connected':bool(value),'email':value['email'] if value else ''}


def servidor(address):
    domain=address.rpartition('@')[2].lower()
    if domain in ('hotmail.com','outlook.com','live.com','msn.com','hotmail.com.br','outlook.com.br'):raise ValueError('A Microsoft não aceita mais senha de app no Outlook e no Hotmail. Use a conexão Outlook, nas Conexões.')
    return SERVIDORES.get(domain,GMAIL if not domain else ('imap.'+domain,993,'smtp.'+domain,465))


def _tls():
    context=ssl.create_default_context()
    try:import certifi;context.load_verify_locations(certifi.where())
    except (ImportError,OSError):pass
    return context


def _imap(value):
    host,port=value['imap'];client=imaplib.IMAP4(host,port,timeout=20) if value.get('sem_tls') else imaplib.IMAP4_SSL(host,port,ssl_context=_tls(),timeout=20)
    client.login(value['email'],value['senha']);return client


def _smtp(value):
    host,port=value['smtp']
    if value.get('sem_tls'):return smtplib.SMTP(host,port,timeout=20)
    if port==465:client=smtplib.SMTP_SSL(host,port,timeout=20,context=_tls())
    else:client=smtplib.SMTP(host,port,timeout=20);client.starttls(context=_tls())
    client.login(value['email'],value['senha']);return client


def _motivo(error,address=''):
    text=str(error);google=servidor(address)==GMAIL if address else False
    if isinstance(error,(imaplib.IMAP4.error,smtplib.SMTPAuthenticationError)) and re.search(r'AUTHENTICATIONFAILED|Invalid credentials|Application-specific|Username and Password|authentication failed|535',text,re.I):
        return 'O servidor recusou a senha. '+('No Gmail vale só a senha de app de 16 letras, não a senha normal da conta.' if google else 'Confira o endereço e a senha de app.')
    if isinstance(error,(OSError,TimeoutError)):return 'Não consegui falar com o servidor de e-mail. Confira a internet.'
    return 'O servidor de e-mail recusou: '+text[:160]


def conectar(address,password,host=None):
    """Entra de verdade na leitura e no envio antes de guardar qualquer coisa."""
    address=str(address or '').strip();password=str(password or '').strip()
    if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',address):raise ValueError('Confira o endereço de e-mail.')
    if not password:raise ValueError('Cole a senha de app.')
    place=host or servidor(address);value={'email':address,'senha':password.replace(' ','') if place==GMAIL or len(password.replace(' ',''))==16 else password,'imap':[place[0],place[1]],'smtp':[place[2],place[3]],**({'sem_tls':True} if len(place)>4 and place[4] else {})}
    try:client=_imap(value);client.logout();sender=_smtp(value);sender.noop();sender.quit()
    except (imaplib.IMAP4.error,smtplib.SMTPException,OSError) as error:raise ValueError(_motivo(error,address)) from None
    fechar();cofre.write(ARQUIVO,json.dumps(value).encode('utf-8'));return {'ok':True,'email':address}


def esquecer():fechar();ARQUIVO.unlink(missing_ok=True)


def fechar():
    with _lock:
        client=_open['imap'];_open.update(imap=None,box=None)
        if client is not None:
            try:client.logout()
            except Exception:pass


class _Sessao:
    """Uma conexao reaproveitada por alguns minutos; quem cai volta uma vez."""
    def __enter__(self):
        _lock.acquire()
        try:
            value=dados()
            if not value:raise Falta('Nenhum e-mail ligado ainda.')
            client=_open['imap']
            if client is not None and (_open['who']!=value['email'] or time.monotonic()-_open['at']>240 or not self._alive(client)):fechar();client=None
            if client is None:
                try:client=_imap(value)
                except (imaplib.IMAP4.error,OSError) as error:raise ValueError(_motivo(error,value['email'])) from None
                _open.update(imap=client,box=None,who=value['email'])
            _open['at']=time.monotonic();self.client=client;self.value=value;return self
        except BaseException:_lock.release();raise

    @staticmethod
    def _alive(client):
        try:return client.noop()[0]=='OK'
        except Exception:return False

    def __exit__(self,kind,error,trace):
        if kind and issubclass(kind,(imaplib.IMAP4.error,OSError)) :
            fechar();_lock.release();raise ValueError(_motivo(error,self.value['email'])) from None
        _lock.release()

    def box(self,name='INBOX',write=False):
        want=(name,write)
        if _open['box']!=want:
            code,_=self.client.select('"'+name.replace('"','')+'"',readonly=not write)
            if code!='OK':raise ValueError('Não abri a caixa '+name+'.')
            _open['box']=want
        return self.client

    @property
    def gmail(self):return 'X-GM-EXT-1' in self.client.capabilities or self.value['imap'][0]=='imap.gmail.com'

    def special(self,flag,names):
        """Pasta da lixeira ou de tudo, em qualquer idioma."""
        for row in self.client.list()[1] or []:
            text=row.decode('utf-8','replace') if isinstance(row,bytes) else '';name=re.search(r'"?([^"]+)"?\s*$',text.partition(') ')[2].partition(' ')[2])
            if name and (flag.lower() in text.lower() or name[1].lower() in names):return name[1]
        return None


def _texto(message):
    """Corpo legivel: texto puro quando existe; HTML sem marcacao quando nao."""
    plain=rich='';files=[]
    for part in message.walk():
        if part.is_multipart():continue
        name=part.get_filename();kind=part.get_content_type()
        if name or part.get_content_disposition()=='attachment':files.append({'nome':str(name or kind)[:120],'tipo':kind,'kb':round(len(part.get_payload(decode=True) or b'')/1024)});continue
        if kind not in ('text/plain','text/html'):continue
        try:body=part.get_content()
        except (LookupError,UnicodeError,KeyError):body=(part.get_payload(decode=True) or b'').decode('utf-8','replace')
        if kind=='text/plain' and not plain:plain=body
        elif kind=='text/html' and not rich:rich=body
    if not plain.strip() and rich:
        body=re.sub(r'(?is)<(style|script|head|title)\b.*?</\1>','',rich);body=re.sub(r'(?i)<br\s*/?>|</(?:p|div|tr|li|h\d)>','\n',body);plain=html.unescape(re.sub(r'(?s)<[^>]+>',' ',body))
    plain=re.sub(r'[ \t\u200b\u200c\u00ad\u034f]+',' ',plain.replace('\r',''));return re.sub(r'\n\s*\n\s*(?:\n\s*)+','\n\n',plain).strip(),files


def sem_citacao(text):
    """So o que a pessoa escreveu agora, sem a conversa antiga colada embaixo."""
    cut=re.search(r'\n\s*(?:Em .{4,90}escreveu:|On .{4,90}wrote:|-{2,} ?(?:Mensagem original|Original Message|Forwarded|Mensagem encaminhada)|_{10,}|De: .+\n(?:Enviad|Data|Sent)|>)',text,re.I);return text[:cut.start()].strip() if cut and cut.start()>0 else text


def _quando(raw):
    try:moment=parsedate_to_datetime(raw)
    except (ValueError,TypeError):return '',''
    if moment.tzinfo is None:moment=moment.replace(tzinfo=timezone.utc)
    local=moment.astimezone();return local.strftime('%d/%m às %H:%M'),moment.astimezone(timezone.utc).isoformat()


def _resumo(uid,message,flags,labels=''):
    name,address=parseaddr(str(message.get('From','')));shown,order=_quando(str(message.get('Date','')));body,files=_texto(message)
    return {'id':uid,'de':(name or address)[:100],'endereco':address[:160],'assunto':' '.join(str(message.get('Subject','') or '(sem assunto)').split())[:200],'previa':' '.join(sem_citacao(body).split())[:220],'quando':shown,'ordem':order,'lido':'\\Seen' in flags,'anexos':[item['nome'] for item in files],
        'automatico':bool(message.get('List-Unsubscribe') or message.get('List-Id') or str(message.get('Auto-Submitted','no')).lower()!='no' or re.search(r'no-?reply|nao-?responda|notifica|newsletter',address,re.I))}


def _consulta(said,gmail):
    """A frase da pessoa em busca do servidor."""
    said=str(said or '').strip()
    if gmail:return ('X-GM-RAW','"'+(said or 'in:inbox is:unread').replace('\\','').replace('"','\\"')+'"')
    if not said or said in ('is:unread','nao lidos'):return ('UNSEEN',)
    who=re.match(r'from:(\S+)$',said);return ('FROM',f'"{who[1]}"') if who else ('CHARSET','UTF-8','TEXT','"'+said.replace('"','')+'"')


def listar(said='',limit=10):
    """Os mais novos primeiro. Sem busca, os nao lidos da caixa de entrada."""
    with _Sessao() as s:
        client=s.box();query=_consulta(said,s.gmail)
        if any(ord(char)>127 for item in query for char in item):
            # Acento vai como literal; o protocolo antigo so aceita ASCII na linha.
            if s.gmail:client.literal=said.encode('utf-8');code,data=client.uid('SEARCH','CHARSET','UTF-8','X-GM-RAW')
            else:client.literal=said.encode('utf-8');code,data=client.uid('SEARCH','CHARSET','UTF-8','TEXT')
        else:code,data=client.uid('SEARCH',*query)
        if code!='OK':raise ValueError('O servidor não aceitou essa busca.')
        ids=(data[0] or b'').split();chosen=ids[-max(1,min(40,int(limit))):][::-1];rows=[]
        if chosen:
            code,parts=client.uid('FETCH',b','.join(chosen).decode(),'(UID FLAGS BODY.PEEK[HEADER] BODY.PEEK[TEXT]<0.60000>)');packs={}
            for part in parts:
                if isinstance(part,tuple):
                    head=part[0].decode('ascii','replace');uid=re.search(r'UID (\d+)',head);key=uid[1] if uid else last
                    last=key;pack=packs.setdefault(key,{'flags':'','head':b'','text':b''});flags=re.search(r'FLAGS \(([^)]*)\)',head)
                    if flags:pack['flags']=flags[1]
                    pack['head' if 'HEADER' in head else 'text']=part[1]
            for uid in chosen:
                pack=packs.get(uid.decode())
                if pack:rows.append(_resumo(uid.decode(),email.message_from_bytes(pack['head']+pack['text'],policy=email.policy.default),pack['flags']))
        return {'total':len(ids),'mensagens':rows,'conta':s.value['email']}


def _baixar(client,uid):
    code,data=client.uid('FETCH',str(uid),'(FLAGS BODY.PEEK[])');part=next((item for item in data or [] if isinstance(item,tuple)),None)
    if code!='OK' or part is None:raise ValueError('Esse e-mail não está mais na caixa de entrada.')
    return email.message_from_bytes(part[1],policy=email.policy.default),' '.join(row.decode('ascii','replace') for row in [part[0],*(item for item in data if isinstance(item,bytes))])


def ler(uid,limit=12000):
    with _Sessao() as s:
        message,flags=_baixar(s.box(),uid);body,files=_texto(message);short=sem_citacao(body);out=_resumo(str(uid),message,flags);out.pop('previa');out.pop('ordem')
        return {**out,'para':str(message.get('To',''))[:300],'texto':short[:limit],**({'continua':True} if len(short)>limit else {}),**({'tem_conversa_anterior':True} if len(body)-len(short)>40 else {}),'anexos':files}


def _enviar(value,message):
    try:client=_smtp(value)
    except (smtplib.SMTPException,OSError) as error:raise ValueError(_motivo(error,value['email'])+' Nada foi enviado.') from None
    try:refused=client.send_message(message)
    except smtplib.SMTPException as error:raise ValueError('O servidor não aceitou o envio: '+str(error)[:160]) from None
    except OSError:
        # Caiu no meio: a copia em Enviados diz se foi.
        if _em_enviados(message['Message-ID']):return
        raise ValueError('A conexão caiu durante o envio e não achei a cópia em Enviados. Provavelmente não saiu: conte isso e pergunte se mando de novo.') from None
    finally:
        try:client.quit()
        except Exception:pass
    if refused:raise ValueError('O servidor recusou: '+', '.join(refused))


def _nova(value,to,subject,text,files=()):
    from pathlib import Path
    message=EmailMessage(policy=email.policy.SMTP);message['From']=value['email'];message['To']=to;message['Subject']=' '.join(str(subject or '').split())[:240];message['Date']=formatdate(localtime=True);message['Message-ID']=make_msgid(domain=value['email'].rpartition('@')[2]);message.set_content(str(text).strip()+'\n')
    total=0
    for path in files:
        import mimetypes
        path=Path(path);data=path.read_bytes();total+=len(data)
        if total>24_000_000:raise ValueError('Os anexos passam de 24 MB. Mande por link.')
        kind,_,sub=(mimetypes.guess_type(path.name)[0] or 'application/octet-stream').partition('/');message.add_attachment(data,maintype=kind,subtype=sub,filename=path.name)
    return message


def enviar(to,subject,text,files=()):
    value=dados()
    if not value:raise Falta('Nenhum e-mail ligado ainda.')
    people=[address for _,address in getaddresses([str(to)]) if re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',address)]
    if not people:raise ValueError('Preciso do endereço de e-mail completo de quem recebe.')
    if not str(text or '').strip():raise ValueError('O e-mail está vazio.')
    message=_nova(value,', '.join(people),subject or '(sem assunto)',text,files);_enviar(value,message)
    return {'para':people,'assunto':message['Subject'],'aceito_pelo_servidor':True,'em_enviados':_em_enviados(message['Message-ID'])}


def _em_enviados(identifier):
    """Procura a copia em Enviados; None quando o servidor nao guarda ou demora."""
    try:
        with _Sessao() as s:
            name=s.special('\\Sent',('sent','enviados','sent items','itens enviados','[gmail]/e-mails enviados','[gmail]/sent mail'))
            if not name:return None
            for _ in range(4):
                client=s.box(name);_open['box']=None;code,data=client.uid('SEARCH','HEADER','Message-ID',f'"{identifier}"')
                if code=='OK' and data[0]:return True
                time.sleep(.6)
    except ValueError:pass
    return None


def responder(uid,text,files=()):
    """Na mesma conversa, para quem escreveu. Depois marca como lido e respondido."""
    if not str(text or '').strip():raise ValueError('A resposta está vazia.')
    with _Sessao() as s:
        original,_=_baixar(s.box(),uid);value=s.value
    name,address=parseaddr(str(original.get('Reply-To') or original.get('From') or ''))
    if not address:raise ValueError('Esse e-mail não tem endereço para resposta.')
    subject=str(original.get('Subject') or '');subject=subject if re.match(r'\s*(?:re|res|resp)\s*:',subject,re.I) else 'Re: '+subject;message=_nova(value,address,subject,text,files);identifier=' '.join(str(original.get('Message-ID') or '').split())
    if identifier:message['In-Reply-To']=identifier;message['References']=(' '.join(str(original.get('References') or '').split())+' '+identifier).strip()[-900:]
    _enviar(value,message)
    try:_marcar(uid,'+FLAGS','(\\Seen \\Answered)')
    except ValueError:pass
    return {'para':address,'nome':name or address,'assunto':message['Subject'],'aceito_pelo_servidor':True,'em_enviados':_em_enviados(message['Message-ID'])}


def _flags(client,uid):
    code,data=client.uid('FETCH',str(uid),'(FLAGS)');text=' '.join(row.decode('ascii','replace') for row in data or [] if isinstance(row,bytes));return text if 'FLAGS' in text else None


def _marcar(uid,operation,flags):
    with _Sessao() as s:
        client=s.box(write=True);client.uid('STORE',str(uid),operation,flags);_open['box']=None;s.box();return _flags(s.client,uid) or ''


def marcar(uid,how='lida'):
    operation,flag={'lida':('+FLAGS','\\Seen'),'nao_lida':('-FLAGS','\\Seen'),'estrela':('+FLAGS','\\Flagged')}[how];seen=_marcar(uid,operation,f'({flag})');return (flag in seen)==(operation[0]=='+')


def tirar(uid,trash=False):
    """Arquiva ou manda para a lixeira do e-mail e confere que saiu da caixa de entrada."""
    with _Sessao() as s:
        target=s.special('\\Trash',('trash','lixeira','deleted','deleted items','itens excluídos')) if trash else s.special('\\Archive' if not s.gmail else '\\All',('archive','arquivo','arquivados','all mail'))
        if not target:raise ValueError('Não achei a pasta '+('da lixeira' if trash else 'de arquivo')+' nesse e-mail.')
        client=s.box(write=True)
        if 'MOVE' in client.capabilities:code,_=client.uid('MOVE',str(uid),'"'+target+'"')
        else:
            code,_=client.uid('COPY',str(uid),'"'+target+'"')
            if code=='OK':client.uid('STORE',str(uid),'+FLAGS','(\\Deleted)');client.expunge()
        _open['box']=None;s.box()
        if code!='OK':raise ValueError('O servidor não deixou mover esse e-mail para '+target+'. Ele continua na caixa de entrada.')
        return _flags(s.client,uid) is None
