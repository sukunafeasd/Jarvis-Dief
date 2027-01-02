"""Avisa quando chega mensagem: um numero no holograma e um cartao que sai sozinho.

Nao abre conversa, nao marca nada como lido e so olha o que ja esta ligado. O WhatsApp da
pessoa fica pronto de fundo, se houver memoria sobrando.
"""
import time
from core import caixa as correio

_visto={'email':None,'painel':None,'zap':None};_conta={'email':0,'painel':0,'zap':0};_zap={'at':0.};_web={'at':0.}


def modo():
    """'tela' (padrao), 'voz' ou 'nao'."""
    from memory.config_manager import load_api_keys
    value=load_api_keys().get('avisos_mensagens','tela');return value if value in ('tela','voz','nao') else 'tela'


def mudar(value):
    from core.eu import _config
    if value not in ('tela','voz','nao'):raise ValueError('Avisos: tela, voz ou não.')
    _config(avisos_mensagens=value);return value


def _email():
    if 'google' in (correio.dados() or {}):
        # Pelo Google com um clique: um navegador invisivel por vez, e so de vez em quando.
        from core.navegador import navegador
        if _web['at'] and time.monotonic()-_web['at']<900:return None
        _web['at']=time.monotonic();browser=navegador();closed=browser.context is None
        try:rows=correio.listar('',6)
        finally:
            if closed and browser.livre():browser.fechar()
    else:rows=correio.listar('',6)
    return rows['total'],[{'chave':row['id'],'fonte':'email','de':row['de'],'texto':row['assunto']} for row in rows['mensagens'] if not row['automatico']]


def _painel():
    from core import painel_vivo
    rows=[row for row in painel_vivo.conversas(20) if row['novas']];return sum(row['novas'] for row in rows),[{'chave':row['id']+row['ordem'],'fonte':'painel','de':row['nome'],'texto':row['ultima']} for row in rows if not row['minha']]


def aquecer():
    """WhatsApp ligado fica pronto de fundo: o primeiro pedido responde na hora e a mensagem avisa sozinha."""
    from core import conexoes,zap
    from core.whatsapp_web import PROFILE
    from memory.config_manager import get_plugin_enabled
    if zap.transport.context is not None or not PROFILE.exists() or not get_plugin_enabled('whatsapp_web') or (conexoes._ler().get('whatsapp') or {}).get('ok') is False:return False
    import psutil
    if psutil.virtual_memory().available<2_500_000_000:return False      # computador apertado: so quando pedirem
    try:zap.transport.dentro('estado',seconds=20);return True
    except ValueError as error:print('[Vigia] zap:',str(error)[:80]);return False


def _whats():
    from core import zap
    if zap.transport.context is None or zap.transport.background is not True:return None
    # O proprio WhatsApp avisa o que chegou; a contagem completa so de vez em quando.
    news=[row for row in zap.novidades() or [] if not row.get('silenciada')]
    if not news and _zap['at'] and time.monotonic()-_zap['at']<240:return None
    _zap['at']=time.monotonic();rows=zap.conversas(20,True)
    return rows['novas'],[{'chave':row['id']+str(row['quando'])+row['previa'],'fonte':'zap','de':row['nome'],'texto':row['previa']} for row in rows['conversas'] if not row.get('silenciada')]


def olhar():
    """(total nao lido, o que chegou desde a ultima vez). Na primeira vez so aprende o que ja estava la."""
    from core.conta_painel import account
    fresh=[]
    for key,ready,work in (('email',lambda:bool(correio.dados()),_email),('painel',lambda:account().connected,_painel),('zap',lambda:True,_whats)):
        try:
            if not ready():_conta[key]=0;_visto[key]=None;continue
            found=work()
        except Exception as error:print('[Vigia]',key,type(error).__name__);continue
        if found is None:continue
        _conta[key],rows=found;now={row['chave'] for row in rows}
        if _visto[key] is not None:fresh+=[row for row in rows if row['chave'] not in _visto[key]]
        _visto[key]=(_visto[key] or set())|now
    return sum(_conta.values()),fresh


def mostrar(player,total,fresh):
    """Numero no Astral; no painel, so o cartao do que acabou de chegar."""
    from core import tela
    window=player._win
    def badge():
        control=getattr(window,'_spectro_controller',None);view=getattr(getattr(control,'window',None),'view',None)
        if getattr(control,'active',False) and hasattr(view,'run'):view.run(f'palco.emblema({int(total)})')
    try:player.on_gui(badge,3)
    except ValueError:pass
    if fresh and not tela.tem('mensagens'):
        rows=[{'id':f"aviso-{n}",'fonte':row['fonte'],'de':row['de'],'texto':row['texto'][:160],'assunto':'','quando':'agora','novas':0,'estado':'nova','rascunho':'','n':0} for n,row in enumerate(fresh[:3])]
        tela.passageira('mensagens',{'itens':rows,'foco':None,'novas':total},player,'Chegou agora' ,9,id='aviso',tamanho='pequeno')
