"""Ele nao para na primeira porta fechada.

Quando uma ferramenta falha, este modulo descobre o motivo olhando o computador, arruma por tras o que
da para arrumar sem risco (abrir o programa, esperar a internet, reabrir a pagina, achar o arquivo que
mudou de lugar, rolar ate o botao) e faz de novo. A conversa recebe o resultado pronto, com o que foi
resolvido, ou o motivo verdadeiro e o proximo passo que falta. Nunca repete envio, compra, exclusao nem
nada que possa ter acontecido pela metade.
"""
from dataclasses import dataclass,field
import json
import os
from pathlib import Path
import re
import time
from core.poder import plain

WINDOWS=os.name=='nt'
LIMITE=2
# Ferramentas em que repetir nao faz estrago, e as acoes de cada uma (None: todas).
LIVRES={'musica':None,'olhar':None,'marcar':None,'exame':None,'consulta':None,'painel':None,'web_search':None,'weather_report':None,'news_briefing':None,'recall_memory':None,'system_monitor':None,'system_knowledge':None,
    'navegar':('abrir','ler','rolar','descer','subir','mostrar','voltar'),'arquivos':('listar','procurar','ler','tamanho'),'programas':('abrir','listar','maximizar','minimizar','restaurar','trazer_para_frente','mover_janela'),
    'mensagens':('verificar','ler','ouvir','conversas','procurar'),'agenda':('ver','livre','procurar'),'servicos':('listar','ler','ver','buscar','procurar'),'habilidade':('listar','ver')}
# Aqui nada chegou a acontecer: a ferramenta parou antes de agir.
ANTES=re.compile(r'^(?:nao achei|nao ha janela|esse numero|nao ha item|nenhuma pagina|a janela (?:desse item|mudou)|o navegador (?:do jarvis )?nao (?:iniciou|abriu)|esta funcao usa um componente)')
REDE=re.compile(r'\b(?:internet|conexao|conectar|offline|rede|getaddrinfo|dns|name not resolved|internet disconnected|connection|timed? ?out|timeout|demorou|nao abriu|unreachable|ssl|network)\b')


@dataclass
class Caso:
    nome:str;args:dict;resultado:dict;dito:str='';feitos:list=field(default_factory=list);vistos:set=field(default_factory=set)
    @property
    def erro(self):return str(self.resultado.get('error') or self.resultado.get('nota') or '')
    @property
    def cru(self):return plain(self.erro)
    @property
    def acao(self):return plain(self.args.get('acao') or self.args.get('action')).replace(' ','_')


@dataclass
class Achado:
    """O motivo em linguagem de gente; `agir` arruma e devolve True, novos argumentos ou None."""
    chave:str;motivo:str;agir:object=None;resolvi:str='';proximo:str=''


# -- olhar o computador --------------------------------------------------------------------------
def online(seconds=1.6):
    """Alguma saida para a internet responde agora?"""
    import socket
    import threading
    done=threading.Event()
    def knock(address):
        try:socket.create_connection(address,seconds).close();done.set()
        except OSError:pass
    for address in (('1.1.1.1',443),('8.8.8.8',443),('208.67.222.222',443)):threading.Thread(target=knock,args=(address,),daemon=True).start()
    return done.wait(seconds+.2)


def esperar(check,seconds,pause=.4):
    until=time.monotonic()+seconds
    while True:
        try:
            if value:=check():return value
        except Exception as error:print('[Resolver]',type(error).__name__)
        if time.monotonic()>=until:return None
        time.sleep(pause)


def travado():
    """A tela de permissao do Windows ou a de bloqueio esta na frente: nenhum programa clica nela."""
    if not WINDOWS:return False
    import ctypes
    user=ctypes.windll.user32;user.OpenInputDesktop.restype=ctypes.c_void_p;handle=user.OpenInputDesktop(0,False,0x0100)
    if handle:user.CloseDesktop(ctypes.c_void_p(handle));return False
    return True


