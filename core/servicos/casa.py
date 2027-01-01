"""A casa inteira em um lugar: Home Assistant, Philips Hue, WLED, Shelly e Tasmota.

Tudo conversa dentro da rede local. Cada ordem e conferida lendo o aparelho de novo.
Fechadura, portao e alarme sempre pedem um sim.
"""
import colorsys
import re
import time
from core import poder
from core.servicos import Recusou,pedir

TIPOS={'light':'luz','switch':'tomada','fan':'ventilador','climate':'ar','cover':'cortina','lock':'fechadura','scene':'cena','script':'rotina','media_player':'tv ou som','vacuum':'aspirador','alarm_control_panel':'alarme','sensor':'sensor','binary_sensor':'sensor','input_boolean':'botão','siren':'sirene','humidifier':'umidificador','water_heater':'aquecedor'}
GUARDA={'fechadura','alarme'}
_conta={'em':0.,'itens':[]}


def _ligacoes():
    from core import conexoes
    return {name:conexoes.dados(name) for name in ('home_assistant','hue') if conexoes.ligada(name)},conexoes.varias('aparelho')


# -- Home Assistant ------------------------------------------------------------------
def _ha(data,method,path,body=None):return pedir(method,data['url'].rstrip('/')+path,{'Authorization':'Bearer '+data['token']},body,timeout=12)
def testar_ha(dados):
    url=str(dados.get('url') or 'http://homeassistant.local:8123').strip().rstrip('/');dados['url']=url if '://' in url else 'http://'+url;info=_ha(dados,'GET','/api/config');return info.get('location_name') or 'Home Assistant'


def _itens_ha(data):
    rows=[]
    for item in _ha(data,'GET','/api/states'):
        domain=item['entity_id'].split('.')[0]
        if domain not in TIPOS:continue
        about=item.get('attributes') or {};rows.append({'nome':about.get('friendly_name') or item['entity_id'],'tipo':TIPOS[domain],'estado':item['state']+(' '+about['unit_of_measurement'] if about.get('unit_of_measurement') else ''),'ligado':item['state'] in ('on','open','heat','cool','playing','unlocked','home'),'fonte':'ha','id':item['entity_id'],**({'brilho':round(about['brightness']/2.55)} if about.get('brightness') else {}),**({'alvo':about['temperature']} if about.get('temperature') else {})})
    return rows


def _faz_ha(data,item,do,value):
    domain=item['id'].split('.')[0];target={'entity_id':item['id']}
    call={'ligar':('turn_on',{}),'desligar':('turn_off',{}),'brilho':('turn_on',{'brightness_pct':value}),'cor':('turn_on',{'rgb_color':value}),'temperatura':('set_temperature',{'temperature':value})}[do]
    service,extra=call
    if domain=='cover':service={'turn_on':'open_cover','turn_off':'close_cover'}.get(service,service)
    elif domain=='lock':service={'turn_on':'lock','turn_off':'unlock'}.get(service,service)
    elif domain=='vacuum':service={'turn_on':'start','turn_off':'return_to_base'}.get(service,service)
    elif domain in ('scene','script'):service='turn_on'
    _ha(data,'POST',f'/api/services/{domain}/{service}',{**target,**extra});time.sleep(.6)
    return next((row for row in _itens_ha(data) if row['id']==item['id']),item)


# -- Philips Hue -----------------------------------------------------------------------
def parear_hue(endereco,parar=lambda:False,segundos=45):
    """Depois de a pessoa apertar o botao redondo da ponte."""
    until=time.monotonic()+segundos
    while time.monotonic()<until and not parar():
        answer=pedir('POST',f'http://{endereco}/api',body={'devicetype':'jarvis#pc'});first=answer[0] if isinstance(answer,list) and answer else {}
        if first.get('success'):return {'endereco':endereco,'chave':first['success']['username']}
        if (first.get('error') or {}).get('type')!=101:raise ValueError('A ponte Hue recusou: '+str((first.get('error') or {}).get('description')))
        time.sleep(1.5)
    raise ValueError('O botão da ponte Hue não foi apertado a tempo.')


def _hue(data,method,path,body=None):
    answer=pedir(method,f"http://{data['endereco']}/api/{data['chave']}{path}",body=body)
    if isinstance(answer,list) and answer and answer[0].get('error'):
        if answer[0]['error'].get('type')==1:raise Recusou('A ponte Hue esqueceu o Jarvis. Conecte de novo.')
        raise ValueError('Hue: '+answer[0]['error'].get('description',''))
    return answer


def testar_hue(dados):return _hue(dados,'GET','/config').get('name') or 'Philips Hue'
def _itens_hue(data):return [{'nome':item['name'],'tipo':'luz','ligado':item['state']['on'],'estado':'ligada' if item['state']['on'] else 'desligada','fonte':'hue','id':'/lights/'+key,**({'brilho':round(item['state']['bri']/2.54)} if item['state'].get('bri') else {})} for key,item in _hue(data,'GET','/lights').items()]+[{'nome':item['name'],'tipo':'luz','grupo':True,'ligado':item['state']['any_on'],'estado':'ligado' if item['state']['any_on'] else 'desligado','fonte':'hue','id':'/groups/'+key} for key,item in _hue(data,'GET','/groups').items() if item.get('type') in ('Room','Zone')]


