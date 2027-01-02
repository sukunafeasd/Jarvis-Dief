"""Marcacoes por cima de qualquer janela: contorno, circulo, seta, foco, sublinhado e numero.

Ficam em uma camada propria, transparente e sem receber cliques, uma por monitor. Seguem
a janela marcada se ela andar e somem sozinhas.
"""
import math
import re
import time
from core.poder import plain

FORMAS=('contorno','circulo','seta','sublinhado','foco','numero')


def _screen(rect):
    """Retangulo fisico para o monitor e as coordenadas do Qt, com escala."""
    from PyQt6.QtCore import QRect
    from PyQt6.QtGui import QGuiApplication
    import os
    screens=QGuiApplication.screens();primary=QGuiApplication.primaryScreen();x,y=(rect[0]+rect[2])//2,(rect[1]+rect[3])//2
    if os.name!='nt':return QRect(rect[0],rect[1],rect[2]-rect[0],rect[3]-rect[1]),primary
    import win32api
    info=win32api.GetMonitorInfo(win32api.MonitorFromPoint((x,y),2));left,top,right,bottom=info['Monitor'];screen=next((item for item in screens if item.name().casefold()==info['Device'].casefold()),None)
    if screen is None:
        same=[item for item in screens if abs(item.geometry().width()*item.devicePixelRatio()-(right-left))<=2 and abs(item.geometry().height()*item.devicePixelRatio()-(bottom-top))<=2];screen=next((item for item in same if (item.geometry().x()==left and item.geometry().y()==top)),None) or (same or [primary])[0]
    scale=screen.devicePixelRatio();origin=screen.geometry().topLeft();a,b,c,d=max(left,rect[0]),max(top,rect[1]),min(right,rect[2]),min(bottom,rect[3])
    return QRect(origin.x()+round((a-left)/scale),origin.y()+round((b-top)/scale),max(2,round((c-a)/scale)),max(2,round((d-b)/scale))),screen


def _monitor(point):
    """Centro, em pixels reais, do monitor onde esta um ponto do Qt."""
    from PyQt6.QtGui import QGuiApplication
    screen=QGuiApplication.screenAt(point) or QGuiApplication.primaryScreen()
    try:
        import win32api
        for handle,_,_ in win32api.EnumDisplayMonitors():
            info=win32api.GetMonitorInfo(handle)
            if info['Device'].casefold()==screen.name().casefold():a,b,c,d=info['Monitor'];return (a+c)//2,(b+d)//2
    except Exception:pass
    box=screen.geometry();return box.center().x(),box.center().y()


