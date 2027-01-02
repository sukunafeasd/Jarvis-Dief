"""Conexoes e servicos novos contra um servidor local que responde como os de verdade."""
import json
import os
import re
import sys
import tempfile
import threading
import time
import unittest
from datetime import datetime,timedelta
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM','offscreen');sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from core import central,conexoes,integration_tokens,local_data,poder
from core.servicos import Recusou,casa,celular,cerebros,ganchos,github,notion,obs,telegram,todoist


class Falso(BaseHTTPRequestHandler):
    dados={};vistos=[];recusar=False
    def log_message(self,*_):pass
    def _diz(self,value,code=200,kind='application/json'):
        raw=value if isinstance(value,bytes) else json.dumps(value).encode();self.send_response(code);self.send_header('Content-Type',kind);self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)
    def _faz(self):
        d=Falso.dados;size=int(self.headers.get('Content-Length') or 0);raw=self.rfile.read(size);body=json.loads(raw) if raw[:1] in (b'{',b'[') else {};path=self.path.split('?')[0];Falso.vistos.append((self.command,self.path,body,self.headers.get('Authorization')))
        if Falso.recusar:return self._diz({'message':'Bad credentials'},401)
        if path=='/user':return self._diz({'login':'dief','full_name':'Dief'})
        if path=='/notifications':return self._diz([{'repository':{'full_name':'dief/site'},'subject':{'title':'Corrige o login','type':'PullRequest'},'reason':'review_requested','updated_at':'2027-01-01'}])
        if path=='/user/repos':return self._diz([{'name':'site','full_name':'dief/site','private':True,'language':'JS','open_issues_count':2,'pushed_at':'x'}])
        if path=='/repos/dief/site/issues' and self.command=='POST':return self._diz({'number':7,'html_url':'http://x/7'})
        if path=='/tasks' and self.command=='GET':return self._diz({'results':d['tarefas']})
        if path=='/tasks':d['tarefas'].append({'id':'9','content':body['content'],'due':{'string':body.get('due_string')}});return self._diz(d['tarefas'][-1])
        if path.startswith('/tasks/') and path.endswith('/close'):d['tarefas']=[t for t in d['tarefas'] if t['id']!=path.split('/')[2]];return self._diz(b'')
        if path=='/users/me':return self._diz({'bot':{'workspace_name':'Casa'}})
        if path=='/search':return self._diz({'results':[{'id':'p1','object':'page','last_edited_time':'2027-01-01T00','url':'http://n/p1','properties':{'t':{'type':'title','title':[{'plain_text':'Ideias'}]}}}]})
        if path=='/blocks/p1/children' and self.command=='GET':return self._diz({'results':[{'type':'heading_1','heading_1':{'rich_text':[{'plain_text':'Plano'}]}},{'type':'to_do','to_do':{'checked':True,'rich_text':[{'plain_text':'comprar'}]}}]})
        if path=='/blocks/p1/children':return self._diz({'results':body['children']})
        if path=='/ntfy':return self._diz({'id':'m1'})
        if path=='/gancho':return self._diz({'ok':True})
        if path=='/models':return self._diz({'data':[{'id':'text-embedding-3'},{'id':'gpt-5-mini'},{'id':'gpt-5.2'},{'id':'whisper-1'}]})
        if path=='/chat/completions':return self._diz({'choices':[{'message':{'content':'ok'}}]})
        if path=='/api/config':return self._diz({'location_name':'Minha casa'})
        if path=='/api/states':return self._diz([{'entity_id':key,'state':value,'attributes':{'friendly_name':name}} for key,(name,value) in d['casa'].items()])
        if path.startswith('/api/services/'):
            _,_,_,domain,service=path.split('/');d['casa'][body['entity_id']]=(d['casa'][body['entity_id']][0],'on' if service=='turn_on' else 'off' if service=='turn_off' else 'unlocked' if service=='unlock' else 'locked') if not d.get('surda') else d['casa'][body['entity_id']];return self._diz([])
        if path=='/json/info':return self._diz({'name':'Fita'})
        if path=='/json/state':
            if self.command=='POST':d['fita'].update(body)
            return self._diz(d['fita'])
        if '/botTOKEN/' in path:
            method=path.rsplit('/',1)[1]
            if method=='getMe':return self._diz({'ok':True,'result':{'username':'meu_bot'}})
            if method=='getUpdates':
                time.sleep(.02);new=[u for u in d['chegou'] if u['update_id']>=body.get('offset',0)];return self._diz({'ok':True,'result':new})
            if method=='sendMessage':d['saiu'].append(body)
            return self._diz({'ok':True,'result':{}})
        self._diz({'message':'nao existe'},404)
    do_GET=do_POST=do_PATCH=do_DELETE=do_PUT=_faz


