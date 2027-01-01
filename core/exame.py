"""Examina o computador: pecas, saude, espaco, programas, rede, seguranca e um arquivo por dentro.

Tudo e medido na hora. Cada achado diz o que foi visto e o que da para fazer; o que nao
pode ser lido aparece como nao medido, nunca como "esta tudo bem".
"""
import hashlib
import json
import os
import re
import stat
import struct
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from core import limpeza,poder
from core.pc import _guard,existing,folder,plain,size as tamanho

WINDOWS=os.name=='nt'
_parar=threading.Event()


def _ps(script,timeout=18):
    """JSON de uma consulta do Windows, ou None quando ela nao respondeu."""
    if not WINDOWS:return None
    from core.powershell_service import run_script
    try:
        text=run_script(script+' | ConvertTo-Json -Compress -Depth 3',timeout).get('stdout') or '';return json.loads(text) if text.strip() else None
    except Exception as error:print('[Exame] consulta:',type(error).__name__);return None


def _reg(root,path,names=None):
    """Valores de uma chave do registro; {} quando ela nao existe."""
    if not WINDOWS:return {}
    import winreg
    base={'HKLM':winreg.HKEY_LOCAL_MACHINE,'HKCU':winreg.HKEY_CURRENT_USER}[root];out={}
    try:
        with winreg.OpenKey(base,path,0,winreg.KEY_READ|winreg.KEY_WOW64_64KEY) as key:
            for index in range(winreg.QueryInfoKey(key)[1]):
                name,value,_=winreg.EnumValue(key,index)
                if names is None or name in names:out[name]=value
    except OSError:pass
    return out


def _subkeys(root,path):
    if not WINDOWS:return []
    import winreg
    base={'HKLM':winreg.HKEY_LOCAL_MACHINE,'HKCU':winreg.HKEY_CURRENT_USER}[root]
    try:
        with winreg.OpenKey(base,path,0,winreg.KEY_READ|winreg.KEY_WOW64_64KEY) as key:return [winreg.EnumKey(key,index) for index in range(winreg.QueryInfoKey(key)[0])]
    except OSError:return []


# -- pecas -------------------------------------------------------------------------
def processador():
    import psutil
    try:cores=psutil.cpu_count(False) or psutil.cpu_count()
    except OSError:cores=os.cpu_count() or 1
    name=' '.join(str(_reg('HKLM',r'HARDWARE\DESCRIPTION\System\CentralProcessor\0',('ProcessorNameString',)).get('ProcessorNameString') or '').split())
    if not name:import platform;name=platform.processor() or 'Processador'
    name=re.sub(r'\((?:R|TM)\)|\bCPU\b|@.*$|\b\d+-Core Processor\b|\bProcessor\b','',name,flags=re.I);name=' '.join(name.split())
    try:use=psutil.cpu_percent(.6)
    except OSError:use=None
    return {'nome':name,'nucleos':cores,'uso':use}


def memoria():
    import psutil
    value=psutil.virtual_memory();return {'total':value.total,'em_uso':value.total-value.available,'uso':value.percent}


def discos():
    import psutil
    rows=[]
    for part in psutil.disk_partitions(False):
        if 'cdrom' in part.opts or not part.fstype or part.fstype in ('squashfs','overlay','tmpfs'):continue
        if WINDOWS:
            import ctypes
            if ctypes.windll.kernel32.GetDriveTypeW(part.device)==4:continue   # disco de rede nao e deste computador
        try:use=psutil.disk_usage(part.mountpoint)
        except OSError:continue
        rows.append({'letra':part.device.rstrip('\\') if WINDOWS else part.mountpoint,'total':use.total,'livre':use.free,'uso':use.percent})
    return rows[:8]


def video():
    """Placas com memoria de verdade, lidas do registro: o valor antigo do Windows para em 4 GB."""
    root=r'SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}';rows=[]
    for key in _subkeys('HKLM',root):
        if not re.fullmatch(r'\d{4}',key):continue
        value=_reg('HKLM',root+'\\'+key,('DriverDesc','DriverVersion','DriverDate','HardwareInformation.qwMemorySize'));memory=value.get('HardwareInformation.qwMemorySize')
        if isinstance(memory,bytes) and len(memory)>=8:memory=struct.unpack('<Q',memory[:8])[0]
        if value.get('DriverDesc') and not re.search(r'basic|remote|virtual|parsec|mirror',value['DriverDesc'],re.I) and value['DriverDesc'] not in [row['nome'] for row in rows]:rows.append({'nome':value['DriverDesc'],'memoria':memory if isinstance(memory,int) else 0,'driver':value.get('DriverVersion',''),'data':value.get('DriverDate','')})
    return rows


def placa():
    value=_reg('HKLM',r'HARDWARE\DESCRIPTION\System\BIOS');text=lambda key:'' if re.search(r'o\.e\.m|default|system (?:product|manufacturer)|to be filled',str(value.get(key) or ''),re.I) else str(value.get(key) or '').strip()
    return {'computador':' '.join(part for part in (text('SystemManufacturer'),text('SystemProductName')) if part),'placa_mae':' '.join(part for part in (text('BaseBoardManufacturer'),text('BaseBoardProduct')) if part),'bios':' '.join(part for part in (text('BIOSVersion'),text('BIOSReleaseDate')) if part)}