def _layer_class():
    from PyQt6.QtCore import QPointF,QRect,QRectF,Qt,QTimer
    from PyQt6.QtGui import QColor,QFont,QFontMetrics,QPainter,QPainterPath,QPen,QPolygonF
    from PyQt6.QtWidgets import QWidget

    class Camada(QWidget):
        def __init__(self,screen,reduced):
            super().__init__(None,Qt.WindowType.Tool|Qt.WindowType.FramelessWindowHint|Qt.WindowType.WindowStaysOnTopHint|Qt.WindowType.WindowTransparentForInput|Qt.WindowType.WindowDoesNotAcceptFocus)
            for flag in (Qt.WidgetAttribute.WA_TranslucentBackground,Qt.WidgetAttribute.WA_TransparentForMouseEvents,Qt.WidgetAttribute.WA_ShowWithoutActivating):self.setAttribute(flag)
            self.setWindowTitle('DIEF JARVIS - Marcas');self.setGeometry(screen.geometry());self.marks=[];self.reduced=reduced;self.font=QFont('Segoe UI',12);self.font.setBold(True);self.timer=QTimer(self);self.timer.setInterval(33);self.timer.timeout.connect(self.tick)

        def add(self,mark):
            self.marks.append(mark);self.timer.start();self.show();self.raise_();self.update()

        def tick(self):
            now=time.monotonic();self.marks=[mark for mark in self.marks if not mark['until'] or now<mark['until']+.35]
            if not self.marks:self.timer.stop();self.hide();return
            # Depois da entrada, so anima o que se mexe: a camada fica quase sem custo.
            calm=all(now-mark['since']>1.2 and not (mark['until'] and now>mark['until']-.1) for mark in self.marks);self.timer.setInterval(120 if calm else 33);self.update()

        def paintEvent(self,event):
            painter=QPainter(self);painter.setRenderHint(QPainter.RenderHint.Antialiasing);now=time.monotonic();spots=[mark for mark in self.marks if mark['forma']=='foco']
            if spots:
                veil=QPainterPath();veil.addRect(QRectF(self.rect()));k=0.
                for mark in spots:
                    k=max(k,self.fade(mark,now));grow=(1-min(1,(now-mark['since'])/.4))**3*140;hole=QPainterPath();hole.addRoundedRect(QRectF(mark['rect']).adjusted(-10-grow,-10-grow,10+grow,10+grow),12,12);veil=veil.subtracted(hole)
                painter.fillPath(veil,QColor(0,0,0,round(165*k)))
            for mark in self.marks:self.draw(painter,mark,now)

        @staticmethod
        def fade(mark,now):
            enter=min(1,(now-mark['since'])/.25);return enter if not mark['until'] else min(enter,max(0,min(1,(mark['until']+.35-now)/.35)))

        def draw(self,painter,mark,now):
            if mark['forma']=='rastro':self.trail(painter,mark,now);return
            if mark.get('de') is not None and not self.reduced:self.beam(painter,mark,now)
            age=now-mark['since'];k=self.fade(mark,now);color=QColor(mark['cor']);painter.setOpacity(k);enter=1-(1-min(1,age/.42))**3;breathe=0 if self.reduced else math.sin(age*4)*1.6;rect=QRectF(mark['rect']);shape=mark['forma'];glow=QColor(color);glow.setAlpha(70);dark=QColor(0,0,0,150)
            def stroke(path,width=3.2):
                painter.setBrush(Qt.BrushStyle.NoBrush)
                for pen in (QPen(dark,width+4),QPen(glow,width+7),QPen(color,width)):pen.setCapStyle(Qt.PenCapStyle.RoundCap);pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin);painter.setPen(pen);painter.drawPath(path)
            path=QPainterPath()
            if shape in ('contorno','foco','toque'):
                grow=5+breathe+(1-enter)*46;path.addRoundedRect(rect.adjusted(-grow,-grow,grow,grow),9,9);stroke(path,2.6)
            elif shape=='circulo':
                pad=max(12.,min(rect.width(),rect.height())*.28)+breathe;area=rect.adjusted(-pad,-pad,pad,pad)
                if area.width()<area.height()*1.0:area.adjust(-(area.height()-area.width())/2,0,(area.height()-area.width())/2,0)
                path.arcMoveTo(area,100);path.arcTo(area,100,-372*enter);stroke(path,4)
            elif shape=='sublinhado':
                y=rect.bottom()+5;path.moveTo(rect.left(),y);path.quadTo(rect.left()+rect.width()*.5*enter,y+4,rect.left()+rect.width()*enter,y-1);stroke(path,4.5)
            elif shape=='seta':
                # Vem do lado com mais espaco e balanca apontando.
                center=rect.center();toward=QPointF(self.width()/2-center.x(),self.height()/2-center.y());size=math.hypot(toward.x(),toward.y()) or 1;ux,uy=toward.x()/size,toward.y()/size
                if size<60:ux,uy=.7,.7
                reach=min((rect.width()/2+8)/max(.001,abs(ux)),(rect.height()/2+8)/max(.001,abs(uy)));bob=0 if self.reduced else (math.sin(age*5)+1)*6;tip=QPointF(center.x()+ux*(reach+bob),center.y()+uy*(reach+bob));tail=QPointF(tip.x()+ux*120*enter,tip.y()+uy*120*enter);path.moveTo(tail);path.lineTo(tip.x()+ux*16,tip.y()+uy*16);stroke(path,6)
                head=QPolygonF([tip,QPointF(tip.x()+ux*26-uy*15,tip.y()+uy*26+ux*15),QPointF(tip.x()+ux*26+uy*15,tip.y()+uy*26-ux*15)]);painter.setPen(QPen(dark,2));painter.setBrush(color);painter.drawPolygon(head);mark['tail']=tail
            elif shape=='numero':
                path.addRoundedRect(rect.adjusted(-4,-4,4,4),7,7);stroke(path,1.8);radius=15;spot=QPointF(max(radius+2,rect.left()-4),max(radius+2,rect.top()-4));painter.setPen(QPen(QColor(0,0,0,170),2));painter.setBrush(color);painter.drawEllipse(spot,radius*enter,radius*enter);painter.setFont(self.font);painter.setPen(QColor('#0b0f14' if color.lightness()>120 else '#ffffff'));painter.drawText(QRectF(spot.x()-radius,spot.y()-radius,radius*2,radius*2),Qt.AlignmentFlag.AlignCenter,str(mark['n']))
            if mark['legenda']:self.label(painter,mark,rect,color)
            painter.setOpacity(1)

        def beam(self,painter,mark,now):
            """A luz sai do holograma, chega ao alvo e se apaga."""
            age=now-mark['since']
            if age>.95:return
            begin=mark['de'];end=QPointF(mark['rect'].center());color=QColor(mark['cor']);head=1-(1-min(1.,age/.24))**3;tail=max(0.,min(1.,(age-.20)/.5));at=lambda t:QPointF(begin.x()+(end.x()-begin.x())*t,begin.y()+(end.y()-begin.y())*t)
            for width,alpha in ((11,38),(5,90),(2,235)):
                color.setAlpha(round(alpha*(1-tail*.8)));pen=QPen(color,width);pen.setCapStyle(Qt.PenCapStyle.RoundCap);painter.setPen(pen);painter.drawLine(at(tail),at(head))
            if age>.2:
                ring=(age-.2)/.55;color.setAlpha(max(0,round(210*(1-ring))));painter.setPen(QPen(color,2.4));painter.setBrush(Qt.BrushStyle.NoBrush);radius=10+46*ring;painter.drawEllipse(end,radius,radius)

        def trail(self,painter,mark,now):
            """Por onde ele voou, apagando da partida para a chegada."""
            age=(now-mark['since'])/.8
            if age>=1:return
            a,b,lift=mark['de'],mark['ate'],mark['alto'];color=QColor(mark['cor']);front=min(1.,age*1.9);back=max(0.,age*1.5-.45);last=None
            for step in range(41):
                t=step/40
                if not back<=t<=front:last=None;continue
                spot=QPointF(a.x()+(b.x()-a.x())*t,a.y()+(b.y()-a.y())*t-lift*math.sin(t*math.pi));strength=(t-back)/max(.05,front-back)*(1-age*.6)
                if last is not None:
                    for width,alpha in ((20*strength,34),(3.2*strength+.4,190)):
                        color.setAlpha(round(alpha*strength));pen=QPen(color,max(.5,width));pen.setCapStyle(Qt.PenCapStyle.RoundCap);painter.setPen(pen);painter.drawLine(last,spot)
                last=spot

        def label(self,painter,mark,rect,color):
            metrics=QFontMetrics(self.font);wide=min(360,self.width()-40);box=metrics.boundingRect(QRect(0,0,wide,2000),Qt.TextFlag.TextWordWrap,mark['legenda']);w,h=box.width()+26,box.height()+16
            if mark['forma']=='seta' and mark.get('tail') is not None:x,y=mark['tail'].x()-w/2,mark['tail'].y()+(10 if mark['tail'].y()>rect.center().y() else -h-10)
            else:x,y=rect.center().x()-w/2,rect.bottom()+20
            if y+h>self.height()-8:y=rect.top()-h-22
            x=max(8,min(self.width()-w-8,x));y=max(8,min(self.height()-h-8,y));plate=QRectF(x,y,w,h);painter.setPen(QPen(color,1.4));painter.setBrush(QColor(8,12,18,236));painter.drawRoundedRect(plate,9,9);painter.setFont(self.font);painter.setPen(QColor('#ffffff'));painter.drawText(plate.adjusted(13,8,-13,-8),Qt.TextFlag.TextWordWrap|Qt.AlignmentFlag.AlignCenter,mark['legenda'])
    return Camada