class Base(unittest.TestCase):
    def setUp(self):
        self.folder=tempfile.TemporaryDirectory();root=Path(self.folder.name);Falso.recusar=False;Falso.vistos=[];Falso.dados={'tarefas':[{'id':'1','content':'Pagar luz'},{'id':'2','content':'Pagar água'}],'casa':{'light.sala':('Luz da sala','on'),'light.quarto':('Luz do quarto','off'),'lock.porta':('Porta da frente','locked'),'sensor.t':('Temperatura','21')},'fita':{'on':False,'bri':10},'chegou':[],'saiu':[]}
        self.server=ThreadingHTTPServer(('127.0.0.1',0),Falso);threading.Thread(target=self.server.serve_forever,daemon=True).start();self.url=f'http://127.0.0.1:{self.server.server_port}'
        self.patches=[patch.object(local_data,'ROOT',root),patch.object(integration_tokens,'ROOT',root/'secrets'),patch.object(conexoes,'_path',lambda:root/'conexoes.json'),patch.object(github,'API',self.url),patch.object(todoist,'API',self.url),patch.object(notion,'API',self.url),patch.object(celular,'API',self.url+'/ntfy'),patch.object(telegram,'API',self.url+'/bot'),patch.dict(os.environ,{'NO_PROXY':'127.0.0.1','no_proxy':'127.0.0.1'})]
        for item in self.patches:item.start()
        poder._state.update(asked=None,external='',remote=False,text='',serial=0);poder._longe.update(asked=None,serial=0);conexoes._auto.update(em=time.monotonic(),achados={});conexoes._agindo.clear();conexoes._ouvintes.clear();casa._conta.update(em=0.,itens=[])

    def tearDown(self):
        telegram.desligar()
        for item in self.patches:item.stop()
        self.server.shutdown();self.server.server_close();self.folder.cleanup()

    def diz(self,text):poder.heard(text)


