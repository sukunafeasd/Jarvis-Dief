"""Compoe a trilha do Jarvis: a espera do login, a abertura inteira, a curta e os sons da Forja.

Tudo nasce aqui, de osciladores e ruido: nao ha gravacao, amostra nem melodia de terceiros.
Os tempos da abertura sao os mesmos de core/spatial/palco/despertar.mjs; mudou la, muda aqui.

    python tools/gerar_trilha.py [pasta]
"""
from pathlib import Path
import subprocess
import sys
import numpy as np
from scipy.signal import butter,fftconvolve,istft,sosfilt,stft

SR=48000;rng=np.random.default_rng(4177)
NOTA=lambda name:440*2**((({'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}[name[0]]+(1 if '#' in name else -1 if 'b' in name else 0)+12*(int(name[-1])+1))-69)/12)
# Os instantes da abertura, em segundos.
T={'detecta':.25,'chega':.70,'trava':1.45,'conecta':2.05,'treme':2.60,'quebra':3.10,'nasce':3.95,'olho':5.35,'esquerda':5.80,'direita':6.55,'baixo':7.15,'frente':7.60,'pisca':8.30,'desfaz':8.65,'palavra':9.80,'implode':11.30,'mundo':11.80,'fim':13.2}


def tempo(seconds):return np.arange(int(seconds*SR))/SR
def curva(t,*points):
    """Automacao por pontos (tempo, valor), com passagem suave."""
    x,y=zip(*points);at=np.interp(t,x,np.arange(len(x)));i=np.minimum(at.astype(int),len(x)-2);k=at-i;k=k*k*(3-2*k);y=np.array(y,float);return y[i]+(y[i+1]-y[i])*k
def pan(mono,where=0.):
    angle=(np.asarray(where)+1)*np.pi/4;return np.stack([mono*np.cos(angle),mono*np.sin(angle)])
def filtro(x,low=None,high=None,order=2):
    if low:x=sosfilt(butter(order,low,'highpass',fs=SR,output='sos'),x)
    if high:x=sosfilt(butter(order,high,'lowpass',fs=SR,output='sos'),x)
    return x


class Faixa:
    """Uma mesa de dois canais com mandada de reverberacao."""
    def __init__(self,seconds):self.n=int(seconds*SR);self.seco=np.zeros((2,self.n));self.molhado=np.zeros((2,self.n))
    def por(self,sound,at=0.,gain=1.,wet=.35):
        sound=np.atleast_2d(sound);sound=np.vstack([sound,sound])*.7071 if sound.shape[0]==1 else sound;i=int(at*SR);a=max(0,-i);i=max(0,i);m=min(sound.shape[1]-a,self.n-i)
        if m>0:part=sound[:,a:a+m]*gain;self.seco[:,i:i+m]+=part;self.molhado[:,i:i+m]+=part*wet
    def pronta(self,tail=3.2,level=.86,loop=False):
        t=tempo(tail);ir=np.stack([filtro(rng.standard_normal(len(t))*np.exp(-t*2.1)*np.minimum(1,t/.012),180,6800) for _ in range(2)]);ir/=np.sqrt((ir**2).sum(1,keepdims=True));wet=np.stack([fftconvolve(self.molhado[c],ir[c]) for c in range(2)])
        if loop:out=self.seco+wet[:,:self.n];extra=wet[:,self.n:self.n*2];out[:,:extra.shape[1]]+=extra
        else:out=self.seco+wet[:,:self.n]
        out=np.stack([filtro(channel,28) for channel in out]);out=np.tanh(out*1.25/np.percentile(np.abs(out),99.7));return out/np.abs(out).max()*level


# -- instrumentos ---------------------------------------------------------------------------
def almofada(notes,seconds,corte,ataque=1.2,solta=1.4,vozes=3,harm=22,largo=.8):
    """Cordas de sintetizador: serras somadas, cada harmonico passando por um filtro que se move."""
    t=tempo(seconds);cut=corte(t) if callable(corte) else np.full_like(t,corte);out=np.zeros((2,len(t)))
    for name in notes:
        base=NOTA(name)
        for voice in range(vozes):
            detune=(voice-(vozes-1)/2)*.0042+rng.normal(0,.0006);f=base*(1+detune);drift=1+.0011*np.sin(2*np.pi*(.17+.09*rng.random())*t+rng.random()*6);phase=2*np.pi*np.cumsum(f*drift)/SR+rng.random()*6.28;mono=np.zeros_like(t)
            for k in range(1,harm+1):
                if k*f>15000:break
                mono+=np.sin(k*phase)/k/(1+(k*f/cut)**4)
            out+=pan(mono,largo*((voice/(max(1,vozes-1)))*2-1)+rng.normal(0,.08))
    envelope=np.minimum(1,t/ataque)*np.minimum(1,np.maximum(0,(seconds-t)/solta));return out*envelope**1.4/len(notes)/vozes


def coral(notes,seconds,ataque=.5,solta=1.5,vogal=((620,90),(1080,110),(2500,190))):
    """Um 'ah' distante: serra com vibrato atravessando tres ressonancias."""
    t=tempo(seconds);out=np.zeros((2,len(t)))
    for name in notes:
        for side in (-.6,.6):
            f=NOTA(name)*(1+rng.normal(0,.002));phase=2*np.pi*np.cumsum(f*(1+.005*np.sin(2*np.pi*(4.9+rng.random()*.5)*t+rng.random()*6)*np.minimum(1,t/1.2)))/SR;mono=np.zeros_like(t)
            for k in range(1,40):
                if k*f>7000:break
                mono+=np.sin(k*phase+rng.random()*.2)/k**.6*sum(np.exp(-((k*f-c)/(w*1.7))**2) for c,w in vogal)
            out+=pan(mono+filtro(rng.standard_normal(len(t)),900,4200)*.018,side)
    return out*np.minimum(1,t/ataque)*np.minimum(1,np.maximum(0,(seconds-t)/solta))/len(notes)


def sino(f,seconds=2.2,brilho=3.,ratio=3.51):
    """Vidro tocado: modulacao em frequencia que se apaga antes da nota."""
    t=tempo(seconds);return np.sin(2*np.pi*f*t+brilho*np.exp(-t*5)*np.sin(2*np.pi*f*ratio*t))*np.exp(-t*2.6)*np.minimum(1,t/.002)+.22*np.sin(2*np.pi*f*2.005*t)*np.exp(-t*4)


def sopro(seconds,inicio,fim,largura=.5,forma=1.6,volta=False):
    """Vento que varre o espectro: a passagem de alguma coisa grande."""
    n=int(seconds*SR);f,tt,spec=stft(rng.standard_normal((2,n)),SR,nperseg=1024);k=np.clip(tt/seconds,0,1);centre=inicio*(fim/inicio)**(k**forma);mask=np.exp(-((np.log2(np.maximum(f,20))[:,None]-np.log2(centre)[None,:])/largura)**2)
    _,out=istft(spec*mask[None],SR,nperseg=1024);out=out[:,:n];out=np.pad(out,((0,0),(0,n-out.shape[1])));t=np.arange(n)/n;env=(t**2.2 if not volta else (1-t)**1.8)*np.minimum(1,(1-t)*40)*np.minimum(1,t*60);return out*env/np.abs(out).max()


def moleculas(seconds,quantos,escala,densidade,subir=0.,curto=.05):
    """Graos de luz: centenas de notas minusculas espalhadas entre os dois ouvidos."""
    n=int(seconds*SR);out=np.zeros((2,n));notes=[NOTA(name) for name in escala];x=np.linspace(0,1,400);p=np.maximum(0,densidade(x));p/=p.sum()
    for _ in range(quantos):
        at=rng.choice(x,p=p);f=notes[rng.integers(len(notes))]*2**rng.integers(0,3)*(1+subir*at);length=curto*(.6+rng.random()*1.8);t=tempo(length);grain=np.sin(2*np.pi*f*t+1.6*np.exp(-t*60)*np.sin(2*np.pi*f*2.7*t))*np.exp(-t*5/length)*np.minimum(1,t/.0015)*(.25+.75*rng.random()**2);i=int(at*(n-len(t)-1));out[:,i:i+len(t)]+=pan(grain,rng.uniform(-1,1))
    return out/np.sqrt(quantos)*1.6


def trava(f=190,seconds=.5,peso=1.):
    """Metal que encaixa: alguns modos de uma peca batida, com um estalo na frente."""
    t=tempo(seconds);body=sum(a*np.sin(2*np.pi*f*r*t+rng.random())*np.exp(-t*d) for r,a,d in ((1,1,14),(2.76,.55,20),(5.4,.34,30),(8.9,.22,44)));click=filtro(rng.standard_normal(len(t)),1800,9000)*np.exp(-t*190);return (body*.5+click*.8)*np.minimum(1,t/.0008)*peso


def servo(de,ate,seconds=.26,giro=34):
    """O olho girando: um motorzinho curioso, com a parada no fim."""
    t=tempo(seconds);k=t/seconds;f=de*(ate/de)**(k*k*(3-2*k));phase=2*np.pi*np.cumsum(f)/SR;tone=np.sin(phase+1.3*np.sin(phase*.5))+.4*np.sin(phase*2.01);tone*=.72+.28*np.sign(np.sin(2*np.pi*giro*t));out=filtro(tone,260,5200)*np.sin(np.pi*np.minimum(1,k*1.02))**.7
    end=trava(820,.09,.5);total=np.zeros(len(t)+len(end));total[:len(t)]+=out*.5;total[len(t)-int(.01*SR):len(t)-int(.01*SR)+len(end)]+=end;return total


def batida(f0=118,f1=38,seconds=.9,clique=.25):
    t=tempo(seconds);f=f1+(f0-f1)*np.exp(-t*26);return np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*4.6)*np.minimum(1,t/.002)+clique*filtro(rng.standard_normal(len(t)),900,5000)*np.exp(-t*160)


def queda(seconds=2.8,f0=92,f1=29):
    t=tempo(seconds);f=f1+(f0-f1)*np.exp(-t*2.4);return np.tanh(1.5*np.sin(2*np.pi*np.cumsum(f)/SR))*np.exp(-t*1.25)*np.minimum(1,t/.004)


def rugido(root,seconds=3.2):
    """O acorde da palavra: metais graves abrindo de uma vez."""
    t=tempo(seconds);out=np.zeros((2,len(t)));cut=180+5200*np.exp(-t*1.7)*np.minimum(1,t/.05)
    for name,gain in root:
        for voice in range(4):
            f=NOTA(name)*(1+rng.normal(0,.0035));phase=2*np.pi*f*t+rng.random()*6;mono=sum(np.sin(k*phase)/k/(1+(k*f/cut)**4) for k in range(1,34) if k*f<12000);out+=pan(mono,rng.uniform(-.9,.9))*gain
    return np.tanh(out*.34)*np.exp(-t*.95)*np.minimum(1,t/.006)*np.minimum(1,(seconds-t)/.6)


def prato(seconds=3.,volta=False):
    t=tempo(seconds);x=np.stack([filtro(rng.standard_normal(len(t)),4200,15000) for _ in range(2)]);return x*(np.exp(-t*1.6)*np.minimum(1,t/.003) if not volta else (t/seconds)**3.2*np.minimum(1,(seconds-t)/.02))


LOGO=('A4','D5','F#5')      # as tres notas do Jarvis, as mesmas em todas as entradas


# -- as pecas -------------------------------------------------------------------------------------
def espera():
    """Fundo do login: respira, nunca cansa, e emenda com o proprio comeco."""
    length=24.;mix=Faixa(length)
    for n,chord in enumerate((('D2','A2','E3','F3','C4'),('Bb1','F2','D3','A3','C4'),('G1','D2','Bb2','F3','A3'),('A1','E2','D3','G3','B3'))):
        pad=almofada(chord,8.4,lambda t,n=n:420+340*np.sin(np.pi*t/8.4)**2+90*n,2.6,2.8)
        for shift in (0,length,-length):mix.por(pad,n*6-1.2+shift,.95,.5)
    for at,name,where in ((1.5,'A4',-.5),(4.7,'E5',.6),(7.9,'D5',-.3),(11.2,'C5',.5),(13.6,'F5',-.6),(17.1,'A4',.2),(19.8,'D5',.6),(22.4,'E5',-.4)):mix.por(pan(sino(NOTA(name),2.6,2.),where),at,.11,.95)
    for at in np.arange(0,length,3.):mix.por(batida(70,34,1.1,0.),at,.20,.12)
    mix.por(moleculas(length-.4,150,('D5','E5','A5','C6'),lambda x:.4+.6*np.sin(np.pi*x*4)**2),.2,.10,.9);return mix.pronta(2.9,.62,True)


def abertura():
    """A entrada inteira: a conta chega, quebra em moleculas, ele nasce, olha e diz quem e."""
    mix=Faixa(T['fim']+3.6);t=T
    # A conta: um fundo suspenso, a varredura, o medalhao girando ate travar e o sinal de conectada.
    mix.por(almofada(('D2','A2','E3','F3'),4.2,lambda x:curva(x,(0,240),(2.8,900),(3.5,2600),(4.2,500)),.9,.6),0,1.0,.45);mix.por(batida(74,36,1.2,0.),.02,.55,.1)
    for n in range(7):mix.por(pan(sino(NOTA('D6')*(1+.0*n),.10,1.2),-.8+n*.26),t['detecta']+n*.062,.055,.4)
    mix.por(sopro(.9,260,2400,.7),t['chega']-.15,.34,.5);mix.por(pan(trava(165,.7),0),t['trava'],.50,.55);mix.por(pan(trava(330,.35),.4),t['trava']+.09,.22,.5)
    for n,name in enumerate(('A5','D6')):mix.por(pan(sino(NOTA(name),1.8,2.4),(-.25,.25)[n]),t['conecta']+n*.11,.24,.75)
    # Treme, puxa o ar e se parte.
    mix.por(sopro(t['quebra']-t['treme']+.02,500,7000,.8,1.2),t['treme'],.55,.3);mix.por(prato(t['quebra']-t['treme'],True),t['treme'],.22,.2)
    mix.por(queda(2.2,110,33),t['quebra'],.80,.18);mix.por(sopro(1.5,5200,320,1.1,.7,True),t['quebra'],.62,.5)
    mix.por(moleculas(2.9,520,('D5','F5','A5','C6','E6'),lambda x:np.exp(-x*3.2)+.5*np.exp(-((x-.72)/.16)**2),-.25,.07),t['quebra'],.70,.7)
    # Ele se monta: o acorde cresce e as placas encaixam cada vez mais perto uma da outra.
    mix.por(almofada(('Bb1','F2','D3','A3','C4'),3.1,lambda x:curva(x,(0,300),(1.8,2600),(3.1,500)),1.1,.9),t['quebra']+.25,1.15,.5)
    at=t['nasce']
    for n in range(13):mix.por(pan(trava(150+rng.random()*380,.28),rng.uniform(-.8,.8)),at,.10+.016*n,.45);at+=.22*.88**n+.02
    mix.por(pan(trava(110,.9,1.2),0),t['olho']-.06,.48,.6)
    # Curioso: coracao baixinho, motorzinho a cada olhada e uma nota que pergunta.
    mix.por(almofada(('D3','A3','E4'),3.8,lambda x:curva(x,(0,500),(2.4,900),(3.8,2200)),.5,.5),t['olho']-.1,.46,.6)
    for n,at in enumerate((t['olho'],t['esquerda']+.02,t['direita']-.02,t['baixo'],t['frente']+.02,t['pisca']-.05)):mix.por(batida(66,40,.5,0.),at,.34,.05)
    mix.por(sopro(.35,700,2600,.5),t['olho'],.16,.5)
    for key,a,b,where,note in (('esquerda',420,760,-.75,'A4'),('direita',760,500,.75,'E5'),('baixo',520,330,.1,'C5')):mix.por(pan(servo(a,b),where),t[key],.19,.35);mix.por(pan(sino(NOTA(note),.9,1.6),where),t[key]+.20,.13,.8)
    mix.por(pan(servo(340,900,.42,26),0),t['frente'],.22,.4);mix.por(pan(sino(NOTA('F5'),1.2,1.8),0),t['frente']+.38,.17,.85)
    for n in range(2):mix.por(pan(trava(1250,.06,.6),(-.1,.1)[n]),t['pisca']+n*.17,.15,.3)
    # Ele se desfaz, tudo converge e a palavra acende.
    lead=t['palavra']-t['desfaz'];mix.por(prato(lead+.5,True),t['desfaz']-.5,.34,.25);mix.por(sopro(lead+.02,240,6200,.9,1.5),t['desfaz'],.62,.35)
    mix.por(moleculas(lead,300,('D5','F5','A5','C6'),lambda x:.2+x**2,.9,.05),t['desfaz'],.55,.6)
    mix.por(rugido((('D1',.9),('D2',1.),('A2',.8),('D3',.55),('F3',.45)),3.1),t['palavra'],1.0,.35);mix.por(queda(3.,86,26),t['palavra'],.95,.1);mix.por(batida(150,40,.8,.6),t['palavra'],.9,.2);mix.por(prato(3.),t['palavra'],.26,.5);mix.por(coral(('D4','A4','F5'),2.2,.12,1.1),t['palavra'],.26,.9)
    # Um vazio de meio segundo, e o dia nasce em maior.
    mix.por(sopro(t['mundo']-t['implode'],5200,180,1.,.8),t['implode'],.5,.25)
    mix.por(queda(2.6,70,31),t['mundo'],.62,.1);mix.por(almofada(('D2','A2','D3','A3','E4','F#4'),4.8,lambda x:curva(x,(0,1200),(.9,4200),(4.8,500)),.10,3.2,4),t['mundo'],1.25,.6);mix.por(coral(('D4','F#4','A4'),3.6,.25,2.4),t['mundo'],.22,1.)
    mix.por(moleculas(3.2,210,('D5','E5','F#5','A5','D6'),lambda x:np.exp(-x*2.),.1,.09),t['mundo'],.44,.85)
    for n,name in enumerate(LOGO):mix.por(pan(sino(NOTA(name),2.8,2.2),(-.3,0,.3)[n]),t['mundo']+.35+n*.19,.34,.85)
    return mix.pronta(3.2,.90)


def curta():
    """Quem volta no mesmo dia: o mesmo nome e o mesmo nascimento, em poucos segundos."""
    mix=Faixa(6.4);hit=1.55;dawn=2.75
    mix.por(sopro(hit+.02,260,6000,.9,1.5),0,.55,.35);mix.por(prato(hit,True),0,.30,.25);mix.por(moleculas(hit,220,('D5','F5','A5','C6'),lambda x:.3+x**2,.6,.05),0,.5,.6)
    mix.por(rugido((('D1',.9),('D2',1.),('A2',.8),('D3',.5)),2.2),hit,.92,.35);mix.por(queda(2.2,86,28),hit,.85,.1);mix.por(prato(2.2),hit,.20,.5)
    mix.por(almofada(('D2','A2','D3','A3','E4','F#4'),3.6,lambda x:curva(x,(0,1300),(.7,3800),(3.6,500)),.08,2.5,4),dawn,1.15,.6)
    for n,name in enumerate(LOGO):mix.por(pan(sino(NOTA(name),2.4,2.2),(-.3,0,.3)[n]),dawn+.25+n*.17,.34,.85)
    return mix.pronta(3.,.86)


def forja_entra():
    """A sobrecarga: tudo sobe, um instante de silencio, e o holograma explode no espaco."""
    mix=Faixa(8.6);boom=2.80
    mix.por(almofada(('D2','Eb2','A2'),2.62,lambda x:curva(x,(0,160),(1.6,900),(2.62,5200)),.3,.03,4),0,1.0,.2);mix.por(sopro(2.58,180,7200,.9,1.3),0,.62,.2);mix.por(prato(2.58,True),0,.30,.15)
    t=tempo(2.58);f=46*2**(2.1*(t/2.58)**2);mix.por(np.tanh(1.8*np.sin(2*np.pi*np.cumsum(f)/SR))*(t/2.58)**1.6*.5,0,.8,.1)
    at=.20
    while at<2.45:mix.por(pan(filtro(rng.standard_normal(int(.05*SR)),1500,11000)*np.exp(-tempo(.05)*90),rng.uniform(-.9,.9)),at,.10+.16*(at/2.5)**2,.35);at+=.03+.20*rng.random()*(1-at/2.9)
    for n in range(6):mix.por(batida(60+n*9,34,.5,.1),n*.42,.30+.09*n,.08)
    mix.por(queda(4.2,128,24),boom,1.25,.12);mix.por(batida(170,34,1.1,.9),boom,1.1,.25);mix.por(prato(4.),boom,.44,.6);mix.por(sopro(2.6,7600,120,1.3,.6,True),boom,.95,.55)
    mix.por(moleculas(5.,420,('D5','F5','A5','C6'),lambda x:np.exp(-x*3.),-.3,.07),boom+.05,.50,.9);mix.por(coral(('D3','A3','D4'),5.,1.4,2.6),boom+.6,.20,1.);mix.por(almofada(('D2','A2','E3'),5.4,lambda x:curva(x,(0,200),(2.4,620),(5.4,220)),1.4,2.4),boom+.3,.62,.7)
    return mix.pronta(3.4,.90)


def forja_sai():
    """O mesmo caminho ao contrario: tudo e puxado para o centro e ele renasce."""
    mix=Faixa(5.6);nasce=1.42
    mix.por(sopro(nasce,140,6800,1.1,1.5),0,.75,.3);mix.por(prato(nasce,True),0,.40,.2);mix.por(moleculas(nasce,300,('D5','F5','A5','C6'),lambda x:.15+x**2,.8,.05),0,.55,.5)
    mix.por(queda(2.2,96,30),nasce,.95,.12);mix.por(batida(140,40,.8,.5),nasce,.8,.2);at=nasce+.06
    for n in range(11):mix.por(pan(trava(160+rng.random()*380,.26),rng.uniform(-.8,.8)),at,.13,.45);at+=.07+.05*rng.random()
    mix.por(almofada(('D2','A2','D3','A3','F#4'),3.4,lambda x:curva(x,(0,900),(.8,3600),(3.4,500)),.10,2.3,4),nasce+.1,1.0,.6)
    for n,name in enumerate(LOGO):mix.por(pan(sino(NOTA(name),2.2,2.2),(-.3,0,.3)[n]),nasce+.75+n*.15,.30,.85)
    return mix.pronta(3.,.84)


def forja_pronta():
    """A criacao ficou pronta: a ultima peca trava e ela se abre."""
    mix=Faixa(5.);mix.por(sopro(1.22,300,5200,.8,1.4),0,.45,.35);mix.por(pan(trava(120,.9,1.2),0),1.16,.60,.5);mix.por(queda(2.,90,32),1.22,.70,.1);mix.por(prato(2.6),1.22,.20,.6)
    mix.por(moleculas(2.2,260,('D5','F#5','A5','D6'),lambda x:np.exp(-x*2.4),.1,.07),1.22,.50,.8);mix.por(almofada(('D2','A2','D3','F#3','A3','E4'),3.4,lambda x:curva(x,(0,1200),(.8,4200),(3.4,500)),.08,2.4,4),1.22,1.0,.6);mix.por(coral(('D4','F#4','A4'),3.,.2,2.),1.22,.20,1.)
    return mix.pronta(3.,.84)


def gravar(path,sound,rate='112k'):
    import shutil
    try:import imageio_ffmpeg;tool=shutil.which('ffmpeg') or imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:tool='ffmpeg'
    data=(np.clip(sound.T,-1,1)*32767).astype('<i2').tobytes();subprocess.run([tool,'-y','-loglevel','error','-f','s16le','-ar',str(SR),'-ac','2','-i','-','-c:a','libopus','-b:a',rate,'-vbr','on',str(path)],input=data,check=True)


if __name__=='__main__':
    folder=Path(sys.argv[1] if len(sys.argv)>1 else Path(__file__).resolve().parents[1]/'core/spatial/palco/som');folder.mkdir(parents=True,exist_ok=True);only=sys.argv[2:] 
    for name,make,rate in (('espera',espera,'80k'),('abertura',abertura,'128k'),('curta',curta,'112k'),('forja_entra',forja_entra,'112k'),('forja_sai',forja_sai,'104k'),('forja_pronta',forja_pronta,'104k')):
        if only and name not in only:continue
        sound=make();gravar(folder/(name+'.opus'),sound,rate);print(name,round(sound.shape[1]/SR,2),'s',(folder/(name+'.opus')).stat().st_size//1024,'KB pico',round(float(np.abs(sound).max()),2),'rms',round(float(np.sqrt((sound**2).mean())),3))
