"""O Jarvis no controle dele mesmo: tamanho, lugar, modo, telas, tema e estado.

Vale igual dentro do painel e no Astral. Nada aqui espera a interface por muito tempo: o
que demora termina sozinho e a resposta diz isso.
"""
import json
import re
import time
from core import estado_real,presenca
from core.poder import plain

PAGINAS={'configuracoes':'profile','configuracao':'profile','config':'profile','ajustes':'profile','opcoes':'profile','perfil':'profile','conta':'account','tema':'account','temas':'account','loja':'account','aparencia':'appearance','voz':'appearance','visual':'appearance','qualidade':'appearance','conexoes':'connections','contas':'connections','integracoes':'connections','habilidades':'skills','habilidade':'skills','skills':'skills','plugins':'connections','ferramentas':'connections','fino':'tuning','ajuste':'tuning','ia':'ai','inteligencia':'ai','modelo':'ai','chave':'ai','memoria':'ai','lembrancas':'ai','atividade':'activity','historico':'activity','registros':'activity','sistema':'system','atualizacao':'system','atualizacoes':'system','permissoes':'system','versao':'system'}
CANTOS={'esquerda':(.22,None),'direita':(.78,None),'centro':(.5,.5),'meio':(.5,.5),'cima':(None,.26),'topo':(None,.26),'alto':(None,.26),'baixo':(None,.72),'embaixo':(None,.72),'esquerdo':(.22,None),'direito':(.78,None),'superior':(None,.26),'inferior':(None,.72),'left':(.22,None),'right':(.78,None),'top':(None,.26),'bottom':(None,.72)}


def pagina(said):
    """Chave da pagina de configuracoes citada, ou None."""
    words=plain(said).split()
    best=next((PAGINAS[word] for word in reversed(words) if word in PAGINAS and word not in ('configuracoes','configuracao','config','ajustes','opcoes')),None)
    if best or (best:=next((PAGINAS[word] for word in words if word in PAGINAS),None)):return best
    # 'conecsoes', 'abilidades': o nome mais parecido.
    from core.parecido import melhor
    near=melhor(said,{name:(name,) for name in PAGINAS},.78,0);return PAGINAS.get(near) if near else None


_NORMAL=re.compile(r'^(?:(?:por favor|pode|agora|entao|jarvis|ei|quero que voce|quero que vc|quero|da pra) )*(?:(?:volta|volte|voltar|fica|fique|ficar|deixa|deixe|entra|entre|entrar|vai|va|retorna|retorne|ativa|ative|ativar|coloca|coloque|sai pro|muda|mude) )(?:(?:tudo|voce|vc|a tela|o painel|ja) )*(?:(?:ao|para o|para|pro|pra|no|em|o|a|de|como|seu|teu) )*(?:(?:modo|estado|jeito|visual) )?(?:normal|padrao|como (?:tava|estava) antes)(?: (?:de novo|agora|por favor|jarvis|ai|tudo|mesmo|de verdade))*$|^modo normal(?: (?:agora|por favor|jarvis))*$')


def pede_normal(text):
    """'Volta ao normal' dito de qualquer jeito, sem confundir com 'tamanho normal'."""
    return bool(_NORMAL.match(plain(text)))


def fator(said,now=1.):
    """'menor', 'muito menor', '60%', 'normal' para o novo tamanho relativo."""
    text=plain(said)
    if match:=re.search(r'(\d{1,3})\s*(?:%|por cento)?',str(said)):return max(.18,min(1.8,int(match[1])/100))
    if any(word in text for word in ('normal','padrao','original')):return 1.
    if any(word in text for word in ('maximo','gigante','enorme','bem grande')):return 1.55
    if any(word in text for word in ('minimo','minusculo','pequenininho','bem pequeno')):return .3
    step=1.8 if any(word in text for word in ('muito','bem','bastante')) else 1.12 if 'pouco' in text else 1.35
    if any(word in text for word in ('menor','diminu','pequen','encolh','reduz')):return max(.18,now/step)
    if any(word in text for word in ('maior','aument','grande','cresc')):return min(1.8,now*step)
    raise ValueError('Diga menor, maior, normal ou uma porcentagem.')


