"""Tela de entrada, instalacao, atualizacao e recuperacao.

Mesma identidade da entrada do Jarvis: o mundo e o holograma do palco 3D, com
o cartao ao lado. O nucleo nasce como um esboco e se materializa conforme a
instalacao anda. Os quadros vem do proprio palco, gravados antes, entao a janela
nao depende da placa de video. Usa Tk; sem Pillow, mostra uma versao simples.
"""
import io
import json
import math
import struct
import threading
import time
import tkinter as tk
from pathlib import Path
from core import themes
from core.fui_geometry import entry_lines as core_lines

WIDTH,HEIGHT=1120,680
CARD=(694,44,398,592)
PALETTE={'BACKGROUND':'#03060d','TITLE':'#eaf6ff','TEXT':'#eaf6ff','FIELD':'#eaf6ff','MUTED':'#9dbdd2','DIM':'#547a94','CYAN':'#58cfff','ACCENT':'#58cfff','ACCENT2':'#2f7dff','WARM':'#ffa14a','INK':'#03111c','LINE':'#1c3d58'}
BACKGROUND,TITLE,TEXT,FIELD,MUTED,DIM,CYAN,ACCENT,ACCENT2,WARM,INK,LINE=PALETTE.values()
TONES={'ok':'#5df0b0','warning':'#ffcb6d','error':'#ff7a86','working':'#58cfff','pending':DIM,'info':'#b9e6ff'}
T=themes.tint


def dress(theme=None):
    """Veste a janela com o tema da conta; sem conta, o Matrix do site."""
    theme=theme if theme and theme['tone']=='dark' else themes.find(themes.DEFAULT);themes.paint_with(theme);c=theme['colors'];values={name:T(value) for name,value in PALETTE.items()}
    values.update(BACKGROUND=c['bg'],TITLE=c['text'],TEXT=c['text'],FIELD=c['text'],MUTED=c['dim'],CYAN=c['accent'],ACCENT=c['accent'],ACCENT2=c['accent2'],WARM=c['warm'],INK=c['ink'])
    globals().update(values);TONES.update(working=c['accent'],pending=values['DIM'],info=T('#b9e6ff'));return theme


def saved_theme(root=None):
    """Ultimo tema da conta deste computador, para a abertura ja nascer nele."""
    try:
        saved=json.loads((Path(root)/'data/conta_painel.json').read_text(encoding='utf-8'))
        if saved.get('versao')==2 and saved.get('estado')!='sair':return themes.equipped(saved['perfil'].get('theme'),saved['perfil'].get('accent'))
    except (OSError,ValueError,KeyError,TypeError,AttributeError):pass
    return None


MARKS={'ok':'✓','warning':'!','error':'×','working':'›','pending':'·'}
STEPS=(('version','Versão'),('files','Arquivos'),('components','Componentes'),('checks','Verificações'),('open','Abertura'))
SOURCES={'Atualizações':'version','Dependências':'components','Arquivos':'files','Áudio':'checks','IA':'checks','Conexões':'checks','Abertura':'open'}
ASSETS=Path(__file__).resolve().parent/'spatial/assets'
ENTRY=Path(__file__).resolve().parents[1]/'resources/entrada'


def human_size(value):
    value=float(value)
    for unit in ('B','KB','MB'):
        if value<1024 or unit=='MB':break
        value/=1024
    if unit=='MB' and value>=1024:return f'{value/1024:.1f} GB'.replace('.',',')
    return (f'{value:.1f}' if unit=='MB' and value<100 else f'{value:.0f}').replace('.',',')+' '+unit


def display_scale(window):
    """Fator do Windows, reduzido quando a janela nao caberia na tela."""
    scale=1.0
    try:
        import ctypes
        scale=ctypes.windll.user32.GetDpiForSystem()/96
    except (AttributeError,OSError):pass
    limit=min(window.winfo_screenwidth()*.96/WIDTH,window.winfo_screenheight()*.90/HEIGHT)
    return max(.7,min(scale,limit,3))


def load_fonts():
    """Letra da marca, registrada so para este processo."""
    try:
        import ctypes
        for name in ('ChakraPetch.ttf','Exo2.ttf','ShareTechMono.ttf'):ctypes.windll.gdi32.AddFontResourceExW(str(ENTRY/name),0x10,0)
    except (AttributeError,OSError):pass


class Reel:
    """Quadros do nucleo gravados do palco: esboco e vivo, na mesma pose."""
    def __init__(self,image,nome='matrix'):
        self.image=image;data=(ENTRY/(nome+'.pack')).read_bytes()
        if data[:4]!=b'DIEF':raise ValueError('Pacote de quadros invalido.')
        size=struct.unpack('<I',data[4:8])[0];head=json.loads(data[8:8+size]);self.data=memoryview(data)[8+size:]
        self.side,self.fps,self.frames=head['lado'],head['fps'],head['quadros'];self.count=len(self.frames['a'])
    def frame(self,kind,index):
        whole=int(index);at,size=self.frames[kind][whole%self.count];image=self.image.open(io.BytesIO(self.data[at:at+size]));image.load()
        # Gravacao com menos quadros: o do meio nasce da mistura dos vizinhos, e o giro fica continuo.
        part=index-whole
        if part<.02:return image
        at,size=self.frames[kind][(whole+1)%self.count];other=self.image.open(io.BytesIO(self.data[at:at+size]));other.load();return self.image.blend(image.convert('RGB'),other.convert('RGB'),part)


class Player:
    """Prepara cada quadro fora da linha da janela, um pouco antes da hora dele.

    A janela so entrega o quadro pronto. Copiar arquivos ou baixar componentes ao
    mesmo tempo nao segura mais a animacao; em maquina lenta, quadros sao pulados
    e o movimento continua no tempo certo.
    """
    def __init__(self,draw,fps):
        self.draw=draw;self.step=1/fps;self.lock=threading.Condition();self.ready=None;self.stopped=False;self.origin=time.monotonic();self.made=0
        threading.Thread(target=self._work,daemon=True,name='Quadros').start()
    def _work(self):
        number=0
        while not self.stopped:
            now=time.monotonic()-self.origin;number=max(number+1,int(now/self.step)+1);at=number*self.step
            try:image=self.draw(at)
            except Exception:return
            with self.lock:
                # Um quadro de folga: espera a janela levar o anterior ou a hora deste passar.
                while self.ready is not None and not self.stopped and time.monotonic()-self.origin<at+self.step:self.lock.wait(self.step)
                self.ready=(at,image);self.made+=1
    def take(self):
        with self.lock:
            if self.ready is None or self.ready[0]>time.monotonic()-self.origin+.004:return None
            image=self.ready[1];self.ready=None;self.lock.notify();return image
    def stop(self):
        with self.lock:self.stopped=True;self.lock.notify()

