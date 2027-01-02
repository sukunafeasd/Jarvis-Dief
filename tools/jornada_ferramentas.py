"""Chama cada ferramenta local de verdade, com dados ficticios e perfil isolado.

    python tools/jornada_ferramentas.py [arquivo-de-saida.json]

Nao usa contas, microfone, nem altera arquivos fora de uma pasta temporaria.
Confirmacoes de tela sao aceitas pelo roteiro apenas para itens criados por ele.
Ferramentas que dependem de conta sao chamadas sem conta: o esperado e uma
explicacao clara, nunca um sucesso.
"""
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import threading
import time
import traceback
from datetime import datetime,timedelta

SOURCE=Path(__file__).resolve().parents[1];sys.path.insert(0,str(SOURCE));os.chdir(SOURCE)
BASE=Path(tempfile.mkdtemp(prefix='jarvis-jornada-',dir=Path.home()));os.environ['DIEF_JARVIS_DATA_DIR']=str(BASE/'dados')
os.environ.setdefault('PYTHONIOENCODING','utf-8')

ROWS=[]


def main():
    from core import confirm
    from core.action_loader import discover_actions
    from core.plugin_loader import discover_plugins
    from core.application_context import ApplicationContext
    accept={'value':True}
    confirm.bind(lambda title,detail:threading.Timer(.05,lambda:confirm.resolve(accept['value'])).start(),lambda:None)
    actions=discover_actions(SOURCE/'actions',set(),lambda _:None);plugins=discover_plugins(SOURCE/'plugins',set(),lambda _:None)
    memory=ApplicationContext();work=BASE/'trabalho';work.mkdir()

    def call(name,expect,/,**parameters):
        """expect: 'ok', 'recusa' (erro explicado) ou 'conta' (precisa de conexao)."""
        started=time.monotonic();problem=''
        try:
            raw=actions.run(name,parameters,{'player':None,'session_memory':memory}) if actions.has(name) else plugins.run(name,parameters,None,memory)
        except Exception as error:raw='';problem=type(error).__name__+' em '+Path(traceback.extract_tb(error.__traceback__)[-1].filename).name
        try:value=json.loads(raw)
        except (ValueError,TypeError):value=None
        text=str(raw);ok=value.get('ok') if isinstance(value,dict) else None
        internal=any(word in text for word in ('Traceback','NameError','AttributeError','TypeError','KeyError','UnboundLocalError'))
        if problem or internal:state='FALHA'
        elif expect=='ok':state='passou' if ok is not False and not text.casefold().startswith(('erro','falha','could not','unknown','acesso negado','não foi possível','origem não','arquivo não')) else 'FALHA'
        # Sem conta: ou recusa explicada, ou um status que se declara desconectado.
        else:state='passou' if ok is not True or value.get('connected') is False or value.get('verified') is False else 'FALHA'
        ROWS.append({'ferramenta':name,'acao':parameters.get('action') or parameters.get('domain') or '','esperado':expect,'resultado':state,
            'segundos':round(time.monotonic()-started,2),'resposta':(problem or text).replace(str(BASE),'<pasta>').replace(str(BASE).replace('\\','\\\\'),'<pasta>')[:400]})
        print(f'{state:8} {name}:{ROWS[-1]["acao"]:16} {ROWS[-1]["resposta"][:150]}',flush=True)
        return value if isinstance(value,dict) else {}

    def job(value,limit=20):
        """Espera um trabalho confirmado na tela terminar."""
        identifier=value.get('job_id') or (value.get('data') or {}).get('job_id')
        if not identifier:return value
        from core.resource_jobs import snapshot
        until=time.monotonic()+limit;state={}
        while time.monotonic()<until:
            state=snapshot(identifier)
            if state.get('state') in ('done','failed','cancelled'):break
            time.sleep(.1)
        ROWS.append({'ferramenta':'(resultado)','acao':identifier[:8],'esperado':'ok','resultado':'passou' if state.get('state') =='done' else 'FALHA','segundos':0,'resposta':json.dumps(state,ensure_ascii=False).replace(str(BASE).replace('\\','\\\\'),'<pasta>')[:400]})
        print(f'{ROWS[-1]["resultado"]:8} └ {ROWS[-1]["resposta"][:150]}',flush=True)
        return state

    tomorrow=datetime.now()+timedelta(days=1);day=tomorrow.strftime('%Y-%m-%d')
    # Agenda, tarefas, lembretes e rotinas
    call('organizer','ok',domain='tasks',action='create',title='Revisar contrato fictício',priority='high')
    item=(call('organizer','ok',domain='tasks',action='list').get('data') or {}).get('items',[{}])[0]
    call('organizer','ok',domain='tasks',action='update',id=item.get('id'),title='Revisar contrato fictício v2')
    call('organizer','ok',domain='tasks',action='complete',id=item.get('id'));call('organizer','ok',domain='tasks',action='delete',id=item.get('id'))
    call('organizer','recusa',domain='tasks',action='delete',id=999999)
    call('organizer','ok',domain='calendar',action='create',title='Reunião fictícia',date=day+' 10:00');call('organizer','ok',domain='calendar',action='list')
    created=call('reminder','ok',action='create',date=day,time='09:00',message='Remédio (teste)');call('reminder','ok',action='create',date=day,time='09:00',message='Remédio (teste)')
    call('reminder','ok',action='list');call('reminder','ok',action='cancel',id=created.get('id') or '',message='Remédio (teste)');call('reminder','recusa',action='create',date='2020-01-01',time='09:00',message='vencido')
    call('personal_routines','ok',action='create',title='Rotina de teste',due=day+'T08:00:00-03:00',repeat='daily');call('personal_routines','ok',action='list');call('personal_routines','ok',action='briefing',domains=['tasks','calendar'])
    call('calendar_planning','ok',action='analyze',source='provided',start=day+'T08:00:00-03:00',end=day+'T18:00:00-03:00',minutes=30,
        events_json=json.dumps([{'title':'A','start':day+'T09:00:00-03:00','end':day+'T10:00:00-03:00'},{'title':'B','start':day+'T09:30:00-03:00','end':day+'T10:30:00-03:00'}]))
    # Contatos, notas, projetos
    call('local_resources','ok',action='create',kind='contact',title='Ana Teste',email='ana@exemplo.com',aliases=['aninha']);call('local_resources','ok',action='resolve',kind='contact',query='aninha')
    call('local_resources','ok',action='create',kind='note',title='Nota fictícia',text='Conteúdo de teste');call('local_resources','ok',action='search',kind='note',query='fictícia');call('local_resources','ok',action='status',kind='project')
    # Memoria e personalidade
    from memory.memory_manager import update_memory
    update_memory({'preferences':{'cafe':{'value':'gosta de café sem açúcar'}}})
    listed=call('memory_control','ok',action='list',query='café');call('memory_control','ok',action='read',id=((listed.get('items') or (listed.get('data') or {}).get('items') or [{}])[0]).get('id'));call('memory_control','ok',action='history');call('personality_control','ok',action='inspect')
    # Arquivos e documentos
    (work/'notas.txt').write_text('Orçamento fictício: 1.234,56\nLinha dois',encoding='utf-8');(work/'dados.csv').write_text('mes,valor\njan,10\nfev,20\n',encoding='utf-8')
    # Ferramentas da 2.6.0
    call('arquivos','ok',acao='criar_pasta',caminho=str(work/'nova'));call('arquivos','ok',acao='criar_arquivo',caminho=str(work/'nova'/'a.txt'),conteudo='olá');call('arquivos','ok',acao='ler',caminho=str(work/'nova'/'a.txt'));__import__('core.poder',fromlist=['heard']).heard('apaga de vez a pasta nova');call('arquivos','ok',acao='apagar_de_vez',caminho=str(work/'nova'))
    call('programas','ok',acao='listar');call('tela','ok',acao='mostrar',tipo='lista',itens=['um','dois']);call('tela','ok',acao='ver');call('tela','ok',acao='limpar');call('atalho','ok',acao='listar')
    # Ferramentas da 2.7.0
    call('exame','ok',acao='pecas');call('exame','ok',acao='processos');call('exame','ok',acao='espaco',alvo=str(work));call('exame','ok',acao='arquivo',alvo=str(work/'notas.txt'));call('exame','ok',acao='grandes',alvo=str(work));call('exame','ok',acao='duplicados',alvo=str(work));call('exame','ok',acao='analisar_limpeza');call('exame','recusa',acao='arquivo',alvo=str(work/'nao-existe.bin'))
    for subject in ('cofre','overlay do exe','Nox','como ganhar moedas'):call('painel','ok',acao='explicar',assunto=subject)
    call('painel','ok',acao='loja',assunto='temas até 600');call('painel','recusa',acao='loja',assunto='helicóptero');call('painel','recusa',acao='explicar',assunto='foguete lunar');call('painel','recusa',acao='mascote')
    call('mensagens','recusa',acao='enviar_rascunhos');call('mensagens','recusa',acao='escrever',fonte='email',qual='ana@exemplo.com',texto='teste');call('mensagens','ok',acao='descartar')
    # Ferramentas da 2.8.0
    call('agenda','ok',acao='criar',titulo='Dentista fictício',quando='amanhã às 15h');call('agenda','ok',acao='ver',quando='amanhã');call('agenda','ok',acao='livre',quando='amanhã');call('agenda','recusa',acao='criar',titulo='sem data');call('agenda','recusa',acao='criar',titulo='x',quando='amanhã às 10h',agenda='google')
    call('conexao','ok',acao='listar');call('conexao','recusa',acao='ligar',nome='geladeira');call('conexao','recusa',acao='testar',nome='notion');call('servicos','recusa',servico='notion',acao='procurar',busca='x');call('servicos','ok',servico='',acao='listar')
    call('casa','recusa',acao='ligar',nome='luz da sala');call('consulta','recusa',assunto='cnpj',busca='11.111.111/1111-11');call('musica','ok' if os.name=='nt' else 'recusa',acao='tocando' if os.name=='nt' else 'pausar');call('navegar','recusa',acao='ler')
    for said in ('respostas curtas','fala mais devagar','não perturbe das 22 às 7','modo turbo','perfil equilibrado',''):call('eu','ok',acao='ajustar',valor=said)
    call('eu','recusa',acao='ajustar',valor='fica azul')
    from core import habilidades
    def skill(expected,**p):
        begin=time.monotonic();result=habilidades.comando(p,None);ROWS.append({'ferramenta':'habilidade','acao':p.get('nome') or p['acao'],'esperado':expected,'resultado':'passou' if bool(result.get('ok'))==(expected=='ok') else 'FALHA','resposta':json.dumps(result,ensure_ascii=False,default=str)[:300],'segundos':round(time.monotonic()-begin,2)});print(ROWS[-1]['resultado'],'habilidade',p.get('nome') or p['acao'],ROWS[-1]['resposta'][:160])
    for p in ({'acao':'listar'},{'acao':'usar','nome':'meus gastos','pedido':'gastei 42 no mercado'},{'acao':'usar','nome':'meus gastos','pedido':'quanto gastei esse mês'},{'acao':'usar','nome':'meus hábitos','pedido':'marca que eu treinei'},{'acao':'usar','nome':'lista de compras','pedido':'põe leite e café na lista'},{'acao':'usar','nome':'modo foco','pedido':'foco 25'},{'acao':'usar','nome':'modo jogo'},{'acao':'usar','nome':'voltar ao normal'},{'acao':'usar','nome':'estudar comigo','pedido':'fotossíntese'},{'acao':'criar','nome':'Radar fictício','passos':'vê o dólar e mostra na tela'},{'acao':'usar','nome':'radar fictício'},{'acao':'desligar','nome':'radar fictício'},{'acao':'apagar','nome':'radar fictício'}):skill('ok',**p)
    skill('recusa',acao='usar',nome='voar');skill('recusa',acao='apagar',nome='meu dia')
    # Novidades da 2.9.0
    def check(name,work_):
        begin=time.monotonic()
        try:good,text=True,str(work_())[:200]
        except Exception as error:good,text=False,type(error).__name__+': '+str(error)[:160]
        ROWS.append({'ferramenta':'novo','acao':name,'esperado':'ok','resultado':'passou' if good else 'FALHA','segundos':round(time.monotonic()-begin,2),'resposta':text})
    def pins():
        from core import fixos
        from core.pinned_scene_store import PinnedSceneStore
        store=PinnedSceneStore(work);rows=[]
        for said in ('dólar','placar do Grêmio','casa','relógio','timer de 5 min','clima do Recife'):data=fixos.pedido(said);key=data['kind']+(':teste' if data['kind'] in ('market','score','weather') else '');rows.append({'key':key,'data':data,'placement':{'x':.1,'y':.1,'width':.3,'height':.4}})
        store.save(rows);back=store.load();assert [row['key'] for row in back]==[row['key'] for row in rows];return [fixos.linha(row['key'],row['data'],(0,0,.3,.4))['titulo'] for row in back]
    def sources():
        from core import live_pins
        return [live_pins.fetch({'provider':name,'parameters':params})['kind'] for name,params in (('agenda',{}),('system',{}),('organizer',{'domain':'tasks','action':'list'}))]
    def leftover():
        from core.navegador import Navegador
        Navegador(work/'perfil')._liberar();return 'perfil livre'
    def eyes():
        from core import olhos
        olhos.aquecer();return 'pronto'
    # Novidades da 2.12.0
    def solver():
        from core import pc,resolver
        folder=work/'mudou';folder.mkdir(exist_ok=True);(folder/'boleto-jornada.txt').write_text('12,90',encoding='utf-8');original=pc._search;pc._search=lambda name,*a,**k:{'achados':[str(folder/'boleto-jornada.txt')]}
        try:out=resolver.resolver('arquivos',{'acao':'ler','caminho':str(work/'boleto-jornada.txt')},pc.arquivos({'acao':'ler','caminho':str(work/'boleto-jornada.txt')}),lambda _,args:pc.arquivos(args))
        finally:pc._search=original
        assert out['ok'] and 'estava em' in out['resolvi'],out;return out['resolvi']
    def holder():
        from core import resolver
        with open(work/'preso.txt','w') as file:file.write('x');who=resolver.quem_usa(work/'preso.txt')
        assert isinstance(who,list);return [who,resolver.travado(),resolver.online()]
    def windows_down():
        from core import pc
        return [pc.minimizadas('bloco de notas'),pc._match_windows('bloco de notas')]
    def planets():
        from core import exploracao
        assert exploracao.destino('me leva pra marte') and len(exploracao.fatos())>=10;return exploracao.frase('earth')
    def power():
        from core import elevation,shell_link,sem_admin
        link=work/'teste.lnk';shell_link.create(str(link),sys.executable,str(work));assert not link.read_bytes()[0x15]&0x20;return [elevation.is_admin(),elevation.conta_comum(),sem_admin.elevado()]
    def flash():
        from core import video
        return [video.modo(),video.summary()]
    # Novidades da 2.11.0
    def aim():
        from PIL import Image,ImageDraw
        from core import mira,olhos
        image=Image.new('RGB',(900,300),'#121212');draw=ImageDraw.Draw(image);draw.ellipse((40,120,76,156),outline='#999',width=2);draw.polygon([(52,128),(52,148),(67,138)],fill='white')
        boxes=mira.pecas(image,(0,90,900,190));assert len(boxes)==1 and abs((boxes[0][0]+boxes[0][2])/2-58)<3;assert mira.intencao('play da Evidências')==('tocar','evidencias')
        return [boxes,olhos.acionar(0,lambda *_:0),mira.retrato((10,10)) is not None]
    def spotify():
        from core import spotify_app
        assert spotify_app.pedido('algo do Djavan')==('artist','Djavan',False);return [spotify_app.executavel() or 'sem aplicativo aqui',spotify_app.titulo(),spotify_app.comando_app('pausar')]
    def brains():
        from core import conexoes
        from core.servicos import cerebros
        free=[key for key,item in cerebros.PROVEDORES.items() if item['gratis']];assert len(free)>=9 and all(conexoes.CATALOGO[key].get('gratis') for key in free);return [free,len(cerebros.rotas())]
    def score():
        from pathlib import Path
        import core
        folder=Path(core.__path__[0])/'spatial/palco/som' if hasattr(core,'__path__') else Path('core/spatial/palco/som');sizes=[(folder/(name+'.opus')).stat().st_size for name in ('espera','abertura','curta','forja_entra','forja_sai','forja_pronta')];assert min(sizes)>50_000;return sizes
    def slim():
        import json,sys
        from pathlib import Path
        mark=Path(sys.prefix)/'enxuto.json';return json.loads(mark.read_text()) if mark.is_file() else 'ainda não limpou'
    def google():
        from googleapiclient.discovery import build_from_document
        from pathlib import Path
        import googleapiclient
        docs=Path(googleapiclient.__file__).parent/'discovery_cache/documents';return [len(list(docs.glob('*.json'))),[bool(build_from_document((docs/(name+'.json')).read_text(encoding='utf-8'),developerKey='x')) for name in ('gmail.v1','calendar.v3','drive.v3')]]
    def science():
        import cv2,numpy,onnxruntime,pandas,scipy.signal,sklearn.linear_model,sympy
        return [cv2.__version__,round(float(scipy.signal.butter(2,.3)[0][0]),3),str(sympy.sqrt(8)),int(pandas.DataFrame({'a':[1,2]}).a.sum()),onnxruntime.__version__]
    # Novidades da 2.10.0
    def strange():
        from core import acervo,fixos
        from core.pinned_scene_store import PinnedSceneStore
        store=PinnedSceneStore(work);rows=[];said=('lista: leite, pão','meta viagem 100 de 500','contador de água','hora em Tóquio','lua','progresso do ano','bateria','espaço em disco','velocidade da internet','QR do site dief.com.br','planta','dragão')
        for text in said:
            data=fixos.pedido(text) or acervo.qualquer(text);name=(data.get('refresh') or {}).get('parameters',{}).get('nome');data={**data,**({'vivos':acervo.ler(name)} if name else {}),'loading':False};rows.append({'key':data['pin_key'],'data':data,'slot':None,'escala':.8})
        store.save(rows[:8]);assert len(store.load())==8;return [fixos.linha(row['key'],row['data'],(0,0,.2,.2))['tipo'] for row in rows]
    def inside():
        from core import whatsapp_web
        sizes=[(whatsapp_web.WEB/name).stat().st_size for name in ('wa.js','zap.js','rede.js')];assert min(sizes)>5000;return sizes
    def opening():
        from core import abertura
        return [abertura.texto('weather',{'city':'Recife','temperature':30,'forecast':[{'min':24,'max':32}],'rain':10}),sorted(abertura.fontes())]
    def sound():
        import io,wave
        from core import zap
        box=io.BytesIO()
        with wave.open(box,'wb') as out:out.setnchannels(1);out.setsampwidth(2);out.setframerate(24000);out.writeframes(b'\0\1'*24000)
        return len(zap._wav(box.getvalue()))
    def grab():
        from core import visao
        image,_=visao.grab();return image.size
    def reflex():
        from core import reflexos
        assert reflexos.entender('encessar sessão')[0]=='encerrar';return 'entendeu'
    # Novidades da 2.13.0
    def astral_voz():
        from core import spectro_commands
        assert spectro_commands.request('traz a barra do chat',active=True)==('controls',{})
        assert spectro_commands.request('marque o botão enviar',active=True)[0]=='highlight'
        return 'astral por voz'
    def forja_voz():
        from core import forge_commands
        assert forge_commands.command_for('cria um site de tarefas') is not None
        assert forge_commands.command_for('tenta de novo') is not None
        assert forge_commands.command_for('que horas são') is None
        return 'forja entende o pedido'
    for name,step in (('astral por voz',astral_voz),('forja por voz',forja_voz),('resolver sozinho',solver),('quem usa o arquivo',holder),('janelas minimizadas',windows_down),('planetas',planets),('administrador',power),('vídeo estável',flash),('fixados guardados',pins),('mira',aim),('Spotify',spotify),('IAs grátis',brains),('trilha',score),('limpeza',slim),('Google sem o catálogo',google),('bibliotecas depois da limpeza',science),('acervo de fixados',strange),('páginas por dentro',inside),('abertura do dia',opening),('áudio de conversa',sound),('captura da tela',grab),('pedido torto',reflex),('fontes dos fixados',sources),('soltar o navegador',leftover),('preparar a leitura da tela',eyes)):check(name,step)
    call('file_controller','ok',action='list',path=str(work));call('file_controller','ok',action='create_file',path=str(work),name='novo.txt',content='olá')
    call('file_controller','ok',action='rename',path=str(work),name='novo.txt',new_name='renomeado.txt');call('file_controller','ok',action='copy',path=str(work),name='renomeado.txt',destination=str(work/'copia.txt'))
    call('file_controller','ok',action='read',path=str(work),name='renomeado.txt');call('file_controller','recusa',action='read',path=str(work),name='nao-existe.txt')
    call('file_processor','ok',file_path=str(work/'dados.csv'),action='info');(work/'br.csv').write_bytes('mês;situação;valor\njan;não pago;10\nfev;pago;20\n'.encode('cp1252'))
    for action,extra in (('stats',{}),('filter',{'column':'situação','value':'pago'}),('sort',{'column':'valor','ascending':False}),('to_excel',{})):call('file_processor','ok',file_path=str(work/'br.csv'),action=action,**extra)
    call('file_processor','recusa',file_path=str(work/'ausente.pdf'),action='info')
    call('document_reader','ok',action='status');call('document_reader','ok',action='read',path=str(work/'notas.txt'));call('document_reader','recusa',action='read',path=str(work/'ausente.pdf'))
    call('file_library','ok',action='status');call('file_library','ok',action='index',path=str(work/'notas.txt'));call('file_library','ok',action='recall',query='orçamento');call('file_library','ok',action='search',folder=str(work),query='notas');call('file_library','ok',action='duplicates',folder=str(work))
    call('office_resources','ok',action='status')
    document=work/'relatorio.docx';job(call('office_resources','ok',action='document',path=str(document),title='Relatório fictício',text='Primeiro parágrafo.\nSegundo parágrafo.'))
    sheet=work/'planilha.xlsx';job(call('office_resources','ok',action='spreadsheet',path=str(sheet),rows_json=json.dumps([['mês','valor'],['jan',10],['fev',20]]),chart=True))
    call('office_resources','ok' if document.exists() else 'recusa',action='read',path=str(document));call('document_reader','ok' if document.exists() else 'recusa',action='read',path=str(document))
    call('markitdown','conta',action='status')
    # Copias, atualizacoes, diagnostico
    call('resource_backups','ok',action='status');backup=job(call('resource_backups','ok',action='create',path=str(work/'copia.zip')));call('resource_backups','ok',action='inspect',path=str(work/'copia.zip'));job(call('resource_backups','ok',action='restore',path=str(work/'copia.zip'),destination=str(work/'recuperado')));call('resource_monitor','ok',action='create',path=str(work/'notas.txt'));call('resource_monitor','ok',action='list')
    for action in ('status','dependencies','plugins','catalog'):call('resource_diagnostics','ok',action=action)
    call('task_execution','ok',action='create',title='Plano fictício',steps=['um','dois']);call('task_execution','ok',action='list');call('task_execution','ok',action='history')
    # Conhecimento e biblioteca
    for action in ('status','list'):call('skill_library','ok',action=action)
    call('skill_library','ok',action='search',query='teste');call('planet_knowledge','ok',action='read',planet='marte');call('planet_knowledge','ok',action='compare',planet='terra',other='marte')
    call('system_knowledge','ok',action='catalog');call('system_knowledge','ok',action='guide',target='abra o bloco de notas')
    # Windows
    call('powershell_control','ok' if os.name=='nt' else 'recusa',action='status');call('powershell_control','recusa',action='execute',command='')
    call('open_app','recusa',app_name='aplicativo-que-nao-existe-xyz')
    call('desktop_resources','ok',domain='notes',action='list',folder=str(work));call('desktop_resources','recusa',domain='git',action='status',folder=str(work))
    call('desktop_accessibility','ok' if os.name=='nt' else 'recusa',action='windows')
    # Dependem de conta: a resposta precisa explicar, nunca fingir
    for name in ('gmail_control','gmail_compose','google_calendar','google_drive','outlook_service','notion_service','spotify_control','home_automation','whatsapp_web','fish_audio',
            'mcp_bridge','github_mcp','playwright_mcp','windows_mcp','context7','deep_research','qdrant_memory','local_transcription'):call(name,'conta',action='status')
    call('gmail_control','conta',action='list');call('gmail_compose','conta',action='send',draft_id='x');call('google_drive','conta',action='list');call('outlook_service','conta',action='list');call('notion_service','conta',action='search',query='x')
    call('spotify_control','conta',action='play',query='x');call('whatsapp_web','conta',action='unread');call('send_message','conta',receiver='Ana Teste',message_text='oi',platform='whatsapp');call('send_message','recusa',receiver='Ana',message_text='oi',platform='telegram')
    call('send_message','recusa',receiver='',message_text='oi')
    # Entradas invalidas
    call('weather_report','recusa',city='');call('forge_protocol','recusa',command='');call('youtube_video','recusa',action='xyz');call('video_player','recusa',action='play',source='')
    counts={state:sum(row['resultado']==state for row in ROWS) for state in ('passou','FALHA')}
    report={'ambiente':sys.platform,'python':sys.version.split()[0],'quando':datetime.now().isoformat(timespec='seconds'),'totais':counts,'linhas':ROWS}
    if len(sys.argv)>1:Path(sys.argv[1]).write_text(json.dumps(report,ensure_ascii=False,indent=1),encoding='utf-8')
    print(counts);sys.stdout.flush()
    shutil.rmtree(BASE,ignore_errors=True);os._exit(1 if counts['FALHA'] else 0)


if __name__=='__main__':
    from PyQt6.QtCore import QCoreApplication
    application=QCoreApplication([]);main()