def _place(win):
    if getattr(win,'_eu_lugar',None) is None:win._eu_lugar={}
    return win._eu_lugar


def _apply(win):
    place={key:value for key,value in _place(win).items() if value is not None};win._stage_run(f'palco.place({json.dumps(place) if place else "null"})')


def tamanho(player,said):
    win=player._win
    if re.search(r'janela|painel',plain(said)):
        def work():
            if win.isFullScreen():win._toggle_fullscreen(win)
            area=win.screen().availableGeometry();k=.62 if re.search('men|peq|dimin',plain(said)) else .9;win.resize(round(area.width()*k),round(area.height()*k));win.move(area.center()-win.rect().center())
        player.on_gui(work);return {'ok':True,'feito':'Janela do painel redimensionada.'}
    if presenca.astral(player):
        now=presenca.spectro(player).window.destination_rect().width()/320;wanted=max(140/320,min(2.,fator(said,now)));result=_spectro(player,'reset') if 'normal' in plain(said) else _spectro(player,'scale',size=round(320*wanted))
        if not result['ok']:return result
        wanted=1. if 'normal' in plain(said) else wanted;return _confere(player,lambda s:abs(s.get('holograma',{}).get('tamanho',0)-wanted)<.06,'O tamanho não mudou.',stage=False)
    value=fator(said,_place(win).get('s') or 1.)
    def work():_place(win)['s']=None if abs(value-1)<.02 else round(value,3);_apply(win)
    before=estado_real.cena(player).get('anchor');player.on_gui(work)
    if before is None:return {'ok':True,'conferido':False,'nota':'A cena 3D não está ativa; a mudança aparece quando ela voltar.'}
    return _confere(player,lambda s:(s['lugar'].get('s') or 1.)==(1. if abs(value-1)<.02 else round(value,3)) and abs(s.get('holograma',{}).get('tamanho',0)-before[2])>.02 or abs(s.get('holograma',{}).get('tamanho',0)-value)<.06,'O holograma não mudou de tamanho.')


def _spectro(player,operation,**settings):
    result=player.control_interface('spectro',operation,json.dumps(settings))
    return {'ok':bool(result.get('ok')),**({} if result.get('ok') else {'error':result.get('error')})}


def _acomodar(player,text):
    """No Astral: encostar na beirada, sentar em uma janela ou voltar a flutuar livre."""
    if not presenca.astral(player):presenca.enter(player)
    vida=presenca.spectro(player).vida;check=lambda modo,error:_confere(player,lambda s:s.get('astral_lugar','').startswith(modo),error,stage=False)
    if re.search(r'\b(?:solta|livre|desgrud)',text):player.on_gui(vida.soltar);return check('flutuando','Não consegui me soltar.')
    if re.search(r'\b(?:grud|segu|senta|em cima d|acompanh)',text):
        from core import pc
        name=re.sub(r'.*\b(?:em cima d[oae]s?|n[oa]s?|[oa]s?|d[oa]s?)\s+','',text).strip();rows=pc._match_windows(name) if name and name not in ('janela','essa janela','esta janela','aqui') else []
        if not rows:
            rows=[row for row in pc._windows() if 'dief jarvis' not in plain(row['title'])][:1] if not name or 'janela' in name or name=='aqui' else []
        if not rows:raise ValueError('Não achei essa janela aberta.')
        if not player.on_gui(lambda:vida.seguir(rows[0]['handle'])):raise ValueError('Essa janela está minimizada.')
        return check('preso','Não consegui acompanhar essa janela.')
    side='esquerda' if 'esquerd' in text else 'direita' if 'direit' in text else ''
    if not player.on_gui(lambda:vida.beirada(side)):raise ValueError('Aqui não há uma beirada livre: há monitores dos dois lados.')
    return check('encostado','Não encostei na beirada.')


