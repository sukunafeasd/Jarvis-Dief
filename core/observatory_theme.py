"""Blue optical glass for settings and pinned projections; cached native material."""
from PyQt6.QtCore import Qt,QRectF
from PyQt6.QtGui import QColor,QImage,QPainter,QPainterPath,QPixmap,QPen,QLinearGradient
from collections import OrderedDict
from functools import lru_cache
import threading
from pathlib import Path


@lru_cache(maxsize=1)
def space_texture():
    return QPixmap(str(Path(__file__).parent/'spatial/assets/deep-space.png'))

ACCENTS={'weather':'#63d9ff','tasks':'#65efbc','calendar':'#ffd58a','gmail':'#ffa4b8',
         'whatsapp':'#66edb2','news':'#b7bdff','system':'#6fd8ef','memory':'#ccadff',
         'files':'#7bc5ff','search':'#76e6dd','photo':'#becaff','data':'#8dcaff'}


def form_path(rect,form,radius):
    """Contorno do tema: redondo, chanfrado, entalhado, concavo ou em arco."""
    path=QPainterPath();x,y,w,h=rect.x(),rect.y(),rect.width(),rect.height();r=min(radius,w/3,h/3)
    if form in ('facet','notch'):
        corners=(1,1,1,1) if form=='facet' else (1,0,1,0);a,b,c,d=(r*k for k in corners)
        path.moveTo(x+a,y);path.lineTo(x+w-b,y);path.lineTo(x+w,y+b);path.lineTo(x+w,y+h-c);path.lineTo(x+w-c,y+h);path.lineTo(x+d,y+h);path.lineTo(x,y+h-d);path.lineTo(x,y+a);path.closeSubpath();return path
    if form=='tactical':
        path.moveTo(x+r,y);path.lineTo(x+w-r,y);path.lineTo(x+w-r,y+r);path.lineTo(x+w,y+r);path.lineTo(x+w,y+h-r);path.lineTo(x+w-r,y+h-r);path.lineTo(x+w-r,y+h);path.lineTo(x+r,y+h);path.lineTo(x+r,y+h-r);path.lineTo(x,y+h-r);path.lineTo(x,y+r);path.lineTo(x+r,y+r);path.closeSubpath();return path
    if form=='luxe':
        path.moveTo(x+r,y);path.lineTo(x+w-r,y);path.quadTo(x+w-r,y+r,x+w,y+r);path.lineTo(x+w,y+h-r);path.quadTo(x+w-r,y+h-r,x+w-r,y+h);path.lineTo(x+r,y+h);path.quadTo(x+r,y+h-r,x,y+h-r);path.lineTo(x,y+r);path.quadTo(x+r,y+r,x+r,y);path.closeSubpath();return path
    if form in ('stone','gothic','liquid','capsule'):
        a,b,c,d={'stone':(.45,1.2,.45,1.2),'gothic':(1.4,1.4,.25,.25),'liquid':(1.7,1.2,1.9,1.1),'capsule':(1.4,.5,1.4,.5)}[form];a,b,c,d=(min(v*r,w/2,h/2) for v in (a,b,c,d))
        path.moveTo(x+a,y);path.lineTo(x+w-b,y);path.quadTo(x+w,y,x+w,y+b);path.lineTo(x+w,y+h-c);path.quadTo(x+w,y+h,x+w-c,y+h);path.lineTo(x+d,y+h);path.quadTo(x,y+h,x,y+h-d);path.lineTo(x,y+a);path.quadTo(x,y,x+a,y);path.closeSubpath();return path
    path.addRoundedRect(rect,r,r);return path


# Uma chapa grande custa uns 100 ms: feita uma vez por tamanho e tema, e de preferencia antes da hora.
_chapas=OrderedDict();_trava=threading.Lock()


def _chave(width,height,scale,accent):
    from core import themes
    return themes.current()['id'],int(width),int(height),round(min(1.5,scale),3),str(accent or '')


def adiantar(pedidos):
    """Desenha chapas numa linha a parte; na hora de pintar elas ja estao prontas."""
    rows=[row for row in dict.fromkeys(pedidos) if row[0]>1 and row[1]>1 and _chave(*row) not in _chapas]
    def work():
        for row in rows:
            try:_guardar(_chave(*row),_desenhar(*row))
            except Exception as error:print('[Chapas]',type(error).__name__);return
    if rows:threading.Thread(target=work,daemon=True,name='Chapas').start()


