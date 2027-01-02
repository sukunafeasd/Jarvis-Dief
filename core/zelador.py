"""Nada fica esquecido na tela.

Tudo o que aparece tem dono e prazo, e quem responde se ainda esta la e a propria cena, nao a memoria do
Jarvis. De tempos em tempos, e sempre que a pessoa interrompe ou muda de assunto, o zelador pergunta a cena
o que ela mostra, tira o que ficou sem dono e confere de novo. "Tirei" so e dito depois de conferido.
"""
import json
import threading
import time
from PyQt6.QtCore import QObject,QThread,QTimer
from core.poder import plain

RITMO=1500
# O que a pessoa chama de cada coisa.
NOMES={'icone':('icone','simbolo','desenho','logo','figura'),'cartao':('cartao','card','quadro','painel','informacao','informacoes','dados'),'legenda':('legenda','texto','escrita','frase'),'prateleira':('resumo','pequenos','de baixo')}


class Zelador(QObject):
    def __init__(self,shell):
        super().__init__(shell);self.shell=shell;self.falou=time.monotonic();self.mostrou=self.falou;self.vazias=0;self.cartao=None
        self.timer=QTimer(self);self.timer.setInterval(RITMO);self.timer.timeout.connect(self._volta)

    # -- a cena responde ----------------------------------------------------------------------
    def superficie(self):
        """Onde as coisas estao sendo mostradas agora: no palco ou na camada do Astral."""
        layer=getattr(self.shell,'_tela_camada',None);view=layer.view if layer is not None else getattr(self.shell,'_stage',None)
        return view if view is not None and getattr(view,'_ready',False) and not getattr(view,'failed',False) else None

    def perguntar(self,answer):
        view=self.superficie()
        if view is None:return answer(None)
        def received(value):
            try:rows=json.loads(value) if isinstance(value,str) else None
            except ValueError:rows=None
            answer(rows if isinstance(rows,list) else None)
        try:view.page().runJavaScript('palco.presentes?.()',received)
        except (RuntimeError,AttributeError):answer(None)

    def varrer(self,rows):
        view=self.superficie()
        if view is not None and rows:view.run('palco.varrer?.('+json.dumps([{'onde':row['onde'],'id':row['id']} for row in rows],ensure_ascii=False)+')')

    # -- o que pede atencao ----------------------------------------------------------------------
    def acordar(self):
        """Algo entrou na tela: comeca a olhar."""
        self.vazias=0;self.mostrou=time.monotonic()
        if not self.timer.isActive():self.timer.start()

    def interrompeu(self):
        """A pessoa falou por cima ou mandou parar: o que era desta resposta sai com ela."""
        from core import tela
        shell=self.shell;shell._stage_icons(shell._scene_icons.cancelar())
        if tela.passou('interrompido'):shell._tela_refresh()
        self._cartao(5000);self.acordar()

    def pediu(self,text):
        """Assunto novo: o que a resposta anterior pos sozinha ganha poucos segundos para sair."""
        from core import tela
        tela.passou('assunto',text)
        if not tela.REFERE.search(plain(text)):self._cartao(7000)
        self.acordar()

    def _cartao(self,wait):
        """O cartao aberto sai depois de `wait`, se ninguem o trocou nem fixou."""
        token=getattr(self.shell,'_presentation',None)
        if not token or getattr(self.shell,'_refresh_lock',None):return
        QTimer.singleShot(wait,lambda:getattr(self.shell,'_presentation',None) is token and not token.get('narration_active') and self.shell._settle_presentation())

    # -- a ronda --------------------------------------------------------------------------------------
    def _volta(self):
        shell=self.shell;now=time.monotonic()
        if getattr(shell,'_closed_for_shutdown',False):self.timer.stop();return
        if getattr(shell.hud,'speaking',False):self.falou=now
        from core import tela
        if tela.passou('tempo',quieto=now-self.falou):shell._tela_refresh()
        shell._stage_icons(shell._scene_icons.vencidos());self._prazo_do_cartao(now);self.perguntar(self._conferir)

    def _prazo_do_cartao(self,now):
        """O cartao que perdeu o relogio dele (a fala foi cortada, ou ele falou de outra coisa)."""
        shell=self.shell;token=getattr(shell,'_presentation',None);panel=getattr(shell,'_content_panel',None)
        if not token or panel is None or not panel.isVisible() or getattr(shell,'_pinned',False) or getattr(shell,'_refresh_lock',None) or shell.hud.speaking:self.cartao=None;return
        if self.cartao is None or self.cartao[0] is not token:self.cartao=(token,now);return
        hold=shell._stage_config().get('presentation_hold',15) if hasattr(shell,'_stage_config') else 15
        if not isinstance(hold,(int,float)) or hold<=0:return
        if now-max(self.cartao[1],self.falou)>min(120,hold)+(20 if token.get('narration_active') else 3):
            token['narration_active']=False;self.cartao=None;shell._settle_presentation()

    def _conferir(self,rows):
        if rows is None:self.vazias+=1
        else:
            left=self.sobras(rows)
            if left:
                print('[Zelador]',', '.join(f"{row['onde']}:{row['id']}" for row in left[:6]));self.varrer(left)
            self.vazias=0 if rows or self.shell._scene_icons.tools else self.vazias+1
        if self.vazias>=3:self.timer.stop()

    def sobras(self,rows):
        """O que a cena mostra e ninguem mais pediu."""
        from core import tela
        shell=self.shell;working={'acao-'+key for key in shell._scene_icons.tools};mine=set(tela.itens());panel=getattr(shell,'_content_panel',None);card=bool(getattr(shell,'_presentation',None)) and panel is not None and panel.isVisible();out=[]
        for row in rows:
            old=row.get('idade',0)>1.4
            if row.get('saindo') or not old and row['onde'] not in ('cartao',):continue
            if row['onde']=='icone':lost=not row.get('vida') and (row['id'].startswith('acao-') and row['id'] not in working or row['id']=='cartao' and not card)
            elif row['onde']=='quadro':lost=row['id'] not in mine
            elif row['onde']=='solto':lost=True
            elif row['onde']=='cartao':lost=not card and time.monotonic()-self.mostrou>2
            else:lost=False
            if lost:out.append(row)
        return out


