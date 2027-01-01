"""Limpeza do computador: mede, limpa so o que e descartavel e mede de novo.

Nunca toca em documentos, downloads, senhas, cookies ou historico. Cada grupo e uma lista
fechada de pastas de cache; atalhos e juncoes nao sao seguidos, entao nada fora delas sai.
O numero que ele diz e a diferenca real entre antes e depois.
"""
import glob
import os
import stat
import time
from pathlib import Path

WINDOWS=os.name=='nt'
RECENTE=6*3600   # o que foi mexido ha pouco pode ser de um instalador aberto
NAVEGADORES=(('Google/Chrome/User Data','chrome'),('Microsoft/Edge/User Data','msedge'),('BraveSoftware/Brave-Browser/User Data','brave'),('Vivaldi/User Data','vivaldi'))
CACHES=('Cache','Code Cache','GPUCache','DawnCache','DawnGraphiteCache','DawnWebGPUCache','Service Worker/CacheStorage','Service Worker/ScriptCache')


def _env(name):
    value=os.environ.get(name,'');return Path(value) if value else None


def grupos():
    """Nome -> pastas descartaveis deste usuario. `novo` diz se arquivo recente tambem pode sair."""
    local,roaming,windows,data=_env('LOCALAPPDATA'),_env('APPDATA'),_env('SystemRoot'),_env('ProgramData');temp=_env('TEMP');out={}
    def add(name,paths,novo=False,admin=False,sobre=''):
        found=[]
        for path in paths:
            try:
                if path and path.is_dir() and not path.is_symlink() and path not in found:found.append(path)
            except OSError:continue
        if found:out[name]={'pastas':found,'novo':novo,'admin':admin,'sobre':sobre}
    add('Temporários',[temp,local and local/'Temp',windows and windows/'Temp'],sobre='arquivos provisórios com mais de seis horas')
    browsers=[]
    for folder,_ in NAVEGADORES:
        base=local and local/folder
        if base and base.is_dir():
            for profile in [base/'Default',*base.glob('Profile *')]:browsers+=[profile/name for name in CACHES]
            browsers+=[base/'ShaderCache',base/'GrShaderCache']
    for base in (roaming and roaming/'Opera Software/Opera Stable',roaming and roaming/'Opera Software/Opera GX Stable',local and local/'Opera Software/Opera Stable',local and local/'Opera Software/Opera GX Stable'):
        if base:browsers+=[base/name for name in CACHES]+[base/'Default'/name for name in CACHES]
    if local and (local/'Mozilla/Firefox/Profiles').is_dir():browsers+=[profile/name for profile in (local/'Mozilla/Firefox/Profiles').iterdir() for name in ('cache2','startupCache','thumbnails')]
    add('Navegadores',browsers,True,sobre='cache de páginas; senhas, histórico e logins ficam')
    add('Programas',[path for base,names in ((roaming,('discord/Cache','discord/Code Cache','discord/GPUCache','Slack/Cache','Slack/Code Cache','Microsoft/Teams/Cache','Microsoft/Teams/Code Cache','Code/Cache','Code/CachedData','Code/Code Cache','Code/GPUCache')),(local,('Spotify/Storage','Spotify/Data','Steam/htmlcache','Packages/MSTeams_8wekyb3d8bbwe/LocalCache/Microsoft/MSTeams/EBWebView/Default/Cache','pip/Cache','npm-cache/_cacache','EpicGamesLauncher/Saved/webcache','Riot Games/Riot Client/Data/Cache'))) if base for path in (base/name for name in names)],True,sobre='cache de aplicativos como Discord, Spotify e Steam')
    add('Vídeo e miniaturas',[local and local/name for name in ('D3DSCache','NVIDIA/DXCache','NVIDIA/GLCache','AMD/DxCache','AMD/DxcCache','Intel/ShaderCache','Microsoft/Windows/INetCache','Microsoft/Windows/Explorer')],True,sobre='cache de vídeo e miniaturas, que o Windows refaz')
    add('Relatórios de erro',[local and local/'CrashDumps',local and local/'Microsoft/Windows/WER/ReportArchive',local and local/'Microsoft/Windows/WER/ReportQueue',data and data/'Microsoft/Windows/WER/ReportArchive',data and data/'Microsoft/Windows/WER/ReportQueue',windows and windows/'Minidump',windows and windows/'LiveKernelReports'],True,sobre='registros de programas que travaram')
    add('Atualizações',[windows and windows/'SoftwareDistribution/Download'],True,True,'instaladores de atualizações já aplicadas')
    return out


def _link(entry):
    try:return entry.is_symlink() or bool(getattr(entry.stat(follow_symlinks=False),'st_file_attributes',0)&getattr(stat,'FILE_ATTRIBUTE_REPARSE_POINT',0x400))
    except OSError:return True


