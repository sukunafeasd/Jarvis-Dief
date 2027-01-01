"""Medidores ao vivo da tela livre: processador, memoria, disco, rede, bateria e relogio."""
import time
from core.poder import plain

NOMES={'cpu':'Processador','memoria':'Memória','disco':'Disco','rede':'Internet','bateria':'Bateria','relogio':'Agora'}
_antes={'rede':None}


def escolher(said):
    text=plain(said)
    if any(word in text for word in ('relogio','hora')) and not any(word in text for word in ('computador','cpu','memoria')):return ['relogio']
    found=[key for key,words in (('cpu',('cpu','processador')),('memoria',('memoria','ram')),('disco',('disco','hd','ssd')),('rede',('rede','internet','download','velocidade')),('bateria',('bateria',))) if any(word in text.split() for word in words)]
    return found or ['cpu','memoria','disco','rede']


def ler(keys):
    """{medidor: [texto, 0..1 ou None, detalhe]} agora."""
    import psutil
    out={}
    for key in keys:
        try:
            if key=='cpu':value=psutil.cpu_percent(None);out[key]=[f'{value:.0f}%',value/100,f'{psutil.cpu_count()} núcleos']
            elif key=='memoria':value=psutil.virtual_memory();out[key]=[f'{value.percent:.0f}%',value.percent/100,f'{(value.total-value.available)/2**30:.1f} de {value.total/2**30:.0f} GB'.replace('.',',')]
            elif key=='disco':
                import os
                value=psutil.disk_usage(os.environ.get('SystemDrive','')+os.sep);out[key]=[f'{value.percent:.0f}%',value.percent/100,f'{value.free/2**30:.0f} GB livres']
            elif key=='rede':
                now=(time.monotonic(),psutil.net_io_counters().bytes_recv,psutil.net_io_counters().bytes_sent);old,_antes['rede']=_antes['rede'],now
                if old and now[0]-old[0]>.2:down,up=((now[n]-old[n])*8/(now[0]-old[0])/1e6 for n in (1,2));out[key]=[f'{down:.1f}'.replace('.',','),min(1,down/100),f'Mbps, enviando {up:.1f}'.replace('.',',')]
                else:out[key]=['…',0,'Mbps']
            elif key=='bateria':value=psutil.sensors_battery();out[key]=[f'{value.percent:.0f}%',value.percent/100,'Carregando' if value.power_plugged else 'Na bateria'] if value else ['Tomada',None,'Este computador não tem bateria']
        except Exception:out[key]=['--',None,'']
    return out
