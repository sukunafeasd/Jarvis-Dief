"""Encontra a cidade que a pessoa escreveu do jeito dela: "Bagé - RS", "sao paulo/sp", "POA"."""
import re
import threading
import unicodedata
import requests

STATES={'ac':'acre','al':'alagoas','ap':'amapa','am':'amazonas','ba':'bahia','ce':'ceara','df':'distrito federal','es':'espirito santo','go':'goias','ma':'maranhao','mt':'mato grosso','ms':'mato grosso do sul','mg':'minas gerais','pa':'para','pb':'paraiba','pr':'parana','pe':'pernambuco','pi':'piaui','rj':'rio de janeiro','rn':'rio grande do norte','rs':'rio grande do sul','ro':'rondonia','rr':'roraima','sc':'santa catarina','sp':'sao paulo','se':'sergipe','to':'tocantins'}
NICKNAMES={'poa':'porto alegre','sampa':'sao paulo','bh':'belo horizonte','floripa':'florianopolis','bsb':'brasilia'}
# Jeitos de dizer "a minha": a cidade salva no perfil e a resposta, nao uma busca.
MINE=re.compile(r'^(?:(?:n[ao]|d[ao]|a|o|em)\s+)?(?:(?:minha|sua|nossa|local|mesma)\s*(?:cidade|localiza[cç][aã]o|regi[aã]o)?|aqui|cidade|local|cidade (?:configurada|atual|padr[aã]o|salva|do perfil|do usu[aá]rio)|localiza[cç][aã]o atual|perfil|usu[aá]rio|user|default|current(?: location| city)?|here|my city|home)$',re.I)
_known={};_lock=threading.Lock()


def plain(text):
    text=unicodedata.normalize('NFKD',str(text or '').lower());return ' '.join(re.sub(r'[^a-z0-9 ]',' ',''.join(c for c in text if not unicodedata.combining(c))).split())


def is_mine(text):return not str(text or '').strip() or bool(MINE.match(' '.join(str(text).split())))


def split(text):
    """('Porto Alegre', 'rio grande do sul') a partir do texto livre."""
    parts=[part.strip() for part in re.split(r'\s*[,/|()]\s*|\s+[-–—]\s+|\s*[-–—](?=[A-Za-z]{2}\b\s*$)',' '.join(str(text or '').split())) if part.strip()]
    if not parts:return '',''
    name,region=parts[0],' '.join(parts[1:])
    words=name.split()
    if not region and len(words)>1 and plain(words[-1]) in STATES and words[-1].lower() not in ('para',):name,region=' '.join(words[:-1]),words[-1]
    region=plain(region)
    for word in ('brasil','brazil','br'):region=re.sub(r'\b'+word+r'\b','',region).strip()
    region=next((STATES[key] for key in STATES if re.fullmatch(key,region)),region);return NICKNAMES.get(plain(name),name),region


def _search(name):
    response=requests.get('https://geocoding-api.open-meteo.com/v1/search',params={'name':name,'count':20,'language':'pt','format':'json'},timeout=12)
    response.raise_for_status();return response.json().get('results') or []


def find(text):
    """Melhor lugar para o texto, ou None. Nome igual, estado pedido, Brasil e populacao, nessa ordem."""
    key=plain(text)
    with _lock:
        if key in _known:return dict(_known[key])
    name,region=split(text)
    if len(plain(name))<2:return None
    found=[]
    for query in dict.fromkeys((name,plain(name),' '.join(plain(name).split()[:3]))):
        found=_search(query)
        if found:break
    if not found:return None
    wanted=plain(name)
    def score(place):
        here=plain(place.get('name'));state=plain(place.get('admin1'));country=plain(place.get('country'))
        return (bool(region) and (region==state or region==country or region in state and len(region)>3),here==wanted,here.startswith(wanted),place.get('country_code')=='BR',int(place.get('population') or 0))
    best=max(found,key=score);value={key_:best.get(key_) for key_ in ('name','admin1','country','country_code','latitude','longitude','timezone')}
    with _lock:
        if len(_known)>60:_known.clear()
        _known[key]=dict(value)
    return value