# -- para quem trabalha fora da interface ------------------------------------------------------------------
def _de(player):
    item=getattr(getattr(player,'_win',None),'__dict__',{}).get('_zelador_item');return item if isinstance(item,Zelador) else None


def na_tela(player,seconds=1.2):
    """O que a cena mostra agora, ou None quando nao da para perguntar (sem cena, ou ja na linha da interface)."""
    item=_de(player)
    if item is None or QThread.currentThread()==item.thread():return None
    box={'done':threading.Event()}
    def ask():item.perguntar(lambda rows:(box.update(rows=rows),box['done'].set()))
    try:player.on_gui(ask,seconds)
    except (ValueError,RuntimeError):return None
    box['done'].wait(seconds);return box.get('rows')


def saiu(player,wanted,seconds=2.2):
    """Espera sair e confere. Devolve o que teimou em ficar; None quando nao deu para conferir."""
    until=time.monotonic()+seconds;swept=False
    while True:
        rows=na_tela(player)
        if rows is None:return None
        left=[row for row in rows if wanted(row)]
        if not left or time.monotonic()>=until:return left
        if not swept and time.monotonic()>until-seconds*.6 and any(not row.get('saindo') for row in left):
            swept=True;item=_de(player);player.on_gui(lambda:item.varrer(left))
        time.sleep(.16)


def citados(player,said):
    """O que esta na cena, fora da tela livre, e combina com o que a pessoa disse."""
    rows=[row for row in na_tela(player) or [] if row['onde'] not in ('quadro','solto') and not row.get('saindo')];text=plain(said)
    if not text or text in ('tudo','todos','tela','isso','esse','essa','este','esta','aquilo','negocio','coisa'):return rows
    words=text.split();kinds={key for key,names in NOMES.items() if any(word in names or word.rstrip('s') in names for word in words)}
    return [row for row in rows if row['onde'] in kinds or plain(row['titulo']) and (text in plain(row['titulo']) or plain(row['titulo']) in text)]


def tirar(player,rows):
    """Tira icones, cartao e legenda da cena pelo caminho de cada um, e confere."""
    item=_de(player)
    if item is None or not rows:return []
    where={row['onde'] for row in rows}
    def work():
        shell=item.shell
        if 'icone' in where:shell._stage_icons(shell._scene_icons.cancelar())
        if 'cartao' in where or any(row['id']=='cartao' for row in rows):shell._content_panel.hide();shell._cancel_presentation();shell._presentation=None;shell._layout_scene(True)
        item.varrer(rows)
    player.on_gui(work);keys={(row['onde'],row['id']) for row in rows};return saiu(player,lambda row:(row['onde'],row['id']) in keys)