class Quadro:
    """As camadas vivas; so existe na linha da interface."""
    def __init__(self,owner):self.owner=owner;self.layers={};self.kind=_layer_class()

    def add(self,rect,forma,legenda='',cor=None,segundos=12.,n=1):
        from core import themes
        local,screen=_screen(rect);layer=self.layer(screen);now=time.monotonic();layer.add({'de':self.origin(layer) if n==1 else None,'rect':local.translated(-layer.x(),-layer.y()),'forma':forma,'legenda':str(legenda)[:200],'cor':cor or themes.current()['colors']['accent'],'since':now,'until':now+segundos if segundos else 0,'n':n})
        control=getattr(self.owner,'_spectro_controller',None)
        if control and control.active and control.window:control.window.raise_()

    def layer(self,screen):
        layer=self.layers.get(screen.name())
        if layer is None or layer.geometry()!=screen.geometry():
            if layer is not None:layer.close();layer.deleteLater()
            layer=self.layers[screen.name()]=self.kind(screen,bool(getattr(self.owner.hud,'motion_reduced',False)))
        return layer

    def origin(self,layer):
        """Centro do holograma, quando ele esta no Astral e neste monitor."""
        from PyQt6.QtCore import QPointF
        control=getattr(self.owner,'_spectro_controller',None);window=getattr(control,'window',None)
        if not getattr(control,'active',False) or window is None or not window.isVisible():return None
        center=window.geometry().center();return QPointF(center-layer.pos()) if layer.geometry().contains(center) else None

    def trail(self,begin,end,lift):
        from PyQt6.QtCore import QPointF,QRect
        from PyQt6.QtGui import QGuiApplication
        from core import themes
        screen=QGuiApplication.screenAt(begin)
        if screen is None or QGuiApplication.screenAt(end) is not screen:return
        layer=self.layer(screen);now=time.monotonic();layer.add({'forma':'rastro','de':QPointF(begin-layer.pos()),'ate':QPointF(end-layer.pos()),'alto':lift,'rect':QRect(),'legenda':'','cor':themes.current()['colors']['accent'],'since':now,'until':now+.8,'n':1})

    def clear(self):
        count=sum(len(layer.marks) for layer in self.layers.values())
        for layer in self.layers.values():layer.marks=[];layer.tick()
        return count


