"""Procura piscadas pretas na tela de verdade e diz o que aconteceu logo antes de cada uma.

Uma piscada dura um ou dois quadros: ninguem consegue dizer de onde ela veio. Aqui o Jarvis olha
a propria tela sessenta vezes por segundo, em miniatura, por um tempo curto e so quando pedem.
Nenhuma imagem e guardada: ficam o instante, o tamanho, a duracao e a acao anterior.
"""
from collections import deque
import os
import threading
import time

LARGURA,ALTURA=64,36
_acoes=deque(maxlen=80)


def marcar(acao):
    """Anota o que o Jarvis acabou de fazer na tela. Barato: pode ser chamado de qualquer lugar."""
    _acoes.append((time.perf_counter(),str(acao)[:80]))


def _antes(at,janela=.9):
    return [acao for when,acao in _acoes if 0<=at-when<=janela][-3:]


class Detector:
    """Recebe miniaturas em cinza e encontra pedacos que apagam e voltam depressa."""
    def __init__(self,claro=14,escuro=5,volta=.35,minimo=.05):
        self.claro=claro;self.escuro=escuro;self.volta=volta;self.minimo=minimo;self.referencia=None;self.aberta=None;self.achadas=[];self.quadros=0

    def ver(self,cells,at):
        self.quadros+=1
        if self.referencia is None or len(self.referencia)!=len(cells):self.referencia=list(cells);return None
        gone=[index for index,(old,new) in enumerate(zip(self.referencia,cells)) if old>=self.claro and new<=self.escuro];share=len(gone)/max(1,len(cells))
        if self.aberta is None:
            if share>=self.minimo:self.aberta={'at':at,'cells':gone,'share':share};return None
            self.referencia=list(cells);return None
        # Aberta: so e piscada se voltar logo. Se ficou escuro, a tela mudou de assunto.
        self.aberta['share']=max(self.aberta['share'],share);back=sum(cells[index]>=self.claro*.7 for index in self.aberta['cells'])
        if back>=len(self.aberta['cells'])*.6:
            found={'at':self.aberta['at'],'ms':round((at-self.aberta['at'])*1000),'parte':round(self.aberta['share']*100),'antes':_antes(self.aberta['at'])};self.achadas.append(found);self.aberta=None;self.referencia=list(cells);return found
        if at-self.aberta['at']>self.volta:self.aberta=None;self.referencia=list(cells)
        return None


def _miniaturas():
    """Funcao que devolve a tela inteira em LARGURA x ALTURA tons de cinza (Windows)."""
    import ctypes
    from ctypes import wintypes
    user=ctypes.WinDLL('user32');gdi=ctypes.WinDLL('gdi32')
    for api,name,args,res in ((user,'GetDC',(wintypes.HWND,),wintypes.HDC),(gdi,'CreateCompatibleDC',(wintypes.HDC,),wintypes.HDC),(gdi,'SelectObject',(wintypes.HDC,wintypes.HGDIOBJ),wintypes.HGDIOBJ),
            (gdi,'StretchBlt',(wintypes.HDC,*(ctypes.c_int,)*4,wintypes.HDC,*(ctypes.c_int,)*4,wintypes.DWORD),wintypes.BOOL),(gdi,'SetStretchBltMode',(wintypes.HDC,ctypes.c_int),ctypes.c_int)):
        call=getattr(api,name);call.argtypes=args;call.restype=res
    class Info(ctypes.Structure):_fields_=[('size',wintypes.DWORD),('w',wintypes.LONG),('h',wintypes.LONG),('planes',wintypes.WORD),('bits',wintypes.WORD),('rest',wintypes.DWORD*6)]
    gdi.CreateDIBSection.argtypes=(wintypes.HDC,ctypes.POINTER(Info),wintypes.UINT,ctypes.POINTER(ctypes.c_void_p),wintypes.HANDLE,wintypes.DWORD);gdi.CreateDIBSection.restype=wintypes.HBITMAP
    width,height=user.GetSystemMetrics(0),user.GetSystemMetrics(1);screen=user.GetDC(None);memory=gdi.CreateCompatibleDC(screen);data=ctypes.c_void_p();info=Info(40,LARGURA,-ALTURA,1,32)
    gdi.SelectObject(memory,gdi.CreateDIBSection(screen,ctypes.byref(info),0,ctypes.byref(data),None,0));gdi.SetStretchBltMode(memory,3);size=LARGURA*ALTURA*4
    def shot():
        gdi.StretchBlt(memory,0,0,LARGURA,ALTURA,screen,0,0,width,height,0x00CC0020);gdi.GdiFlush();raw=ctypes.string_at(data,size);return [(raw[i]+raw[i+1]*2+raw[i+2])>>2 for i in range(0,size,4)]
    return shot


class Cacador:
    def __init__(self):self.correndo=False;self.resultado=None

    def comecar(self,segundos=45,ao_fim=None,tirar=None):
        if self.correndo:return False
        if tirar is None and os.name!='nt':raise OSError('Só funciona no Windows.')
        self.correndo=True;self.resultado=None
        def work():
            detector=Detector()
            try:
                shot=tirar or _miniaturas();until=time.perf_counter()+segundos
                while time.perf_counter()<until:
                    at=time.perf_counter();detector.ver(shot(),at);rest=.0155-(time.perf_counter()-at)
                    if rest>0:time.sleep(rest)
                self.resultado={'piscadas':detector.achadas,'quadros':detector.quadros,'segundos':segundos}
            except Exception as error:self.resultado={'piscadas':[],'quadros':detector.quadros,'segundos':segundos,'erro':type(error).__name__}
            finally:
                self.correndo=False;_registrar(self.resultado)
                if ao_fim:ao_fim(self.resultado)
        threading.Thread(target=work,daemon=True,name='CacadorDePiscadas').start();return True


def _registrar(result):
    from core import video
    for item in result['piscadas'][:40]:video.anotar(f"PISCADA {item['ms']}ms parte={item['parte']}% antes={' > '.join(item['antes']) or 'nada do Jarvis'}")
    video.anotar(f"caca: {len(result['piscadas'])} em {result['segundos']}s, {result['quadros']} quadros vistos{' erro='+result['erro'] if result.get('erro') else ''}")


def frase(result):
    """O resultado em uma frase, para a pessoa."""
    if result.get('erro'):return 'Não consegui olhar a tela agora ('+result['erro']+').'
    found=result['piscadas']
    if not found:return f"Nenhuma piscada em {result['segundos']} segundos ({result['quadros']} quadros conferidos)."
    from collections import Counter
    causes=Counter(item['antes'][-1] if item['antes'] else 'sem ação do Jarvis' for item in found);return f"{len(found)} piscada{'s' if len(found)>1 else ''}: "+', '.join(f'{count} depois de {name}' for name,count in causes.most_common(4))+'. Está no diagnóstico de vídeo.'


unico=Cacador()