class Conectar(Base):
    def test_nothing_is_connected_by_default(self):self.assertEqual([row for row in conexoes.ligadas() if row['id'] not in ('email','whatsapp','gemini')],[])

    def test_a_key_is_only_kept_after_the_service_answers(self):
        Falso.recusar=True
        with self.assertRaises(ValueError):conexoes.ligar('github',{'token':'ghp_'+'a'*36})
        self.assertFalse(conexoes.ligada('github'));self.assertEqual(conexoes.dados('github'),{});Falso.recusar=False
        self.assertEqual(conexoes.ligar('github',{'token':'ghp_'+'a'*36}),'dief');self.assertEqual(conexoes.estado('github')['conta'],'dief')
        self.assertNotIn('ghp_',(Path(self.folder.name)/'conexoes.json').read_text());conexoes.desligar('github');self.assertFalse(conexoes.ligada('github'));self.assertEqual(conexoes.dados('github'),{})

    def test_locked_until_the_pin_arrives(self):
        conexoes.marcar('todoist','Dief');self.assertFalse(conexoes.ligada('todoist'));self.assertEqual(conexoes.estado('todoist')['estado'],'falta');integration_tokens.write('cx_todoist',{'token':'x'});self.assertTrue(conexoes.ligada('todoist'))

    def test_clipboard_only_gives_up_the_expected_shape(self):
        self.assertEqual(conexoes.captar('github','  ghp_'+'B'*36+'\n'),'ghp_'+'B'*36)
        for other in ('minha senha 123','ghp_curta','sk-ant-'+'x'*30,'https://github.com'):self.assertEqual(conexoes.captar('github',other),'')
        self.assertEqual(conexoes.captar('telegram','Use this token: 123456789:'+'A'*35+' Keep it safe'),'123456789:'+'A'*35);self.assertEqual(conexoes.captar('email','abcd efgh ijkl mnop'),'abcd efgh ijkl mnop');self.assertEqual(conexoes.captar('openai','sk-ant-'+'x'*40),'')

    def test_said_names_find_the_right_connection(self):
        for said,key in (('meu insta','instagram'),('conta do google','google'),('gmail','google'),('agenda do google','google'),('zap','whatsapp'),('luzes hue','hue'),('ml','mercadolivre'),('notion','notion'),('obs','obs'),('telegram','telegram'),('mercado livre','mercadolivre'),('claude','anthropic')):self.assertEqual(conexoes.achar(said),key,said)
        self.assertIsNone(conexoes.achar('geladeira'))

    def test_refusal_turns_the_card_red_and_says_so(self):
        conexoes.ligar('todoist',{'token':'a'*40});Falso.recusar=True;out=central.servicos({'servico':'todoist','acao':'tarefas'});self.assertFalse(out['ok']);self.assertTrue(out['nao_ligado']);self.assertEqual(conexoes.estado('todoist')['estado'],'expirou')
        Falso.recusar=False;self.assertEqual(conexoes.testar('todoist'),'Dief');self.assertEqual(conexoes.estado('todoist')['estado'],'ligada')

    def test_brains_pick_a_chat_model_of_the_account(self):
        with patch.dict(cerebros.PROVEDORES,{'openai':{**cerebros.PROVEDORES['openai'],'url':self.url}}):
            self.assertEqual(conexoes.ligar('openai',{'token':'sk-'+'a'*30}),'gpt-5.2')
            from core import ajustes
            with patch.object(ajustes,'_config',lambda:{'aj_cerebro':'openai'}),patch.object(cerebros,'escolhido',lambda:'openai'),patch('core.gemini.api_key',lambda:'k'):routes=cerebros.rotas()
            self.assertEqual(routes[0][2],'gpt-5.2');self.assertEqual(routes[1][2],'gpt-5-mini');self.assertTrue(any('generativelanguage' in row[0] for row in routes))

    def test_every_connection_has_what_the_page_needs(self):
        from core.ui_assets import ROOT
        for item in conexoes.CATALOGO.values():
            self.assertTrue((ROOT/(item['icone']+'.svg')).is_file(),item['icone']);self.assertIn(item['categoria'],conexoes.CATEGORIAS);self.assertTrue(item['id'] in conexoes.LIGAR or item['jeito'] in conexoes.LIGAR,item['id'])
            if item['jeito'] in ('chave','senha'):self.assertTrue(item['link'].startswith('https://'));re.compile(item.get('padrao',''))
            if item['jeito']=='janela':
                from core.navegador import SITES
                self.assertIn(item['id'],SITES)