def mover(player,said):
    text=plain(said);win=player._win
    if 'monitor' in text or 'outra tela' in text:
        if presenca.astral(player):return _spectro(player,'position',anchor='next_monitor')
        def jump():
            from PyQt6.QtGui import QGuiApplication
            screens=QGuiApplication.screens()
            if len(screens)<2:raise ValueError('Só há um monitor ligado.')
            target=screens[(screens.index(win.screen())+1)%len(screens)];full=win.isFullScreen()
            if full:win.showNormal()
            win.setGeometry(target.availableGeometry())
            if full:win.showFullScreen()
        player.on_gui(jump);return {'ok':True}
    if any(word in text for word in ('beirada','lateral','encost','borda','espia')) or re.search(r'\b(?:grud|segu|senta|em cima d|acompanh|solta|flutua livre)',text):return _acomodar(player,text)
    x=next((spot[0] for word,spot in CANTOS.items() if word in text.split() and spot[0] is not None),None);y=next((spot[1] for word,spot in CANTOS.items() if word in text.split() and spot[1] is not None),None);corner='canto' in text or x not in (None,.5) and y not in (None,.5)
    if corner and x is None and y is None:x,y=.86,.76
    if x is None and y is None:raise ValueError('Diga esquerda, direita, centro, cima, baixo, um canto ou outro monitor.')
    if presenca.astral(player):
        moves=([] if x is None else ['left' if x<.5 else 'right' if x>.5 else 'center'])+([] if y in (None,.5) else ['top' if y<.5 else 'bottom']);out={'ok':True}
        for anchor in moves:out=_spectro(player,'position',anchor=anchor)
        if not out['ok']:return out
        return _confere(player,lambda s:(x is None or (s['holograma']['x']<.45 if x<.5 else s['holograma']['x']>.55 if x>.5 else True)) and (y in (None,.5) or (s['holograma']['y']<.5 if y<.5 else s['holograma']['y']>.5)),'Não fui para o lugar pedido.',stage=False)
    def work():
        place=_place(win)
        if x==.5 and y==.5 and not corner:place.pop('x',None);place.pop('y',None)
        else:
            place['x'],place['y']=(.13 if x<.5 else .87 if x>.5 else .5) if corner and x is not None else x if x is not None else .87 if corner else .5,(.2 if y<.5 else .78) if corner and y not in (None,.5) else y if y is not None else .78 if corner else .5
            if corner and not place.get('s'):place['s']=.42
        _apply(win)
    player.on_gui(work)
    def arrived(s):
        h=s.get('holograma',{});dx,dy=h.get('x3d',0),h.get('y3d',0);return (x is None or (dx<-.3 if x<.5 else dx>.3 if x>.5 else True)) and (y in (None,.5) or (dy>.2 if y<.5 else dy<-.2))
    return _confere(player,arrived,'O holograma não foi para o lugar pedido.')


def _ultron_off(player):
    """Encerra o protocolo pelo mesmo caminho da voz, com o turno registrado."""
    phrase='desativar protocolo ultron';player.record_ultron_user(phrase);context=player.ultron_user_context();runtime=player.ultron_runtime();result=runtime.command(phrase,phrase,user_turn=context['serial']);player.present_ultron(runtime.snapshot(),result)


def _forge_off(player):
    import threading
    packet={'action':'exit','done':threading.Event()};player._win._forge_sig.emit(packet);packet['done'].wait(13)


def normal(player):
    """Volta tudo ao padrao e so diz que voltou depois de conferir, item por item."""
    from core import tela
    before=estado_real.ler(player);win=player._win
    if before['modo']=='astral':player.control_interface('spectro','exit','{}')
    if before['forja']:_forge_off(player)
    if before['ultron']:
        try:_ultron_off(player)
        except (ValueError,OSError,KeyError,TypeError):pass
    player.control_interface('rest','off');player.control_interface('environment','normal')
    def work():
        hub=getattr(win,'_settings_hub',None)
        if hub and hub.isVisible():hub.close()
        if win._terminal.isVisible():win._terminal.close_panel()
        if win.isMinimized() or not win.isVisible() or not win.isFullScreen():win.showFullScreen()
        win.setWindowOpacity(1.);win.raise_();win.activateWindow();_place(win).clear();_apply(win)
    player.on_gui(work,8);player.control_interface('close','');shown=tela.itens()
    if shown:tela.comando({'acao':'limpar'},player)
    ok,state=estado_real.esperar(player,lambda now:not estado_real.fora_do_normal(now),7);missing=estado_real.fora_do_normal(state) if state else ['tudo: a interface não respondeu']
    out={'ok':ok,'conferido':True,'agora':estado_real.curto(state)}
    run=getattr(win,'_stage_run',None)
    if ok and callable(run):player.on_gui(lambda:run('palco.pulse(1)'))
    if shown:out['tirei_da_tela']=f'{len(shown)} itens; "volta o que estava na tela" traz de novo'
    if not ok:out['error']='Ainda não voltou: '+', '.join(missing)+'. Diga exatamente isso; não diga que está normal.'
    return out


