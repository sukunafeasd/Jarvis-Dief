"""O que ja esta neste computador: jogos, pastas da nuvem, notas do Obsidian, favoritos e musica."""
import json
import os
import re
import time
from pathlib import Path
from core.poder import plain

WINDOWS=os.name=='nt'


# -- jogos --------------------------------------------------------------------------
def jogos():
    """Steam, Epic e Riot instalados: [{nome, loja, id}]."""
    from actions import game_updater as g
    rows=[]
    try:
        steam=g._find_steam_path()
        if steam:rows+=[{'nome':item['name'],'loja':'Steam','id':item['id'],'gb':round(item['size']/1e9,1)} for item in g._get_steam_games(steam) if not re.search(r'redistributable|proton|steam linux|steamworks',item['name'],re.I)]
    except Exception:pass
    try:rows+=[{'nome':item['name'],'loja':'Epic','id':item['id']} for item in g._get_epic_games()]
    except Exception:pass
    for name,(product,path) in {'VALORANT':('valorant','VALORANT'),'League of Legends':('league_of_legends','League of Legends')}.items():
        if WINDOWS and (Path('C:/Riot Games')/path).is_dir():rows.append({'nome':name,'loja':'Riot','id':product})
    seen=set();return [row for row in sorted(rows,key=lambda row:plain(row['nome'])) if not (plain(row['nome']) in seen or seen.add(plain(row['nome'])))]


def jogar(said):
    """Abre pela loja e espera aparecer um programa novo antes de dizer que abriu."""
    import psutil
    rows=jogos();wanted=plain(said);found=[row for row in rows if plain(row['nome'])==wanted] or [row for row in rows if wanted in plain(row['nome'])] or [row for row in rows if ''.join(word[0] for word in plain(row['nome']).split())==wanted.replace(' ','')] or [row for row in rows if all(word in plain(row['nome']).split() for word in wanted.split())]
    if not found:raise ValueError('Não achei esse jogo instalado. Tenho: '+', '.join(row['nome'] for row in rows[:20])+'.' if rows else 'Não achei jogos instalados da Steam, da Epic ou da Riot.')
    game=found[0]
    if len(found)>1 and plain(game['nome'])!=wanted:raise ValueError('Qual deles? '+', '.join(row['nome'] for row in found[:6])+'.')
    before={item.pid for item in psutil.process_iter()}
    if game['loja']=='Riot':
        import subprocess
        from core.sem_admin import lancar
        lancar([r'C:\Riot Games\Riot Client\RiotClientServices.exe','--launch-product='+game['id'],'--launch-patchline=live'])
    else:
        from core.pc import _start
        _start(f"steam://rungameid/{game['id']}" if game['loja']=='Steam' else f"com.epicgames.launcher://apps/{game['id']}?action=launch&silent=true")
    until=time.monotonic()+12;fresh=[]
    while time.monotonic()<until and not fresh:
        time.sleep(1)
        for item in psutil.process_iter(['name','pid']):
            if item.info['pid'] not in before and re.search(r'\.exe$|^steam|wine',item.info['name'] or '',re.I) and not re.search(r'helper|crash|service|update|webhelper|conhost|cmd\.',item.info['name'] or '',re.I):fresh.append(item.info['name'])
    return {'jogo':game['nome'],'loja':game['loja'],'abrindo':True,**({'apareceu':fresh[0]} if fresh else {'nota':'A loja recebeu o pedido, mas o jogo ainda não apareceu. Ele pode estar atualizando.'})}


# -- pastas da nuvem -------------------------------------------------------------------
def nuvens():
    """Nome -> pasta dos servicos que ja sincronizam neste computador."""
    home=Path.home();out={}
    for name,path in (('OneDrive',os.environ.get('OneDrive') or os.environ.get('OneDriveConsumer') or home/'OneDrive'),('OneDrive do trabalho',os.environ.get('OneDriveCommercial')),('Google Drive',home/'Google Drive'),('iCloud Drive',home/'iCloudDrive')):
        if path and Path(path).is_dir():out[name]=str(path)
    try:out['Dropbox']=next(iter(json.loads((Path(os.environ.get('LOCALAPPDATA',home/'.local'))/'Dropbox/info.json').read_text(encoding='utf-8')).values()))['path']
    except (OSError,ValueError,StopIteration,KeyError):
        if (home/'Dropbox').is_dir():out['Dropbox']=str(home/'Dropbox')
    if WINDOWS and 'Google Drive' not in out:
        for letter in 'GHIJ':
            for folder in ('Meu Drive','My Drive'):
                if Path(f'{letter}:/{folder}').is_dir():out['Google Drive']=f'{letter}:/{folder}'
    if found:=cofres():out['Obsidian']=found[0]
    return out


