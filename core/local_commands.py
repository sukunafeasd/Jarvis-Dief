"""Pedidos que o Jarvis entende e cumpre sem a IA conectada.

Regras simples e conservadoras: uma frase que nao corresponda exatamente a uma
destas formas nao e adivinhada; a pessoa recebe a explicacao do que fazer.
"""
from datetime import datetime,timedelta
import re
from core.protocol_commands import normalize

WEEKDAYS={'segunda':0,'terca':1,'quarta':2,'quinta':3,'sexta':4,'sabado':5,'domingo':6}
PLEASE=r'(?:por favor[, ]+)?(?:(?:pode|poderia|quero que voce|quero)\s+)?'


def _original(text,value):
    """Recupera acentos e maiusculas do trecho final ja normalizado."""
    words=str(text).strip().rstrip('.!?').split()
    return ' '.join(words[-len(value.split()):]) if value else ''


def when(value,now=None):
    """Data relativa em portugues -> datetime local; None quando ambigua."""
    now=now or datetime.now();value=normalize(value)
    match=re.fullmatch(r'(?:daqui a|em)\s+(\d{1,3})\s+(minutos?|horas?|dias?)',value)
    if match:
        amount=int(match[1]);unit=match[2][0]
        return (now+timedelta(minutes=amount) if unit=='m' else now+timedelta(hours=amount) if unit=='h' else now+timedelta(days=amount)).replace(second=0,microsecond=0)
    hour=re.search(r'\b(?:as|a)\s+(\d{1,2})(?:[:h](\d{2}))?(?:\s*(?:horas?|h))?\b(?:\s+da\s+(manha|tarde|noite))?',value)
    day=now.date();explicit=False
    if 'depois de amanha' in value:day+=timedelta(days=2);explicit=True
    elif re.search(r'\bamanha\b',value):day+=timedelta(days=1);explicit=True
    elif re.search(r'\bhoje\b',value):explicit=True
    else:
        for name,index in WEEKDAYS.items():
            if re.search(r'\b'+name+r'(?:-feira| feira)?\b',value):
                day+=timedelta(days=(index-now.weekday())%7 or 7);explicit=True;break
        date=re.search(r'\bdia\s+(\d{1,2})(?:/(\d{1,2}))?\b',value)
        if date:
            month=int(date[2]) if date[2] else now.month;year=now.year
            try:
                target=datetime(year,month,int(date[1])).date()
                if target<now.date():
                    target=datetime(year+(1 if date[2] or month==12 else 0),month if date[2] else month%12+1,int(date[1])).date()
            except ValueError:return None
            day=target;explicit=True
    if not hour:return None
    h,m=int(hour[1]),int(hour[2] or 0)
    if hour[3] in ('tarde','noite') and h<12:h+=12
    if h>23 or m>59:return None
    result=datetime(day.year,day.month,day.day,h,m)
    if not explicit and result<=now:result+=timedelta(days=1)
    return result if result>now else None


def parse(text):
    """(operacao, parametros) ou None."""
    value=normalize(text)
    if re.fullmatch(PLEASE+r'(?:que horas sao|me diga as horas|que dia e hoje|qual a data de hoje)',value):return 'clock',{}
    if re.fullmatch(PLEASE+r'(?:abra|abrir|mostre|mostrar)\s+(?:as |a tela de )?(?:configuracoes|preferencias)',value):return 'open_settings',{'page':'profile'}
    if re.fullmatch(PLEASE+r'(?:abra|abrir|mostre|mostrar)\s+(?:as )?conexoes',value):return 'open_settings',{'page':'connections'}
    if re.fullmatch(PLEASE+r'(?:como esta o (?:sistema|computador|pc)|status do sistema|mostre o sistema|(?:mostre )?(?:o )?uso d[aeo] (?:cpu|memoria))',value):return 'system_status',{}
    match=re.fullmatch(PLEASE+r'(?:fixe|fixar|anote|anotar|crie|criar)\s+(?:uma |a )?nota(?:\s+(?:dizendo|com|que))?\s*[: ]\s*(.+)',value) or re.fullmatch(PLEASE+r'(?:anote|anotar)\s+(?:que )?(.+)',value)
    if match:return 'pin_note',{'text':_original(text,match[1])}
    match=re.fullmatch(PLEASE+r'(?:me )?(?:lembre|lembrar|avise)(?:-me)?\s+(?:de |que |para )?(.+?)\s+((?:hoje|amanha|depois de amanha|daqui a|em \d|(?:na |no )?(?:segunda|terca|quarta|quinta|sexta|sabado|domingo)|dia \d|as \d).*)',value)
    if match:
        moment=when(match[2])
        if moment:
            tail=len(match[2].split());words=str(text).strip().rstrip('.!?').split()
            title=' '.join(words[:len(words)-tail]);title=' '.join(title.split()[-len(match[1].split()):])
            return 'create_event',{'title':title[:1].upper()+title[1:],'date':moment.isoformat(timespec='minutes')}
        return 'unclear',{'message':'Entendi o lembrete, mas não o horário. Diga, por exemplo: amanhã às 9h.'}
    match=re.fullmatch(PLEASE+r'(?:crie|criar|adicione|adicionar)\s+(?:a |uma )?tarefa\s*:?\s+(.+)',value)
    if match:return 'create_task',{'title':_original(text,match[1])}
    if re.fullmatch(PLEASE+r'(?:mostre|mostrar|quais sao|liste|listar)?\s*(?:as )?minhas tarefas',value):return 'list_tasks',{}
    if re.fullmatch(PLEASE+r'(?:mostre|mostrar|qual e|abra)?\s*(?:a )?(?:minha agenda|agenda de hoje)',value) or value in ('meus compromissos','proximos compromissos'):return 'list_events',{}
    match=re.fullmatch(PLEASE+r'(?:abra|abrir|inicie|iniciar)\s+(?:o |a )?(?:aplicativo |programa )?([a-z0-9][a-z0-9 .+-]{1,40})',value)
    if match and not re.search(r'\b(?:e|depois|para|janela|aba|arquivo|pasta|site|modo|projeto)\b',match[1]):return 'open_app',{'name':_original(text,match[1])}
    return None


HELP=('Sem a IA conectada eu ainda posso: abrir os modos Astral, Forja e Segurança; buscar lembranças; fixar notas; criar tarefas e lembretes; '
      'mostrar agenda e sistema; abrir aplicativos e as configurações.')
