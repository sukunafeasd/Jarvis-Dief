"""Tema equipado no Painel, aplicado a toda a interface nativa.

As telas foram escritas na paleta azul original. Esta camada traduz cada cor
para a paleta do tema ativo no momento em que o estilo e aplicado, entao trocar
de tema atualiza janelas abertas sem reconstruir nenhuma.
"""
from functools import lru_cache
from pathlib import Path
import colorsys
import json
import re

ROOT=Path(__file__).resolve().parents[1]
DEFAULT='matrix'
# Cor de destaque escolhida no site; 'green' significa a cor do proprio tema.
ACCENTS={'emerald':('#2fe07f','#a3f7c4'),'blue':('#4f9dff','#a5d0ff'),'amber':('#ffb13d','#ffd98a'),'pink':('#ff6fb8','#ffb3da'),'red':('#ff5c66','#ffa6a0'),'purple':('#b388ff','#dcc4ff'),'gold':('#f2c14e','#ffe9a8'),'ice':('#8fe6ff','#dff7ff')}
FORMS={'terminal':.15,'soft':1.55,'ribbon':.9,'facet':1.05,'notch':.8,'capsule':1.5,'plate':.45,'stone':1.2,'luxe':.85,'retro':.3,'arcade':1.1,'gothic':.75,'tactical':.6,'liquid':1.7}
FONTS={'tech':('ChakraPetch.ttf','Chakra Petch'),'mono':('ShareTechMono.ttf','Share Tech Mono'),'serif':('Cinzel.ttf','Cinzel'),'fun':('Fredoka.ttf','Fredoka'),
    'retro':('Audiowide.ttf','Audiowide'),'festive':('MountainsOfChristmas.ttf','Mountains of Christmas'),'gothic':('GrenzeGotisch.ttf','Grenze Gotisch'),'round':('Quicksand.ttf','Quicksand')}
_state={'theme':None,'installed':False,'serial':0}
_listeners=[]
_families={}


@lru_cache(maxsize=1)
def catalogue():
    return tuple(json.loads((ROOT/'core/spatial/palco/temas.json').read_text(encoding='utf-8')))


def shared():
    """Temas que existem no site; so estes podem ser equipados."""
    return tuple(theme for theme in catalogue() if theme['id']!='prime')


def find(identifier):
    """'theme_sakura' e 'sakura' sao o mesmo tema; os classicos da loja guardam o prefixo."""
    identifier=str(identifier or '');known={theme['id']:theme for theme in catalogue()}
    return known.get(identifier) or known.get(identifier.removeprefix('theme_'))


def equipped(identifier,accent=None):
    """O tema como o site pinta: o equipado, com a cor de destaque da conta."""
    theme=find(identifier) or find(DEFAULT);pick=ACCENTS.get(str(accent or ''))
    if not pick:return theme
    pair=tuple(_hex(mix('#0b1030',pick[0],t)) for t in (.55,.4)) if theme['tone']=='light' else pick
    return {**theme,'id':theme['id']+'-'+str(accent),'colors':{**theme['colors'],'accent':pair[0],'accent2':pair[1]}}


def current():
    if _state['theme'] is None:_state['theme']=find(DEFAULT)
    return _state['theme']


def installed():return _state['installed']


def paint_with(theme):
    """Cores do tema para quem desenha sem o Qt: a janela do instalador."""
    if theme is not _state['theme'] or not _state['installed']:_state.update(theme=theme,installed=True,serial=_state['serial']+1)


def _rgb(value):
    value=value.lstrip('#')
    if len(value)==3:value=''.join(c*2 for c in value)
    return tuple(int(value[i:i+2],16)/255 for i in (0,2,4))


def _hex(rgb):return '#'+''.join(f'{round(max(0,min(1,c))*255):02x}' for c in rgb)


def mix(a,b,t):
    a,b=(_rgb(x) if isinstance(x,str) else x for x in (a,b));return tuple(x+(y-x)*t for x,y in zip(a,b))


def with_accent(theme,accent):
    """O tema padrao com a cor escolhida pela pessoa neste computador."""
    h,l,s=colorsys.rgb_to_hls(*_rgb(accent));second=colorsys.hls_to_rgb((h+.07)%1,max(.42,l*.78),s)
    return {**theme,'id':theme['id']+'-'+accent.lstrip('#').lower(),'colors':{**theme['colors'],'accent':accent.lower(),'accent2':_hex(second)}}


def _ramp(stops,value):
    for (a,color),(b,other) in zip(stops,stops[1:]):
        if value<=b:return mix(color,other,(value-a)/(b-a) if b>a else 0)
    return _rgb(stops[-1][1]) if isinstance(stops[-1][1],str) else stops[-1][1]