def sistema():
    import platform,psutil
    from core.sobre_mim import windows
    value=_reg('HKLM',r'SOFTWARE\Microsoft\Windows NT\CurrentVersion',('DisplayVersion','CurrentBuild','UBR','EditionID'));up=time.time()-psutil.boot_time()
    return {'nome':windows(),'versao':' '.join(str(part) for part in (value.get('DisplayVersion'),f"{value['CurrentBuild']}.{value.get('UBR',0)}" if value.get('CurrentBuild') else '') if part) or platform.release(),'ligado_ha_horas':round(up/3600,1)}


def bateria():
    import psutil
    try:value=psutil.sensors_battery()
    except (AttributeError,OSError):return None
    return {'carga':round(value.percent),'na_tomada':bool(value.power_plugged),**({'minutos_restantes':round(value.secsleft/60)} if not value.power_plugged and value.secsleft and 0<value.secsleft<86400*2 else {})} if value else None


def processos(limit=8):
    """Quem mais usa memoria e processador neste instante, somado por programa."""
    import psutil
    items=[]
    for proc in psutil.process_iter(['name','memory_info']):
        try:proc.cpu_percent(None);items.append(proc)
        except (psutil.Error,OSError):pass
    time.sleep(.7);total={};cores=psutil.cpu_count() or 1
    for proc in items:
        try:
            name=proc.info['name'] or '?'
            if proc.pid==0 or name.lower() in ('system idle process',):continue
            row=total.setdefault(name,{'nome':name,'memoria':0,'cpu':0.,'quantos':0});row['memoria']+=proc.info['memory_info'].rss if proc.info['memory_info'] else 0;row['cpu']+=proc.cpu_percent(None)/cores;row['quantos']+=1
        except (psutil.Error,OSError):pass
    shape=lambda row:{'programa':row['nome'],'memoria':tamanho(row['memoria']),'processador':f"{row['cpu']:.0f}%",**({'processos':row['quantos']} if row['quantos']>1 else {})}
    return {'por_memoria':[shape(row) for row in sorted(total.values(),key=lambda row:-row['memoria'])[:limit]],'por_processador':[shape(row) for row in sorted(total.values(),key=lambda row:-row['cpu'])[:5] if row['cpu']>=1]}


# -- programas ---------------------------------------------------------------------
def programas():
    """Programas instalados, com versao e tamanho. None fora do Windows."""
    if not WINDOWS:return None
    import winreg
    rows={}
    for root,view in ((winreg.HKEY_LOCAL_MACHINE,winreg.KEY_WOW64_64KEY),(winreg.HKEY_LOCAL_MACHINE,winreg.KEY_WOW64_32KEY),(winreg.HKEY_CURRENT_USER,0)):
        try:base=winreg.OpenKey(root,r'SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall',0,winreg.KEY_READ|view)
        except OSError:continue
        with base:
            for index in range(winreg.QueryInfoKey(base)[0]):
                try:
                    with winreg.OpenKey(base,winreg.EnumKey(base,index)) as key:
                        def value(name):
                            try:return winreg.QueryValueEx(key,name)[0]
                            except OSError:return None
                        name=str(value('DisplayName') or '').strip()
                        if not name or value('SystemComponent')==1 or value('ParentKeyName'):continue
                        rows.setdefault(name.lower(),{'nome':name,'versao':str(value('DisplayVersion') or ''),'kb':int(value('EstimatedSize') or 0),'data':str(value('InstallDate') or ''),'de':str(value('Publisher') or '')[:60],'pasta':str(value('InstallLocation') or '').strip('"')})
                except (OSError,ValueError,TypeError):continue
    return sorted(rows.values(),key=lambda row:-row['kb'])


RUN=r'Software\Microsoft\Windows\CurrentVersion\Run';APROVADO=r'Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved'


def inicializacao():
    """O que abre com o Windows, e se esta ligado. None fora do Windows."""
    if not WINDOWS:return None
    rows=[]
    def active(root,key,name):value=_reg(root,APROVADO+'\\'+key,(name,)).get(name);return not (isinstance(value,bytes) and value and value[0]&1)
    for root,path,key in (('HKCU',RUN,'Run'),('HKLM',RUN,'Run'),('HKLM',r'Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Run','Run32')):
        for name,command in _reg(root,path).items():rows.append({'nome':name,'comando':str(command)[:200],'ligado':active(root,key,name),'de_todos':root=='HKLM','raiz':root,'chave':key})
    for base,root in ((os.environ.get('APPDATA',''),'HKCU'),(os.environ.get('ProgramData',''),'HKLM')):
        path=Path(base)/r'Microsoft\Windows\Start Menu\Programs\Startup'
        try:entries=[item for item in path.iterdir() if item.name.lower()!='desktop.ini'] if base else []
        except OSError:entries=[]
        for item in entries:rows.append({'nome':item.stem,'comando':str(item),'ligado':active(root,'StartupFolder',item.name),'de_todos':root=='HKLM','raiz':root,'chave':'StartupFolder','valor':item.name})
    return rows


def mudar_inicializacao(name,on):
    """Liga ou desliga como o Gerenciador de Tarefas faz; confere lendo de novo."""
    rows=inicializacao() or [];wanted=plain(name);found=[row for row in rows if plain(row['nome'])==wanted] or [row for row in rows if wanted and wanted in plain(row['nome']+' '+Path(row['comando'].strip('"').split('.exe')[0]).name)]
    if not found:raise ValueError('Não achei isso na inicialização. Tenho: '+', '.join(row['nome'] for row in rows[:20])+'.')
    row=found[0];data=bytes([2 if on else 3])+bytes(11);value=row.get('valor') or row['nome'];path=APROVADO+'\\'+row['chave']
    if row['de_todos']:
        from core import administrador
        quote=value.replace("'","''");administrador.run(f"New-Item -Force -Path 'HKLM:\\{path}' -ErrorAction SilentlyContinue | Out-Null; Set-ItemProperty -Path 'HKLM:\\{path}' -Name '{quote}' -Type Binary -Value ([byte[]]({','.join(map(str,data))}))",30)
    else:
        import winreg
        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER,path,0,winreg.KEY_SET_VALUE|winreg.KEY_WOW64_64KEY) as key:winreg.SetValueEx(key,value,0,winreg.REG_BINARY,data)
    now=next((item['ligado'] for item in inicializacao() if item['nome']==row['nome'] and item['raiz']==row['raiz']),None);return {'ok':now==on,'conferido':True,'programa':row['nome'],'abre_com_o_windows':now,**({} if now==on else {'error':'O Windows não guardou a mudança.'})}


