"""Procura aparelhos na rede de casa (mDNS), sem pacote extra e sem sair da rede local."""
import socket
import struct
import time

SERVICOS={'_home-assistant._tcp.local':'home_assistant','_hue._tcp.local':'hue','_wled._tcp.local':'wled','_shelly._tcp.local':'shelly','_googlecast._tcp.local':'chromecast','_androidtvremote2._tcp.local':'android_tv','_airplay._tcp.local':'airplay','_ipp._tcp.local':'impressora','_printer._tcp.local':'impressora','_http._tcp.local':'http'}


def _nome(name):return b''.join(bytes([len(part)])+part.encode() for part in name.split('.') if part)+b'\0'


def pergunta(names):return struct.pack('>HHHHHH',0,0,len(names),0,0,0)+b''.join(_nome(name)+struct.pack('>HH',12,0x8001) for name in names)


def _le_nome(data,at,depth=0):
    parts=[];end=None
    while at<len(data) and depth<20:
        size=data[at]
        if size==0:at+=1;break
        if size&0xC0==0xC0:
            target=struct.unpack('>H',data[at:at+2])[0]&0x3FFF;end=end or at+2;rest,_=_le_nome(data,target,depth+1);parts.append(rest);at=end;return '.'.join(part for part in parts if part),end
        parts.append(data[at+1:at+1+size].decode('utf-8','replace'));at+=1+size
    return '.'.join(parts),end or at


def resposta(data):
    """Registros uteis de um pacote: PTR, SRV, TXT e A."""
    _,_,questions,answers,authority,extra=struct.unpack('>HHHHHH',data[:12]);at=12;out=[]
    for _ in range(questions):_,at=_le_nome(data,at);at+=4
    for _ in range(answers+authority+extra):
        name,at=_le_nome(data,at);kind,_,_,size=struct.unpack('>HHIH',data[at:at+10]);at+=10;body=data[at:at+size]
        if kind==12:out.append(('PTR',name,_le_nome(data,at)[0]))
        elif kind==33:out.append(('SRV',name,(_le_nome(data,at+6)[0],struct.unpack('>H',body[4:6])[0])))
        elif kind==1 and size==4:out.append(('A',name,socket.inet_ntoa(body)))
        elif kind==16:
            fields={};spot=0
            while spot<len(body):
                length=body[spot];key,_,value=body[spot+1:spot+1+length].partition(b'=');fields[key.decode('utf-8','replace').lower()]=value.decode('utf-8','replace');spot+=1+length
            out.append(('TXT',name,fields))
        at+=size
    return out


def _placas():
    import psutil
    for rows in psutil.net_if_addrs().values():
        for item in rows:
            if item.family==socket.AF_INET and not item.address.startswith(('127.','169.254.')):yield item.address


def juntar(records,fallback=None):
    """Dos registros soltos para aparelhos: tipo, nome, endereco e porta."""
    where={name.lower():value for kind,name,value in records if kind=='A'};ports={name.lower():value for kind,name,value in records if kind=='SRV'};texts={name.lower():value for kind,name,value in records if kind=='TXT'};out={}
    for kind,service,instance in records:
        if kind!='PTR' or service.lower() not in SERVICOS:continue
        host,port=ports.get(instance.lower(),('',0));address=where.get(host.lower()) or (fallback or {}).get(instance.lower());fields=texts.get(instance.lower(),{})
        if not address:continue
        sort=SERVICOS[service.lower()];label=instance[:-len(service)-1].strip('.')
        if sort=='http':
            sort='shelly' if label.lower().startswith('shelly') else 'tasmota' if 'tasmota' in label.lower() else ''
            if not sort:continue
        out[(sort,address)]={'tipo':sort,'nome':fields.get('fn') or fields.get('location_name') or fields.get('ty') or label.replace('\\032',' '),'endereco':address,'porta':port,'dados':fields}
    return list(out.values())


def procurar(segundos=2.6):
    """Pergunta em cada placa de rede e ouve as respostas."""
    sockets=[];records=[];came={}
    for address in _placas():
        try:link=socket.socket(socket.AF_INET,socket.SOCK_DGRAM,socket.IPPROTO_UDP);link.setsockopt(socket.IPPROTO_IP,socket.IP_MULTICAST_TTL,2);link.bind((address,0));link.settimeout(.15);sockets.append(link)
        except OSError:continue
    begin=time.monotonic();asked=-9
    try:
        while time.monotonic()-begin<segundos:
            if time.monotonic()-asked>1:
                asked=time.monotonic()
                for link in sockets:
                    try:link.sendto(pergunta(list(SERVICOS)),('224.0.0.251',5353))
                    except OSError:continue
            for link in sockets:
                try:data,(source,_)=link.recvfrom(9000)
                except OSError:continue
                try:rows=resposta(data)
                except (struct.error,IndexError):continue
                records+=rows
                for kind,_,value in rows:
                    if kind=='PTR':came[value.lower()]=source
            if not sockets:break
    finally:
        for link in sockets:link.close()
    return juntar(records,came)