def _guardar(key,image):
    with _trava:
        _chapas[key]=image;_chapas.move_to_end(key)
        # As pequenas quase nao pesam; o limite conta pontos de imagem, perto de 60 MB.
        while len(_chapas)>1 and sum(item.width()*item.height() for item in _chapas.values())>15_000_000:_chapas.popitem(last=False)


def themed_plate(width,height,scale=1,accent=None):
    key=_chave(width,height,scale,accent)
    with _trava:image=_chapas.get(key)
    if image is None:image=_desenhar(width,height,scale,accent);_guardar(key,image)
    return QPixmap.fromImage(image)


def _desenhar(width,height,scale=1,accent=None):
    """Vidro do tema: cor, textura, corte e luz vindos do tema equipado."""
    from core import themes
    theme=themes.current();c=theme['colors'];form=theme['form'];light=theme['tone']=='light';radius={'terminal':3,'plate':8,'retro':5,'soft':26,'arcade':16}.get(form,17)
    scale=min(1.5,scale);image=QImage(max(1,round(width*scale)),max(1,round(height*scale)),QImage.Format.Format_ARGB32_Premultiplied);image.setDevicePixelRatio(scale);image.fill(Qt.GlobalColor.transparent)
    p=QPainter(image);p.setRenderHint(QPainter.RenderHint.Antialiasing);area=QRectF(6,6,max(1,width-12),max(1,height-12));path=form_path(area,form,radius)
    def tone(name,alpha=255,other=None,k=0):
        color=QColor(themes._hex(themes.mix(c[name],c[other],k)) if other else c[name]);color.setAlpha(alpha);return color
    glass=QLinearGradient(0,0,width*.6,height)
    for at,color in ((0,tone('surface',246,'accent',.10)),(.35,tone('bg2',247)),(.75,tone('bg',248,'bg2',.6)),(1,tone('surface',246,'accent2',.10))):glass.setColorAt(at,color)
    p.fillPath(path,glass);p.save();p.setClipPath(path)
    from PyQt6.QtGui import QRadialGradient
    for x,y,name,alpha in ((width*.12,0,'accent',34),(width*.95,height,'accent2',30)):
        glow=QRadialGradient(x,y,max(width,height)*.62);glow.setColorAt(0,tone(name,alpha));glow.setColorAt(1,tone(name,0));p.fillRect(area,glow)
    line=tone('text',9 if not light else 16);p.setPen(QPen(line,1))
    if form in ('terminal','retro'):
        p.setPen(QPen(tone('bg',90) if not light else line,1))
        for y in range(6,height-6,3):p.drawLine(6,y,width-6,y)
    elif form in ('ribbon','tactical'):
        step=12 if form=='ribbon' else 6;p.setPen(QPen(line,step*.5))
        for x in range(-height,width,step*2):p.drawLine(x,height,x+height,0)
    elif form in ('notch','arcade'):
        for x in range(6,width,9 if form=='notch' else 22):p.drawLine(x,6,x,height-6)
        if form=='arcade':
            for y in range(6,height,22):p.drawLine(6,y,width-6,y)
    elif form=='facet':
        shard=QPainterPath();shard.moveTo(0,0);shard.lineTo(width*.36,0);shard.lineTo(width*.10,height);shard.lineTo(0,height);p.fillPath(shard,tone('text',11));shard=QPainterPath();shard.moveTo(width*.74,0);shard.lineTo(width,0);shard.lineTo(width,height);shard.lineTo(width*.58,height);p.fillPath(shard,tone('text',6))
    elif form=='plate':
        for y in range(6,height-6,3):p.setPen(QPen(tone('text',5+(y*7)%6),1));p.drawLine(6,y,width-6,y)
        if width>120 and height>90:
            p.setPen(Qt.PenStyle.NoPen)
            for x,y in ((20,20),(width-20,20),(20,height-20),(width-20,height-20)):p.setBrush(tone('accent',70));p.drawEllipse(QRectF(x-3,y-3,6,6));p.setBrush(tone('text',90));p.drawEllipse(QRectF(x-1.8,y-2.2,2.4,2.4))
            p.setBrush(Qt.BrushStyle.NoBrush)
    elif form=='liquid':
        shine=QLinearGradient(0,0,width,height*.5);shine.setColorAt(0,tone('accent',44));shine.setColorAt(.4,tone('accent',0));shine.setColorAt(.6,tone('accent2',0));shine.setColorAt(1,tone('accent2',44));p.fillRect(area,shine)
    sheen=QLinearGradient(0,0,0,min(height,130));sheen.setColorAt(0,QColor(255,255,255,150) if light else tone('text',26));sheen.setColorAt(1,QColor(255,255,255,0) if light else tone('text',0));p.fillRect(area,sheen);p.restore()
    edge=themes.tint(accent) if accent else c['accent']
    for size,alpha in ((12,9),(8,15),(5,24),(2.4,70)):
        color=QColor(edge);color.setAlpha(alpha);p.setPen(QPen(color,size));p.drawPath(path)
    rim=QLinearGradient(0,0,width,height)
    for at,color in ((0,tone('accent',240)),(.28,tone('accent',70)),(.55,tone('accent2',190)),(.8,tone('accent2',60)),(1,tone('warm',210))):rim.setColorAt(at,color)
    p.setPen(QPen(rim,1.6));p.drawPath(path);p.setPen(QPen(tone('text',26),1));p.drawPath(form_path(area.adjusted(3,3,-3,-3),form,max(2,radius-3)));p.end();return image