# -- rede e protecao ---------------------------------------------------------------
def rede():
    import socket
    import psutil
    stats=psutil.net_if_stats();rows=[]
    for name,addresses in psutil.net_if_addrs().items():
        ip=next((item.address for item in addresses if item.family==socket.AF_INET),'')
        if ip and not ip.startswith(('127.','169.254.')) and stats.get(name) and stats[name].isup:rows.append({'placa':name,'ip':ip,'velocidade':f'{stats[name].speed} Mbps' if stats[name].speed else ''})
    lag=[]
    for host in ('1.1.1.1','8.8.8.8'):
        try:
            begin=time.perf_counter()
            with socket.create_connection((host,443),3):lag.append((time.perf_counter()-begin)*1000)
        except OSError:pass
    try:begin=time.perf_counter();socket.getaddrinfo('www.google.com',443);names=(time.perf_counter()-begin)*1000
    except OSError:names=None
    talking={}
    try:
        for item in psutil.net_connections('inet'):
            if item.status=='ESTABLISHED' and item.raddr and item.pid and not item.raddr.ip.startswith(('127.','::1')):
                try:name=psutil.Process(item.pid).name()
                except psutil.Error:continue
                talking[name]=talking.get(name,0)+1
    except (psutil.AccessDenied,OSError):pass
    return {'internet':bool(lag),'atraso_ms':round(min(lag)) if lag else None,'nomes_ms':round(names) if names is not None else None,'placas':rows,'programas_conectados':[f'{name} ({count})' for name,count in sorted(talking.items(),key=lambda row:-row[1])[:10]]}


SEGURANCA="""$d=Get-MpComputerStatus -ErrorAction SilentlyContinue;$f=@(Get-NetFirewallProfile -ErrorAction SilentlyContinue|Where-Object{-not $_.Enabled}|ForEach-Object Name);$a=@(Get-CimInstance -Namespace root/SecurityCenter2 -ClassName AntiVirusProduct -ErrorAction SilentlyContinue|ForEach-Object displayName);$t=@(Get-MpThreatDetection -ErrorAction SilentlyContinue|Select-Object -First 5|ForEach-Object{($_.Resources -join ', ')});
[pscustomobject]@{antivirus=$a;tempo_real=$d.RealTimeProtectionEnabled;assinaturas_dias=$d.AntivirusSignatureAge;ultima_rapida_dias=$d.QuickScanAge;firewall_desligado=$f;ameacas=$t;reinicio_pendente=(Test-Path 'HKLM:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\WindowsUpdate\\Auto Update\\RebootRequired')}"""


def seguranca():
    """Antivirus, firewall e ameacas vistas pelo proprio Windows; None quando nao respondeu."""
    return _ps(SEGURANCA,22)


def saude_discos():return _ps('Get-PhysicalDisk -ErrorAction SilentlyContinue | Select-Object FriendlyName,MediaType,HealthStatus',15)