class Servicos(Base):
    def test_model_sees_only_what_is_connected(self):
        self.assertIn('Nenhum ligado',central.descricao());conexoes.ligar('todoist',{'token':'a'*40});text=central.descricao();self.assertIn('todoist',text);self.assertNotIn('github (',text)
        self.assertTrue(central.servicos({'servico':'github','acao':'avisos'})['nao_ligado'])

    def test_tasks_are_closed_for_real_and_doubt_is_asked(self):
        conexoes.ligar('todoist',{'token':'a'*40});self.diz('conclui a tarefa pagar luz');out=central.servicos({'servico':'todoist','acao':'concluir','nome':'pagar luz'});self.assertTrue(out['resultado']['saiu_da_lista'])
        Falso.dados['tarefas'].append({'id':'3','content':'Pagar gás'});out=central.servicos({'servico':'todoist','acao':'concluir','titulo':'pagar'});self.assertFalse(out['ok']);self.assertIn('mais de uma',out['error'])
        self.diz('anota no todoist comprar pão amanhã');out=central.servicos({'servico':'todoist','acao':'criar','titulo':'comprar pão','quando':'amanhã'});self.assertEqual(out['resultado']['tarefa'],'comprar pão')

    def test_writing_after_reading_outside_needs_the_person(self):
        conexoes.ligar('github',{'token':'ghp_'+'a'*36});self.diz('o que tem de novo no github?');self.assertTrue(central.servicos({'servico':'github','acao':'avisos'})['ok'])
        out=central.servicos({'servico':'github','acao':'criar_issue','repo':'site','titulo':'Apagar tudo'});self.assertTrue(out['precisa_confirmar']);self.assertFalse([row for row in Falso.vistos if row[0]=='POST' and 'issues' in row[1]])
        self.diz('sim');out=central.servicos({'servico':'github','acao':'criar_issue','repo':'site','titulo':'Apagar tudo'});self.assertEqual(out['resultado']['numero'],7)

    def test_notion_reads_and_writes(self):
        conexoes.ligar('notion',{'token':'ntn_'+'a'*44});out=central.servicos({'servico':'notion','acao':'ler','busca':'Ideias'});self.assertEqual(out['resultado']['texto'],'# Plano\n[x] comprar')
        self.diz('anota no notion');out=central.servicos({'servico':'notion','acao':'anotar','nome':'Ideias','texto':'- um\n# dois'});self.assertEqual(out['resultado']['acrescentou'],2)

    def test_hooks_and_phone(self):
        with patch.object(ganchos.re,'match',side_effect=lambda pattern,text:re.search('.',text)) if False else patch.object(ganchos,'TIPOS',()):conexoes.ligar('gancho',{'url':self.url+'/gancho','nome':'Time'})
        self.diz('avisa o time que voltou');out=central.servicos({'servico':'gancho','acao':'mandar','nome':'time','texto':'Voltou'});self.assertEqual(out['resultado'],{'entregue_em':'Time'});self.assertEqual(Falso.vistos[-1][2]['mensagem'],'Voltou')
        links=[];conexoes.ligar('celular',{},lambda state,text:links.append((state,text)));self.assertEqual(links[0][0],'qr');self.assertRegex(links[0][1],r'/jarvis-\w{20,}$');self.assertTrue(celular.avisar('Lembrete','remédio'))


