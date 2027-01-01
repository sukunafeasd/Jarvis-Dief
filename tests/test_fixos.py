"""Pecas fixadas: dizem so o que veio da fonte, cabem ao lado do holograma e obedecem pela voz."""
import http.server
import json
import os
import re
import tempfile
import threading
import unittest
from datetime import datetime,timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from core import fixos
from core.pin_layout import arrange

ROOT=Path(__file__).resolve().parents[1];AGORA=datetime(2027,1,1,13,48).astimezone()
def iso(**delta):return (AGORA+timedelta(**delta)).isoformat()
def peca(**data):return fixos.linha(data.get('pin_key') or data['kind'],data,(0,0,.3,.4),AGORA)


class Words(unittest.TestCase):
    def test_weather_says_what_the_source_said(self):
        row=peca(kind='weather',city='Porto Alegre',temperature=20.4,condition='Nublado',code=3,rain=92,wind=11.1,humidity=84,is_day=1,observed='2027-01-01T13:45',forecast=[{'max':24.6,'min':20.2}]);self.assertEqual((row['titulo'],row['numero'],row['forte']),('Porto Alegre','20°','Nublado'));self.assertEqual(row['linhas'][:2],[['Chuva','92%'],['Hoje','20° a 25°']]);self.assertAlmostEqual(row['dados']['hora'],13.75)
        bare=peca(kind='weather',city='X');self.assertEqual((bare['numero'],bare['linhas']),('',[]))

    def test_agenda_finds_the_next_one_and_counts_down(self):
        row=peca(kind='calendar',items=[{'title':'Café','due':iso(hours=-4)},{'title':'Dentista','due':iso(minutes=42)},{'title':'Jantar','due':iso(days=1)}]);self.assertEqual((row['numero'],row['forte'],row['fraco']),('14:30','Dentista','Em 42 min'));self.assertEqual(row['linhas'],[['Jantar','amanhã 13:48']]);self.assertEqual([e['proximo'] for e in row['dados']['eventos']],[False,True])
        self.assertEqual(peca(kind='calendar',items=[])['forte'],'Nada marcado');whole=peca(kind='calendar',items=[{'title':'Férias','due':'2027-01-02'}]);self.assertEqual((whole['numero'],whole['fraco']),('','Amanhã, dia todo'))

    def test_late_tasks_stand_out(self):
        row=peca(kind='tasks',count=3,items=[{'title':'Proposta','due':'2026-12-31'},{'title':'Cabo','due':'2027-01-01'},{'title':'João','due':''}]);self.assertEqual((row['numero'],row['fraco'],row['quente']),('3','Atrasada, era ontem',True));self.assertEqual(row['linhas'],[['Cabo','hoje'],['João','']]);self.assertEqual(peca(kind='tasks',items=[])['forte'],'Tudo em dia')

    def test_messages_money_game_and_home(self):
        zap=peca(kind='whatsapp',items=[{'title':'Ana','detail':'vem hoje?','value':'3'},{'title':'Família','detail':'oi','value':'Não lida'}]);self.assertEqual((zap['numero'],zap['forte'],zap['dados']['conversas']),('4','Ana: vem hoje?',2))
        mail=peca(kind='gmail',count=7,items=[{'title':'Fatura','detail':'Banco <x@y.com>'}]);self.assertEqual((mail['numero'],mail['fraco']),('7','Banco'))
        coin=peca(kind='market',name='Dólar Americano',value=5.4213,change=-.83,high=5.45,low=5.37,series=[5,5.4]);self.assertEqual((coin['numero'],coin['forte'],coin['fraco']),('5,42','Caiu 0,83% hoje','Máxima 5,45, mínima 5,37'));self.assertEqual(peca(kind='market',value=612345.9)['numero'],'612.346')
        game=peca(kind='score',state='in',clock="67'",league='Brasileirão',home={'name':'Grêmio','score':2},away={'name':'Inter','score':1});self.assertEqual((game['numero'],game['fraco'],game['quente']),('2×1',"Ao vivo, 67'",True));soon=peca(kind='score',state='pre',date=iso(days=1),home={'name':'A'},away={'name':'B'});self.assertEqual((soon['numero'],soon['fraco']),('13:48','Amanhã'))
        home=peca(kind='home',items=[{'title':'Sala','type':'luz','on':True},{'title':'Quarto','type':'luz','on':False},{'title':'TV','type':'tomada','on':True,'detail':'ligado'}]);self.assertEqual((home['numero'],home['forte'],home['dados']['acesas']),('1','luz acesa',1))

    def test_waiting_and_silence_are_said_plainly(self):
        self.assertEqual(peca(kind='news',loading=True)['forte'],'Buscando…');lost=peca(kind='gmail',loading=True,live={'stale':True,'message':'Nenhum e-mail ligado'});self.assertEqual((lost['forte'],lost['fraco'],lost['velho']),('Ainda sem dados','Nenhum e-mail ligado',False));self.assertTrue(peca(kind='system',cpu_percent=5,live={'stale':True,'message':'x'})['velho'])
        self.assertEqual(peca(kind='weather',forecast='quebrado',temperature=1)['tipo'],'weather')