def saude(avanco=lambda pecas:None):
    """Exame geral. As partes rodam juntas e cada uma aparece quando fica pronta."""
    parts={};order=('Processador','Memória','Disco','Vídeo','Proteção','Inicialização');cards={name:{'nome':name,'estado':'medindo','valor':'','detalhe':'medindo','parte':.3} for name in order};lock=threading.Lock()
    def card(name,**value):
        with lock:cards[name].update(value);avanco([dict(item) for item in cards.values() if item['nome'] in cards])
    def run(name,work):
        try:parts[name]=work()
        except Exception as error:parts[name]=None;print('[Exame]',name,type(error).__name__)
    jobs={'cpu':processador,'memoria':memoria,'discos':discos,'video':video,'sistema':sistema,'bateria':bateria,'processos':processos,'inicio':inicializacao,'seguranca':seguranca,'saude_discos':saude_discos,'rede':rede,'placa':placa}
    def finish(name):
        value=parts.get(name)
        if name=='cpu' and value and value['uso'] is None:card('Processador',valor=str(value['nucleos']),detalhe=value['nome'][:60]+', uso não medido',parte=1,estado='bom')
        elif name=='cpu' and value:card('Processador',valor=f"{value['uso']:.0f}%",detalhe=f"{value['nome']}, {value['nucleos']} núcleos"[:60],parte=value['uso']/100,estado='atencao' if value['uso']>85 else 'bom')
        elif name=='memoria' and value:card('Memória',valor=f"{value['uso']:.0f}%",detalhe=f"{tamanho(value['em_uso'])} de {tamanho(value['total'])}",parte=value['uso']/100,estado='ruim' if value['uso']>92 else 'atencao' if value['uso']>80 else 'bom')
        elif name=='discos' and value:
            main=next((disk for disk in value if disk['letra'].upper().startswith('C')),value[0]);card('Disco',valor=f"{main['uso']:.0f}%",detalhe=f"{tamanho(main['livre'])} livres em {main['letra']}",parte=main['uso']/100,estado='ruim' if main['uso']>92 else 'atencao' if main['uso']>84 else 'bom')
        elif name=='video':card('Vídeo',**({'valor':tamanho(value[0]['memoria']) if value[0]['memoria'] else 'Ok','detalhe':value[0]['nome'][:50],'parte':1,'estado':'bom'} if value else {'valor':'?','detalhe':'não medido','parte':0,'estado':'atencao'}))
        elif name=='seguranca':
            bad=value and (value.get('tempo_real') is False and not value.get('antivirus') or value.get('ameacas'));warn=value and (value.get('firewall_desligado') or (value.get('assinaturas_dias') or 0)>7)
            card('Proteção',**({'valor':'Alerta' if bad else 'Atenção' if warn else 'Ativa','detalhe':('ameaça registrada' if value.get('ameacas') else 'antivírus desligado') if bad else ('firewall desligado' if value.get('firewall_desligado') else 'vacina desatualizada') if warn else ', '.join(value.get('antivirus') or ['Windows Defender'])[:40],'parte':1,'estado':'ruim' if bad else 'atencao' if warn else 'bom'} if value else {'valor':'?','detalhe':'não medido','parte':0,'estado':'atencao'}))
        elif name=='inicio':
            count=sum(row['ligado'] for row in value or []);card('Inicialização',**({'valor':str(count),'detalhe':'programas abrem com o Windows','parte':min(1,count/20),'estado':'atencao' if count>10 else 'bom'} if value is not None else {'valor':'?','detalhe':'não medido','parte':0,'estado':'atencao'}))
    avanco(list(cards.values()));shown={'cpu':'Processador','memoria':'Memória','discos':'Disco'}
    with ThreadPoolExecutor(6) as pool:
        futures={pool.submit(run,name,work):name for name,work in jobs.items()}
        from concurrent.futures import as_completed
        for future in as_completed(futures):
            name=futures[future];finish(name)
            if name in shown and not parts.get(name):card(shown[name],valor='?',detalhe='não medido',parte=0,estado='atencao')
    return parts,list(cards.values())


def achados(parts):
    """Problemas de verdade, do pior para o menor, cada um com o que fazer."""
    rows=[];add=lambda level,what,fix:rows.append({'gravidade':level,'achado':what,'solucao':fix})
    for disk in parts.get('discos') or []:
        if disk['uso']>92:add('alta',f"{disk['letra']} está {disk['uso']:.0f}% cheio, com {tamanho(disk['livre'])} livres",'limpar e ver o que mais ocupa espaço')
        elif disk['uso']>84:add('média',f"{disk['letra']} está {disk['uso']:.0f}% cheio",'ver o que ocupa espaço')
    health=parts.get('saude_discos');health=[health] if isinstance(health,dict) else health or []
    for disk in health:
        if disk.get('HealthStatus') not in (None,'Healthy',0,'0'):add('alta',f"O Windows avisa problema no disco {disk.get('FriendlyName')}",'copiar os arquivos importantes e trocar o disco')
    memory=parts.get('memoria')
    if memory and memory['uso']>85:heavy=((parts.get('processos') or {}).get('por_memoria') or [{}])[0];add('alta' if memory['uso']>92 else 'média',f"Memória em {memory['uso']:.0f}%"+(f", puxada por {heavy.get('programa')} com {heavy.get('memoria')}" if heavy else ''),'fechar o que não está usando')
    safe=parts.get('seguranca')
    if safe:
        if safe.get('ameacas'):add('alta','O antivírus registrou ameaças: '+'; '.join(map(str,safe['ameacas']))[:200],'rodar uma verificação completa')
        if safe.get('tempo_real') is False and not [name for name in safe.get('antivirus') or [] if 'defender' not in name.lower()]:add('alta','A proteção em tempo real está desligada','ligar o Windows Defender')
        if safe.get('firewall_desligado'):add('média','Firewall desligado em: '+', '.join(safe['firewall_desligado']),'ligar o firewall')
        if (safe.get('assinaturas_dias') or 0)>7 and (safe.get('assinaturas_dias') or 0)<9999:add('média',f"Vacinas do antivírus com {safe['assinaturas_dias']} dias",'atualizar as vacinas')
        if safe.get('reinicio_pendente'):add('baixa','O Windows espera reiniciar para terminar atualizações','reiniciar quando puder')
    start=[row for row in parts.get('inicio') or [] if row['ligado']]
    if len(start)>10:add('média',f'{len(start)} programas abrem com o Windows','desligar os que você não usa')
    system=parts.get('sistema')
    if system and system['ligado_ha_horas']>24*7:add('baixa',f"Ligado há {system['ligado_ha_horas']/24:.0f} dias sem reiniciar",'reiniciar')
    net=parts.get('rede')
    if net and not net['internet']:add('alta','Sem internet agora','conferir o cabo ou o Wi-Fi')
    elif net and (net['atraso_ms'] or 0)>150:add('média',f"Internet com atraso de {net['atraso_ms']} ms",'aproximar do roteador ou usar cabo')
    order={'alta':0,'média':1,'baixa':2};return sorted(rows,key=lambda row:order[row['gravidade']])


# -- espaco ------------------------------------------------------------------------
def _medir(root,until,skip=()):
    """Bytes de uma pasta inteira, sem seguir atalhos. (bytes, completo)."""
    total=0;pending=[str(root)]
    while pending:
        if time.monotonic()>until or _parar.is_set():return total,False
        try:entries=os.scandir(pending.pop())
        except OSError:continue
        with entries:
            for entry in entries:
                try:
                    if limpeza._link(entry):continue
                    if entry.is_dir(follow_symlinks=False):pending.append(entry.path)
                    else:total+=entry.stat(follow_symlinks=False).st_size
                except OSError:continue
    return total,True