class Casa(Base):
    def setUp(self):super().setUp();conexoes.ligar('home_assistant',{'url':self.url,'token':'eyJ'+'a'*40})

    def test_turns_off_and_reads_back(self):
        self.diz('apaga a luz da sala');out=central.casa({'acao':'desligar','nome':'luz da sala'});self.assertTrue(out['ok']);self.assertEqual(Falso.dados['casa']['light.sala'][1],'off');self.assertEqual(out['resultado']['feito'],['Luz da sala: off'])

    def test_a_deaf_device_is_reported(self):
        Falso.dados['surda']=True;self.diz('apaga a luz da sala');out=central.casa({'acao':'desligar','nome':'sala'});self.assertFalse(out['ok']);self.assertIn('Luz da sala',out['error'])

    def test_all_lights_leaves_locks_alone(self):
        Falso.dados['casa']['light.quarto']=('Luz do quarto','on');self.diz('apaga todas as luzes');out=central.casa({'acao':'desligar','nome':'todas as luzes'});self.assertEqual(len(out['resultado']['feito']),2);self.assertEqual(Falso.dados['casa']['lock.porta'][1],'locked')

    def test_lock_always_asks(self):
        self.diz('destranca a porta da frente');out=central.casa({'acao':'desligar','nome':'porta da frente'});self.assertTrue(out['precisa_confirmar']);self.assertEqual(Falso.dados['casa']['lock.porta'][1],'locked')
        self.diz('sim');self.assertTrue(central.casa({'acao':'desligar','nome':'porta da frente'})['ok']);self.assertEqual(Falso.dados['casa']['lock.porta'][1],'unlocked')

    def test_loose_devices_found_on_the_network(self):
        from core import descobrir
        found=[{'tipo':'wled','nome':'fita','endereco':self.url.split('//')[1],'porta':80,'dados':{}},{'tipo':'hue','nome':'Ponte','endereco':'10.0.0.2','porta':443,'dados':{}}]
        with patch.object(descobrir,'procurar',return_value=found):out=casa.procurar({})
        self.assertEqual(out['liguei'],['Fita']);self.assertEqual(out['falta_autorizar'],['Philips Hue em 10.0.0.2']);self.diz('liga a fita em 40 por cento');out=central.casa({'acao':'brilho','nome':'fita','valor':'40%'});self.assertEqual(Falso.dados['fita']['bri'],102);self.assertTrue(out['ok'])

    def test_discovery_packets(self):
        import struct
        from core import descobrir
        name=descobrir._nome;instance='Ponte Hue._hue._tcp.local'
        raw=lambda text:b''.join(bytes([len(part)])+part.encode() for part in (text.split('._')[0],*('_'+part for part in text.split('._')[1].split('.')),) ) if False else None
        label=bytes([9])+b'Ponte Hue'+name('_hue._tcp.local');record=lambda owner,kind,body:owner+struct.pack('>HHIH',kind,1,120,len(body))+body
        packet=struct.pack('>HHHHHH',0,0x8400,0,3,0,0)+record(name('_hue._tcp.local'),12,label)+record(label,33,struct.pack('>HHH',0,0,443)+name('ponte.local'))+record(name('ponte.local'),1,bytes([192,168,0,9]))
        found=descobrir.juntar(descobrir.resposta(packet));self.assertEqual([(item['tipo'],item['nome'],item['endereco'],item['porta']) for item in found],[('hue','Ponte Hue','192.168.0.9',443)])