class Asking(unittest.TestCase):
    def test_every_name_people_use(self):
        kinds={'clima':'weather','o clima':'weather','minha agenda':'calendar','meus e-mails':'gmail','a minha casa':'home','agenda':'calendar','tarefas':'tasks','e-mail':'gmail','zap':'whatsapp','notícias':'news','computador':'system','relógio':'clock','dólar':'market','bitcoin':'market','placar do Grêmio':'score','casa':'home','timer de 10 min':'timer','unicórnio':None}
        for said,kind in kinds.items():
            found=fixos.pedido(said);self.assertEqual(found and found['kind'],kind,said)
        self.assertEqual(fixos.pedido('clima do Rio de Janeiro')['refresh']['parameters']['city'],'Rio de Janeiro');self.assertEqual(fixos.pedido('placar do Grêmio')['refresh']['parameters'],{'busca':'grêmio'});timer=fixos.pedido('timer de 90 segundos: Macarrão');self.assertEqual((timer['total'],timer['title']),(90,'Macarrão'));self.assertRegex(fixos.linha('timer',timer,(0,0,1,1))['numero'],r'^01:(?:30|2\d)$');self.assertEqual(fixos.linha('system',fixos.pedido('computador'),(0,0,1,1))['forte'],'Buscando…');self.assertEqual(fixos.pedido('cronômetro de 2 horas')['total'],7200)

    def test_what_was_said_pins_even_if_the_model_only_looked_it_up(self):
        for said,names in {'fixa o clima aí':['o clima'],'deixa o dólar e a minha agenda fixados na tela':['o dólar','a minha agenda'],'Jarvis, fixa o placar do Grêmio':['o placar do Grêmio'],'fixa as notícias de tecnologia':['as notícias de tecnologia'],'como tá o tempo?':[],'tira o clima fixado':[],'fixa isso':[],'o que tá fixado?':[]}.items():self.assertEqual(fixos.falado(said),names,said)
        import asyncio
        import main
        live=main.JarvisLive.__new__(main.JarvisLive);live.ui=object();live._application_context=SimpleNamespace(user_text='fixa o clima aí');asked=[];reply=SimpleNamespace(response={'result':'{}'})
        with patch('core.tela.comando',lambda p,player:asked.append(p) or {'ok':True,'fixei':p['itens']}):asyncio.run(live._pin_spoken('weather_report',SimpleNamespace(id='1'),reply));asyncio.run(live._pin_spoken('agenda',SimpleNamespace(id='2'),reply));asyncio.run(live._pin_spoken('comando',SimpleNamespace(id='3'),reply))
        self.assertEqual((asked,reply.response['ja_fixei_na_tela']),([{'acao':'fixar','itens':['o clima']}],['o clima']))

    def test_sources_only_the_pins_use(self):
        from core import live_pins
        with patch('core.caixa.dados',return_value={'google':True}),patch('core.caixa.listar',return_value={'total':4,'mensagens':[{'assunto':'Oi','de':'Ana'}]}):model=live_pins.fetch({'provider':'caixa','parameters':{}})
        self.assertEqual((model['kind'],model['count'],model['items'][0]['title']),('gmail',4,'Oi'));rows=[{'titulo':'Dentista','inicio':AGORA,'fim':AGORA+timedelta(hours=1),'dia':False,'fonte':'Google'}]
        with patch('core.agendas.ler',return_value=(rows,{})):model=live_pins.fetch({'provider':'agenda','parameters':{}})
        self.assertEqual(model['items'][0]['title'],'Dentista')
        for spec in fixos.DIRETOS.values():
            if spec:self.assertIn(spec['provider'],live_pins.INTERVALS)
        self.assertEqual(live_pins.specification({'kind':'market','refresh':{'provider':'cotacao','parameters':{'busca':'euro','x':1}}})['parameters'],{'busca':'euro'})

    def test_numbers_of_money_and_game(self):
        from core.servicos import brasil
        daily=[{'bid':'5.42','pctChange':'0.8','high':'5.45','low':'5.37','name':'Dólar Americano/Real Brasileiro'},{'bid':'5.38'},{'bid':'5.30'}]
        with patch.object(brasil,'pedir',return_value=daily):now=brasil.cotacao({'busca':'dólar'})
        self.assertEqual((now['name'],now['value'],now['series']),('Dólar Americano',5.42,[5.30,5.38,5.42]))
        def game(state,home,away,when):return {'date':when,'status':{'type':{'state':state},'displayClock':"67'"},'competitions':[{'competitors':[{'homeAway':'away','score':'1','team':{'displayName':away,'color':'e02a2a'}},{'homeAway':'home','score':'2','team':{'displayName':home,'color':'zz'}}]}]}
        now=datetime.now().astimezone();board={'leagues':[{'name':'Brasileirão'}],'events':[game('post','Grêmio','Vasco',(now-timedelta(days=2)).isoformat()),game('in','Inter','Grêmio',now.isoformat()),game('pre','Bahia','Santos',now.isoformat())]}
        with patch.object(brasil,'pedir',return_value=board):live=brasil.placar({'busca':'grêmio'})
        self.assertEqual((live['state'],live['home'],live['away']['color']),('in',{'name':'Inter','score':2,'color':None},'#e02a2a'))
        with patch.object(brasil,'pedir',return_value={'events':[]}):self.assertEqual(brasil.placar({'busca':'xis'})['text'],'Nenhum jogo por perto')