def espaco(root,segundos=40,avanco=lambda rows:None):
    """Tamanho de cada pasta logo abaixo de root, medidas em paralelo."""
    until=time.monotonic()+segundos;rows=[];loose=0;folders=[];full=True
    with os.scandir(root) as entries:
        for entry in entries:
            try:
                if limpeza._link(entry):continue
                if entry.is_dir(follow_symlinks=False):folders.append((entry.name,entry.path))
                else:loose+=entry.stat(follow_symlinks=False).st_size
            except OSError:continue
    with ThreadPoolExecutor(6) as pool:
        from concurrent.futures import as_completed
        jobs={pool.submit(_medir,path,until):(name,path) for name,path in folders};tick=0
        for job in as_completed(jobs):
            name,path=jobs[job];size,done=job.result();full=full and done
            if size:rows.append({'nome':name,'caminho':path,'bytes':size})
            if time.monotonic()-tick>.35:tick=time.monotonic();avanco(rows)
    if loose:rows.append({'nome':'Arquivos soltos','caminho':str(root),'bytes':loose})
    rows.sort(key=lambda row:-row['bytes']);avanco(rows);return rows,full


PULAR={'windows','$recycle.bin','system volume information','programdata','program files','program files (x86)','node_modules','.git','appdata'}


def _pessoais(where=''):
    return [existing(where)] if where else [path for path in {folder(name) for name in ('desktop','downloads','documents','pictures','music','videos')} if path.is_dir()]


def _arquivos(roots,until):
    for root in roots:
        pending=[str(root)]
        while pending:
            if time.monotonic()>until or _parar.is_set():return
            try:entries=os.scandir(pending.pop())
            except OSError:continue
            with entries:
                for entry in entries:
                    try:
                        if limpeza._link(entry):continue
                        if entry.is_dir(follow_symlinks=False):
                            if entry.name.lower() not in PULAR:pending.append(entry.path)
                        else:yield entry.path,entry.stat(follow_symlinks=False)
                    except OSError:continue


def grandes(where='',limit=15,segundos=30,antigos=False):
    """Os maiores arquivos; com antigos, so os que ninguem mexe ha mais de um ano."""
    import heapq
    border=time.time()-365*86400;rows=((info.st_size,path,info.st_mtime) for path,info in _arquivos(_pessoais(where),time.monotonic()+segundos) if info.st_size>5_000_000 and (not antigos or max(info.st_mtime,info.st_atime)<border))
    return [{'nome':Path(path).name,'caminho':path,'bytes':size,'tamanho':tamanho(size),'mudou':datetime.fromtimestamp(changed).strftime('%d/%m/%Y')} for size,path,changed in heapq.nlargest(limit,rows)]


def _resumo_hash(path,inteiro=False):
    digest=hashlib.blake2b(digest_size=20)
    with open(path,'rb') as file:
        if inteiro:
            while block:=file.read(1<<20):digest.update(block)
        else:
            size=os.fstat(file.fileno()).st_size;digest.update(file.read(65536));file.seek(max(0,size-65536));digest.update(file.read(65536))
    return digest.digest()


def duplicados(where='',segundos=45):
    """Arquivos identicos byte a byte. Fica o mais antigo; os outros sao as copias."""
    until=time.monotonic()+segundos;sizes={}
    for path,info in _arquivos(_pessoais(where),until-segundos*.4):
        if info.st_size>100_000:sizes.setdefault(info.st_size,[]).append((path,info.st_ctime))
    groups=[]
    for size,paths in sorted(sizes.items(),reverse=True):
        if len(paths)<2:continue
        if time.monotonic()>until:break
        quick={}
        for path,born in paths:
            try:quick.setdefault(_resumo_hash(path),[]).append((path,born))
            except OSError:continue
        for same in quick.values():
            if len(same)<2:continue
            exact={}
            for path,born in same:
                try:exact.setdefault(_resumo_hash(path,True) if size>131072 else b'',[]).append((path,born))
                except OSError:continue
            for copies in exact.values():
                if len(copies)>1:copies.sort(key=lambda row:(row[1],len(row[0])));groups.append({'fica':copies[0][0],'copias':[path for path,_ in copies[1:]],'bytes':size})
    return groups


# -- um arquivo por dentro ------------------------------------------------------------
ASSINATURAS=((b'MZ','programa do Windows'),(b'%PDF','PDF'),(b'PK\x03\x04','arquivo compactado ou documento do Office'),(b'\x89PNG','imagem PNG'),(b'\xff\xd8\xff','imagem JPEG'),(b'GIF8','imagem GIF'),(b'Rar!','RAR'),(b'7z\xbc\xaf','7-Zip'),(b'\xd0\xcf\x11\xe0','documento antigo do Office ou MSI'),(b'ID3','música MP3'),(b'OggS','áudio Ogg'),(b'fLaC','música FLAC'),(b'RIFF','WAV, AVI ou WebP'),(b'SQLite format 3','banco de dados SQLite'),(b'\x7fELF','programa de Linux'))
PERIGOSAS={'.exe','.scr','.bat','.cmd','.ps1','.vbs','.js','.jse','.wsf','.msi','.com','.pif','.hta','.lnk','.reg','.dll'}