def quem_usa(path):
    """Os programas que estao com este arquivo aberto, pelo proprio Windows."""
    if not WINDOWS:return []
    import ctypes
    from ctypes import wintypes
    class Unico(ctypes.Structure):_fields_=[('pid',wintypes.DWORD),('inicio',wintypes.FILETIME)]
    class Processo(ctypes.Structure):_fields_=[('unico',Unico),('nome',wintypes.WCHAR*256),('servico',wintypes.WCHAR*64),('tipo',ctypes.c_int),('estado',wintypes.ULONG),('sessao',wintypes.DWORD),('reinicia',wintypes.BOOL)]
    try:lib=ctypes.WinDLL('rstrtmgr')
    except OSError:return []
    session=wintypes.DWORD();key=ctypes.create_unicode_buffer(33)
    if lib.RmStartSession(ctypes.byref(session),0,key):return []
    try:
        files=(wintypes.LPCWSTR*1)(str(path))
        if lib.RmRegisterResources(session,1,files,0,None,0,None):return []
        need,count,reason=wintypes.UINT(),wintypes.UINT(12),wintypes.DWORD();rows=(Processo*12)()
        if lib.RmGetList(session,ctypes.byref(need),ctypes.byref(count),rows,ctypes.byref(reason)):return []
        return list(dict.fromkeys(rows[n].nome for n in range(count.value) if rows[n].unico.pid!=os.getpid()))
    finally:lib.RmEndSession(session)


def abrir_por_tras(name):
    """Abre o programa sem tomar a tela e espera a janela dele existir."""
    from core import pc
    before={item['handle'] for item in pc._windows()};was=before and pc._windows()[0]['handle']
    try:opened=pc._open(name)
    except (ValueError,OSError):return None
    window=esperar(lambda:next(iter(pc._match_windows(name)),None) or next(iter(pc.minimizadas(name)),None),12)
    if was and window and WINDOWS:
        try:
            from core.maos import front
            front(was)
        except Exception:pass
    return opened.get('aberto') if window else None


def _programa_citado(text):
    """O programa que a frase cita e que este computador conhece."""
    from core import pc
    low=f' {plain(text)} '
    return next((name for name in sorted(pc.PROCESSES,key=len,reverse=True) if f' {name} ' in low and name not in ('terminal','opera','explorador de arquivos')),None)


# -- os motivos, do mais certo para o mais geral ------------------------------------------------------
def _componente(c):
    if 'ainda esta sendo preparado' not in c.cru and c.resultado.get('error_code')!='component_preparing':return None
    from core import componentes
    return Achado('componente','Uma parte do Jarvis que esta função usa ainda estava terminando de baixar.',lambda:bool(esperar(componentes.complete,25,1.)),'esperei a parte que faltava terminar de baixar','Diga que essa parte ainda está baixando e faça assim que a pessoa pedir de novo.')


def _internet(c):
    if not REDE.search(c.cru) or c.nome in ('arquivos','programas','agir','tela','eu') or online():return None
    return Achado('internet','A internet deste computador caiu.',lambda:bool(esperar(online,16,1.5)),'a internet tinha caído; esperei voltar','Diga que a internet caiu. Não é defeito da ferramenta: é só pedir de novo quando voltar.')


def _travado(c):
    if c.nome not in ('agir','olhar','marcar','musica') or not travado():return None
    return Achado('travado','O Windows está mostrando a tela de permissão ou a de bloqueio, e nenhum programa consegue mexer nela.',lambda:bool(esperar(lambda:not travado(),12,.5)),'esperei a tela de permissão do Windows fechar','Peça para a pessoa responder a janela do Windows; depois continue sozinho.')


def _navegador(c):
    if c.nome not in ('navegar','musica','mensagens','painel','servicos') or not re.search(r'navegador (?:do jarvis )?nao (?:iniciou|concluiu|abriu)|target .*closed|context .*closed|browser .*closed',c.cru):return None
    def arrumar():
        from core.navegador import navegador
        try:navegador().fechar()
        except ValueError:pass
        navegador()._forget();return True
    return Achado('navegador','O navegador do Jarvis tinha travado.',arrumar,'reiniciei o navegador do Jarvis')


def _pagina(c):
    if c.nome!='navegar' or 'nenhuma pagina' not in c.cru:return None
    from core.navegador import navegador
    last=getattr(navegador(),'ultima','')
    return Achado('pagina','A página tinha sido fechada por falta de uso.',(lambda:bool(navegador().abrir(last).get('ok'))) if last else None,'reabri a página','Abra o site primeiro com navegar abrir.')


def _numero_velho(c):
    if c.nome not in ('agir','navegar') or not re.search(r'esse numero|nao ha item|a janela (?:desse item|mudou)',c.cru):return None
    field='alvo' if c.nome=='agir' else 'item';number=str(c.args.get(field) or '').lstrip('#')
    def arrumar():
        if not number.isdigit() or c.nome!='agir':return None
        from core import olhos
        scene=olhos.last();name=next((item.name for item in scene.elements if item.number==int(number)),'') if scene else ''
        return {**c.args,field:name} if name else None
    return Achado('tela_mudou','A tela mudou depois que eu olhei.',arrumar,'olhei de novo e achei pelo nome','Olhe de novo e use o número novo.')