class Places(unittest.TestCase):
    def test_up_to_six_never_touch_nor_cover_the_hologram(self):
        kinds=['weather','calendar','system','tasks','clock','note']
        for w,h in ((1280,640),(1600,820),(1920,1000),(2560,1300)):
            for n in range(1,7):
                rects=list(arrange({k:{'data':{'kind':k}} for k in kinds[:n]},w,h,grande=True).values());self.assertEqual(len(rects),n)
                for i,(x,y,a,b) in enumerate(rects):
                    self.assertTrue(x>=0 and y>=0 and x+a<=w and y+b<=h);self.assertFalse(x<w*.5<x+a,(w,h,n))
                    for X,Y,A,B in rects[i+1:]:self.assertFalse(x<X+A and X<x+a and y<Y+B and Y<y+b,(w,h,n))

    def test_where_the_person_put_it_is_where_it_stays(self):
        pins={'weather':{'data':{'kind':'weather'},'placement':{'x':.3,'y':.2,'width':.3,'height':.4}},'system':{'data':{'kind':'system'}}};out=arrange(pins,1600,820,grande=True);self.assertEqual(out['weather'],(480,164,480,328))
        pins['system']['placement']={'x':.35,'y':.25,'width':.3,'height':.4}
        with self.assertRaisesRegex(ValueError,'sobrepor'):arrange(pins,1600,820,strict=True,grande=True)