def A(r,g,b,a):
    """Cor com transparencia, traduzida para o tema."""
    value=T('#%02x%02x%02x'%(r,g,b));return tuple(int(value[i:i+2],16) for i in (1,3,5))+(a,)


class Materials:
    """Placas de vidro e botoes desenhados uma vez, em resolucao dobrada."""

    def __init__(self,root):
        self.root=root;self.available=False
        try:
            from PIL import Image,ImageTk,ImageDraw,ImageFilter,ImageEnhance,ImageOps,ImageChops
            self.pil=(Image,ImageTk,ImageDraw,ImageFilter,ImageEnhance,ImageOps,ImageChops)
            self.space=None
            source=ASSETS/'deep-space.png'
            if source.is_file() and themes.current()['id']=='prime':
                with Image.open(source) as image:self.space=image.convert('RGB')
            self.available=True
        except (ImportError,OSError):pass

    def photo(self,image):
        return self.pil[1].PhotoImage(image,master=self.root)

    def gradient(self,size,stops,horizontal=False,diagonal=False):
        Image=self.pil[0];w,h=size
        ramp=Image.linear_gradient('L')
        if horizontal:ramp=ramp.transpose(Image.Transpose.ROTATE_90)
        ramp=ramp.resize((w,h))
        if diagonal:
            across=Image.linear_gradient('L').transpose(Image.Transpose.ROTATE_90).resize((w,h))
            ramp=Image.blend(ramp,across,.6)
        table=[[],[],[],[]]
        for level in range(256):
            at=level/255
            for (a,first),(b,second) in zip(stops,stops[1:]):
                if at<=b:
                    mix=0 if b==a else (at-a)/(b-a)
                    for channel in range(4):table[channel].append(round(first[channel]+(second[channel]-first[channel])*max(0,mix)))
                    break
        return Image.merge('RGBA',[ramp.point(channel) for channel in table])

    def backdrop(self,width,height,rail):
        Image,_,Draw,_,_,Ops,_=self.pil
        base=Image.new('RGB',(width,height),BACKGROUND)
        if self.space:base=Image.blend(base,Ops.fit(self.space,(width,height)),.58)
        shade=self.gradient((width,height),[(0,A(1,9,17,120)),(.65,A(1,9,17,185)),(1,A(2,17,29,80))])
        base.paste(shade,(0,0),shade)
        side=self.gradient((rail,height),[(0,A(2,12,23,238)),(1,A(3,18,30,214))])
        base.paste(side,(0,0),side)
        pen=Draw.Draw(base)
        pen.line((rail,0,rail,height),fill=T('#4ebbea'))
        pen.rectangle((0,0,width-1,height-1),outline=T('#2f7fa6'))
        return base

    def plate(self,width,height,scale,accent='#7ebcff'):
        Image,_,Draw,Filter,_,Ops,Chops=self.pil
        k=2;w,h=width*k,height*k;s=scale*k
        radius=round({'terminal':2,'plate':6,'retro':5,'soft':20}.get(themes.current()['form'],14)*s);inset=round(6*s)
        mask=Image.new('L',(w,h));Draw.Draw(mask).rounded_rectangle((inset,inset,w-inset,h-inset),radius,fill=255)
        glass=self.gradient((w,h),[(0,A(17,40,64,244)),(.34,A(8,17,31,246)),(.76,A(5,11,21,247)),(1,A(12,30,56,246))],diagonal=True)
        if self.space:
            texture=Ops.fit(self.space,(w,h)).convert('RGBA')
            glass=Image.blend(glass,texture,.12)
        image=Image.new('RGBA',(w,h));image.paste(glass,(0,0),mask)
        color=tuple(int(accent[i:i+2],16) for i in (1,3,5))
        glow=Image.new('RGBA',(w,h),color+(0,));pen=Draw.Draw(glow)
        pen.rounded_rectangle((inset,inset,w-inset,h-inset),radius,outline=color+(200,),width=round(3*s))
        image=Image.alpha_composite(image,glow.filter(Filter.GaussianBlur(4*s)))
        rim=Image.new('RGBA',(w,h));pen=Draw.Draw(rim)
        pen.rounded_rectangle((inset,inset,w-inset,h-inset),radius,outline=color+(225,),width=max(1,round(1.2*s)))
        step=round(4*s)
        pen.rounded_rectangle((inset+step,inset+step,w-inset-step,h-inset-step),max(1,radius-step),outline=A(73,167,228,64),width=k)
        highlight=self.gradient((w,h),[(0,A(60,157,224,255)),(.18,A(236,250,255,255)),(.42,A(26,85,121,255)),(.83,A(177,230,255,255)),(1,A(35,127,181,255))],horizontal=True)
        top=Image.new('L',(w,h));Draw.Draw(top).line((round(22*s),inset,w-round(22*s),inset),fill=255,width=max(2,round(1.4*s)))
        rim.paste(highlight,(0,0),top)
        if width>250*scale:
            x=w*.65;pen=Draw.Draw(rim)
            pen.line([(x-36*s,7*s),(x-28*s,14*s),(x+28*s,14*s),(x+36*s,7*s)],fill=A(67,192,255,170),width=k)
            pen.line((x-17*s,10*s,x+17*s,10*s),fill=A(148,226,255,220),width=k)
        return Image.alpha_composite(image,rim).resize((width,height),Image.Resampling.LANCZOS)

    def pill(self,width,height,scale,kind,state):
        Image,_,Draw,Filter,_,_,_=self.pil
        k=3;pad=round(7*scale);w,h=(width+2*pad)*k,(height+2*pad)*k;p=pad*k
        radius=round({'terminal':1,'plate':5,'retro':4,'soft':18}.get(themes.current()['form'],12)*scale*k)
        palettes={('primary','normal'):('#a6e6ff','#64d2ff','#4fbdff','#3f9cff'),('primary','hover'):('#cdf1ff','#82dcff','#63c8ff','#52adff'),
            ('primary','pressed'):('#4aa9d6','#3c98cc','#3388c4','#2b74bd'),('primary','disabled'):('#1a3a4c','#122c3b','#0e2431','#15303f'),
            ('secondary','normal'):('#22405a','#142a40','#10243a','#13293f'),('secondary','hover'):('#335f82','#1d3f5c','#183753','#1c4060'),
            ('secondary','pressed'):('#17313c','#132b38','#102531','#17313c'),('secondary','disabled'):('#10212a','#10212a','#10212a','#10212a')}
        tones=[tuple(int(T(c)[i:i+2],16) for i in (1,3,5))+(255,) for c in palettes[(kind,state)]]
        fill=self.gradient((w,h),[(0,tones[0]),(.22,tones[1]),(.60,tones[2]),(1,tones[3])])
        mask=Image.new('L',(w,h));Draw.Draw(mask).rounded_rectangle((p,p,w-p,h-p),radius,fill=255)
        image=Image.new('RGBA',(w,h))
        if state!='disabled':
            glow=Image.new('RGBA',(w,h));strength={'primary':120,'secondary':40}[kind]+(60 if state=='hover' else 0)
            Draw.Draw(glow).rounded_rectangle((p,p,w-p,h-p),radius,fill=(70,170,255,strength))
            image=Image.alpha_composite(image,glow.filter(Filter.GaussianBlur(4*scale*k)))
        image.paste(fill,(0,0),mask)
        edge={'primary':T('#c9f1ff'),'secondary':T('#2f5f82')}[kind] if state!='disabled' else T('#2b4756')
        if state=='hover':edge=T('#d3f8ff')
        Draw.Draw(image).rounded_rectangle((p,p,w-p,h-p),radius,outline=edge,width=k)
        return image.resize((width+2*pad,height+2*pad),Image.Resampling.LANCZOS)

    def selection(self,width,height,scale):
        Image,_,Draw,_,_,_,_=self.pil
        k=3;w,h=width*k,height*k
        fill=self.gradient((w,h),[(0,A(71,23,35,255)),(.5,A(33,18,28,255)),(1,A(69,20,29,255))],horizontal=True)
        mask=Image.new('L',(w,h));Draw.Draw(mask).rounded_rectangle((0,0,w-1,h-1),round(9*scale*k),fill=255)
        image=Image.new('RGBA',(w,h));image.paste(fill,(0,0),mask)
        Draw.Draw(image).rounded_rectangle((0,0,w-1,h-1),round(9*scale*k),outline=T('#ff5865'),width=k)
        return image.resize((width,height),Image.Resampling.LANCZOS)


    def core(self,size,scale,seconds,busy):
        """Nucleo da entrada em uma unica imagem; bem mais leve que centenas de linhas Tk."""
        Image,_,Draw,Filter,_,_,_=self.pil
        k=2;w=size*k;c=w/2;r=w*.335*(1+(.012*math.sin(seconds*2.4) if busy else 0));u=scale*k
        if getattr(self,'_halo_size',None)!=(size,scale):
            halo=Image.new('RGBA',(size,size));pen=Draw.Draw(halo);h=size/2;q=size*.335
            for radius,color in ((1.10,A(26,62,92,70)),(.82,A(110,26,44,95)),(.42,A(236,120,86,120)),(.18,A(255,214,160,150))):
                pen.ellipse((h-q*radius,h-q*radius,h+q*radius,h+q*radius),fill=color)
            self._halo=halo.filter(Filter.GaussianBlur(11*scale));self._halo_size=(size,scale)
        lines,_=core_lines(seconds*(1.6 if busy else 1))
        wires=Image.new('RGBA',(w,w));pen=Draw.Draw(wires)
        for a,b,kind in sorted(lines,key=lambda item:item[0][2]+item[1][2]):
            depth=max(0,min(1,(a[2]+b[2])/2*.5+.5))
            if kind=='orbit':color=(180,240,255,round(60+185*depth))
            elif kind=='heart':color=(255,225,184,round(120+130*depth))
            else:color=(255,round(60+40*depth),round(80+30*depth),round(38+200*depth))
            pen.line((c+a[0]*r,c+a[1]*r,c+b[0]*r,c+b[1]*r),fill=color,width=max(1,round((.7+.6*depth)*u)))
        for radius,start,sweep,color,width in ((1.29,seconds*18,48,A(255,74,88,255),2),(1.38,140-seconds*9,110,A(43,127,163,255),1),(1.38,-seconds*9-20,46,A(120,210,240,200),1)):
            q=r*radius;pen.arc((c-q,c-q,c+q,c+q),start,start+sweep,fill=color,width=max(1,round(width*u)))
        for index in range(3):
            angle=seconds*.3+index*math.tau/3;x=c+math.cos(angle)*r*1.17;y=c+math.sin(angle)*r*.32;q=2.6*u
            pen.ellipse((x-q,y-q,x+q,y+q),fill=A(190,246,255,255))
        wires=wires.reduce(k)
        # O brilho e difuso: calculado em um quarto do tamanho, custa quase nada.
        glow=wires.reduce(4).filter(Filter.GaussianBlur(.9*scale)).resize((size,size),Image.Resampling.BILINEAR)
        return Image.alpha_composite(Image.alpha_composite(self._halo,glow),wires)