def _faz_hue(data,item,do,value):
    body={'ligar':{'on':True},'desligar':{'on':False},'brilho':{'on':True,'bri':max(1,round((value or 0)*2.54))}}.get(do)
    if do=='cor':hue,sat,bright=colorsys.rgb_to_hsv(*(part/255 for part in value));body={'on':True,'hue':round(hue*65535),'sat':round(sat*254),'bri':max(1,round(bright*254))}
    if body is None:raise ValueError('Essa luz não faz isso.')
    _hue(data,'PUT',item['id']+('/action' if item['id'].startswith('/groups') else '/state'),body);time.sleep(.5);return next(row for row in _itens_hue(data) if row['id']==item['id'])


# -- aparelhos soltos na rede ------------------------------------------------------------
def testar_solto(dados):
    kind,host=dados['tipo'],dados['endereco']
    if kind=='wled':return pedir('GET',f'http://{host}/json/info',timeout=5).get('name') or 'WLED'
    if kind=='shelly':info=pedir('GET',f'http://{host}/shelly',timeout=5);dados['geracao']=int(info.get('gen') or 1);return info.get('name') or dados.get('nome') or info.get('id') or 'Shelly'
    if kind=='tasmota':return pedir('GET',f'http://{host}/cm?cmnd=FriendlyName1',timeout=5).get('FriendlyName1') or 'Tasmota'
    raise ValueError('Tipo de aparelho desconhecido.')


def _le_solto(data):
    host=data['endereco']
    if data['tipo']=='wled':state=pedir('GET',f'http://{host}/json/state',timeout=5);return state['on'],round(state['bri']/2.55)
    if data['tipo']=='shelly':return (pedir('GET',f'http://{host}/rpc/Switch.GetStatus?id=0',timeout=5)['output'] if data.get('geracao',1)>1 else pedir('GET',f'http://{host}/relay/0',timeout=5)['ison']),None
    return str(pedir('GET',f'http://{host}/cm?cmnd=Power',timeout=5).get('POWER') or '').upper()=='ON',None


def _itens_soltos(rows):
    out=[]
    for name,data in rows.items():
        try:on,bright=_le_solto(data)
        except ValueError:out.append({'nome':name,'tipo':'luz' if data['tipo']=='wled' else 'tomada','estado':'fora da rede','ligado':False,'fonte':'solto','id':name});continue
        out.append({'nome':name,'tipo':'luz' if data['tipo']=='wled' else 'tomada','estado':'ligado' if on else 'desligado','ligado':on,'fonte':'solto','id':name,**({'brilho':bright} if bright is not None else {})})
    return out


def _faz_solto(data,item,do,value):
    host=data['endereco'];on=do!='desligar'
    if data['tipo']=='wled':pedir('POST',f'http://{host}/json/state',body={'on':on,**({'bri':max(1,round(value*2.55))} if do=='brilho' else {}),**({'seg':[{'col':[list(value)]}]} if do=='cor' else {})})
    elif do not in ('ligar','desligar'):raise ValueError('Esse aparelho só liga e desliga.')
    elif data['tipo']=='shelly':pedir('GET',f"http://{host}/rpc/Switch.Set?id=0&on={'true' if on else 'false'}" if data.get('geracao',1)>1 else f"http://{host}/relay/0?turn={'on' if on else 'off'}")
    else:pedir('GET',f"http://{host}/cm?cmnd=Power%20{'On' if on else 'Off'}")
    time.sleep(.3);now,bright=_le_solto(data);return {**item,'ligado':now,'estado':'ligado' if now else 'desligado',**({'brilho':bright} if bright is not None else {})}


# -- juntos ---------------------------------------------------------------------------
def itens(fresh=True):
    if not fresh and time.monotonic()-_conta['em']<20:return _conta['itens']
    accounts,loose=_ligacoes()
    if not accounts and not loose:raise ValueError('Nenhum aparelho da casa ligado ainda. Posso procurar na rede: use a ação procurar.')
    rows=[];errors=[]
    for name,read in (('home_assistant',_itens_ha),('hue',_itens_hue)):
        if name in accounts:
            try:rows+=read(accounts[name])
            except ValueError as error:errors.append(str(error))
    rows+=_itens_soltos(loose)
    if not rows and errors:raise ValueError(errors[0])
    _conta.update(em=time.monotonic(),itens=rows);return rows