def arquivo(said):
    """Tudo o que da para saber de um arquivo ou pasta sem abrir nem executar."""
    path=existing(said);info=path.stat();stamp=lambda value:datetime.fromtimestamp(value).strftime('%d/%m/%Y %H:%M');out={'nome':path.name,'caminho':str(path),'criado':stamp(info.st_ctime),'mudou':stamp(info.st_mtime)}
    if path.is_dir():
        size,full=_medir(path,time.monotonic()+20);kinds={};count=0
        for item,_ in _arquivos([path],time.monotonic()+10):count+=1;kinds[Path(item).suffix.lower() or 'sem extensão']=kinds.get(Path(item).suffix.lower() or 'sem extensão',0)+1
        return {**out,'tipo':'pasta','tamanho':tamanho(size)+('' if full else ' ou mais'),'arquivos':count,'mais_comuns':dict(sorted(kinds.items(),key=lambda row:-row[1])[:8])}
    with open(path,'rb') as file:head=file.read(4096)
    real=next((name for sign,name in ASSINATURAS if head.startswith(sign)),'vídeo MP4' if head[4:8]==b'ftyp' else 'texto' if head and b'\x00' not in head else 'dados' if head else 'vazio');out.update(tamanho=tamanho(info.st_size),tipo_real=real,extensao=path.suffix.lower());alerts=[]
    if info.st_size<=600_000_000:
        digest=hashlib.sha256()
        with open(path,'rb') as file:
            while block:=file.read(1<<20):digest.update(block)
        out['sha256']=digest.hexdigest()
    if re.search(r'\.(?:pdf|docx?|xlsx?|jpe?g|png|mp[34]|txt)\.(?:exe|scr|bat|cmd|js|vbs|com|pif|lnk)$',path.name,re.I):alerts.append('O nome finge ser um documento, mas é um programa.')
    if real=='programa do Windows' and path.suffix.lower() not in ('.exe','.dll','.sys','.scr','.ocx','.cpl','.com','.drv','.mui'):alerts.append('É um programa com extensão trocada.')
    try:
        mark=open(str(path)+':Zone.Identifier',encoding='utf-8',errors='replace').read() if WINDOWS else '';found=re.search(r'HostUrl=(\S+)',mark);out['veio_de']=found[1][:200] if found else 'internet' if 'ZoneId=3' in mark else None
    except OSError:pass
    if real=='programa do Windows':
        signed=_ps("$s=Get-AuthenticodeSignature -LiteralPath '"+str(path).replace("'","''")+"';$v=(Get-Item -LiteralPath '"+str(path).replace("'","''")+"').VersionInfo;[pscustomobject]@{estado=[string]$s.Status;de=$s.SignerCertificate.Subject;produto=$v.ProductName;versao=$v.ProductVersion;empresa=$v.CompanyName;descricao=$v.FileDescription}",20)
        if signed:
            signer=re.search(r'(?:CN|O)=("?)([^",]+)\1',str(signed.get('de') or ''));out.update(produto=signed.get('produto'),versao=signed.get('versao'),empresa=signed.get('empresa'),descricao=signed.get('descricao'),assinatura={'Valid':'válida, de '+(signer[2] if signer else 'quem publicou'),'NotSigned':'sem assinatura','HashMismatch':'QUEBRADA: o arquivo foi alterado'}.get(signed.get('estado'),signed.get('estado')))
            if signed.get('estado')=='HashMismatch':alerts.append('O arquivo foi alterado depois de assinado.')
            elif signed.get('estado')=='NotSigned':alerts.append('Ninguém assinou este programa; só abra se confiar na origem.')
        else:out['assinatura']='não conferida'
    elif real.startswith('imagem'):
        try:
            from PIL import Image
            with Image.open(path) as image:
                out['dimensoes']=f'{image.width} x {image.height}';exif=image.getexif();camera=' '.join(str(exif.get(tag) or '').strip() for tag in (271,272)).strip()
                if camera:out['camera']=camera
                if exif.get(306):out['tirada_em']=str(exif.get(306))
                if 34853 in exif:out['tem_localizacao']=True
        except Exception:alerts.append('A imagem está danificada ou incompleta.')
    elif head.startswith(b'PK'):
        import zipfile
        try:
            with zipfile.ZipFile(path) as bundle:names=bundle.namelist();out.update(itens_dentro=len(names),exemplos=names[:12],aberto_ocupa=tamanho(sum(item.file_size for item in bundle.infolist())))
            if path.suffix.lower()=='.zip' and any(Path(name).suffix.lower() in PERIGOSAS for name in names):alerts.append('Tem programa dentro: '+', '.join(name for name in names if Path(name).suffix.lower() in PERIGOSAS)[:160])
        except (zipfile.BadZipFile,OSError):alerts.append('O compactado está danificado.')
    elif real=='texto':
        text=head.decode('utf-8','replace');out['comeco']=text[:600];out['linhas']=sum(block.count(b'\n') for block in iter(lambda f=open(path,'rb'):f.read(1<<20),b'')) if info.st_size<50_000_000 else None
    if path.suffix.lower() in PERIGOSAS and out.get('veio_de') and not out.get('assinatura','').startswith('válida'):alerts.append('É executável e veio da internet.')
    return {**{key:value for key,value in out.items() if value not in (None,'')},'alertas':alerts or 'nada suspeito nos sinais que consigo ver'}


# -- comandos ------------------------------------------------------------------------
GRUPOS={'temporarios':'Temporários','navegadores':'Navegadores','navegador':'Navegadores','cache':'Navegadores','programas':'Programas','aplicativos':'Programas','video':'Vídeo e miniaturas','miniaturas':'Vídeo e miniaturas','relatorios':'Relatórios de erro','erros':'Relatórios de erro','atualizacoes':'Atualizações','lixeira':'Lixeira','lixo':'Lixeira'}