@lru_cache(maxsize=4096)
def _translate(value,serial):
    c=current()['colors'];light=current()['tone']=='light';r,g,b=_rgb(value);h,l,s=colorsys.rgb_to_hls(r,g,b);hue=h*360
    chroma=max(r,g,b)-min(r,g,b)
    if 158<=hue<=262 or chroma<.05 or l<.16 and chroma<.12:
        if l>=.93 or chroma<.05 and l>.7:return _hex(_rgb(c['text']))
        dark=[(0,c['bg']),(.07,c['bg']),(.13,mix(c['bg2'],c['surface'],.5)),(.22,mix(c['surface'],c['raised'],.7)),(.33,mix(c['raised'],c['accent'],.30))]
        if l<.33:return _hex(_ramp(dark,l))
        if s<.46 or chroma<.22:return _hex(_ramp([(.33,mix(c['raised'],c['accent'],.35)),(.55,mix(c['dim'],c['accent'],.25)),(.72,c['dim']),(.93,c['text'])],l))
        return _hex(_ramp([(.33,mix(c['raised'],c['accent'],.45)),(.5,mix(c['accent'],c['accent2'],.45)),(.66,c['accent']),(.82,mix(c['accent'],c['text'],.45)),(.93,mix(c['accent'],c['text'],.86))],l))
    if (hue>=325 or hue<16) and l<.32:return _hex(mix(c['surface'],c['accent2'],.18+.5*l))
    if light and l>.42:return _hex(colorsys.hls_to_rgb(h,.36,min(1,s)))
    return value.lower()


# Vermelho usado como enfeite da selecao; avisos e erros usam outros tons.
DECORATIVE={'#ff5865':'accent','#ff303b':'accent','#ff5262':'accent2'}


def tint(value):
    """Cor da paleta original para a paleta do tema."""
    if not isinstance(value,str) or not re.fullmatch(r'#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})',value):return value
    if not _state['installed']:return value
    key=DECORATIVE.get(value.lower())
    return current()['colors'][key] if key else _translate(value.lower(),_state['serial'])


def ink(value,alpha=255):
    from PyQt6.QtGui import QColor
    color=QColor(tint(value));color.setAlpha(max(0,min(255,round(alpha))));return color


_TOKEN=re.compile(r'#[0-9a-fA-F]{8}\b|#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{4}\b|#[0-9a-fA-F]{3}\b|rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*(?:,\s*([\d.%]+)\s*)?\)|(border(?:-\w+)*-radius\s*:\s*)([\d.]+)px')


@lru_cache(maxsize=2048)
def _skin(text,serial):
    factor=FORMS.get(current()['form'],1.)
    def replace(match):
        if match[5]:return f'{match[5]}{round(float(match[6])*factor)}px'
        if match[1]:
            r,g,b=_rgb(tint('#%02x%02x%02x'%tuple(min(255,int(match[i])) for i in (1,2,3))))
            values=[str(round(v*255)) for v in (r,g,b)]
            return f"rgba({','.join(values+[match[4]])})" if match[4] else f"rgb({','.join(values)})"
        value=match[0]
        if len(value) in (5,9):
            size=1 if len(value)==5 else 2;return tint(value[:-size])+(value[-size:]*2 if size==1 else value[-size:])
        return tint(value)
    out=_TOKEN.sub(replace,text)
    if '#primaryAction' in out:
        c=current()['colors'];family=display_family()
        out+=f"\nQPushButton#primaryAction{{color:{c['ink']};background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 {_hex(mix(c['accent'],'#ffffff',.42))},stop:.5 {c['accent']},stop:1 {_hex(mix(c['accent'],c['accent2'],.55))});border:1px solid {_hex(mix(c['accent'],'#ffffff',.5))};}}\nQPushButton#primaryAction:hover{{background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 {_hex(mix(c['accent'],'#ffffff',.55))},stop:1 {c['accent']});color:{c['ink']};}}"
        if family:out+=f"\nQLabel#settingsTitle,QLabel#settingsBrand,QLabel#sectionHeading{{font-family:'{family}';}}\nQLabel#settingsTitle{{color:{c['text']};}}"
    return out


def skin(text):
    return _skin(text,_state['serial']) if _state['installed'] and text else text


PAGES={'presentation.html':(('presentation.html','reference-skin.css','observatory.css'),'cartoes.css'),'forja.html':(('forja.css',),'oficina.css')}