def cofres():
    """Cofres do Obsidian, do mais recente para o mais antigo."""
    try:rows=json.loads((Path(os.environ.get('APPDATA',Path.home()/'.config'))/'obsidian/obsidian.json').read_text(encoding='utf-8'))['vaults'].values()
    except (OSError,ValueError,KeyError,AttributeError):return []
    return [row['path'] for row in sorted(rows,key=lambda row:-(row.get('ts') or 0)) if Path(row.get('path','')).is_dir()]


def notas(said,limit=8):
    """Procura nas notas do Obsidian pelo nome e pelo texto."""
    words=[word for word in plain(said).split() if len(word)>2];rows=[]
    if not cofres():raise ValueError('O Obsidian não está neste computador.')
    for path in (path for vault in cofres()[:3] for path in Path(vault).rglob('*.md') if '.trash' not in path.parts):
        try:text=path.read_text(encoding='utf-8',errors='replace')[:200_000]
        except OSError:continue
        name,body=plain(path.stem),plain(text);score=sum(5*(word in name)+min(3,body.count(word)) for word in words)
        if words and all(word in name+' '+body for word in words) or not words:rows.append((score,path.stat().st_mtime,path,text))
    rows.sort(key=lambda row:(-row[0],-row[1]));return [{'nota':path.stem,'caminho':str(path),'texto':text[:1800] if index<2 else text[:200]} for index,(_,_,path,text) in enumerate(rows[:limit])]


def anotar(title,text):
    """Cria a nota ou acrescenta no fim da que ja existe."""
    vaults=cofres()
    if not vaults:raise ValueError('O Obsidian não está neste computador.')
    clean=re.sub(r'[<>:"/\\|?*#^\[\]]','',str(title)).strip()[:120] or time.strftime('Nota %d-%m-%Y');found=next((path for path in Path(vaults[0]).rglob('*.md') if plain(path.stem)==plain(clean)),None);path=found or Path(vaults[0])/(clean+'.md');before=path.read_text(encoding='utf-8') if found else ''
    from core.local_data import atomic_write
    atomic_write(path,((before.rstrip()+'\n\n' if before.strip() else '')+str(text).strip()+'\n').encode('utf-8'));return {'nota':path.stem,'caminho':str(path),'acrescentada':bool(found),'conferido':str(text).strip() in path.read_text(encoding='utf-8')}


# -- favoritos -----------------------------------------------------------------------------
def favoritos(said,limit=10):
    """Favoritos do Edge, Chrome e Brave."""
    root=Path(os.environ.get('LOCALAPPDATA',Path.home()/'.config'));rows=[];words=plain(said).split()
    def walk(node):
        if node.get('type')=='url':rows.append((node.get('name') or '',node.get('url') or ''))
        for child in node.get('children') or []:walk(child)
    for place in ('Microsoft/Edge/User Data','Google/Chrome/User Data','BraveSoftware/Brave-Browser/User Data'):
        for path in (root/place).glob('*/Bookmarks'):
            try:
                for node in json.loads(path.read_text(encoding='utf-8'))['roots'].values():
                    if isinstance(node,dict):walk(node)
            except (OSError,ValueError,KeyError):continue
    seen=set();return [{'nome':name,'link':url} for name,url in rows if url.startswith('http') and all(word in plain(name+' '+url) for word in words) and not (url in seen or seen.add(url))][:limit]


# -- musica ----------------------------------------------------------------------------------
TECLAS={'tocar':0xB3,'pausar':0xB3,'proxima':0xB0,'anterior':0xB1,'parar':0xB2}


