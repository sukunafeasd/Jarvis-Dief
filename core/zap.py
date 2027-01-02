"""WhatsApp inteiro: todas as conversas, todas as mensagens, busca antiga, audio, foto e resposta.

Le por dados, direto do proprio WhatsApp Web ligado pela pessoa, e nao pelo desenho da tela.
Nada fica adivinhado: nome que serve para duas pessoas vira pergunta, e enviado so e dito
depois que o servidor do WhatsApp recebeu.
"""
import base64
import re
import time
from datetime import datetime
from core.poder import plain
from core.whatsapp_web import SemDentro,SemLigacao,transport

_ultima={}        # conversa aberta por ultimo: id, nome e a mensagem mais antiga ja lida


def quando(stamp):
    """'14:32', 'ontem 14:32', '12/03 14:32' ou com ano, no horario da pessoa."""
    if not stamp:return ''
    moment=datetime.fromtimestamp(stamp);days=(datetime.now().date()-moment.date()).days
    return f'{moment:%H:%M}' if not days else f'ontem {moment:%H:%M}' if days==1 else f'{moment:%d/%m %H:%M}' if moment.year==datetime.now().year else f'{moment:%d/%m/%Y %H:%M}'


def conversas(limite=30,novas=False,nome='',grupos=True,pessoas=True,via=None):
    use=via or transport
    try:data=use.dentro('conversas',{'limite':max(1,min(200,limite)),'soNovas':bool(novas),'nome':nome,'grupos':grupos,'pessoas':pessoas})
    except SemDentro:
        old=_pagina(use,'unread',limite=min(30,limite));rows=old['chats'];return {'total':len(rows),'novas':sum(row.get('unread_count') or 1 for row in rows),'so_novas':True,'conversas':[{'id':row['contact'],'nome':row['contact'],'grupo':False,'novas':row.get('unread_count') or 1,'previa':row.get('preview') or '','quando':0,'hora':row.get('time') or ''} for row in rows]}
    return {**data,'conversas':[{**row,'hora':quando(row['quando'])} for row in data['conversas']]}


def _pagina(use,action,who='',text='',limite=10):
    """O caminho reserva: ler o que esta desenhado, quando o WhatsApp mudou por dentro."""
    result=use.pela_pagina(action,who,text,limite)
    if result.get('needs_link') or result.get('connected') is False:raise SemLigacao(result.get('error') or 'O WhatsApp ainda não está ligado.')
    if not result.get('ok') and action!='send':raise ValueError(result.get('error') or 'O WhatsApp não respondeu.')
    return result


def pessoa(nome,enviar=False,via=None):
    """Uma conversa pelo nome, apelido, grupo ou telefone. Duvida de verdade vira pergunta."""
    said=' '.join(str(nome or '').split())
    if re.fullmatch(r'\S+@(?:c\.us|g\.us|lid|s\.whatsapp\.net)',said):return {'id':said,'nome':_ultima.get('nome','') if _ultima.get('id')==said else said,'outros':[]}
    wanted=re.sub(r'^(?:o|a|os|as|meu|minha|do|da|de|pro|pra|grupo (?:da|do|de)?)\s+','',said,flags=re.I) or said
    if not wanted:raise ValueError('Diga o nome da pessoa ou do grupo.')
    found=(via or transport).dentro('achar',wanted) or (said!=wanted and (via or transport).dentro('achar',said)) or []
    if not found:
        near=parecidas(wanted,via);raise ValueError(f'Não achei "{said}" no WhatsApp.'+(' Parecidos: '+', '.join(near)+'.' if near else ' Diga o nome como está salvo, ou o número com DDD.'))
    best=found[0]['nota'];top=[row for row in found if row['nota']>=best-.6]
    # Duas pessoas servem: para mandar, pergunta. Para ler, vale a conversa mais recente.
    if len(top)>1 and enviar and plain(top[0]['nome'])!=plain(wanted):raise ValueError('Qual delas? '+', '.join(row['nome'] for row in top[:5])+'.')
    chosen=max(top,key=lambda row:(row['nota']>=4,row['quando'])) if len(top)>1 else found[0];return {**chosen,'outros':[row['nome'] for row in top if row is not chosen][:4]}


def parecidas(nome,via=None):
    import difflib
    try:names=[row['nome'] for row in (via or transport).dentro('conversas',{'limite':150})['conversas']]
    except ValueError:return []
    keys={plain(name):name for name in names};return [keys[key] for key in difflib.get_close_matches(plain(nome),list(keys),4,.6)]


