"""O palco sem placa de video: quadros gravados do proprio holograma.

Usado no modo grafico leve e quando o 3D falha. A cor de cada tema sai de uma
troca de base: cada ponto e lido como parte ciano, parte quente, e remontado com
as cores do tema.
"""
import io
import json
import struct
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]/'resources/entrada'
CORE=(349,310)
WIDTH=1240


def recolour(theme,source=None):
    """Matriz 3x4 do Pillow que leva as cores gravadas para as do tema."""
    from core.themes import find
    base=(source or find('prime'))['colors'];rgb=lambda c:[int(c[i:i+2],16)/255 for i in (1,3,5)]
    a,w=rgb(base['accent']),rgb(base['warm']);c=theme['colors'];ta,tw=rgb(c['accent']),rgb(c['warm'])
    aa,ww,aw=(sum(x*y for x,y in zip(p,q)) for p,q in ((a,a),(w,w),(a,w)));det=aa*ww-aw*aw
    first=[(ww*x-aw*y)/det for x,y in zip(a,w)];second=[(aa*y-aw*x)/det for x,y in zip(a,w)]
    out=[]
    for target_a,target_w in zip(ta,tw):out+=[target_a*x+target_w*y for x,y in zip(first,second)]+[0]
    return tuple(out)


class LightStage:
    def __init__(self):
        # Com o WebP ja registrado, o Pillow nao sai carregando os outros 45 formatos no primeiro
        # quadro: isso acontecia dentro da primeira pintura e deixava a tela preta por ate um segundo.
        from PIL import Image,JpegImagePlugin,WebPImagePlugin  # noqa: F401
        self.image=Image;data=(ROOT/'nucleo.pack').read_bytes();size=struct.unpack('<I',data[4:8])[0];head=json.loads(data[8:8+size])
        self.data=memoryview(data)[8+size:];self.side,self.fps,self.frames=head['lado'],head['fps'],head['quadros'];self.count=len(self.frames['b'])
        with Image.open(ROOT/'fundo.jpg') as picture:self.source=picture.convert('RGB')
# Mascara redonda em volta do nucleo: a borda do quadro some no mundo.
        reach=340;disc=Image.radial_gradient('L').resize((reach*2,)*2);disc=disc.point([round(255*max(0,min(1,(1-v*1.4142/255)/.22))) for v in range(256)])
        self.feather=Image.new('L',(self.side,self.side));self.feather.paste(disc,(CORE[0]-disc.width//2,CORE[1]-disc.height//2))
        self.theme=None;self.world=None;self.matrix=None

    def wear(self,theme):
        if theme is self.theme:return
        self.theme=theme;self.matrix=None if theme['id']=='prime' else recolour(theme);Image=self.image;x=CORE[0];half=WIDTH//2;height=self.source.height
        # O mundo gravado tem o nucleo a esquerda; espelhado, ele fica no centro.
        right=self.source.crop((x,0,x+half,height));world=Image.new('RGB',(WIDTH,height));world.paste(right.transpose(Image.Transpose.FLIP_LEFT_RIGHT),(0,0));world.paste(right,(half,0))
        self.world=self._tone(world)

    def _tone(self,image):return image.convert('RGB',self.matrix) if self.matrix else image

    def frame(self,seconds,level=0.,resting=False):
        """Cena inteira em um quadro de WIDTH x altura do pacote."""
        at,size=self.frames['a' if resting else 'b'][int(seconds*self.fps)%self.count];core=self.image.open(io.BytesIO(self.data[at:at+size]));core.load();core=self._tone(core)
        if level>.02:
            from PIL import ImageEnhance
            core=ImageEnhance.Brightness(core).enhance(1+.45*min(1,level))
        scene=self.world.copy();scene.paste(core,(WIDTH//2-CORE[0],0),self.feather);return scene

    def nucleo(self,seconds,raio=212):
        """So o nucleo, sem o mundo: (imagem, modo). No tema claro vira tinta com transparencia."""
        at,size=self.frames['b'][int(seconds*self.fps)%self.count];core=self.image.open(io.BytesIO(self.data[at:at+size])).convert('RGB').crop((CORE[0]-raio,CORE[1]-raio,CORE[0]+raio,CORE[1]+raio))
        from PIL import ImageChops
        round_=getattr(self,'_roda',None)
        if round_ is None or round_.width!=raio*2:
            # Borda macia: a gravacao traz um pedaco do mundo em volta, que aqui nao interessa.
            round_=self._roda=self.image.radial_gradient('L').resize((raio*2,)*2).point([round(255*max(0,min(1,(1-v*1.4142/255)/.16))) for v in range(256)])
        core=ImageChops.multiply(core,self.image.merge('RGB',(round_,)*3))
        if (self.theme or {}).get('tone')!='light':return self._tone(core),'RGB'
        ink=self.theme['colors']['accent'];plate=self.image.new('RGB',core.size,ink);light=core.convert('L').point([min(255,round(value*1.7)) for value in range(256)]);plate.putalpha(light);return plate,'RGBA'

    def pixmap(self,seconds,level=0.,resting=False):
        from PyQt6.QtGui import QImage,QPixmap
        scene=self.frame(seconds,level,resting);data=scene.tobytes()
        return QPixmap.fromImage(QImage(data,scene.width,scene.height,scene.width*3,QImage.Format.Format_RGB888))


_shared={'stage':None,'failed':False}


def shared():
    """Uma instancia por processo; None se o pacote de quadros nao abrir."""
    if _shared['stage'] is None and not _shared['failed']:
        try:_shared['stage']=LightStage()
        except (OSError,ValueError,KeyError,ImportError):_shared['failed']=True
    return _shared['stage']


def adiantar():
    """Deixa o primeiro quadro pronto antes de a janela aparecer."""
    from core import themes
    stage=shared()
    if stage is None:return False
    stage.wear(themes.current());stage.pixmap(0);return True


def paint(painter,rect,seconds,level=0.,resting=False,scale=1.):
    """Cobre `rect` com a cena, com o nucleo no centro. Devolve False se nao houver quadros."""
    from PyQt6.QtCore import QRectF
    from core import themes
    stage=shared()
    if stage is None:return False
    stage.wear(themes.current());picture=stage.pixmap(seconds,level,resting);k=max(rect.width()/picture.width(),rect.height()/picture.height())*scale
    w,h=picture.width()*k,picture.height()*k;painter.setRenderHint(painter.RenderHint.SmoothPixmapTransform)
    painter.drawPixmap(QRectF(rect.x()+(rect.width()-w)/2,rect.y()+(rect.height()-h)*.5,w,h),picture,QRectF(picture.rect()));return True