def _tecla(code):
    import ctypes
    user=ctypes.windll.user32;user.keybd_event(code,0,1,0);user.keybd_event(code,0,3,0)


def tocando():
    """'Artista - Musica' do que toca no Spotify, no aplicativo ou escondido. None parado ou fechado."""
    from core import spotify_app
    if now:=spotify_app.titulo():return now
    if spotify_app.no_navegador() and (now:=spotify_app.agora_navegador()):return now['titulo']+(' - '+now['artista'] if now['artista'] else '')
    return None


def musica(action,said=''):
    """Controla o que estiver tocando; com nome, acha no Spotify e toca no aplicativo."""
    action=plain(action) or 'tocar'
    if action=='tocando':now=tocando();return {'tocando':now} if now else {'tocando':None,'nota':'Nada tocando no Spotify agora.'}
    if action=='tocar' and said:
        from core import ajustes
        if ajustes.valor('musica')=='youtube' and 'spotify' not in plain(said):return _youtube(said)
        return _audivel(_spotify(said))
    if action not in TECLAS:raise ValueError('Ações: tocar, pausar, proxima, anterior, tocando.')
    from core import spotify_app
    if spotify_app.no_navegador() and not spotify_app.titulo():
        now=spotify_app.comando_navegador(action)
        if now:return {'pausado':True,'conferido':True} if action=='pausar' and not now['tocando'] else {'tocando':now['titulo'],'artista':now['artista'],'conferido':now['tocando']}
    if not WINDOWS:raise ValueError('O controle de música funciona no Windows.')
    before=tocando()
    if action=='tocar' and before:return {'tocando':before,'ja_estava':True}
    if action=='pausar' and before is None and _spotify_aberto():return {'pausado':True,'ja_estava':True}
    if action=='tocar' and not before and (now:=spotify_app.continuar()):return _audivel({**now,'resolvi':'o Spotify estava fechado; abri por trás e continuei de onde parou'})
    # Com o Spotify aberto a ordem vai so para ele; sem ele, a tecla de midia serve para qualquer tocador.
    direct=_spotify_aberto() and spotify_app.comando_app(action)
    if not direct:_tecla(TECLAS[action])
    for turn in range(14):
        time.sleep(.25);now=tocando()
        if turn==6 and direct and now==before:_tecla(TECLAS[action])
        if action=='pausar' and before and now is None:return {'pausado':True,'conferido':True}
        if action in ('tocar','proxima','anterior') and now and now!=before:return {'tocando':now,'conferido':True}
    return {'comando_enviado':True,'nota':'Mandei o comando de mídia do Windows. Não consigo ler o nome da música nesse aplicativo.'}


def _audivel(result):
    """Tocar no mudo nao e tocar: se o som do computador esta zerado, ele volta."""
    if not result.get('tocando') or not WINDOWS:return result
    try:
        from ctypes import POINTER,cast
        import comtypes
        from comtypes import CLSCTX_ALL
        from pycaw.pycaw import AudioUtilities,IAudioEndpointVolume
        comtypes.CoInitialize();volume=cast(AudioUtilities.GetSpeakers().Activate(IAudioEndpointVolume._iid_,CLSCTX_ALL,None),POINTER(IAudioEndpointVolume));done=[]
        if volume.GetMute():volume.SetMute(0,None);done.append('o som estava no mudo; tirei')
        if volume.GetMasterVolumeLevelScalar()<.04:volume.SetMasterVolumeLevelScalar(.25,None);done.append('o volume estava em zero; deixei em 25%')
    except Exception as error:print('[Musica] som:',type(error).__name__);return result
    return {**result,'resolvi':'; '.join([item for item in (result.get('resolvi'),) if item]+done)} if done else result


def _youtube(said):
    import json
    from actions.youtube_video import youtube_video
    result=youtube_video({'action':'play','query':said});return {'youtube':result if isinstance(result,(dict,list)) else str(result)[:400]}


def _spotify_aberto():
    from core.pc import processes
    return bool(processes('spotify'))


def _spotify(said):
    from core import spotify_app
    return spotify_app.tocar(said)