def modo(player,said):
    text=plain(said)
    from core import exploracao
    state=player._win._environment;target=exploracao.destino(said,state.override=='exploration',state.planet)
    if target:return exploracao.ir(player,target)
    if any(word in text for word in ('normal','padrao','tudo','comeco','inicio')) or text in ('','voltar','volta'):return normal(player)
    if any(word in text for word in ('astral','espectro','flutu','fora')):presenca.enter(player);return _confere(player,lambda s:s['modo']=='astral','Não consegui entrar no modo Astral.',6)
    if any(word in text for word in ('painel','base','janela','dentro')):return voltar(player)
    if any(word in text for word in ('descans','repous','dorm','sono')):player.control_interface('rest','on');return _confere(player,lambda s:s['repouso'],'Não entrei em repouso.')
    if 'acord' in text:player.control_interface('rest','off');return _confere(player,lambda s:not s['repouso'],'Continuo em repouso.')
    if 'explora' in text or 'espaco' in text or 'solar' in text:return exploracao.ir(player,exploracao.astro(said) or 'sistema')
    raise ValueError('Modos: normal, painel, astral, descanso, acordar ou exploração.')


def _confere(player,test,error,seconds=4,stage=True,**extra):
    """Espera o efeito aparecer. O que volta e o estado lido, nao o pedido aceito."""
    ok,state=estado_real.esperar(player,test,seconds,stage);return {'ok':ok,'conferido':True,**extra,'agora':estado_real.curto(state),**({} if ok else {'error':error+' Diga isso com clareza; não diga que deu certo.'})}


def voltar(player):
    """Volta ao painel, sem desfazer o resto."""
    if presenca.astral(player):player.control_interface('spectro','exit','{}')
    win=player._win
    def work():
        if win.isMinimized() or not win.isVisible():win.showFullScreen()
        win.setWindowOpacity(1.);win.raise_();win.activateWindow()
    player.on_gui(work);return _confere(player,lambda s:s['modo']=='painel' and s['janela'] not in ('escondida','minimizada'),'A janela do painel não voltou.',6,False)


def abrir(player,said):
    text=plain(said);win=player._win
    if any(word in text for word in ('guia','ajuda','exemplos','sabe fazer','comandos')):
        from core import guia
        return {**guia.mostrar(player),'nota':'O guia está na tela. Diga em uma frase que a pessoa pode pedir em voz normal, sem decorar nada.'}
    if any(word in text for word in ('conversa','chat','terminal','mensagens')):
        if presenca.astral(player):voltar(player)
        result=player.control_interface('open','chat');return {'ok':bool(result.get('ok')),'aberto':'conversa'}
    if any(word in text.split() for word in ('tarefas','agenda','clima','noticias','computador','desempenho')):
        kind={'tarefas':'tasks','agenda':'calendar','clima':'weather','noticias':'news','computador':'system','desempenho':'system'}[next(word for word in ('tarefas','agenda','clima','noticias','computador','desempenho') if word in text.split())];result=player.control_interface('open',kind);return {'ok':bool(result.get('ok')),'aberto':text,**({} if result.get('ok') else {'error':result.get('error')})}
    key=pagina(said) or 'profile'
    if presenca.astral(player):voltar(player)
    from PyQt6.QtCore import QTimer
    # Pede e solta: montar a tela pode levar um instante e ninguem fica esperando.
    player.on_gui(lambda:QTimer.singleShot(0,lambda:win._open_settings_tab(key)),6);until=time.monotonic()+7
    while time.monotonic()<until:
        time.sleep(.12)
        try:shown=player.on_gui(lambda:bool(getattr(win,'_settings_hub',None) and win._settings_hub.isVisible()),3)
        except ValueError:continue
        if shown:
            from core.system_knowledge import SETTINGS_PAGES
            return {'ok':True,'aberto':'Configurações > '+SETTINGS_PAGES[key]['title']}
    return {'ok':True,'aberto':'Configurações','nota':'Pedi para abrir; a tela ainda está carregando. Não repita o pedido.'}