def _janela_fechada(c):
    """Pediram para mexer em um programa que nem esta aberto."""
    from core import pc
    wanted=re.search(r'há janela de "([^"]+)"',c.erro)
    if c.nome=='programas' and wanted and c.acao in ('maximizar','restaurar','trazer_para_frente','mover_janela'):name=str(c.args.get('nome') or wanted[1])
    elif c.nome in ('agir','olhar','marcar') and c.cru.startswith('nao achei'):
        name=_programa_citado(f"{c.args.get('alvo') or ''} {c.args.get('para') or ''} {c.dito}")
        if not name or pc._match_windows(name):return None
    else:return None
    title=name[:1].upper()+name[1:]
    return Achado('fechado:'+plain(name),f'O {title} não estava aberto.',lambda:bool(abrir_na_frente(name)),f'o {title} estava fechado; abri e continuei',f'{title} não abriu. Veja com programas se está instalado e ofereça instalar.')


def abrir_na_frente(name):
    """Para clicar nele a janela precisa aparecer: abre, ou traz de volta se estava minimizada."""
    from core import pc
    for item in pc.minimizadas(name)[:1]:
        import ctypes
        ctypes.windll.user32.ShowWindow(item['handle'],9);time.sleep(.5);return True
    try:pc._open(name)
    except (ValueError,OSError):return None
    window=esperar(lambda:next(iter(pc._match_windows(name)),None),14)
    if window:time.sleep(1.2)
    return window


def _fora_da_vista(c):
    """O botao existe, mas esta mais abaixo ou a tela ainda esta carregando."""
    if not (c.nome in ('agir','navegar') and re.search(r'^nao achei .* na (?:tela|pagina)',c.cru)) or c.acao in ('esperar','tecla','rolar'):return None
    step=sum(1 for key in c.vistos if key.startswith('vista'))
    def arrumar():
        if c.nome=='navegar':
            from core.navegador import navegador
            navegador().rolar(True);return True
        if not step:time.sleep(1.3);return True
        from core.maos import comando
        return bool(comando({'acao':'rolar','texto':'baixo 6'}).get('ok'))
    return Achado(f'vista{step}','O item não estava à vista.',arrumar,'esperei a tela carregar' if c.nome=='agir' and not step else 'rolei até achar','Olhe a tela com olhar e diga o que há de mais parecido com o que a pessoa pediu.')


def _arquivo(c):
    if c.nome!='arquivos' or not re.search(r'^nao achei',c.cru):return None
    from core import pc
    said=str(c.args.get('caminho') or c.args.get('nome') or '');name=re.split(r'[\\/]',said.strip('\\/ "'))[-1]
    if not name:return None
    found=[path for path in pc._search(name,seconds=5,limit=12)['achados']];low=plain(Path(name).stem);same=[path for path in found if plain(Path(path).stem)==low or plain(Path(path).name)==plain(name)]
    if len(same)==1 and c.acao in LIVRES['arquivos']+('copiar','compactar'):
        where=str(Path(same[0]).parent);return Achado('arquivo',f'"{name}" não estava onde se esperava.',lambda:{**c.args,'caminho':same[0]},f'"{Path(same[0]).name}" estava em {where}')
    if same or found:return Achado('arquivo',f'"{name}" não está nesse lugar.',None,'','Achei: '+'; '.join((same or found)[:4])+'. Confirme qual é antes de mexer.')
    return Achado('arquivo',f'Não existe nada chamado "{name}" nas suas pastas.',None,'','Diga isso e pergunte outro nome, ou onde costuma ficar.')


def _em_uso(c):
    if not re.search(r'winerror 32|sendo usado|being used|outro processo',c.cru):return None
    from core import pc
    path=re.search(r"'([^']{3,260})'",c.erro);target=path[1].replace('\\\\','\\') if path else str(c.args.get('caminho') or '')
    try:who=quem_usa(pc.place(target) if target else '')
    except (OSError,ValueError):who=[]
    return Achado('em_uso','O arquivo está aberto em '+(' e '.join(who[:3]) if who else 'outro programa')+'.',None,'','Pergunte se pode fechar '+(who[0] if who else 'esse programa')+' e, com o sim, feche e repita.')


def _negado(c):
    if not re.search(r'negou o acesso|acesso negado|access is denied|winerror 5\b',c.cru):return None
    path=str(c.args.get('caminho') or '')
    def arrumar():
        # So leitura e a causa mais comum, e tirar isso nao perde nada.
        from core import pc
        import stat
        try:target=pc.existing(path)
        except (ValueError,OSError):return None
        mode=target.stat().st_mode
        if mode&stat.S_IWRITE:return None
        target.chmod(mode|stat.S_IWRITE);return True
    return Achado('negado','O Windows protege esse item.',arrumar if path and c.nome=='arquivos' else None,'o arquivo estava marcado como somente leitura; liberei','Use comando com admin=true para fazer a mesma coisa; se for do próprio Windows, avise a pessoa antes.')


