"""Le e escreve calendarios (.ics) com repeticao, excecao, fuso e dia inteiro."""
import re
import uuid
from datetime import date,datetime,time as hora,timedelta,timezone
from zoneinfo import ZoneInfo

WINDOWS_TZ={'e. south america standard time':'America/Sao_Paulo','brasilia standard time':'America/Sao_Paulo','eastern standard time':'America/New_York','pacific standard time':'America/Los_Angeles','gmt standard time':'Europe/London','romance standard time':'Europe/Paris','central brazilian standard time':'America/Cuiaba','sa western standard time':'America/Manaus','bahia standard time':'America/Bahia'}


def _linhas(text):return re.sub(r'\r?\n[ \t]','',text.replace('\r\n','\n')).split('\n')


def _limpa(value):return re.sub(r'\\([,;\\])',r'\1',value.replace('\\n','\n').replace('\\N','\n')).strip()


def _fuso(name):
    try:return ZoneInfo(WINDOWS_TZ.get(str(name).strip('"').lower(),str(name).strip('"')))
    except Exception:return None


def _quando(value,params):
    """(instante, dia inteiro). Sem fuso escrito, vale o deste computador."""
    value=value.strip()
    if params.get('VALUE')=='DATE' or re.fullmatch(r'\d{8}',value):return datetime.strptime(value[:8],'%Y%m%d').astimezone(),True
    moment=datetime.strptime(value.rstrip('Z')[:15],'%Y%m%dT%H%M%S')
    if value.endswith('Z'):return moment.replace(tzinfo=timezone.utc),False
    zone=_fuso(params['TZID']) if params.get('TZID') else None;return moment.replace(tzinfo=zone) if zone else moment.astimezone(),False


def _duracao(value):
    found=re.match(r'([+-]?)P(?:(\d+)W)?(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?$',value)
    if not found:return timedelta()
    weeks,days,hours,minutes,seconds=(int(part or 0) for part in found.groups()[1:]);return timedelta(days=days+weeks*7,hours=hours,minutes=minutes,seconds=seconds)*(-1 if found[1]=='-' else 1)


def ler(text):
    """Compromissos crus: um por VEVENT."""
    events=[];now=None;depth=[];name=''
    for line in _linhas(text):
        head,sep,value=line.partition(':')
        if not sep:continue
        # Dois pontos dentro de aspas pertencem ao parametro.
        while head.count('"')%2:more,_,value=value.partition(':');head+=':'+more
        parts=re.split(r';(?=(?:[^"]*"[^"]*")*[^"]*$)',head);key=parts[0].upper();params={k.upper():v.strip('"') for k,_,v in (part.partition('=') for part in parts[1:])}
        if key=='BEGIN':
            depth.append(value.upper())
            if value.upper()=='VEVENT':now={'fora':[]}
            continue
        if key=='END':
            if value.upper()=='VEVENT' and now is not None:
                if 'inicio' in now:events.append(now)
                now=None
            if depth:depth.pop()
            continue
        if key=='X-WR-CALNAME' and not name:name=_limpa(value)
        if now is None or depth and depth[-1]!='VEVENT':continue
        try:
            if key=='DTSTART':now['inicio'],now['dia']=_quando(value,params)
            elif key=='DTEND':now['fim'],_=_quando(value,params)
            elif key=='DURATION':now['duracao']=_duracao(value)
            elif key=='EXDATE':now['fora']+=[_quando(item,params)[0] for item in value.split(',')]
            elif key=='RECURRENCE-ID':now['no_lugar'],_=_quando(value,params)
            elif key=='RRULE':now['regra']=value
            elif key in ('SUMMARY','LOCATION','DESCRIPTION','UID','STATUS','URL'):now[{'SUMMARY':'titulo','LOCATION':'local','DESCRIPTION':'notas','UID':'uid','STATUS':'estado','URL':'link'}[key]]=_limpa(value)
        except (ValueError,OverflowError):continue
    return {'nome':name,'eventos':events}


def _chave(moment):return moment.astimezone(timezone.utc).replace(microsecond=0)


def entre(data,begin,end,limite=300):
    """Compromissos que acontecem no periodo, com as repeticoes abertas."""
    from dateutil.rrule import rrulestr
    moved={(item.get('uid'),_chave(item['no_lugar'])) for item in data['eventos'] if 'no_lugar' in item};rows=[]
    for item in data['eventos']:
        if item.get('estado','').upper()=='CANCELLED':continue
        start=item['inicio'];length=item['fim']-start if item.get('fim') and item['fim']>=start else item.get('duracao') or (timedelta(days=1) if item.get('dia') else timedelta(hours=1));starts=[start]
        if item.get('regra') and 'no_lugar' not in item:
            skip={_chave(moment) for moment in item['fora']};zone=start.tzinfo
            try:
                # A repeticao anda no relogio da parede: 9h continua 9h quando muda o horario de verao.
                rule=re.sub(r'UNTIL=(\d{8})(T\d{6})?Z?',lambda m:'UNTIL='+m[1]+(m[2] or 'T235959'),item['regra']);plain=start.replace(tzinfo=None);window=begin.astimezone(zone).replace(tzinfo=None)-length
                starts=[]
                for moment in rrulestr('RRULE:'+rule,dtstart=plain).xafter(window,count=limite,inc=True):
                    local=moment.replace(tzinfo=zone)
                    if local>=end:break
                    if _chave(local) not in skip and (item.get('uid'),_chave(local)) not in moved:starts.append(local)
            except (ValueError,TypeError,ZeroDivisionError):starts=[start]
        for moment in starts:
            finish=moment+length
            if finish>begin and moment<end:rows.append({'titulo':item.get('titulo') or 'Sem título','inicio':moment,'fim':finish,'dia':item.get('dia',False),**{key:item[key] for key in ('local','notas','link','uid') if item.get(key)}})
    rows.sort(key=lambda row:(row['inicio'],row['titulo']));return rows[:limite]


def _escreve(value):return str(value).replace('\\','\\\\').replace(';','\\;').replace(',','\\,').replace('\n','\\n')


def evento(titulo,inicio,fim,dia=False,local='',notas='',aviso=None,uid=None):
    """Um VEVENT pronto para mandar a um calendario."""
    stamp=lambda moment:moment.astimezone(timezone.utc).strftime('%Y%m%dT%H%M%SZ');uid=uid or uuid.uuid4().hex+'@jarvis'
    when=[f"DTSTART;VALUE=DATE:{inicio:%Y%m%d}",f"DTEND;VALUE=DATE:{fim:%Y%m%d}"] if dia else ['DTSTART:'+stamp(inicio),'DTEND:'+stamp(fim)]
    lines=['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//DIEF JARVIS//PT-BR','BEGIN:VEVENT','UID:'+uid,'DTSTAMP:'+stamp(datetime.now(timezone.utc)),*when,'SUMMARY:'+_escreve(titulo)]
    if local:lines.append('LOCATION:'+_escreve(local))
    if notas:lines.append('DESCRIPTION:'+_escreve(notas))
    if aviso:lines+=['BEGIN:VALARM','ACTION:DISPLAY','DESCRIPTION:'+_escreve(titulo),f'TRIGGER:-PT{int(aviso)}M','END:VALARM']
    lines+=['END:VEVENT','END:VCALENDAR'];out=[]
    for line in lines:
        raw=line.encode('utf-8')
        while len(raw)>74:
            cut=74
            while raw[cut]&0xC0==0x80:cut-=1
            out.append(raw[:cut].decode());raw=b' '+raw[cut:]
        out.append(raw.decode())
    return uid,'\r\n'.join(out)+'\r\n'