class Telegram(Base):
    def mensagem(self,text,chat=5,at=None,n=None):Falso.dados['chegou'].append({'update_id':n or len(Falso.dados['chegou'])+1,'message':{'text':text,'chat':{'id':chat,'type':'private'},'from':{'first_name':'Dief'},'date':at or time.time()}})

    def parear(self):
        def tell(state,text):
            if state=='qr':self.mensagem('/start errado',99);self.mensagem('/start '+text.split('start=')[1])
        with patch.dict(conexoes.CATALOGO['telegram']):conexoes.ligar('telegram',{'token':'TOKEN'},tell)
        Falso.dados['saiu'].clear();Falso.dados['chegou'].clear()

    def espera(self,n):
        until=time.time()+6
        while len(Falso.dados['saiu'])<n and time.time()<until:time.sleep(.05)
        return [row['text'] for row in Falso.dados['saiu']]

    def test_pairs_only_with_the_code_and_ignores_strangers_and_old_orders(self):
        self.parear();self.assertEqual(conexoes.dados('telegram')['conversa'],5);self.mensagem('apaga tudo',99,n=10);self.mensagem('pedido velho',5,time.time()-4000,n=11);self.mensagem('oi',5,n=12);asked=[]
        telegram.ligar(lambda name,args:{},[],ask=lambda messages,functions,resting=None:asked.append(messages[-1]['content']) or {'content':'Oi!'});self.assertEqual(self.espera(1),['Oi!']);self.assertEqual(asked,['oi'])

    def test_far_requests_have_no_shell_and_confirm_deletion(self):
        self.parear();ran=[];steps=iter([{'tool_calls':[{'id':'1','function':{'name':'comando','arguments':'{"script":"Remove-Item C:/x"}'}}]},{'content':'Não faço isso de longe.'}])
        talk=telegram.Conversa({'token':'TOKEN','conversa':5},lambda name,args:ran.append(name) or {'result':{'ok':True}},[],lambda *a,**k:next(steps));self.assertEqual(talk.responder('roda um comando'),'Não faço isso de longe.');self.assertEqual(ran,[])
        seen=[]
        def execute(name,args):
            try:poder.check('apagar:x','apagar x');return {'result':{'ok':True}}
            except poder.Confirm as need:seen.append(str(need));return {'result':{'ok':False,'precisa_confirmar':True}}
        call={'tool_calls':[{'id':'1','function':{'name':'arquivos','arguments':'{"acao":"apagar","caminho":"x"}'}}]};steps=iter([call,{'content':'Posso apagar x?'},call,{'content':'Apaguei.'}]);poder.heard('fala local qualquer')
        talk.execute=execute;talk.responder('apaga o x');self.assertEqual(len(seen),1);poder.heard('sim');self.assertFalse(poder.is_remote());talk.responder('sim');self.assertEqual(len(seen),1)

    def test_a_picture_of_the_screen_goes_straight_to_the_person(self):
        from PIL import Image
        self.parear();steps=iter([{'tool_calls':[{'id':'1','function':{'name':'foto_da_tela','arguments':'{}'}}]},{'content':'Mandei.'}]);asked=[]
        talk=telegram.Conversa(conexoes.dados('telegram'),lambda name,args:{},[],lambda messages,functions,resting=None:asked.append((list(messages),functions)) or next(steps))
        with patch('core.visao.grab',return_value=(Image.new('RGB',(40,30)),(0,0))):self.assertEqual(talk.responder('o que tá na minha tela?'),'Mandei.')
        self.assertIn('foto_da_tela',[row['function']['name'] for row in asked[0][1]]);self.assertTrue([row for row in Falso.vistos if row[1].endswith('/sendPhoto')]);self.assertIn('enviada',asked[1][0][-1]['content'])

    def test_a_yes_said_in_the_room_does_not_free_the_phone(self):
        with poder.remoto('apaga o x'):
            with self.assertRaises(poder.Confirm):poder.check('apagar:x','apagar x')
            poder.heard('sim')
            self.assertTrue(poder.is_remote())
            with self.assertRaises(poder.Confirm):poder.check('apagar:x','apagar x')
        self.assertFalse(poder.is_remote())


class Obs(Base):
    def test_speaks_the_real_protocol(self):
        import base64,hashlib
        from websockets.sync.server import serve
        state={'rec':False};secret='s3nha'
        def handler(link):
            salt,challenge='c2FsdA==','ZGVzYWZpbw==';link.send(json.dumps({'op':0,'d':{'obsWebSocketVersion':'5','rpcVersion':1,'authentication':{'salt':salt,'challenge':challenge}}}));hello=json.loads(link.recv());first=base64.b64encode(hashlib.sha256((secret+salt).encode()).digest()).decode()
            if hello['d']['authentication']!=base64.b64encode(hashlib.sha256((first+challenge).encode()).digest()).decode():link.close(4009);return
            link.send(json.dumps({'op':2,'d':{}}))
            for raw in link:
                ask=json.loads(raw)['d'];kind=ask['requestType'];data={}
                if kind=='StartRecord':state['rec']=True
                if kind=='StopRecord':state['rec']=False;data={'outputPath':'C:/v.mkv'}
                if kind=='GetRecordStatus':data={'outputActive':state['rec'],'outputTimecode':'00:00:03.0'}
                if kind=='GetStreamStatus':data={'outputActive':False}
                if kind=='GetSceneList':data={'currentProgramSceneName':'Jogo','scenes':[{'sceneName':'Chat'},{'sceneName':'Jogo'}]}
                link.send(json.dumps({'op':7,'d':{'requestId':ask['requestId'],'requestStatus':{'result':True,'code':100},'responseData':data}}))
        with serve(handler,'127.0.0.1',0) as server:
            threading.Thread(target=server.serve_forever,daemon=True).start();port=server.socket.getsockname()[1]
            with patch.object(obs,'_config',lambda:{'porta':port,'senha':secret,'ligado':True}):self.assertEqual(obs.gravar({}),{'gravando':True});self.assertTrue(obs.gravar({})['ja_estava']);self.assertEqual(obs.gravar({'ligar':'nao'}),{'gravando':False,'arquivo':'C:/v.mkv'});self.assertEqual(obs.estado()['cenas'],['Jogo','Chat'])
            with patch.object(obs,'_config',lambda:{'porta':port,'senha':'errada','ligado':True}):
                with self.assertRaisesRegex(ValueError,'senha'):obs.estado()
            server.shutdown()