def _instalar(c):
    if c.nome!='programas' or c.acao!='abrir' or 'entre os programas' not in c.cru:return None
    from core import pc
    name=str(c.args.get('nome') or '');package=pc.WINGET.get(plain(name))
    if not package and WINDOWS:
        try:package=(pc._find_package(name) or ('',))[0]
        except Exception:package=''
    return Achado('ausente',f'{name} não está instalado neste computador.',None,'',f'Ofereça instalar agora: programas instalar {name}.' if package else 'Diga que não está instalado. Se for um serviço, ofereça abrir pelo site.')


def _ocupado(c):
    if not (re.search(r'\b(?:429|500|502|503|504)\b|temporar|sobrecarreg|ocupado|tente de novo|demorou|timed? ?out|timeout|connection (?:reset|aborted)',c.cru)):return None
    return Achado('ocupado','O serviço demorou a responder.',lambda:time.sleep(2.2) or True,'o serviço engasgou; esperei um pouco e deu','Diga que o serviço está fora do ar agora e ofereça tentar mais tarde.')


MOTIVOS=(_componente,_travado,_internet,_navegador,_pagina,_numero_velho,_janela_fechada,_fora_da_vista,_arquivo,_em_uso,_negado,_instalar,_ocupado)


# -- a conversa -----------------------------------------------------------------------------------------
def ler(result):
    """O retorno da ferramenta como dicionario, venha como texto ou pronto."""
    if isinstance(result,str):
        try:result=json.loads(result)
        except ValueError:return None
    return result if isinstance(result,dict) else None


def falhou(result):
    """Falha de verdade: nem pergunta, nem cancelamento, nem coisa que talvez tenha acontecido."""
    return isinstance(result,dict) and result.get('ok') is False and not any(result.get(key) for key in ('precisa_confirmar','cancelled','uncertain','em_andamento','retry_blocked','nao_ligado','pending_confirmation','motivo'))


def pode_repetir(c):
    if c.resultado.get('execution_started') is True:return False
    if c.nome in LIVRES and (LIVRES[c.nome] is None or c.acao in LIVRES[c.nome]):return True
    return bool(ANTES.match(c.cru)) and c.nome in ('agir','navegar','arquivos','programas','tela') or c.nome=='arquivos' and bool(re.search(r'negou o acesso',c.cru))


def diagnosticar(c):
    for look in MOTIVOS:
        try:found=look(c)
        except Exception as error:
            print('[Resolver]',look.__name__,type(error).__name__);continue
        if found and found.chave not in c.vistos:return found
    return None


def resolver(nome,args,resultado,tentar,dito='',parar=lambda:False,limite=LIMITE):
    """Descobre, arruma e repete. Devolve o resultado final; a primeira falha volta com o motivo junto."""
    first=ler(resultado)
    if not falhou(first):return None
    case=Caso(nome,dict(args or {}),first,dito);last=None;tried=[]
    for _ in range(limite+1):
        found=diagnosticar(case)
        if found is None:break
        last=found;case.vistos.add(found.chave)
        if found.agir is None or not pode_repetir(case) or len(tried)>=limite or parar():break
        print('[Resolver]',nome,found.chave)
        try:fixed=found.agir()
        except Exception as error:print('[Resolver] arrumar:',type(error).__name__);fixed=None
        if not fixed or parar():
            if fixed is None or fixed is False:tried.append(found.motivo)
            # Sem isto nada mais adianta: e este o motivo que a pessoa precisa ouvir.
            if found.chave in ('internet','travado','componente'):break
            continue
        if isinstance(fixed,dict):case.args=fixed
        case.feitos.append(found.resolvi);tried.append(found.resolvi);again=ler(tentar(nome,case.args))
        if again is None:break
        if not falhou(again):
            if again.get('ok') is not False:
                from core import erros
                erros.anotar('Resolvido sozinho',found.motivo+' '+'; '.join(item for item in case.feitos if item))
            return {**again,**({'resolvi':'; '.join(item for item in case.feitos if item)} if again.get('ok') is not False else {})}
        case.resultado=again
    out=dict(case.resultado)
    if last:out['motivo']=last.motivo
    if tried:out['ja_tentei']=tried[:3]
    out['proximo_passo']=(last.proximo if last and last.proximo else '') or 'Descubra a causa com olhar, exame ou comando, arrume e tente por outro caminho antes de responder.'
    return out