def fechar(player,said):
    text=plain(said);win=player._win;done=[]
    def work():
        hub=getattr(win,'_settings_hub',None)
        if hub and hub.isVisible() and (not text or any(word in text for word in ('config','ajuste','tudo','tela','perfil','conex','aparencia','sistema')) or not any(word in text for word in ('conversa','chat'))):hub.close();done.append('configurações')
        if win._terminal.isVisible() and (not text or any(word in text for word in ('conversa','chat','tudo'))):win._terminal.close_panel();done.append('conversa')
        if win._content_panel.isVisible() and any(word in text for word in ('tudo','cartao','painel','resultado','clima','noticia','agenda','tarefa')):done.append('cartão')
    player.on_gui(work,8)
    if 'cartão' in done:player.control_interface('close','')
    if 'tudo' in text:
        from core import tela
        tela.comando({'acao':'limpar'},player);done.append('itens da tela')
    wants=lambda s:not s['configuracoes'] and not (s['conversa'] and any(word in text for word in ('conversa','chat','tudo'))) and not ('cartão' in done and s['cartao'])
    return _confere(player,wants,'Ainda há algo aberto.',stage=False,fechado=done or 'nada estava aberto')


def tema(player,said):
    from core import themes
    from core.conta_painel import account
    text=plain(re.sub(r'^(?:o |para |pro |pra )?tema (?:do |da |de )?','',str(said),flags=re.I));person=account();options=themes.shared();mine=[item for item in options if person.owns(item['id'])]
    if not text or text in ('outro','proximo','aleatorio','qualquer','surpresa'):
        import random
        others=[item for item in mine if item['id']!=themes.current()['id'].partition('-')[0]]
        if not others:return {'ok':False,'error':'Só há um tema na sua conta. Os outros ficam na loja do Painel.'}
        choice=random.choice(others)
    else:
        from core.pc import best
        found=best(text,[(item['name'],item) for item in options]) or next(((item['name'],item) for item in options if text in plain(item['name']+' '+item['id']+' '+item.get('note',''))),None)
        if not found:return {'ok':False,'error':'Não conheço esse tema.','seus_temas':[item['name'] for item in mine]}
        choice=found[1]
    if not person.owns(choice['id']):return {'ok':False,'error':f'O tema {choice["name"]} ainda não é seu; ele fica na loja do Painel.','seus_temas':[item['name'] for item in mine]}
    if not player.on_gui(lambda:player._win._equip_theme(choice['id']),6):return {'ok':False,'error':'O tema não foi equipado. Confira a conexão com o Painel.'}
    return _confere(player,lambda s:s['tema']==choice['name'],'O tema não mudou.',stage=False,tema=choice['name'])


def transparencia(player,said):
    text=plain(said);match=re.search(r'(\d{1,3})',str(said))
    if presenca.astral(player):
        if match:return _spectro(player,'opacity',value=max(.18,1-int(match[1])/100))
        return _spectro(player,'opacity',delta=.18 if 'menos' in text or 'solid' in text or 'visivel' in text else -.18)
    win=player._win
    def work():
        now=win.windowOpacity();value=1-int(match[1])/100 if match else 1. if any(word in text for word in ('normal','nenhuma','sem')) else now+.2 if any(word in text for word in ('menos','solid','visivel')) else now-.2;win.setWindowOpacity(max(.25,min(1.,value)));return win.windowOpacity()
    return {'ok':True,'transparencia':f'{(1-player.on_gui(work))*100:.0f}%'}


def _config(**values):
    from memory.config_manager import CONFIG_FILE,mutate_config
    mutate_config(lambda config:config.update(values),path=CONFIG_FILE)