class Panel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PyQt6.QtWidgets import QApplication
        cls.app=QApplication.instance() or QApplication([])

    def setUp(self):
        import ui
        from core import acesso
        from PyQt6.QtWidgets import QWidget
        class Stage(QWidget):
            failed=False;_loaded=True;_ready=True
            def __init__(self,parent):super().__init__(parent);self.code=[]
            def run(self,code,keep=True):self.code.append(code)
            def wear(self,*a,**k):pass
            def sync(self,*a):pass
            def stop(self):pass
        self.folder=tempfile.TemporaryDirectory();self.addCleanup(self.folder.cleanup);config=Path(self.folder.name)/'c.json';config.write_text('{}')
        for item in (patch.object(ui,'API_FILE',config),patch.object(acesso,'liberado',lambda:True)):item.start();self.addCleanup(item.stop)
        w=self.w=ui.MainWindow(str(ui.BASE_DIR/'core/face_model.obj'));w.resize(1600,900);w._pin_store.save=lambda pins:None;w._pending_saved_pins=[];w._pins_restored=True;self.stage=Stage(w._scene_stage);w._space_view=self.stage;w._scene_stage.resize(1600,820);w._live_pins.tick=lambda pins:None
        self.addCleanup(lambda:(w.close(),w.deleteLater()));self.player=SimpleNamespace(_win=w,control_interface=lambda action,value='',setting='':self.ask(action,value,setting))

    def ask(self,action,value='',setting=''):
        request={'action':action,'value':value,'setting':setting,'done':threading.Event()};self.w._apply_interface_request(request);return request['result']

    def sent(self):return json.loads(next(code for code in reversed(self.stage.code) if code.startswith('palco.fixos?.set('))[len('palco.fixos?.set('):-1])

    def test_pinning_by_voice_needs_nothing_open(self):
        from core import tela
        out=tela.comando({'acao':'fixar','itens':['dólar','agenda','relógio']},self.player);self.assertTrue(out['ok'],out);self.assertEqual(out['fixei'],['dólar','agenda','relógio']);self.assertEqual([row['tipo'] for row in self.sent()],['market','calendar','clock']);self.assertEqual(self.sent()[0]['forte'],'Buscando…')
        self.assertEqual(tela.comando({'acao':'ver'},self.player)['fixados'],['Cotação (dolar)','Agenda','Relógio']);self.assertTrue(tela.comando({'acao':'tirar','nome':'dólar'},self.player)['ok']);self.assertEqual(list(self.w._pin_previews),['calendar','clock'])
        self.assertTrue(tela.comando({'acao':'mover','nome':'relógio','posicao':'em cima na direita'},self.player)['ok']);x,y=self.sent()[1]['caixa'][:2];self.assertTrue(x>.5 and y<.3);tela.comando({'acao':'desafixar','nome':'tudo'},self.player);self.assertEqual((self.w._pin_previews,self.sent()),({},[]))

    def test_data_arrives_without_moving_anything_and_without_repeating(self):
        self.ask('pin','computador');before=self.sent()[0]['caixa'];key='system';token=self.w._pin_previews[key]['live_token'];self.w._update_pin(key,{'kind':'system','cpu_percent':41.,'ram_percent':60.},persist=False,live=True);row=self.sent()[0];self.assertEqual((row['numero'],row['caixa']),('41%',before));count=len(self.stage.code);self.w._fixos_sync();self.assertEqual(len(self.stage.code),count);self.assertEqual(self.w._pin_previews[key]['live_token'],token)

    def test_asking_about_a_pinned_subject_calls_the_piece(self):
        self.ask('pin','tarefas');self.w.show();self.w._show_manifestation({'kind':'tasks','title':'TAREFAS','items':[],'refresh':{'provider':'organizer','parameters':{'domain':'tasks','action':'list'}}});self.assertFalse(self.w._content_panel.isVisible());self.assertTrue(any('fixos?.chamar("tasks")' in code for code in self.stage.code))

    def test_without_3d_the_same_facts_come_as_text(self):
        for name in ('clima','relógio','timer de 2 min'):self.ask('pin',name)
        self.w._pin_previews['weather']['data'].update(city='Recife',temperature=30.,condition='Céu limpo',loading=False);self.stage.failed=True;self.w._pins_sem_3d();pins=self.w._pin_previews
        self.assertEqual(sorted(pins),['clock','timer','weather']);self.assertFalse(any(item.get('peca') for item in pins.values()));self.assertRegex(pins['clock']['label'].text(),r'^\d\d:\d\d · \d+ de ');self.assertRegex(pins['timer']['label'].text(),r'^0[12]:\d\d');self.assertIn('30',pins['weather']['label'].text());self.w._pins_plain_tick()

    def test_drag_zoom_and_close_by_mouse(self):
        self.ask('pin','clima');self.ask('pin','agenda');handle=self.w._pin_previews['weather']['widget'];other=self.w._pin_previews['calendar']['widget'].geometry();rect=handle.geometry();rect.moveTo(400,60);self.w._pin_dropped('weather',rect);self.assertEqual(handle.geometry().topLeft(),rect.topLeft());self.assertEqual(self.w._pin_previews['calendar']['widget'].geometry(),other)
        wide=handle.width();self.w._pin_zoom('weather',1.2);self.assertGreater(handle.width(),wide);[self.w._pin_zoom('weather',1.2) for _ in range(20)];self.assertLessEqual(handle.width(),1600*.63);handle.tirar();self.assertEqual(list(self.w._pin_previews),['calendar'])

    def test_photo_note_and_timer_are_pieces_too(self):
        from PyQt6.QtGui import QColor,QPixmap
        from core import tela
        picture=QPixmap(60,40);picture.fill(QColor('red'));path=Path(self.folder.name)/'f.png';picture.save(str(path));self.w._attachments['ab12']={'path':str(path),'image':True,'name':'Praia'};self.w._pin_store.assets=Path(self.folder.name)/'a';self.w._pin_image('ab12');self.assertTrue(self.sent()[0]['imagem'].startswith('data:image/jpeg'))
        tela.comando({'acao':'fixar','nome':'nota: comprar pão'},self.player);self.assertEqual(self.sent()[1]['texto'],'comprar pão');out=tela.comando({'acao':'mostrar','tipo':'contagem','texto':'3 minutos','titulo':'Ovo'},self.player);self.assertTrue(out['ok'],out);self.assertEqual((self.sent()[2]['tipo'],self.sent()[2]['titulo'],self.sent()[2]['dados']['total']),('timer','Ovo',180))
        told=[];self.w.on_tela_event=lambda *a:told.append(a);self.w.ACABOU_MS=30;self.w._fixo_acabou('timer');self.w._fixo_acabou('timer');self.assertEqual(told,[('contagem','Ovo')])
        import time
        end=time.monotonic()+2
        while 'timer' in self.w._pin_previews and time.monotonic()<end:self.app.processEvents();time.sleep(.005)
        self.assertEqual(list(self.w._pin_previews),['photo:ab12','note'])

    def test_closing_right_after_a_timer_ends_does_not_crash(self):
        import time
        from PyQt6 import sip
        self.ask('pin','timer de 1 min');self.w.ACABOU_MS=40;self.w._fixo_acabou('timer');widget=self.w._pin_previews.pop('timer')['widget'];sip.delete(widget);end=time.monotonic()+.25
        while time.monotonic()<end:self.app.processEvents();time.sleep(.005)
        self.assertTrue(sip.isdeleted(widget))