def _achar(said,rows,do):
    wanted=poder.plain(said);words=[word for word in wanted.split() if word not in ('a','o','as','os','da','do','de','no','na','luz','luzes','lampada','lampadas')];able=[row for row in rows if row['tipo']!='sensor'];exact=[row for row in able if poder.plain(row['nome'])==wanted]
    if exact:return exact[:1]
    if re.search(r'\b(?:tudo|todas|todos|casa inteira|casa toda)\b',wanted):
        lights=[row for row in able if row['tipo']=='luz' and not row.get('grupo')] if 'luz' in wanted or 'lampada' in wanted else [row for row in able if row['tipo'] in ('luz','tomada','ventilador') and not row.get('grupo')]
        return [row for row in lights if do!='desligar' or row['ligado']] or lights[:1]
    found=[row for row in able if words and all(word in poder.plain(row['nome']) for word in words)];only=[row for row in found if row['tipo']=='luz'] if 'luz' in wanted or 'lampada' in wanted or do in ('brilho','cor') else []
    found=only or found;groups=[row for row in found if row.get('grupo')]
    if groups:return groups[:1]
    if not found:raise ValueError(f'Não achei "{said}". Tenho: '+', '.join(row['nome'] for row in able[:20])+'.')
    return found


def _mandar(p,do):
    rows=itens();said=str(p.get('nome') or '').strip()
    if not said:raise ValueError('Diga qual aparelho ou cômodo.')
    chosen=_achar(said,rows,do);value=None
    if do=='brilho':number=re.search(r'\d+',str(p.get('valor') or ''));value=max(1,min(100,int(number[0]))) if number else {'fraco':25,'baixo':25,'medio':55,'forte':100,'alto':100,'maximo':100}.get(poder.plain(p.get('valor')),60)
    elif do=='temperatura':number=re.search(r'\d+(?:[.,]\d)?',str(p.get('valor') or ''));value=float(number[0].replace(',','.')) if number else None
    elif do=='cor':
        from core.biblioteca import cor
        tone=cor(p.get('valor'))
        if not tone:raise ValueError('Não conheço essa cor.')
        value=[int(tone[n:n+2],16) for n in (1,3,5)]
    if do=='temperatura' and value is None:raise ValueError('Diga a temperatura.')
    guarded=[row for row in chosen if row['tipo'] in GUARDA or 'portao' in poder.plain(row['nome'])]
    if guarded:poder.check('casa:'+do+guarded[0]['id'],f"{'destravar ou abrir' if do=='desligar' or 'portao' in poder.plain(guarded[0]['nome']) else 'mexer em'} {guarded[0]['nome']}",danger=True)
    accounts,loose=_ligacoes();done=[]
    for row in chosen[:30]:
        try:now=_faz_ha(accounts['home_assistant'],row,do,value) if row['fonte']=='ha' else _faz_hue(accounts['hue'],row,do,value) if row['fonte']=='hue' else _faz_solto(loose[row['id']],row,do,value);ok=True if row['tipo'] in ('cena','rotina') else now['ligado']==(do!='desligar') or row['tipo'] in ('ar','fechadura','cortina','aspirador','tv ou som');done.append((now,ok))
        except ValueError as error:done.append(({**row,'estado':str(error)},False))
    bad=[row['nome']+': '+str(row['estado']) for row,ok in done if not ok];return {'feito':[f"{row['nome']}: {row['estado']}"+(f", {row['brilho']}%" if row.get('brilho') and row['ligado'] else '') for row,ok in done if ok],**({'nao_mudou':bad} if bad else {})}


def ver(p):
    rows=itens();wanted=poder.plain(p.get('nome') or '');rows=[row for row in rows if not wanted or wanted in poder.plain(row['nome']+' '+row['tipo'])];return {'aparelhos':[f"{row['nome']} ({row['tipo']}): {row['estado']}"+(f", {row['brilho']}%" if row.get('brilho') and row['ligado'] else '') for row in rows[:60]],'ligados':sum(row['ligado'] for row in rows if row['tipo'] in ('luz','tomada','ventilador')),'total':len(rows)}


def procurar(p):
    """Acha o que existe na rede e liga sozinho o que nao pede chave."""
    from core import conexoes,descobrir
    found=descobrir.procurar();fresh=[];waiting=[]
    for item in found:
        if item['tipo'] in ('wled','shelly','tasmota'):
            if any(data.get('endereco')==item['endereco'] for data in conexoes.varias('aparelho').values()):continue
            try:data={'tipo':item['tipo'],'endereco':item['endereco'],'nome':item['nome']};name=testar_solto(data);conexoes.guardar_varias('aparelho',name,data);fresh.append(name)
            except ValueError:continue
        elif item['tipo'] in ('home_assistant','hue') and not conexoes.ligada(item['tipo']):waiting.append({'home_assistant':'Home Assistant','hue':'Philips Hue'}[item['tipo']]+' em '+item['endereco'])
    return {'liguei':fresh,'falta_autorizar':waiting,'tambem_na_rede':[item['nome'] for item in found if item['tipo'] in ('chromecast','android_tv','airplay','impressora')][:10],**({} if found else {'nota':'Nada respondeu. Confira se o computador está na mesma rede Wi-Fi da casa.'})}


ACOES={'ver':(ver,'nome?',False),'ligar':(lambda p:_mandar(p,'ligar'),'nome',True),'desligar':(lambda p:_mandar(p,'desligar'),'nome',True),'brilho':(lambda p:_mandar(p,'brilho'),'nome, valor',True),'cor':(lambda p:_mandar(p,'cor'),'nome, valor',True),'temperatura':(lambda p:_mandar(p,'temperatura'),'nome, valor',True),'procurar':(procurar,'',False)}