class Cena:
    """Leva a medicao para a tela sem atrasar o trabalho."""
    def __init__(self,player,name,title):self.player=player;self.name=name;self.title=title;self.at=0.
    def __call__(self,data,force=False):
        if self.player is None or not force and time.monotonic()-self.at<.3:return
        first,self.at=self.at==0,time.monotonic()
        from core import tela
        try:
            # Um exame por vez na tela; o resultado fica um minuto e meio e sai sozinho.
            if first:tela.trocar([name for name in ('limpeza','exame','espaco') if name!=self.name])
            if force:tela.passageira(self.name,data,self.player,self.title,90)
            else:tela.cena(self.name,data,self.player,titulo=self.title)
        except Exception as error:print('[Exame] cena:',type(error).__name__)


def _escolha(said):
    text=plain(said);chosen=[]
    for word,name in GRUPOS.items():
        if word in text and name not in chosen:chosen.append(name)
    return chosen


@_guard
def comando(p,player=None):
    _parar.clear();action=plain(p.get('acao') or 'saude').replace(' ','_');what=str(p.get('alvo') or '').strip()
    if action=='saude':
        show=Cena(player,'exame','Saúde do computador');parts,cards=saude(lambda rows:show({'pecas':rows,'fase':'medindo'}));show({'pecas':cards,'fase':'pronto'},True);found=achados(parts);missing=[name for name in ('seguranca','video','inicio') if parts.get(name) is None]
        return {'ok':True,'medido_agora':True,'sistema':parts.get('sistema'),'pecas':[f"{card['nome']}: {card['valor']} ({card['detalhe']})" for card in cards],'bateria':parts.get('bateria'),'problemas':found or 'nenhum problema encontrado','mais_pesados':(parts.get('processos') or {}).get('por_memoria',[])[:5],**({'nao_medido':missing} if missing else {}),'nota':'Diga o que importa em duas ou três frases e ofereça resolver o primeiro problema. Não leia a lista.'}
    if action=='pecas':
        cpu,mem=processador(),memoria();disks=saude_discos();return {'ok':True,**placa(),'processador':f"{cpu['nome']}, {cpu['nucleos']} núcleos",'memoria':tamanho(mem['total']),'video':[card['nome']+(f", {tamanho(card['memoria'])}" if card['memoria'] else '')+(f", driver {card['driver']} de {card['data']}" if card['driver'] else '') for card in video()] or 'não medido','discos':[f"{disk['letra']} {tamanho(disk['total'])}, {tamanho(disk['livre'])} livres" for disk in discos()],**({'saude_dos_discos':disks} if disks else {}),'sistema':sistema(),**({'bateria':bateria()} if bateria() else {})}
    if action in ('analisar_limpeza','limpar'):
        show=Cena(player,'limpeza','Limpeza');before=limpeza.analisar();shape=lambda rows,phase,free:{'fase':phase,'total':sum(row['bytes'] for row in before if row['nome']!='Lixeira' or phase!='analise'),'liberado':free,'grupos':rows}
        rows=[{'nome':row['nome'],'total':row['bytes'],'resta':row['bytes'],'estado':'cheio'} for row in before if row['bytes']];total=sum(row['bytes'] for row in before);show({'fase':'analise','total':total,'liberado':0,'grupos':rows},True)
        listing=[{'grupo':row['nome'],'tamanho':tamanho(row['bytes']),'o_que_e':row['sobre'],**({'precisa_administrador':True} if row['admin'] else {})} for row in sorted(before,key=lambda row:-row['bytes']) if row['bytes']]
        if action=='analisar_limpeza':return {'ok':True,'medido_agora':True,'da_para_liberar':tamanho(total),'grupos':listing,'nota':'Diga o total e pergunte se pode limpar. A Lixeira só sai se a pessoa disser.'}
        chosen=_escolha(what) or [row['nome'] for row in before if not row['admin'] and row['nome']!='Lixeira'];everything=any(word in plain(what) for word in ('tudo','completa','profunda','geral'))
        if everything:chosen=[row['nome'] for row in before]
        # A Lixeira guarda coisas da pessoa: so com a palavra dela.
        if 'Lixeira' in chosen and not re.search(r'\b(?:lixeira|lixo|tudo)\b',plain(poder.texto())):chosen.remove('Lixeira')
        chosen=[name for name in chosen if any(row['nome']==name and row['bytes'] for row in before)]
        if not chosen:return {'ok':True,'liberado':'0 B','nota':'Já está limpo: não há nada descartável para tirar.'}
        poder.check('apagar:limpeza:'+','.join(sorted(chosen)),'limpar '+', '.join(chosen))
        state={row['nome']:row for row in rows if row['nome'] in chosen};free=lambda:sum(row['total']-row['resta'] for row in state.values())
        def move(name,left,size):state[name].update(resta=left,total=max(size,state[name]['total']),estado='limpando');show({'fase':'limpando','total':total,'liberado':free(),'grupos':list(state.values())})
        disk=discos();done=[]
        for name in chosen:
            done+=limpeza.limpar([name],move,_parar.is_set);state[name]['estado']='pronto';show({'fase':'limpando','total':total,'liberado':free(),'grupos':list(state.values())},True)
        gone=sum(row['antes']-row['depois'] for row in done);rest=sum(row['depois'] for row in done)
        if gone<=0 and rest<20_000_000:show({'fase':'fim','total':total,'liberado':0,'grupos':list(state.values())},True);return {'ok':True,'conferido':True,'liberado':'0 B','nota':f'Já estava limpo. Só restam {tamanho(rest)} que programas abertos estão usando.'}
        show({'fase':'fim','total':total,'liberado':gone,'grupos':list(state.values())},True);after=discos()
        return {'ok':gone>0 or all(row['depois']==0 for row in done),'conferido':True,'liberado':tamanho(max(0,gone)),'por_grupo':[{'grupo':row['nome'],'liberou':tamanho(max(0,row['antes']-row['depois'])),**({'ficou':tamanho(row['depois'])+', em uso por programas abertos'} if row['depois']>1_000_000 else {})} for row in done],**({'espaco_livre_agora':f"{tamanho(after[0]['livre'])} em {after[0]['letra']}"} if after else {}),**({'interrompido':True} if _parar.is_set() else {}),**({'ficou_para_depois':[row for row in listing if row['grupo'] not in chosen]} if len(chosen)<len(listing) else {}),**({} if gone>0 else {'error':'Nada pôde ser apagado: os arquivos estão em uso. Diga isso.'})}
    if action=='parar':_parar.set();return {'ok':True,'parado':True}
    if action=='espaco':
        root=Path(what+'\\') if re.fullmatch(r'[A-Za-z]:',what) else existing(what) if what else Path(os.environ.get('SystemDrive','C:')+'\\') if WINDOWS else Path.home()
        show=Cena(player,'espaco','O que ocupa '+(root.name or str(root).rstrip('\\')));rows,full=espaco(root,avanco=lambda rows:show({'itens':[{'nome':row['nome'],'bytes':row['bytes']} for row in rows]}));show({'itens':[{'nome':row['nome'],'bytes':row['bytes']} for row in rows]},True)
        return {'ok':True,'medido_agora':True,'pasta':str(root),'maiores':[{'nome':row['nome'],'tamanho':tamanho(row['bytes']),'caminho':row['caminho']} for row in rows[:12]],**({} if full else {'parcial':'Nem tudo coube no tempo; os números são um mínimo.'}),'nota':'Diga os três maiores e ofereça abrir um deles.'}
    if action in ('grandes','antigos'):
        rows=grandes(what,antigos=action=='antigos')
        if player is not None and rows:Cena(player,'espaco','Maiores arquivos' if action=='grandes' else 'Parados há mais de um ano')({'itens':[{'nome':row['nome'],'bytes':row['bytes']} for row in rows]},True)
        return {'ok':True,'arquivos':[{key:row[key] for key in ('nome','tamanho','mudou','caminho')} for row in rows],'nota':'Para apagar, use arquivos com os caminhos que a pessoa escolher.' if rows else 'Nada grande nessas pastas.'}
    if action=='duplicados':
        groups=duplicados(what);waste=sum(len(group['copias'])*group['bytes'] for group in groups);return {'ok':True,'conjuntos':len(groups),'desperdicio':tamanho(waste),'maiores':[{'fica':group['fica'],'copias':group['copias'][:5],'cada':tamanho(group['bytes'])} for group in groups[:10]],'nota':'São idênticos byte a byte. Para limpar, pergunte antes e mande só as copias para a Lixeira com arquivos.' if groups else 'Nenhuma cópia idêntica.'}
    if action=='arquivo':
        if not what:raise ValueError('Diga qual arquivo ou pasta.')
        return {'ok':True,**arquivo(what)}
    if action=='programas':
        rows=programas()
        if rows is None:raise ValueError('A lista de programas só existe no Windows.')
        wanted=plain(what);rows=[row for row in rows if not wanted or wanted in plain(row['nome']+' '+row['de'])];return {'ok':True,'quantos':len(rows),'programas':[{'nome':row['nome'],**({'versao':row['versao']} if row['versao'] else {}),**({'tamanho':tamanho(row['kb']*1024)} if row['kb'] else {}),**({'instalado':f"{row['data'][6:8]}/{row['data'][4:6]}/{row['data'][:4]}"} if re.fullmatch(r'\d{8}',row['data']) else {})} for row in rows[:25]]}
    if action=='inicializacao':
        rows=inicializacao()
        if rows is None:raise ValueError('Só existe no Windows.')
        return {'ok':True,'ligados':[row['nome'] for row in rows if row['ligado']],'desligados':[row['nome'] for row in rows if not row['ligado']]}
    if action in ('desligar_inicio','ligar_inicio'):return mudar_inicializacao(what,action=='ligar_inicio')
    if action=='processos':return {'ok':True,'medido_agora':True,**processos()}
    if action=='rede':return {'ok':True,'medido_agora':True,**rede()}
    if action=='seguranca':
        value=seguranca()
        if value is None:raise ValueError('O Windows não respondeu sobre a proteção. Não diga que está seguro.')
        return {'ok':True,'medido_agora':True,**value,'problemas':achados({'seguranca':value}) or 'nenhum'}
    if action=='verificar_virus':
        from core.powershell_service import run_script
        full='complet' in plain(what);result=run_script(f'Start-MpScan -ScanType {"FullScan" if full else "QuickScan"} -ErrorAction Stop;Get-MpThreatDetection|Select-Object -First 5 -ExpandProperty Resources',600)
        if not result.get('ok',True) or result.get('returncode'):raise ValueError('O Defender não fez a verificação: '+str(result.get('stderr') or result.get('error') or 'sem motivo informado')[:200])
        found=str(result.get('stdout') or '').strip();return {'ok':True,'conferido':True,'verificacao':'completa' if full else 'rápida','registros_de_ameaca':found or 'nenhum'}
    raise ValueError('Ação desconhecida.')