class Files(http.server.SimpleHTTPRequestHandler):
    extensions_map={**http.server.SimpleHTTPRequestHandler.extensions_map,'.mjs':'text/javascript'}
    def __init__(self,*a,**k):super().__init__(*a,directory=str(ROOT),**k)
    def log_message(self,*a):pass


@unittest.skipUnless(Path('/opt/pw-browsers/chromium').is_file(),'sem navegador para o ensaio')
class Stage(unittest.IsolatedAsyncioTestCase):
    async def test_every_piece_is_born_lives_and_leaves_without_errors(self):
        from playwright.async_api import async_playwright
        server=http.server.ThreadingHTTPServer(('127.0.0.1',0),Files);threading.Thread(target=server.serve_forever,daemon=True).start();pw=await async_playwright().start();browser=await pw.chromium.launch(executable_path='/opt/pw-browsers/chromium',args=['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
        try:
            page=await browser.new_page(viewport={'width':640,'height':380});bad=[];page.on('pageerror',lambda error:bad.append(str(error)));page.on('console',lambda message:bad.append(message.text) if message.type=='error' else None);await page.goto(f'http://127.0.0.1:{server.server_port}/core/spatial/palco.html?manual=1&q=0&tema=matrix');await page.wait_for_function('document.body.dataset.ready||document.body.dataset.error',timeout=50000)
            kinds=re.findall(r"(\w+):[A-Z]",(ROOT/'core/spatial/palco/pecas.mjs').read_text(encoding='utf-8').split('export const PECAS={')[1].split('}')[0]);self.assertEqual(set(kinds)|{'peca'},set(fixos.NOMES))
            from core import acervo
            extra=re.findall(r"(\w+):[A-Z]",(ROOT/'core/spatial/palco/acervo.mjs').read_text(encoding='utf-8').split('Object.assign(PECAS,{')[1].split('}')[0]);self.assertEqual(set(extra)|{'quadro'},set(acervo.ACERVO));kinds+=extra
            for start in range(0,len(kinds),6):
                rows=[{'id':kind,'tipo':kind,'caixa':[.34*(n%3),.5*(n//3),.32,.48],'titulo':'T','numero':'12','forte':'Forte','fraco':'','linhas':[['a','1']],'texto':'nota','imagem':'data:image/gif;base64,R0lGODlhAQABAAAAACw=' if kind=='photo' else '','dados':{'total':3,'n':3,'fim':4e9,'codigo':95,'serie':[1,2,3],'eventos':[{'ini':9,'fim':10,'proximo':True}],'manchetes':[['A','x'],['B','y']]}} for n,kind in enumerate(kinds[start:start+6])]
                await page.evaluate('r=>palco.fixos.set(r)',rows);await page.wait_for_function('[...palco.fixos.itens.values()].every(f=>f.saindo||f.pronto)',timeout=30000)
                for _ in range(14):await page.evaluate('quadro(.08)')
                shown=await page.evaluate("()=>[...document.querySelectorAll('.fixo[data-on=sim]')].map(n=>n.dataset.tipo)");self.assertTrue(set(kinds[start:start+6])<=set(shown),(kinds[start:start+6],shown));self.assertEqual(await page.evaluate('[...palco.fixos.itens.values()].filter(f=>!f.saindo&&!f.cheia&&!f.so&&!f.numPx).map(f=>f.tipo)'),[])
            await page.evaluate('palco.fixos.set([])')
            for _ in range(12):await page.evaluate('quadro(.08)')
            self.assertEqual(await page.evaluate("[palco.fixos.itens.size,document.querySelectorAll('.fixo').length]"),[0,0]);self.assertEqual(bad,[])
        finally:await browser.close();await pw.stop();server.shutdown()


if __name__=='__main__':unittest.main()