@lru_cache(maxsize=12)
def _page_css(page,serial):
    folder=ROOT/'core/spatial';sources,extra=PAGES[page];theme=current();parts=[]
    base=(folder/'palco/palco.css').read_text(encoding='utf-8')
    fonts=''.join(re.findall(r'@font-face\{.*?\}',base,re.S)).replace('../../../resources','../../resources')
    forms='\n'.join(re.findall(r'^(?::root|\[data-forma=\w+\])\{.*\}$',base,re.M))
    for name in sources:
        text=(folder/name).read_text(encoding='utf-8')
        if name.endswith('.html'):text=''.join(re.findall(r'<style>(.*?)</style>',text,re.S))
        parts.append(_skin(text,serial))
    names=','.join(["'"+FONTS[theme['font']][1]+"'","'Exo 2'","'Segoe UI'",'sans-serif'])
    root=':root{'+''.join(f'--{key}:{value};' for key,value in theme['colors'].items())+f'--display:{names};color-scheme:'+theme['tone']+'}'
    return '\n'.join((fonts,*parts,forms,root,(folder/'palco'/extra).read_text(encoding='utf-8')))


def dress(view,page):
    """Veste uma pagina interna ja carregada com o tema atual."""
    if not _state['installed']:return
    theme=current();css=json.dumps(_page_css(page,_state['serial']),ensure_ascii=False)
    view.page().runJavaScript('(()=>{let s=document.getElementById("tema");if(!s){s=document.createElement("style");s.id="tema";document.head.append(s);}s.textContent='+css
        +';Object.assign(document.documentElement.dataset,'+json.dumps({'forma':theme['form'],'tom':theme['tone'],'tema':theme['id']})+');})()')


def display_family():
    """Fonte de titulo do tema, registrada uma vez."""
    name=current()['font']
    if name not in _families:
        _families[name]=''
        try:
            from PyQt6.QtGui import QFontDatabase
            file,family=FONTS[name];found=QFontDatabase.applicationFontFamilies(QFontDatabase.addApplicationFont(str(ROOT/'resources/temas/fontes'/file)))
            _families[name]=found[0] if found else ''
        except (KeyError,ImportError):pass
    return _families[name]


def on_change(callback):_listeners.append(callback)


def install(theme=None):
    """Liga a traducao de cores em todos os widgets desta aplicacao."""
    from PyQt6.QtWidgets import QLabel,QWidget
    if theme:_state['theme']=theme
    if _state['installed']:return
    _state['installed']=True;_state['serial']+=1
    native_set,native_get=QWidget.setStyleSheet,QWidget.styleSheet;QLabel.setPixmap
    saved=[(kind,name,kind.__dict__[name]) for kind,name in ((QWidget,'setStyleSheet'),(QWidget,'styleSheet'),(QLabel,'setPixmap'))]
    def set_style(widget,text):
        widget.__dict__['_original_style']=text;native_set(widget,skin(text))
    def get_style(widget):
        original=widget.__dict__.get('_original_style');return original if original is not None else native_get(widget)
    native_pixmap=QLabel.setPixmap
    def set_pixmap(label,pixmap):
        label.__dict__['_symbol_source']=getattr(pixmap,'source',None);native_pixmap(label,pixmap)
    QLabel.setPixmap=set_pixmap;_state['label']=native_pixmap
    QWidget.setStyleSheet,QWidget.styleSheet=set_style,get_style
    _state['native']=(native_set,native_get);_state['restore']=saved


def uninstall():
    if not _state['installed']:return
    for kind,name,original in _state.pop('restore'):setattr(kind,name,original)
    _state['installed']=False;_state['theme']=None;_state['serial']+=1;_listeners.clear()


def wear(theme):
    """Troca o tema de tudo que esta aberto."""
    if isinstance(theme,str):theme=find(theme)
    if not theme or theme['id']==current()['id']:return False
    _state['theme']=theme;_state['serial']+=1
    if _state['installed']:
        from PyQt6.QtWidgets import QApplication
        native=_state['native'][0]
        for widget in QApplication.allWidgets():
            try:
                original=widget.__dict__.get('_original_style')
                if original:native(widget,skin(original))
                symbol=widget.__dict__.get('_symbol_source')
                if symbol:
                    from core.ui_assets import symbol_pixmap
                    widget.setPixmap(symbol_pixmap(*symbol))
                if hasattr(widget,'_plate_key'):widget._plate_key=None
                widget.update()
            except RuntimeError:continue
    for callback in list(_listeners):
        try:callback(theme)
        except RuntimeError:_listeners.remove(callback)
    return True