def quadro(owner):
    if getattr(owner,'_marcas',None) is None:owner._marcas=Quadro(owner)
    return owner._marcas


def touch(player,rect):
    """Mostra onde ele vai clicar, por um instante."""
    if player is None or not callable(getattr(player,'on_gui',None)):return
    player.on_gui(lambda:quadro(player._win).add(rect,'toque',segundos=.55),1);time.sleep(.22)


def region(text,monitor):
    """'0.1,0.2,0.3,0.4' (x, y, largura, altura) no monitor."""
    found=re.fullmatch(r'\s*'+r'\s*[,;]\s*'.join([r'(\d*\.?\d+)%?']*4)+r'\s*',str(text))
    if not found:return None
    values=[float(value) for value in found.groups()];values=[value/100 for value in values] if max(values)>1 else values;w,h=monitor[2]-monitor[0],monitor[3]-monitor[1];x,y,ww,hh=values
    return round(monitor[0]+x*w),round(monitor[1]+y*h),round(monitor[0]+min(1,x+ww)*w),round(monitor[1]+min(1,y+hh)*h)


def alvos(text,para=''):
    """Retangulos do que marcar: numeros, textos, janelas ou regioes."""
    from core import maos,olhos,poder
    scene=olhos.last();rows=[]
    if not scene or time.monotonic()-scene.at>240:scene=olhos.observe()
    if area:=region(text,scene.monitor):return [(area,'região')]
    for part in [item.strip() for item in re.split(r'\s*;\s*|\s*,\s*(?=\d+\s*(?:,|$))' if re.fullmatch(r'[\d\s,;]+',str(text)) and '.' not in str(text) else r'\s*;\s*',str(text)) if item.strip()]:
        said=plain(part)
        if area:=region(part,scene.monitor):rows.append((area,'região'));continue
        if said in ('janela','esta janela','a janela','janela da frente') and scene.front:rows.append((scene.front['rect'],scene.front['title']));continue
        window=next((item for item in [scene.front,*scene.others] if item and said.startswith('janela ') and plain(part[7:]) in plain(item['title']+' '+item['app'])),None)
        if window:rows.append((window['rect'],window['title']));continue
        x,y,item,_=maos.locate(part,scene if scene is not None and time.monotonic()-scene.at<2.5 else None,para,poder.texto());rows.append((item.rect,item.name) if item is not None else ((x-22,y-22,x+22,y+22),'ponto'))
    return rows


def comando(p,player=None):
    from core import biblioteca,presenca
    p={key:value for key,value in (p or {}).items() if value not in (None,'')};forma=plain(p.get('forma') or 'contorno');forma={'circular':'circulo','destaque':'contorno','retangulo':'contorno','quadrado':'contorno','sublinhar':'sublinhado','luz':'foco','holofote':'foco','numeros':'numero','numerar':'numero','flecha':'seta','apagar':'limpar','tirar':'limpar'}.get(forma,forma)
    try:
        owner=getattr(player,'_win',None)
        if owner is None:raise ValueError('A interface não está disponível.')
        if forma=='limpar':return {'ok':True,'apagadas':player.on_gui(lambda:quadro(owner).clear())}
        if forma not in FORMAS:raise ValueError('Forma desconhecida. Use: '+', '.join(FORMAS)+' ou limpar.')
        if not p.get('alvo'):raise ValueError('Diga o que marcar: número do olhar, texto que aparece ou "x,y,largura,altura" de 0 a 1.')
        rows=alvos(p['alvo'],str(p.get('para') or ''));notes=dict.fromkeys(filter(None,[presenca.clear(player,((rect[0]+rect[2])//2,(rect[1]+rect[3])//2),exigir=False) for rect,_ in rows]));seconds=float(p.get('segundos',14));color=biblioteca.cor(p.get('cor'))
        def work():
            board=quadro(owner)
            for n,(rect,_) in enumerate(rows,1):board.add(rect,forma,p.get('legenda','') if n==1 else '',color,seconds,n)
        player.on_gui(work);return {'ok':True,'marquei':[name for _,name in rows],**({'aviso':' '.join(notes)} if notes else {}),**({'some_em':f'{seconds:.0f} s'} if seconds else {'nota':'Fica até você limpar.'})}
    except (ValueError,OSError) as error:return {'ok':False,'error':str(error)}
    except Exception as error:
        from core import erros
        erros.anotar('Marcar',type(error).__name__+': '+str(error)[:160]);return {'ok':False,'error':'Não consegui agora ('+type(error).__name__+'). Use olhar e tente pelo número.'}