def optical_plate(width,height,scale=1,accent='#7ebcff'):
    from core import themes
    if themes.installed():return themed_plate(width,height,scale,accent)
    scale=min(1.5,scale)
    image=QPixmap(max(1,round(width*scale)),max(1,round(height*scale)))
    image.setDevicePixelRatio(scale);image.fill(Qt.GlobalColor.transparent)
    p=QPainter(image);p.setRenderHint(QPainter.RenderHint.Antialiasing)
    path=QPainterPath();path.addRoundedRect(QRectF(6,6,max(1,width-12),max(1,height-12)),14,14)
    glass=QLinearGradient(0,0,width,height)
    for at,color in ((0,'#082438'),(.30,'#03131f'),(.72,'#020d18'),(1,'#06334d')):
        c=QColor(color);c.setAlpha(249);glass.setColorAt(at,c)
    p.fillPath(path,glass);p.save();p.setClipPath(path)
    texture=space_texture()
    if not texture.isNull():
        p.setOpacity(.13);p.drawPixmap(QRectF(0,0,width,height),texture,QRectF(texture.rect()));p.setOpacity(1)
    sheen=QLinearGradient(0,0,width*.75,height*.40)
    sheen.setColorAt(0,QColor(164,209,255,25));sheen.setColorAt(.35,QColor(130,170,255,7));sheen.setColorAt(1,QColor(0,0,0,0))
    p.fillPath(path,sheen)
    p.restore()
    edge=QColor(accent)
    for size,alpha in ((12,8),(8,18),(5,28),(2,130),(1,235)):
        edge.setAlpha(alpha);p.setPen(QPen(edge,size));p.drawPath(path)
    inset=QPainterPath();inset.addRoundedRect(QRectF(10,10,max(1,width-20),max(1,height-20)),10,10)
    p.setPen(QPen(QColor(73,167,228,65),1));p.drawPath(inset)
    highlight=QLinearGradient(15,6,width-15,6)
    for at,c in ((0,'#3c9de0'),(.18,'#ecfaff'),(.42,'#1a5579'),(.83,'#b1e6ff'),(1,'#237fb5')):highlight.setColorAt(at,QColor(c))
    p.setPen(QPen(highlight,1.4));p.drawLine(22,6,width-22,6)
    # Etched conductors remain on the rim, clear of labels and controls.
    if width>250:
        x=width*.65
        rail=QPainterPath();rail.moveTo(x-36,7);rail.lineTo(x-28,14);rail.lineTo(x+28,14);rail.lineTo(x+36,7)
        p.setPen(QPen(QColor(67,192,255,150),1));p.drawPath(rail)
        p.setPen(QPen(QColor(148,226,255,210),1));p.drawLine(round(x-17),10,round(x+17),10)
    p.end();return image