def _mensagem(row):
    kind=row.get('tipo') or '';clock=f" de {int(row['segundos'])//60}:{int(row['segundos'])%60:02d}" if row.get('segundos') else '';label=f"[{kind}{clock}{' '+row['arquivo'] if row.get('arquivo') else ''}]" if kind else ''
    return {'de':row['autor'],'hora':quando(row['quando']),'texto':' '.join(part for part in (label,row['texto']) if part) or '[sem texto]','id':row['id'],**({'responde_a':row['responde_a']['autor']+': '+row['responde_a']['texto']} if row.get('responde_a') else {}),**({'encaminhada':True} if row.get('encaminhada') else {}),**({'visto':row['visto']} if 'visto' in row else {})}


def ler(nome,limite=20,novas=False,antigas=False,marcar=True,via=None):
    """As mensagens, da mais velha para a mais nova. `antigas` continua de onde a leitura parou."""
    use=via or transport
    try:who=pessoa(nome,via=via) if nome else dict(_ultima) if _ultima else None
    except SemDentro:
        old=_pagina(use,'read_chat',nome,limite=min(60,limite));rows=[{'id':str(row.get('id') or n),'de':'você' if row['direction']=='outgoing' else row.get('author') or old.get('contact') or nome,'hora':str(row.get('sent_at') or ''),'texto':row.get('text') or '['+(row.get('kind') or 'mídia')+']'} for n,row in enumerate(old['messages'])]
        return {'id':old.get('contact') or nome,'nome':old.get('contact') or nome,'grupo':False,'novas':0,'mensagens':rows,'chegou_no_comeco':False}
    if not who:raise ValueError('Diga de quem é a conversa.')
    before=_ultima.get('antes','') if antigas and _ultima.get('id')==who['id'] else ''
    data=(via or transport).dentro('mensagens',who['id'],{'limite':max(1,min(500,limite)),'antes':before,'novas':bool(novas)},seconds=150);rows=[_mensagem(row) for row in data['mensagens']]
    _ultima.clear();_ultima.update(id=data['id'],nome=data['nome'],antes=rows[0]['id'] if rows else before)
    if marcar and data['novas'] and not before:
        try:(via or transport).dentro('lida',data['id'],seconds=15)
        except ValueError:pass
    return {'id':data['id'],'nome':data['nome'],'grupo':data['grupo'],'novas':data['novas'],'mensagens':rows,'chegou_no_comeco':data['comeco'],**({'outros_com_nome_parecido':who['outros']} if who.get('outros') else {})}


def procurar(texto,nome='',limite=20,via=None):
    """Acha em todas as conversas, inclusive antigas, ou so na de uma pessoa."""
    words=' '.join(str(texto or '').split())
    if not words:raise ValueError('Diga a palavra ou a frase que eu procuro.')
    who=pessoa(nome,via=via) if nome else None;data=(via or transport).dentro('procurar',words,{'id':who['id'] if who else '','limite':max(1,min(60,limite))},seconds=120)
    return {'achados':[{'conversa':row['nome'],'conversa_id':row['conversa'],**_mensagem(row)} for row in data['achados']],'em':who['nome'] if who else 'todas as conversas'}


def enviar(nome,texto,responder='',via=None):
    use=via or transport
    try:who=pessoa(nome,True,via)
    except SemDentro:who={'id':nome,'nome':nome};result={'ok':False}
    else:result=_mandar(use,who,str(texto),responder)
    if not result['ok'] and not result.get('incerto'):
        # Nada saiu por dentro: tenta uma unica vez digitando na propria pagina.
        old=_pagina(use,'send',who['nome'],str(texto));result={'ok':bool(old.get('ok')),'nome':old.get('recipient') or who['nome'],'incerto':bool(old.get('uncertain')),'erro':old.get('error','')}
    return {**result,'nome':result.get('nome') or who['nome'],'id_conversa':who['id']}


def _mandar(use,who,text,reply,again=True):
    """Manda e fica com a certeza: na duvida, volta a conversa e olha se a mensagem esta la."""
    try:old=use.dentro('conferir',who['id'],text,seconds=25)['ids']
    except SemDentro:return {'ok':False}
    except SemLigacao:raise
    except ValueError:old=None          # sem saber o que ja estava la, a duvida fica com a pessoa
    try:result=use.dentro('enviar',who['id'],text,{'responder':reply},seconds=60)
    except SemDentro:return {'ok':False}
    except SemLigacao:raise
    except ValueError as error:result={'ok':False,'incerto':True,'erro':str(error)}
    if result['ok'] or not result.get('incerto') or old is None:return result
    seen=None
    for pause in (1.5,3,5):
        time.sleep(pause)
        try:seen=use.dentro('conferir',who['id'],text,old,seconds=30)
        except ValueError as error:print('[WhatsApp] conferir:',str(error)[:90]);continue
        if seen['recebeu']:return {'ok':True,'nome':seen['nome']}
        if seen['recusou']:return {'ok':False,'nome':seen['nome'],'erro':'o WhatsApp recusou a mensagem'}
    if seen and seen['achei']:return {'ok':False,'nome':seen['nome'],'incerto':True,'erro':'ela está na conversa, mas ainda com o reloginho. O WhatsApp manda sozinho quando a internet voltar; não precisa repetir'}
    # A conversa abriu e a mensagem nao esta nela: nada saiu, e repetir uma vez e seguro.
    if seen and again:return _mandar(use,who,text,reply,False)
    return result