def _on(said,name):
    text=plain(said)
    if any(word in text for word in ('deslig','off','tirar','tira','sem','nao','parar','mudo','silenci')):return False
    if any(word in text for word in ('lig','on','ativ','mostrar','coloc','abrir','sim')):return True
    raise ValueError(f'Diga ligar ou desligar {name}.')


def estado(player):
    from core import erros,tela,video
    from core.release_identity import VERSION
    now=estado_real.ler(player);odd=estado_real.fora_do_normal(now);out={'ok':True,'conferido':True,'versao':VERSION,**estado_real.curto(now),'normal':not odd,**({'fora_do_normal':odd} if odd else {}),'tema':now['tema'],'microfone':now['microfone'],'conexao':now['conexao'],'na_tela':[tela.resumo(key,item) for key,item in tela.itens().items()]}
    try:out['video']=video.summary()
    except Exception:pass
    if last:=erros.ultimos(3):out['ultimos_problemas']=last
    return out


def comando(p,player=None):
    p=p or {};action=plain(p.get('acao') or 'estado').replace(' ','_');said=str(p.get('valor') or '')
    try:
        if action=='ajustar':
            from core import ajustes
            return ajustes.por_voz(said)
        if player is None or not callable(getattr(player,'on_gui',None)):raise ValueError('A interface não está disponível.')
        win=player._win
        if action=='tamanho':return tamanho(player,said or 'menor')
        if action=='mover':return mover(player,said)
        if action=='modo':
            # O reflexo ja entendeu o destino; repetir a leitura da frase so abriria margem para erro.
            if p.get('_explora'):
                from core import exploracao
                return exploracao.ir(player,p['_explora'])
            return modo(player,said)
        if action=='curiosidade':
            from core import exploracao
            count=win._curiosidade=getattr(win,'_curiosidade',0)+1;player.on_gui(lambda:win._stage_run("palco.explora?.acao('outra')"));return {'ok':True,**exploracao.contar(said or win._environment.planet,count)}
        if action=='abrir':return abrir(player,said or 'configuracoes')
        if action=='fechar':return fechar(player,said)
        if action=='tema':return tema(player,said)
        if action=='transparencia':return transparencia(player,said or 'mais')
        if action=='normal':return normal(player)
        if action=='voltar':return normal(player) if 'normal' in plain(said) else voltar(player)
        if action=='esconder':
            if presenca.astral(player):return _spectro(player,'minimal')
            player.on_gui(win.showMinimized);return _confere(player,lambda s:s['janela']=='minimizada','A janela não minimizou.',stage=False,nota='Continuo ouvindo. Diga "volta" para eu aparecer.')
        if action=='minimizar':player.on_gui(win.showMinimized);return _confere(player,lambda s:s['janela']=='minimizada','A janela não minimizou.',stage=False)
        if action=='tela_cheia':
            off=re.search(r'sair|desl|nao|normal|tir',plain(said));player.on_gui(lambda:win._toggle_fullscreen(win) if bool(off)==win.isFullScreen() else None);return _confere(player,lambda s:(s['janela']=='tela cheia')!=bool(off),'A tela cheia não mudou.',stage=False)
        if action=='legendas':on=_on(said or 'ligar','as legendas');_config(legendas=on);return {'ok':True,'legendas':'ligadas' if on else 'desligadas'}
        if action=='microfone':on=_on(said,'o microfone');result=player.control_interface('setting','on' if on else 'off','microphone');return {'ok':bool(result.get('ok')),'microfone':'ligado' if on else 'desligado',**({} if on else {'nota':'Para voltar a me ouvir, use o botão do microfone ou digite.'})}
        if action=='estado':return estado(player)
        if action=='erros':
            from core import erros
            rows=erros.ultimos();return {'ok':True,'problemas':rows or 'Nenhum problema registrado nesta sessão.'}
        if action=='encerrar':
            leave=getattr(player,'on_shutdown_request',None)
            if callable(leave):leave();return {'ok':True,'encerrando':True,'nota':'Despeça-se em uma frase curta.'}
            raise ValueError('Feche pela janela.')
        raise ValueError('Ação desconhecida.')
    except (ValueError,OSError) as error:return {'ok':False,'error':str(error)}
