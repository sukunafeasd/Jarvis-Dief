"""OBS Studio: gravar, transmitir, trocar cena e silenciar. A senha local e lida sozinha."""
import base64
import hashlib
import json
import os
from pathlib import Path

ARQUIVO=Path(os.environ.get('APPDATA',''))/'obs-studio/plugin_config/obs-websocket/config.json'


def _config():
    try:value=json.loads(ARQUIVO.read_text(encoding='utf-8'))
    except (OSError,ValueError):return {}
    return {'porta':int(value.get('server_port') or 4455),'senha':value.get('server_password') or '','ligado':bool(value.get('server_enabled')),'pede':value.get('auth_required',True)}


def achar():
    """None sem OBS; senao o que falta."""
    value=_config();return None if not value and not ARQUIVO.parent.parent.parent.is_dir() else {**value,'instalado':True}


def ligar_servidor():
    """Liga o controle remoto do OBS no arquivo dele; vale na proxima abertura."""
    value=json.loads(ARQUIVO.read_text(encoding='utf-8')) if ARQUIVO.is_file() else {'server_port':4455,'auth_required':True,'server_password':base64.b64encode(os.urandom(12)).decode()}
    value.update(server_enabled=True,first_load=False);ARQUIVO.parent.mkdir(parents=True,exist_ok=True);ARQUIVO.write_text(json.dumps(value),encoding='utf-8')


def _pedir(*requests):
    """Abre, autentica, faz os pedidos e fecha."""
    from websockets.exceptions import WebSocketException
    from websockets.sync.client import connect
    value=_config() or {'porta':4455,'senha':''}
    try:link=connect(f"ws://127.0.0.1:{value['porta']}",open_timeout=3,close_timeout=1,proxy=None)
    except (OSError,TimeoutError,WebSocketException):raise ValueError('O OBS não respondeu. Abra o OBS'+('.' if value.get('ligado') else ' e ligue Ferramentas, Configurações do servidor WebSocket.')) from None
    with link:
        hello=json.loads(link.recv(timeout=4));auth=hello['d'].get('authentication');identify={'rpcVersion':1,'eventSubscriptions':0}
        if auth:first=base64.b64encode(hashlib.sha256((value['senha']+auth['salt']).encode()).digest()).decode();identify['authentication']=base64.b64encode(hashlib.sha256((first+auth['challenge']).encode()).digest()).decode()
        link.send(json.dumps({'op':1,'d':identify}))
        try:
            if json.loads(link.recv(timeout=4)).get('op')!=2:raise ValueError('O OBS recusou a conexão.')
        except WebSocketException:raise ValueError('O OBS recusou a senha do servidor WebSocket.') from None
        out=[]
        for number,(kind,data) in enumerate(requests):
            link.send(json.dumps({'op':6,'d':{'requestType':kind,'requestId':str(number),'requestData':data or {}}}))
            while True:
                reply=json.loads(link.recv(timeout=6))
                if reply.get('op')==7 and reply['d']['requestId']==str(number):break
            state=reply['d']['requestStatus']
            if not state['result']:raise ValueError('O OBS não fez: '+(state.get('comment') or f"código {state['code']}"))
            out.append(reply['d'].get('responseData') or {})
        return out


def testar(dados=None):return 'OBS '+_pedir(('GetVersion',None))[0]['obsVersion']


def estado(p=None):
    record,stream,scene=_pedir(('GetRecordStatus',None),('GetStreamStatus',None),('GetSceneList',None));return {'gravando':record['outputActive'],'tempo_gravando':record.get('outputTimecode','')[:8] if record['outputActive'] else None,'ao_vivo':stream['outputActive'],'cena':scene.get('currentProgramSceneName'),'cenas':[item['sceneName'] for item in reversed(scene['scenes'])]}


def gravar(p):
    off=str(p.get('ligar','sim')).lower() in ('nao','não','false','parar','0');now=estado()
    if now['gravando']==(not off):return {**now,'ja_estava':True}
    done=_pedir(('StopRecord' if off else 'StartRecord',None))[0];now=estado();return {'gravando':now['gravando'],**({'arquivo':done['outputPath']} if done.get('outputPath') else {})}


def transmitir(p):off=str(p.get('ligar','sim')).lower() in ('nao','não','false','parar','0');_pedir(('StopStream' if off else 'StartStream',None));return {'ao_vivo':estado()['ao_vivo']}


def cena(p):
    from core.poder import plain
    rows=estado()['cenas'];wanted=plain(p['nome']);found=next((name for name in rows if plain(name)==wanted),None) or next((name for name in rows if wanted in plain(name)),None)
    if not found:raise ValueError('Cenas do OBS: '+', '.join(rows)+'.')
    _pedir(('SetCurrentProgramScene',{'sceneName':found}));return {'cena':estado()['cena']}


def microfone(p):
    from core.poder import plain
    inputs=_pedir(('GetInputList',None))[0]['inputs'];wanted=plain(p.get('nome') or 'mic');found=next((item['inputName'] for item in inputs if wanted in plain(item['inputName'])),None)
    if not found:raise ValueError('Entradas do OBS: '+', '.join(item['inputName'] for item in inputs)+'.')
    _pedir(('SetInputMute',{'inputName':found,'inputMuted':str(p.get('ligar','nao')).lower() in ('nao','não','false','0')}));return {'entrada':found,'mudo':_pedir(('GetInputMute',{'inputName':found}))[0]['inputMuted']}


def clipe(p):_pedir(('SaveReplayBuffer',None));return {'salvo':_pedir(('GetLastReplayBufferReplay',None))[0].get('savedReplayPath') or True}


ACOES={'estado':(estado,'o que está acontecendo',False),'gravar':(gravar,'ligar: sim ou não',True),'transmitir':(transmitir,'ligar: sim ou não',True),'cena':(cena,'nome',True),'microfone':(microfone,'ligar: sim ou não, nome?',True),'clipe':(clipe,'salva o replay',True)}