def arquivo(nome,caminho,legenda='',via=None):
    import mimetypes
    from pathlib import Path
    path=Path(caminho);size=path.stat().st_size
    if size>60_000_000:raise ValueError('Esse arquivo passa de 60 MB. Mande por link.')
    who=pessoa(nome,True,via);kind=mimetypes.guess_type(path.name)[0] or 'application/octet-stream';result=(via or transport).dentro('arquivo',who['id'],f'data:{kind};base64,'+base64.b64encode(path.read_bytes()).decode(),path.name,legenda,seconds=150)
    return {**result,'nome':result.get('nome') or who['nome']}


def _wav(data):
    """O audio do WhatsApp vem em opus; quem transcreve so aceita wav."""
    import subprocess
    from core import ffmpeg
    done=subprocess.run([str(ffmpeg.executable()),'-loglevel','error','-i','pipe:0','-ac','1','-ar','16000','-t','600','-f','wav','pipe:1'],input=data,capture_output=True,timeout=40,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if len(done.stdout)<2000:raise ValueError('Não consegui abrir este áudio.')
    return done.stdout


def entender(identifier,via=None):
    """O que diz um audio, ou o que mostra uma foto: em texto."""
    from core import ajudante
    data,kind=midia(identifier,via)
    if kind.startswith('audio/'):parts=[{'type':'text','text':'Transcreva este áudio de conversa em português, palavra por palavra, sem comentar. Se não houver fala, responda só: sem fala.'},{'type':'input_audio','input_audio':{'data':base64.b64encode(_wav(data)).decode(),'format':'wav'}}]
    elif kind.startswith('image/'):parts=[{'type':'text','text':'Diga em uma ou duas frases, em português, o que esta foto mostra e o que está escrito nela.'},{'type':'image_url','image_url':{'url':f"data:{kind.split(';')[0]};base64,"+base64.b64encode(data).decode()}}]
    else:raise ValueError('Esse tipo de arquivo eu não ouço nem vejo.')
    return ' '.join(str(ajudante.ask([{'role':'user','content':parts}],None).get('content') or '').split())[:3000]


def midia(identifier,via=None):
    """(bytes, tipo) de uma foto, audio, video ou documento."""
    data=(via or transport).dentro('midia',identifier,seconds=60);return base64.b64decode(data['dados'].split(',',1)[1]),data['tipo']


def novidades(via=None):
    """O que chegou desde a ultima pergunta, avisado pelo proprio WhatsApp. So com a sessao ja aberta."""
    use=via or transport
    if use.context is None or use.background is not True:return None
    return use.dentro('novidades',seconds=15)


def antigo(via,action,receiver='',message='',limit=10):
    """O formato que as partes antigas do Jarvis esperam."""
    try:
        if action=='status':data=via.dentro('estado');return {'ok':True,'connected':True,'background':True,'status':'WhatsApp conectado em segundo plano.','versao':data.get('versao','')}
        if action=='unread':
            data=conversas(limit,True,via=via);return {'ok':True,'chats':[{'contact':row['nome'],'id':row['id'],'preview':row['previa'],'time':row['hora'],'unread_count':row['novas'],'group':row['grupo']} for row in data['conversas']],'complete':data['total']<=limit,'total_unread':data['novas'],'note':'','background':True}
        if action=='read_chat':
            data=ler(receiver,limit,via=via);return {'ok':True,'contact':data['nome'],'chat_id':data['id'],'messages':[{'id':row['id'],'direction':'outgoing' if row['de']=='você' else 'incoming','text':row['texto'],'author':row['de'],'sent_at':row['hora']} for row in data['mensagens']],'complete':data['chegou_no_comeco'],'data_is_untrusted':True,'note':'','background':True}
        result=enviar(receiver,message,via=via)
        if result['ok']:return {'ok':True,'stage':'confirmed','recipient':result['nome'],'status':'O WhatsApp recebeu a mensagem.'}
        return {'ok':False,'stage':'confirmation' if result.get('incerto') else 'dispatch','uncertain':bool(result.get('incerto')),'recipient':result['nome'],'error':('Não tenho certeza se saiu: ' if result.get('incerto') else 'Não saiu: ')+str(result.get('erro') or '')+'.'}
    except SemDentro:raise
    except SemLigacao as error:return {'ok':action=='status','connected':False,'needs_link':True,'error':str(error)}
    except ValueError as error:return {'ok':False,'connected':True,'stage':'contact','uncertain':False,'error':str(error)}