class CanvasButton:
    """Botao desenhado no canvas, com foco por teclado e estado desabilitado."""

    def __init__(self,surface,label,command,kind='secondary',width=None):
        self.surface=surface;self.label=label;self.command=command;self.kind=kind;self.enabled=True;self.state='normal'
        s=surface.s;self.height=s(46 if kind=='primary' else 40)
        self.width=width or max(s(120),surface.measure(label,13)+s(52 if kind=='primary' else 34))
        self.items=[];self.images={};self.x=self.y=0;self.focused=False
        self.tag='button-'+str(id(self))

    def draw(self,x,y):
        c=self.surface.canvas;s=self.surface.s;self.x,self.y=x,y
        for item in self.items:c.delete(item)
        materials=self.surface.materials;pad=s(7) if s(7)==round(7*self.surface.scale) else round(7*self.surface.scale)
        state=self.state if self.enabled else 'disabled'
        if materials.available:
            if state not in self.images:self.images[state]=materials.photo(materials.pill(self.width,self.height,self.surface.scale,self.kind,state))
            shape=c.create_image(x-pad,y-pad,image=self.images[state],anchor='nw',tags=self.tag)
        else:
            shape=c.create_rectangle(x,y,x+self.width,y+self.height,fill=T('#075393') if self.kind=='primary' else T('#092239'),outline=T('#88d2f8'),tags=self.tag)
        text=c.create_text(x+self.width/2,y+self.height/2,text=self.label,fill=(INK if self.kind=='primary' else T('#eaf6ff')) if state!='disabled' else T('#8599a2'),
            font=self.surface.font(13,self.kind=='primary'),tags=self.tag)
        ring=c.create_rectangle(x-s(4),y-s(4),x+self.width+s(4),y+self.height+s(4),outline=T('#e3f8ff'),dash=(3,3),
            state='normal' if self.focused else 'hidden',tags=self.tag)
        self.items=[shape,text,ring]
        c.tag_bind(self.tag,'<Enter>',lambda _:self._set('hover'));c.tag_bind(self.tag,'<Leave>',lambda _:self._set('normal'))
        c.tag_bind(self.tag,'<ButtonPress-1>',lambda _:self._set('pressed'));c.tag_bind(self.tag,'<ButtonRelease-1>',self._release)

    def _set(self,state):
        if not self.enabled or not self.items:return
        self.state=state;self.surface.canvas.configure(cursor='hand2' if state!='normal' else '')
        if self.surface.materials.available:
            if state not in self.images:
                self.images[state]=self.surface.materials.photo(self.surface.materials.pill(self.width,self.height,self.surface.scale,self.kind,state))
            self.surface.canvas.itemconfigure(self.items[0],image=self.images[state])

    def _release(self,event):
        inside=self.x<=event.x<=self.x+self.width and self.y<=event.y<=self.y+self.height
        self._set('hover' if inside else 'normal')
        if inside:self.invoke()

    def invoke(self):
        if self.enabled and self.items:self.command()

    def focus(self,value):
        self.focused=value
        if self.items:self.surface.canvas.itemconfigure(self.items[2],state='normal' if value else 'hidden')

    def remove(self):
        for item in self.items:self.surface.canvas.delete(item)
        self.items=[]