def _so_miniaturas(root):return root.name=='Explorer'


def arquivos(group,limite=None):
    """(caminho, tamanho) de cada arquivo descartavel, sem seguir atalhos."""
    border=time.time()-RECENTE
    for root in group['pastas']:
        pending=[root]
        while pending:
            try:entries=list(os.scandir(pending.pop()))
            except OSError:continue
            for entry in entries:
                if limite and time.monotonic()>limite:return
                if _link(entry):continue
                try:
                    if entry.is_dir(follow_symlinks=False):pending.append(Path(entry.path));continue
                    info=entry.stat(follow_symlinks=False)
                except OSError:continue
                if _so_miniaturas(root) and not entry.name.lower().startswith(('thumbcache_','iconcache_')):continue
                if not group['novo'] and info.st_mtime>border:continue
                yield entry.path,info.st_size


def lixeira():
    """(itens, bytes) na Lixeira de todos os discos."""
    if not WINDOWS:return 0,0
    import ctypes
    class Info(ctypes.Structure):_fields_=[('size',ctypes.c_uint32),('bytes',ctypes.c_int64),('items',ctypes.c_int64)]
    info=Info();info.size=ctypes.sizeof(info)
    try:return (int(info.items),int(info.bytes)) if ctypes.windll.shell32.SHQueryRecycleBinW(None,ctypes.byref(info))==0 else (0,0)
    except (OSError,AttributeError):return 0,0


def esvaziar_lixeira():
    import ctypes
    ctypes.windll.shell32.SHEmptyRecycleBinW(None,None,7);return lixeira()[0]==0


def analisar(segundos=25):
    """Quanto cada grupo ocupa agora."""
    until=time.monotonic()+segundos;rows=[]
    for name,group in grupos().items():
        total=count=0
        for _,size in arquivos(group,until):total+=size;count+=1
        rows.append({'nome':name,'bytes':total,'arquivos':count,'sobre':group['sobre'],'admin':group['admin']})
    items,size=lixeira()
    if items:rows.append({'nome':'Lixeira','bytes':size,'arquivos':items,'sobre':'o que você já apagou','admin':False})
    return rows


def limpar(nomes,avanco=lambda nome,resta,total:None,parar=lambda:False):
    """Apaga arquivo por arquivo. Em uso fica para tras e entra na conta como nao removido."""
    groups=grupos();out=[]
    for name in nomes:
        if parar():break
        if name=='Lixeira':
            items,size=lixeira();avanco(name,size,size);ok=esvaziar_lixeira() if items else True;left=lixeira()[1];avanco(name,left,size);out.append({'nome':name,'antes':size,'depois':left,'removidos':items if ok else 0,'em_uso':0});continue
        group=groups.get(name)
        if not group:continue
        found=list(arquivos(group));total=sum(size for _,size in found);left=total;gone=busy=0;tick=time.monotonic();avanco(name,total,total);folders=set()
        if group['admin']:
            _admin_limpar(group['pastas']);left=sum(size for _,size in arquivos(group));gone=len(found)-sum(1 for _ in arquivos(group))
        else:
            for path,size in found:
                if parar():break
                try:os.unlink(path);left-=size;gone+=1;folders.add(os.path.dirname(path))
                except OSError:
                    try:os.chmod(path,stat.S_IWRITE);os.unlink(path);left-=size;gone+=1;folders.add(os.path.dirname(path))
                    except OSError:busy+=1
                if time.monotonic()-tick>.12:tick=time.monotonic();avanco(name,left,total)
            roots={str(root) for root in group['pastas']}
            for folder in sorted(folders,key=len,reverse=True):
                while folder not in roots and any(folder.startswith(root) for root in roots):
                    try:os.rmdir(folder)
                    except OSError:break
                    folder=os.path.dirname(folder)
            left=sum(size for _,size in arquivos(group))
        avanco(name,left,total);out.append({'nome':name,'antes':total,'depois':left,'removidos':gone,'em_uso':busy})
    return out


def _admin_limpar(pastas):
    """So a pasta de atualizacoes baixadas, com o servico parado enquanto isso."""
    from core import administrador
    root=os.path.join(os.environ.get('SystemRoot',r'C:\Windows'),'SoftwareDistribution','Download')
    if [str(path).lower() for path in pastas]!=[root.lower()]:raise ValueError('Pasta de atualizações inesperada.')
    return administrador.run("$s=Get-Service wuauserv,bits -ErrorAction SilentlyContinue|Where-Object Status -eq Running;$s|Stop-Service -Force -ErrorAction SilentlyContinue;Get-ChildItem -LiteralPath \"$env:SystemRoot\\SoftwareDistribution\\Download\" -Force|Remove-Item -Recurse -Force -ErrorAction SilentlyContinue;$s|Start-Service -ErrorAction SilentlyContinue",120)