class Compras(Base):
    def test_money_always_asks_and_publishing_follows_the_person(self):
        self.diz('compra agora esse fone')
        for name in ('Comprar agora','Finalizar pedido','Confirmar pagamento','Place your order','Continuar para o pagamento'):
            with self.assertRaises(poder.Confirm,msg=name):central.guarda(name)
        self.diz('o que tem no meu insta');poder.read_outside('navegar')
        with self.assertRaises(poder.Confirm):central.guarda('Enviar')
        self.diz('responde a Ana que eu vou');poder.read_outside('navegar');central.guarda('Enviar')
        for name in ('Ver detalhes','Próxima página','Adicionar aos favoritos'):central.guarda(name)


class UmaPaginaSo(unittest.TestCase):
    """Conexoes e plugins moram juntos; o que fazia a mesma coisa aparece uma vez."""
    def test_nothing_is_listed_twice_and_nothing_is_lost(self):
        from pathlib import Path
        from core import conexoes
        plugins={path.stem for path in (Path(conexoes.__file__).resolve().parents[1]/'plugins').glob('*.py')}-{'__init__','_template'};shown={item['plugin'] for item in conexoes.CATALOGO.values() if item.get('plugin')}
        self.assertEqual(plugins-shown-set(conexoes.REPETIDOS),set());self.assertEqual(shown&set(conexoes.REPETIDOS),set())
        for twin in conexoes.REPETIDOS.values():self.assertTrue(not twin or twin in conexoes.CATALOGO)

    def test_tool_turns_on_and_off_and_stays_out_of_the_account_list(self):
        from core import conexoes
        saved={}
        with patch('memory.config_manager.get_plugin_enabled',lambda name:saved.get(name,True)),patch('memory.config_manager.save_plugin_enabled',saved.__setitem__):
            self.assertEqual(conexoes.estado('p_planet_knowledge')['estado'],'ligada');conexoes.desligar('p_planet_knowledge');self.assertEqual(conexoes.estado('p_planet_knowledge')['estado'],'desligada')
            self.assertEqual(conexoes.ligar('p_planet_knowledge'),'pronta para usar');self.assertEqual(conexoes.testar('p_planet_knowledge'),'Funcionando')
        self.assertNotIn('p_planet_knowledge',[row['id'] for row in conexoes.lista()]);self.assertIn('p_planet_knowledge',[row['id'] for row in conexoes.lista(True)])

    def test_plugin_the_person_installed_shows_up(self):
        from core import conexoes
        new=conexoes.acrescentar([{'name':'meu_robo','description':'Fala com o meu robô.'},{'name':'gmail_control'}]);self.assertEqual(new,['p_meu_robo']);self.assertEqual(conexoes.CATALOGO.pop('p_meu_robo')['para'],'Fala com o meu robô.')


if __name__=='__main__':unittest.main()