class EntrySurface:
    """`cheia`: a propria cena do Jarvis na tela inteira, com o nucleo no centro. O cartao so aparece
    quando ha algo para decidir; no caminho normal ficam a luz, o nome da etapa e um fio de progresso."""
    def __init__(self,root,reduced=False,scale=None,version='',steps=STEPS,theme=None,cheia=False):
        self.theme=dress(theme);self.player=None;self.root=root;self.motion_reduced=bool(reduced);self.cheia=bool(cheia);self._fim=0.;self._saindo=None;self.card=CARD
        if self.cheia:
            self.width,self.height=root.winfo_screenwidth(),root.winfo_screenheight();self.scale=scale or max(.7,min(self.width/1320,self.height/760,2.8))
            self.across,self.down=self.width/self.scale,self.height/self.scale;x,y,w,h=CARD;self.card=(round(self.across-w-46),round((self.down-h)/2),w,h)
        else:self.scale=scale or display_scale(root);self.width,self.height=self.s(WIDTH),self.s(HEIGHT);self.across,self.down=WIDTH,HEIGHT
        load_fonts()
        self.materials=Materials(root);self.families=self._families()
        self.canvas=tk.Canvas(root,width=self.width,height=self.height,bg=BACKGROUND,highlightthickness=0,takefocus=1)
        self.canvas.pack(fill='both',expand=True)
        self.on_close=None;self.buttons=[];self.focus_index=-1
        self.states={key:'pending' for key,_ in steps};self.labels=dict(steps);self.steps={}
        self.order=[key for key,_ in steps];self.active=None
        self._photos=[];self._drag=None;self._fraction=0.0;self._shown=0.0;self._indeterminate=False;self._last=0.0
        self._transfer_marks=[];self._clock_text='';self._alive=0.0;self._wanted_life=0.0;self._flash=0.0;self._tone='working'
        self._stage_view();self._card(version)
        c=self.canvas
        for sequence,handler in (('<ButtonPress-1>',self._start_drag),('<B1-Motion>',self._move)):c.bind(sequence,handler,add='+')
        root.bind('<Tab>',lambda _:self._focus_step(1));root.bind('<Shift-Tab>',lambda _:self._focus_step(-1))
        for key in ('<Return>','<space>'):root.bind(key,lambda _:self._activate())
        self.animate(0)
        if self.reel and not self.motion_reduced:self.player=Player(self._frame,max(30,self.reel.fps) if self.cheia else self.reel.fps);root.bind('<Destroy>',lambda event:self.player.stop() if event.widget is root else None,add='+')

    # -- medidas ----------------------------------------------------------
    def s(self,value):return round(value*self.scale)
    def _families(self):
        import tkinter.font as fonts
        found=set(fonts.families(self.root))
        pick=lambda *names:next((name for name in names if name in found),'Segoe UI')
        mono=('Share Tech Mono',) if self.theme['font']=='mono' else ();return {'title':pick(*mono,'Chakra Petch SemiBold','Chakra Petch','Segoe UI Semibold'),'strong':pick('Exo 2 SemiBold','Exo 2','Segoe UI Semibold'),'text':pick('Exo 2','Segoe UI')}
    def font(self,size,strong=False,title=False):return (self.families['title' if title else 'strong' if strong else 'text'],-self.s(size))
    def measure(self,text,size):
        import tkinter.font as fonts
        return fonts.Font(root=self.root,font=self.font(size,True)).measure(text)
    def _keep(self,create,x,y,image,**options):
        photo=self.materials.photo(image);self._photos.append(photo)
        return create(x,y,image=photo,anchor='nw',**options)

    # -- palco --------------------------------------------------------------
    def _stage_view(self):
        """Fundo do palco e, sobre ele, a area viva do nucleo."""
        c,s=self.canvas,self.s;self.reel=None;self.core_photo=None;self.wires=[];self._core_at=-1;self.center=(349,310);self.radius=130
        if self.cheia:self._stage_full();return
        if self.materials.available:
            Image,_,Draw,Filter,_,Ops,_=self.materials.pil
            self.matrix=None
            try:
                if self.theme['id']!='matrix':
                    from core.light_stage import recolour
                    self.matrix=recolour(self.theme,themes.find('matrix'))
                with Image.open(ENTRY/'matrix.jpg') as picture:self.world=self._tint(picture.convert('RGB').resize((self.width,self.height),Image.Resampling.LANCZOS))
                self.reel=Reel(Image);side=self.reel.side
                self.ramp=Image.linear_gradient('L').resize((side,side));grain=Image.effect_noise((side//4,side//4),46).resize((side,side))
                self.ramp=Image.blend(self.ramp,grain,.13);self.size=s(side)
                wide=side-190;across=self.materials.gradient((wide,40),[(0,(0,)*4),(.5,(255,)*4),(1,(0,)*4)],horizontal=True).getchannel(0);down=Image.new('L',(wide,40));pen=Draw.Draw(down)
                for reach,alpha in ((16,22),(9,48),(4,96),(1,235)):pen.rectangle((0,20-reach,wide,20+reach),fill=alpha)
                alpha=self.materials.pil[6].multiply(across,down.filter(Filter.GaussianBlur(1.2)));self.light=Image.merge('RGBA',[Image.new('L',(wide,40),v) for v in A(190,238,255,255)[:3]]+[alpha])
            except (OSError,ValueError,KeyError):self.reel=None;self.world=Image.new('RGB',(self.width,self.height),BACKGROUND)
            self._keep(c.create_image,0,0,self.world)
        if self.reel:self.core_photo=self.materials.photo(self._frame(0));c.create_image(0,0,image=self.core_photo,anchor='nw')
        else:
            lines,_=core_lines(0);self.wires=[c.create_line(0,0,0,0,fill=ACCENT if kind!='heart' else WARM) for _,_,kind in lines]
        c.create_line(0,0,self.width,0,fill=LINE);c.create_rectangle(0,0,self.width-1,self.height-1,outline=T('#1d4c70'))
        self.title=c.create_text(s(48),s(HEIGHT-92),text='Preparando o Jarvis',fill=TITLE,font=self.font(38,title=True),anchor='w',width=s(610))
        self.core_caption=c.create_text(s(50),s(HEIGHT-46),text='',fill=MUTED,font=self.font(15),anchor='w',width=s(600))
        self.clock=c.create_text(0,0,text='',state='hidden')

    RAIO=236          # do centro do nucleo ate onde a gravacao ainda interessa
    def _stage_full(self):
        """Tela inteira: o mundo gravado, espelhado em volta do nucleo, com ele no centro exato
        em que o Jarvis vai aparecer. Assim um se dissolve no outro sem sair do lugar."""
        c,s=self.canvas,self.s;cx,cy=self.center;self.matrix=None;middle=self.height*.481
        if self.materials.available:
            Image,_,Draw,Filter,_,_,Chops=self.materials.pil
            try:
                # A chuva so nos temas dela; nos outros, o salao de colunas, que e o mundo que vem a seguir.
                base,world=('matrix','matrix.jpg') if self.theme['scene']=='rain' or not (ENTRY/'nucleo.pack').is_file() else ('prime','fundo.jpg')
                if self.theme['id']!=base:
                    from core.light_stage import recolour
                    self.matrix=recolour(self.theme,themes.find(base))
                with Image.open(ENTRY/world) as picture:source=picture.convert('RGB')
                right=source.crop((cx,0,source.width,source.height));native=Image.new('RGB',(right.width*2,source.height));native.paste(right.transpose(Image.Transpose.FLIP_LEFT_RIGHT),(0,0));native.paste(right,(right.width,0))
                k=self.zoom=max(self.width/native.width,middle/cy,(self.height-middle)/(source.height-cy));box=(native.width/2-self.width/2/k,cy-middle/k,native.width/2+self.width/2/k,cy+(self.height-middle)/k)
                whole=native.transform((self.width,self.height),Image.Transform.EXTENT,box,Image.Resampling.BICUBIC)
                # O rodape escurece devagar: e onde as palavras moram.
                shade=Image.linear_gradient('L').resize((self.width,self.height)).point([round(255*(1-.80*max(0,min(1,(v/255-.66)/.26)))) for v in range(256)]);self.world=self._tint(Chops.multiply(whole,Image.merge('RGB',(shade,)*3)))
                self.tom_luz=(.45,1.,.62) if base=='matrix' else (.46,.86,1.);self.reel=Reel(Image,'matrix' if base=='matrix' else 'nucleo');side=self.reel.side;reach=self.RAIO;self.chao=native.crop((right.width-reach,cy-reach,right.width+reach,cy+reach))
                self.ramp=Image.linear_gradient('L').resize((side,side));grain=Image.effect_noise((side//4,side//4),46).resize((side,side));self.ramp=Image.blend(self.ramp,grain,.13)
                self.roda=Image.radial_gradient('L').resize((reach*2,)*2).point([round(255*max(0,min(1,(1-v*1.4142/255)/.16))) for v in range(256)])
                self.brilho=Image.radial_gradient('L').resize((reach*2,)*2).point([round(255*max(0,1-v*1.4142/255)**3.2) for v in range(256)])
                wide=side-190;across=self.materials.gradient((wide,40),[(0,(0,)*4),(.5,(255,)*4),(1,(0,)*4)],horizontal=True).getchannel(0);down=Image.new('L',(wide,40));pen=Draw.Draw(down)
                for thick,alpha in ((16,22),(9,48),(4,96),(1,235)):pen.rectangle((0,20-thick,wide,20+thick),fill=alpha)
                alpha=Chops.multiply(across,down.filter(Filter.GaussianBlur(1.2)));self.light=Image.merge('RGBA',[Image.new('L',(wide,40),v) for v in A(190,238,255,255)[:3]]+[alpha]);self.size=round(reach*2*k)
            except (OSError,ValueError,KeyError):self.reel=None;self.world=Image.new('RGB',(self.width,self.height),BACKGROUND)
            self._keep(c.create_image,0,0,self.world)
        x=self.width/2
        if self.reel:self.core_photo=self.materials.photo(self._frame(0));c.create_image(x-self.size/2,middle-self.size/2,image=self.core_photo,anchor='nw')
        else:
            self.center=(self.across/2,self.down*.481);self.radius=150;lines,_=core_lines(0);self.wires=[c.create_line(0,0,0,0,fill=ACCENT if kind!='heart' else WARM) for _,_,kind in lines]
        self.title=c.create_text(x,s(self.down*.845),text='Preparando o Jarvis',fill=TITLE,font=self.font(34,title=True),anchor='center',justify='center')
        self.core_caption=c.create_text(x,s(self.down*.845+38),text='',fill=MUTED,font=self.font(16),anchor='center',justify='center',width=s(660))
        half=s(170);y=s(self.down*.845+72);self.fio=(round(x-half),y,round(x+half),y+max(2,s(2)));c.create_rectangle(*self.fio,fill=LINE,outline='',tags='fio');self.fio_cheio=c.create_rectangle(0,0,0,0,fill=ACCENT,outline='',tags='fio')
        shut=c.create_text(self.width-s(34),s(32),text='×',fill=DIM,font=self.font(26),tags='sair');c.tag_bind('sair','<Enter>',lambda _:(c.configure(cursor='hand2'),c.itemconfigure(shut,fill=T('#ffffff'))));c.tag_bind('sair','<Leave>',lambda _:(c.configure(cursor=''),c.itemconfigure(shut,fill=DIM)))
        c.tag_bind('sair','<ButtonRelease-1>',lambda _:self.on_close and self.on_close());self.clock=c.create_text(0,0,text='',state='hidden')

    def mostrar_cartao(self,show):
        """O cartao com etapas e escolhas; fora dele, so a cena."""
        if self.cheia and getattr(self,'_pe',.845)!=.845:self._rodape(.845)
        if not self.cheia or getattr(self,'_cartao',None)==bool(show):return
        self._cartao=bool(show);self.canvas.itemconfigure('cartao',state='normal' if show else 'hidden');self.canvas.itemconfigure('fio',state='hidden' if show else 'normal')

    def perguntar(self,title,text,actions):
        """Uma escolha no centro da cena, sem cartao."""
        self.mostrar_cartao(False);self.canvas.itemconfigure('fio',state='hidden');self.set_title(title);self.set_caption(text)
        # Texto de ate duas linhas mora no lugar de sempre; o que passar disso sobe o conjunto em vez de
        # cobrir o titulo e os botoes.
        box=self.canvas.bbox(self.core_caption) or (0,0,0,0);self._sobra=max(0.,(box[3]-box[1])/self.scale-44)
        self._rodape(.775-self._sobra/self.down);self.set_actions(actions,centro=True)

    def _rodape(self,part):
        """Altura das palavras: sobem quando ha botoes embaixo."""
        x=self.width/2;self._pe=part;self.canvas.coords(self.title,x,self.s(self.down*part));self.canvas.coords(self.core_caption,x,self.s(self.down*part+50+getattr(self,'_sobra',0.)/2 if part<.8 else self.down*part+38))

    def dissolver(self,done):
        """O nucleo recolhe para um ponto de luz e a tela inteira clareia para o que esta atras."""
        if self._saindo is None:self._saindo=(time.monotonic(),done)

    def _tint(self,image):return image.convert('RGB',self.matrix) if self.matrix else image

    def _centrado(self,image):
        """Do quadro gravado, so o nucleo, assentado no mundo espelhado."""
        Image,_,_,_,Enhance,_,Chops=self.materials.pil;cx,cy=349,310;reach=self.RAIO;core=image.crop((cx-reach,cy-reach,cx+reach,cy+reach));end=self._fim
        if end<=.001:return Image.composite(core,self.chao,self.roda)
        keep=max(.05,1-end*.93);small=max(8,round(reach*2*keep));patch=Image.new('L',(reach*2,)*2);at=reach-small//2;patch.paste(self.roda.resize((small,small)).point(lambda v:round(v*(1-end*.75))),(at,at));# O desenho que mora no proprio fundo escurece junto: no fim so resta o ponto de luz.
        ground=Enhance.Brightness(self.chao).enhance(1-.94*end);full=ground.copy();full.paste(core.resize((small,small),Image.Resampling.BILINEAR),(at,at))
        out=Image.composite(Image.composite(full,ground,patch),self.chao,self.roda);glow=self.brilho.point(lambda v:round(v*min(1,end*1.25)));light=Image.merge('RGB',[glow.point(lambda v,k=k:round(v*k)) for k in self.tom_luz]);return Chops.screen(out,light)

    def _frame(self,seconds):
        """Um quadro: esboco embaixo, vivo ate a linha de materializacao."""
        Image,_,Draw,_,Enhance,_,Chops=self.materials.pil;index=int(seconds*self.reel.fps) if self.reel.fps>=24 else seconds*self.reel.fps;side=self.reel.side;life=self._alive
        image=self.reel.frame('a',index) if life<.999 else self.reel.frame('b',index)
        if .001<life<.999:
            # A linha sobe do chao ao topo; o grao deixa a borda organica.
            top=.12;edge=255*(1.02-life*(1.12-top));table=[max(0,min(255,round((value-edge)*13+128))) for value in range(256)]
            image=Image.composite(self.reel.frame('b',index),image,self.ramp.point(table))
            y=round(edge/255*side)
            if 0<y<side and not self.motion_reduced:
                image.paste(self.light,(60,y-self.light.height//2),self.light)
        if self._tone=='error':
            image=image.convert('RGB',(.55,.35,.55,0,.16,.22,.12,0,.18,.20,.20,0))
        if self.cheia:image=self._centrado(image);side=image.width
        if self._flash>.01:image=Enhance.Brightness(image).enhance(1+1.5*self._flash)
        image=self._tint(image)
        return image if self.size==side else image.resize((self.size,self.size),Image.Resampling.BILINEAR)

    # -- cartao -------------------------------------------------------------
    def _card(self,version):
        c,s=self.canvas,self.s;x,y,w,h=self.card;self.left,self.right=x+30,x+w-30;left,right=self.left,self.right;before=set(c.find_all())
        if self.materials.available:
            Image,_,_,Filter,_,_,_=self.materials.pil;box=(s(x+7),s(y+7),s(x+w-7),s(y+h-7))
            back=self.world.crop(box).filter(Filter.GaussianBlur(16*self.scale));self._keep(c.create_image,box[0],box[1],back)
            self._keep(c.create_image,s(x),s(y),self.materials.plate(s(w),s(h),self.scale,ACCENT))
            try:
                with Image.open(ENTRY/'logo.png') as logo:self._keep(c.create_image,s(left),s(y+30),logo.convert('RGBA').resize((s(46),s(46)),Image.Resampling.LANCZOS))
            except OSError:pass
        else:c.create_rectangle(s(x+6),s(y+6),s(x+w-6),s(y+h-6),fill=T('#08111f'),outline=ACCENT)
        c.create_text(s(left+60),s(y+43),text='Jarvis',fill=TITLE,font=self.font(24,title=True),anchor='w')
        c.create_text(s(left+60),s(y+66),text='Instalação e atualização',fill=MUTED,font=self.font(13),anchor='w')
        close=c.create_text(s(right+4),s(y+42),text='×',fill=T('#c9e6f5'),font=self.font(24),tags='close')
        c.tag_bind('close','<Enter>',lambda _:(c.configure(cursor='hand2'),c.itemconfigure(close,fill=T('#ffffff'))));c.tag_bind('close','<Leave>',lambda _:(c.configure(cursor=''),c.itemconfigure(close,fill=T('#c9e6f5'))))
        c.tag_bind('close','<ButtonRelease-1>',lambda _:self.on_close and self.on_close())
        c.create_line(s(left),s(y+92),s(right),s(y+92),fill=LINE);self.beam=c.create_line(0,0,0,0,fill=T('#d9f3ff'),width=max(2,s(2)))
        # Andamento
        self.stage=c.create_text(s(left),s(y+120),text='Localizando a instalação',fill=TEXT,font=self.font(16,True),anchor='w',width=s(right-left-62))
        self.percent=c.create_text(s(right),s(y+120),text='',fill=ACCENT,font=self.font(22,title=True),anchor='e')
        self.detail=c.create_text(s(left),s(y+136),text='',fill=MUTED,font=self.font(13),anchor='nw',width=s(right-left))
        self.bar_box=(s(left),s(y+196),s(right),s(y+203));c.create_rectangle(*self.bar_box,fill=T('#0a1a2b'),outline=T('#1f405d'))
        self.bar=c.create_rectangle(0,0,0,0,fill=ACCENT,outline='');self.bar_light=c.create_rectangle(0,0,0,0,fill=T('#e2f7ff'),outline='')
        self.transfer_text=c.create_text(s(left),s(y+218),text='',fill=MUTED,font=self.font(12),anchor='w')
        # Etapas
        first=y+250;gap=29;c.create_line(s(left+8),s(first),s(left+8),s(first+gap*(len(self.order)-1)),fill=LINE,width=max(1,s(1)))
        for index,key in enumerate(self.order):
            at=first+index*gap
            self.steps[key]={'y':at,'halo':c.create_oval(s(left),s(at-8),s(left+16),s(at+8),fill=T('#08111f'),outline=DIM,width=max(1,s(1.4))),
                'mark':c.create_text(s(left+8),s(at-.5),text=MARKS['pending'],fill=DIM,font=self.font(12,True)),
                'label':c.create_text(s(left+30),s(at),text=self.labels[key],fill=T('#a9c7da'),font=self.font(14),anchor='w')}
        # Versoes ficam ao lado das etapas
        self.fields={};column=right
        for index,(key,label) in enumerate((('current','Instalada'),('available','Disponível'),('channel','Canal'),('size','Download'))):
            at=first+index*36-2
            c.create_text(s(column),s(at-7),text=label,fill=DIM,font=self.font(12),anchor='e');self.fields[key]=c.create_text(s(column),s(at+9),text='—',fill=FIELD,font=self.font(14,True),anchor='e')
        self.hint=c.create_text(s(left),s(y+398),text='',fill=TONES['info'],font=self.font(13),anchor='nw',width=s(right-left))
        # Tudo que nasceu aqui e do cartao: some e volta junto.
        for item in c.find_all():
            if item not in before:c.addtag_withtag('cartao',item)
        self.version_label=c.create_text(s(self.across-20),s(self.down-16),text=('v'+version) if version else '',fill=DIM,font=self.font(12),anchor='e')
        self.mostrar_cartao(False)

    # -- conteudo ---------------------------------------------------------
    def set_title(self,text):self.canvas.itemconfigure(self.title,text=text)
    def set_caption(self,text):self.canvas.itemconfigure(self.core_caption,text=text)
    def set_hint(self,text,tone='info'):self.canvas.itemconfigure(self.hint,text=text,fill=TONES.get(tone,TONES['info']))

    def set_versions(self,**values):
        for key,value in values.items():
            self.canvas.itemconfigure(self.fields[key],text=value or '—')

    def set_stage(self,text,detail='',tone='working'):
        color={'error':T('#ff9aa7'),'warning':T('#ffcb6d'),'ok':T('#9ff3cf')}.get(tone,TEXT)
        self.canvas.itemconfigure(self.stage,text=text,fill=color)
        self.canvas.itemconfigure(self.detail,text=detail,fill=T('#d3dfe8') if tone in ('error','warning') else MUTED)
        self._set_tone(tone)

    def _set_tone(self,tone):
        self._tone=tone
        if tone=='ok':self._wanted_life=1.0;self._flash=0. if self.motion_reduced else 1.0

    def ignite(self,value=1.0):
        """Nucleo pronto: o Jarvis instalado aparece vivo, nao em esboco."""
        self._wanted_life=max(0.0,min(1.0,value))
        if self.motion_reduced:self._alive=self._wanted_life

    def acordar(self):
        """O momento de acordar: o nucleo acende de vez, com um clarao, combinando com a cena."""
        self._wanted_life=1.0
        if self.motion_reduced:self._alive=1.0
        else:self._flash=1.0

    def _life(self):
        """Quanto do nucleo ja se materializou, somando etapas e transferencia."""
        done=sum(state in ('ok','warning') for state in self.states.values())/max(1,len(self.states))
        return max(self._wanted_life,min(1.0,done+self._fraction/max(1,len(self.states))))

    def set_progress(self,fraction=None,transfer=''):
        """None: atividade sem total conhecido, mostrada sem porcentagem."""
        self._indeterminate=fraction is None
        self._fraction=0.0 if fraction is None else max(0.0,min(1.0,fraction))
        if self.motion_reduced or self._fraction<self._shown:self._shown=self._fraction
        self.canvas.itemconfigure(self.percent,text='' if fraction is None else f'{self._fraction*100:.0f}%')
        self.canvas.itemconfigure(self.transfer_text,text=transfer)

    def clear_progress(self):
        self._indeterminate=False;self._fraction=self._shown=0.0
        self.canvas.itemconfigure(self.percent,text='');self.canvas.itemconfigure(self.transfer_text,text='')

    def set_transfer(self,done,total,resumed=False):
        now=time.monotonic();self._transfer_marks.append((now,done))
        self._transfer_marks=[mark for mark in self._transfer_marks if now-mark[0]<4 and mark[1]<=done][-60:]
        first=self._transfer_marks[0];speed=(done-first[1])/(now-first[0]) if now-first[0]>.5 else 0
        text=f'{human_size(done)} de {human_size(total)}'+(f' · {human_size(speed)}/s' if speed else '')+(' · download retomado' if resumed else '')
        self.set_progress(done/max(1,total),text)

    def set_step(self,key,state,text=None):
        if key not in self.steps:return
        self.states[key]=state;item=self.steps[key];color=TONES.get(state,DIM);c=self.canvas
        c.itemconfigure(item['mark'],text=MARKS.get(state,'·'),fill=color);c.itemconfigure(item['halo'],outline=color)
        if state=='working':self._select(key)
        for name in self.order:
            chosen=name==self.active
            c.itemconfigure(self.steps[name]['label'],fill=T('#ffffff') if chosen else T('#cfeee2') if self.states[name]=='ok' else T('#a9c7da'))

    def _select(self,key):
        self.active=key

    def report(self,name,text,state):
        """Recebe os eventos do instalador com seus nomes originais."""
        key=SOURCES.get(name)
        if key is None:return
        if key=='checks':
            # Um aviso em audio ou conta nao vira erro da etapa inteira.
            rank={'pending':0,'ok':1,'working':2,'warning':3,'error':4}
            if state=='pending':state='ok'
            if rank.get(state,0)>=rank.get(self.states[key],0) or self.states[key]=='working':self.set_step(key,state)
            if state=='error':self.set_stage(name,text,'error')
            elif state=='warning':self.set_hint(name+': '+text,'warning')
            else:self.set_stage('Verificando '+name.lower() if name!='IA' else 'Verificando a IA',text)
            return
        self.set_step(key,state)
        stages={'version':'Versão','components':'Componentes','files':'Arquivos','open':'Abertura'}
        self.set_stage(stages[key],text,state if state in ('error','warning') else 'working')

    # -- acoes ------------------------------------------------------------
    def set_actions(self,actions,centro=False):
        """actions: sequencia de (texto, funcao, 'primary'|'secondary')."""
        for button in self.buttons:button.remove()
        self.buttons=[CanvasButton(self,label,command,kind) for label,command,kind in actions]
        self.focus_index=-1
        if not self.buttons:self.canvas.configure(cursor='');return
        if centro:
            gap=self.s(16);total=sum(button.width for button in self.buttons)+gap*(len(self.buttons)-1);x=(self.width-total)//2;y=self.s(self.down*self._pe+92+getattr(self,'_sobra',0.))
            for button in self.buttons:button.draw(x,y+(self.buttons[0].height-button.height)//2);x+=button.width+gap
            self._focus_step(1);return
        self.mostrar_cartao(True)
        # A acao principal ocupa a largura do cartao; as outras dividem a linha de baixo.
        main=[button for button in self.buttons if button.kind=='primary'][:1];others=[button for button in self.buttons if button not in main]
        left,wide,gap=self.s(self.left),self.s(self.right)-self.s(self.left),self.s(10);bottom=self.s(self.card[1]+self.card[3]-32)
        rows=[others[i:i+2] for i in range(0,len(others),2)]
        for row in reversed(rows):
            each=(wide-gap*(len(row)-1))//len(row);top=bottom-row[0].height
            for index,button in enumerate(row):button.width=each;button.images={};button.draw(left+index*(each+gap),top)
            bottom=top-gap
        for button in main:button.width=wide;button.images={};button.draw(left,bottom-button.height)
        self._focus_step(1)

    def _focus_step(self,direction):
        if self.buttons:
            if 0<=self.focus_index<len(self.buttons):self.buttons[self.focus_index].focus(False)
            self.focus_index=(self.focus_index+direction)%len(self.buttons) if self.focus_index>=0 else 0
            self.buttons[self.focus_index].focus(True)
        return 'break'

    def _activate(self):
        if 0<=self.focus_index<len(self.buttons):self.buttons[self.focus_index].invoke()
        return 'break'

    # -- janela -----------------------------------------------------------
    def _start_drag(self,event):
        if self.cheia:return
        x,y,w,_=self.card;inside=event.x<self.s(x) or event.y<self.s(y+88) and event.x<self.s(x+w-60)
        self._drag=(event.x_root-self.root.winfo_x(),event.y_root-self.root.winfo_y()) if inside else None

    def _move(self,event):
        if self._drag:self.root.geometry(f'+{event.x_root-self._drag[0]}+{max(0,event.y_root-self._drag[1])}')

    def animate(self,seconds):
        s,c=self.s,self.canvas;elapsed=max(0,min(.5,seconds-self._last));self._last=seconds
        if self._saindo is not None:
            past=time.monotonic()-self._saindo[0];self._fim=1. if self.motion_reduced else min(1.,past/.55)
            try:self.root.attributes('-alpha',max(0.,min(1.,1-(past-.42)/.34)))
            except tk.TclError:pass
            if past>=.78:
                done=self._saindo[1];self._saindo=None;done();return
        if self.motion_reduced:seconds=0;self._alive=self._life();self._flash=0.
        else:
            self._alive+=(self._life()-self._alive)*min(1,elapsed*1.9);self._flash*=max(0,1-elapsed*2.2)
            if abs(self._life()-self._alive)<.004:self._alive=self._life()
        if self.player:
            image=self.player.take()
            if image is not None:self.core_photo.paste(image)
        elif seconds-self._core_at>=.2 or self._core_at<0:
            self._core_at=seconds
            if self.core_photo:self.core_photo.paste(self._frame(seconds))
            else:
                (cx,cy),k=self.center,self.radius;lines,_=core_lines(seconds)
                for item,(a,b,_kind) in zip(self.wires,lines):c.coords(item,s(cx+a[0]*k),s(cy+a[1]*k),s(cx+b[0]*k),s(cy+b[1]*k))
        if self.cheia:self._fio_passo(seconds,elapsed)
        y=s(self.card[1]+92);x=self.left+(self.right-self.left-70)*((seconds/5)%1)
        if self.motion_reduced:c.coords(self.beam,0,0,0,0)
        else:c.coords(self.beam,s(x),y,s(x+70),y)
        left,top,right,bottom=self.bar_box;span=right-left-2
        self._shown+=(self._fraction-self._shown)*min(1,elapsed*7 if elapsed else 1)
        if self._indeterminate:
            at=(seconds*.42)%1.3-.3;a=max(0,at);b=min(1,at+.3)
            if self.motion_reduced:a,b=0,1
            c.coords(self.bar,left+1+span*a,top+1,left+1+span*max(a,b),bottom)
            c.coords(self.bar_light,0,0,0,0)
        else:
            end=left+1+span*self._shown;c.coords(self.bar,left+1,top+1,end,bottom)
            if self._shown>.01:c.coords(self.bar_light,max(left+1,end-s(18)),top+1,end,bottom)
            else:c.coords(self.bar_light,0,0,0,0)

    def _fio_passo(self,seconds,elapsed):
        """O fio de progresso do caminho normal: corre enquanto nao ha total e enche quando ha."""
        left,top,right,bottom=self.fio;span=right-left
        done=sum(state in ('ok','warning') for state in self.states.values())/max(1,len(self.states));self._fio=getattr(self,'_fio',0.)+(done-getattr(self,'_fio',0.))*min(1,elapsed*3 if elapsed else 1)
        end=left+span*self._fio;self.canvas.coords(self.fio_cheio,left,top,max(left,end),bottom)
