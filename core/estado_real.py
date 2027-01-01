"""O estado do Jarvis como ele esta de verdade, lido da janela e da cena, nunca presumido.

Toda acao sobre ele mesmo termina aqui: espera o efeito aparecer e diz o que ficou e o
que faltou. Quem fala com a pessoa usa isto, e nao o fato de o comando ter sido aceito.
"""
import json
import threading
import time
from core import presenca


def cena(player,seconds=1.6):
    """Medidas do holograma na cena 3D: [x, y, tamanho], forma, modo e quantos itens."""
    win=player._win;stage=getattr(win,'_stage',None)
    if stage is None or not getattr(stage,'_ready',False):return {}
    box={};done=threading.Event()
    def answer(value):box['value']=value;done.set()
    try:player.on_gui(lambda:stage.page().runJavaScript('JSON.stringify(window.hologramDiagnostics())',answer),3)
    except ValueError:return {}
    done.wait(seconds)
    try:return json.loads(box.get('value') or '{}')
    except ValueError:return {}


def ler(player,stage=True):
    """Fotografia completa. So fatos observados agora."""
    from core import tela,themes
    win=player._win;control=presenca.spectro(player)
    def work():
        hub=getattr(win,'_settings_hub',None);rect=win.geometry();environment=getattr(win,'_environment',None);presentation=(getattr(win,'_presentation',None) or {}).get('model',{})
        return {'janela':'escondida' if not win.isVisible() else 'minimizada' if win.isMinimized() else 'tela cheia' if win.isFullScreen() else f'{rect.width()}x{rect.height()}',
            'repouso':bool(win._resting),'exploracao':bool(environment and environment.override=='exploration'),'ambiente':environment.override or 'normal' if environment else 'normal','planeta':environment.planet if environment else None,
            'ultron':((getattr(win,'_ultron_payload',None) or {}).get('state') or {}).get('phase','idle')!='idle','forja':getattr(getattr(win,'_forge_controller',None),'active',False) is True,
            'configuracoes':bool(hub and hub.isVisible()),'conversa':bool(win._terminal.isVisible()),'cartao':presentation.get('kind') or ('texto' if win._content_panel.isVisible() else None) if win._content_panel.isVisible() else None,
            'opacidade':round(win.windowOpacity(),2),'microfone':'mudo' if win._muted else 'ligado','situacao':win.hud.state,'conexao':'ligada' if getattr(win,'_connection_status',{}).get('connected') else 'sem sessão de voz','lugar':dict(getattr(win,'_eu_lugar',None) or {})}
    out=player.on_gui(work,6);out['modo']='astral' if control and control.active else 'painel';out['tema']=themes.current()['name'];out['na_tela']=list(tela.itens())
    if out['modo']=='astral' and control.window:
        def holo():rect=control.window.destination_rect();area=control.window.screen().availableGeometry();return {'tamanho':rect.width()/320,'x':(rect.center().x()-area.x())/max(1,area.width()),'y':(rect.center().y()-area.y())/max(1,area.height()),'opacidade':control.window.destination_opacity()}
        out['holograma']=player.on_gui(holo);vida=getattr(control,'vida',None);place=vida.estado() if vida else ''
        if isinstance(place,str) and place:out['astral_lugar']=place
    elif stage:
        data=cena(player)
        if data.get('anchor'):x,y,size=data['anchor'];out['holograma']={'x3d':round(x,2),'y3d':round(y,2),'tamanho':round(size,2)};out['forma']=data.get('form')
    return out


NORMAL=(('o modo Astral',lambda s:s['modo']=='painel'),('a janela',lambda s:s['janela'] not in ('escondida','minimizada')),('o repouso',lambda s:not s['repouso']),('a exploração',lambda s:s['ambiente'] in ('normal','assistant')),
    ('o Protocolo Ultron',lambda s:not s['ultron']),('a Forja',lambda s:not s['forja']),('as configurações abertas',lambda s:not s['configuracoes']),('a transparência',lambda s:s['opacidade']>=.99),('o tamanho e o lugar do holograma',lambda s:not s['lugar'] and abs(s.get('holograma',{}).get('tamanho',1)-1)<.12 and abs(s.get('holograma',{}).get('x3d',0))<.35),('o cartão aberto',lambda s:not s['cartao']))


def fora_do_normal(state):return [name for name,ok in NORMAL if not ok(state)]


def esperar(player,test,seconds=5,stage=True):
    """Le ate o teste passar ou o tempo acabar; devolve (passou, estado)."""
    until=time.monotonic()+seconds;state={}
    while True:
        try:state=ler(player,stage)
        except ValueError:pass
        if state and test(state):return True,state
        if time.monotonic()>until:return False,state
        time.sleep(.2)


def curto(state):
    """O estado em poucas palavras, para o modelo repetir sem inventar."""
    holo=state.get('holograma',{});size=holo.get('tamanho');out={'modo':state.get('modo'),'janela':state.get('janela'),**({'holograma':f'{size*100:.0f}% do tamanho'} if size else {})}
    if state.get('astral_lugar'):out['no_astral']=state['astral_lugar']
    for key in ('repouso','ultron','forja','configuracoes','conversa'):
        if state.get(key):out[key]=True
    if state.get('ambiente') not in ('normal','assistant',None):out['ambiente']=state.get('planeta') or state['ambiente']
    if state.get('cartao'):out['cartao_aberto']=state['cartao']
    if state.get('na_tela'):out['na_tela']=state['na_tela']
    if state.get('opacidade',1)<.99:out['transparencia']=f"{(1-state['opacidade'])*100:.0f}%"
    return out
