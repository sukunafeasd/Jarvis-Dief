"""Nada esquecido na tela: dono, prazo, interrupcao e retirada conferida na propria cena."""
import functools
import http.server
import json
import os
import sys
import threading
import time
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock,patch

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from PyQt6.QtCore import QCoreApplication,QObject
from PyQt6.QtWidgets import QApplication
from core import poder,tela,zelador
from core.icones_cena import SceneIcons


class Icones(unittest.TestCase):
    def setUp(self):self.now=[0.];self.icons=SceneIcons(lambda:self.now[0])

    def test_same_tool_twice_never_leaves_the_icon_behind(self):
        self.icons.begin('web_search');self.now[0]=.5;self.assertEqual(self.icons.due()[0][0],'show')
        self.icons.begin('web_search');self.assertEqual(self.icons.end('web_search','completed'),[])   # a segunda ainda trabalha
        self.assertEqual(self.icons.end('web_search','completed')[0][0],'resolve');self.assertEqual(self.icons.tools,{})

    def test_interruption_clears_everything_of_the_answer(self):
        self.icons.begin('mensagens');self.now[0]=1;self.icons.due();out=self.icons.cancelar()
        self.assertEqual({item[1]['id'] for item in out},{'acao-mensagens','fala'});self.assertEqual(self.icons.tools,{});self.assertEqual(self.icons.end('mensagens','completed'),[])

    def test_a_question_nobody_answered_expires(self):
        self.icons.begin('mensagens');self.icons.end('mensagens','pending');self.assertEqual(self.icons.vencidos(),[]);self.now[0]=91;self.assertEqual(self.icons.vencidos(),[('hide',{'id':'acao-mensagens'})])


class DonoEPrazo(unittest.TestCase):
    def setUp(self):tela._itens.clear();self.addCleanup(tela._itens.clear)
    def por(self,said,**item):
        with patch.object(poder,'texto',return_value=said):return tela.comando({'acao':'mostrar','tipo':'lista','titulo':item.pop('titulo','Planetas'),'itens':['Marte','Vênus'],**item})['id']

    def test_what_the_person_asked_for_stays_and_his_illustration_leaves(self):
        asked=self.por('coloca na tela a lista dos planetas');his=self.por('quais sao os planetas',titulo='Outros');now=time.monotonic()
        self.assertEqual(tela.passou('tempo',quieto=5,agora=now+5),[]);self.assertEqual(tela.passou('tempo',quieto=60,agora=now+60),[his]);self.assertEqual(list(tela.itens()),[asked])

    def test_talking_over_removes_the_illustration_at_once(self):
        asked=self.por('mostra os planetas');his=self.por('quais sao os planetas',titulo='Outros');self.assertEqual(tela.passou('interrompido'),[his]);self.assertIn(asked,tela.itens())

    def test_new_subject_gives_a_few_seconds_and_a_follow_up_keeps_it(self):
        his=self.por('quais sao os planetas');now=time.monotonic();tela.passou('assunto','quanto esta o dolar',agora=now);self.assertEqual(tela.passou('tempo',agora=now+1),[]);self.assertEqual(tela.passou('tempo',agora=now+5),[his])
        his=self.por('quais sao os planetas');tela.passou('assunto','quanto esta o dolar',agora=now);tela.passou('assunto','fala mais desse segundo',agora=now);self.assertEqual(tela.passou('tempo',agora=now+6),[])

    def test_a_timer_is_never_taken_away(self):
        with patch.object(poder,'texto',return_value='daqui a cinco minutos tenho que sair'):key=tela.comando({'acao':'mostrar','tipo':'contagem','texto':'5 min'})['id']
        tela.passou('interrompido');self.assertEqual(tela.passou('tempo',quieto=400,agora=time.monotonic()+400),[]);self.assertIn(key,tela.itens())


class Vista:
    """A cena de mentira: responde o que esta na tela e obedece, ou teima."""
    _ready=True;failed=False
    def __init__(self,rows,teima=()):self.rows=rows;self.teima=set(teima);self.ran=[]
    def page(self):return NS(runJavaScript=lambda code,answer:answer(json.dumps(self.rows)))
    def run(self,code):
        self.ran.append(code)
        if code.startswith('palco.varrer'):
            gone={item['id'] for item in json.loads(code[code.index('(')+1:-1])};self.rows=[row for row in self.rows if row['id'] not in gone or row['id'] in self.teima]


def linha(onde,id,titulo='',**k):return {'onde':onde,'id':id,'titulo':titulo,'idade':5,'vida':0,'saindo':False,**k}


class Ronda(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def setUp(self):tela._itens.clear();self.addCleanup(tela._itens.clear)
    def casa(self,rows,teima=()):
        shell=QObject();shell._stage=Vista(rows,teima);shell._scene_icons=SceneIcons();shell.hud=NS(speaking=False);shell._stage_icons=Mock();shell._tela_refresh=Mock();shell._content_panel=Mock(isVisible=lambda:False);shell._presentation=None;shell._cancel_presentation=Mock();shell._layout_scene=Mock();shell._settle_presentation=Mock()
        item=shell.__dict__['_zelador_item']=zelador.Zelador(shell);self.addCleanup(item.timer.stop);return shell,item

    def test_orphans_are_swept_and_living_things_stay(self):
        shell,item=self.casa([linha('icone','acao-web_search','Pesquisa'),linha('icone','acao-mensagens','Mensagens'),linha('icone','fala','Clima',vida=5.2),linha('icone','acao-exame',idade=.4),linha('quadro','fantasma','Velho')]);shell._scene_icons.begin('mensagens');item._volta()
        self.assertEqual([row['id'] for row in shell._stage.rows],['acao-mensagens','fala','acao-exame'])

    def test_card_that_lost_its_clock_leaves(self):
        shell,item=self.casa([]);shell._content_panel.isVisible=lambda:True;shell._presentation={'model':{'kind':'weather'}};item.falou=0;item._prazo_do_cartao(100);item._prazo_do_cartao(110);shell._settle_presentation.assert_not_called();item._prazo_do_cartao(119);shell._settle_presentation.assert_called_once()

    def fora(self,shell,run):
        """Roda como as ferramentas: fora da linha da interface."""
        player=NS(_win=shell);calls=[];player.on_gui=lambda work,seconds=5:calls.append(work);box={}
        worker=threading.Thread(target=lambda:box.update(out=run(player)),daemon=True);worker.start();end=time.monotonic()+8
        while worker.is_alive() and time.monotonic()<end:
            while calls:calls.pop(0)()
            QCoreApplication.processEvents();time.sleep(.005)
        return box['out']

    def test_removed_is_only_said_after_the_scene_confirms(self):
        shell,_=self.casa([linha('quadro','nota','Nota')]);tela._itens['nota']={'tipo':'texto','titulo':'Nota','texto':'x','lugar':None}
        out=self.fora(shell,lambda player:tela.comando({'acao':'tirar','id':'nota'},player));self.assertTrue(out['ok']);self.assertTrue(out['conferido']);self.assertTrue(any('varrer' in code for code in shell._stage.ran))
        shell,_=self.casa([linha('quadro','nota','Nota')],teima=('nota',));tela._itens['nota']={'tipo':'texto','titulo':'Nota','texto':'x','lugar':None}
        out=self.fora(shell,lambda player:tela.comando({'acao':'tirar','id':'nota'},player));self.assertFalse(out['ok']);self.assertIn('Ainda aparece',out['error'])

    def test_take_this_icon_away_reaches_what_is_not_in_the_free_screen(self):
        shell,_=self.casa([linha('icone','acao-web_search','Pesquisa')]);out=self.fora(shell,lambda player:tela.comando({'acao':'tirar','nome':'esse ícone'},player));self.assertTrue(out['ok']);self.assertEqual(out['tirados'],['Pesquisa'])
        out=self.fora(shell,lambda player:tela.comando({'acao':'tirar','nome':'ícone'},player));self.assertTrue(out['ok']);self.assertIn('não há nada meu',out['nota'])


class Silencioso(http.server.SimpleHTTPRequestHandler):
    extensions_map={**http.server.SimpleHTTPRequestHandler.extensions_map,'.mjs':'text/javascript'}
    def log_message(self,*_):pass


class NaCena(unittest.TestCase):
    def test_the_scene_tells_and_sweeps(self):
        from playwright.sync_api import sync_playwright
        server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Silencioso,directory=str(ROOT)));threading.Thread(target=server.serve_forever,daemon=True).start();self.addCleanup(server.shutdown)
        with sync_playwright() as play:
            browser=play.chromium.launch(args=['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']);page=browser.new_page(viewport={'width':640,'height':360});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
            page.goto(f'http://127.0.0.1:{server.server_port}/core/spatial/palco.html?manual=1&q=0&tema=matrix');page.wait_for_function('document.body.dataset.ready||document.body.dataset.error',timeout=60000)
            ve=lambda:{(row['onde'],row['id']):row for row in json.loads(page.evaluate('palco.presentes()'))}
            page.evaluate("()=>{palco.topics.run([['show',{id:'acao-x',icon:'globe',title:'Pesquisa',state:'working'}]]);palco.quadro.set([{id:'nota',tipo:'texto',titulo:'Nota',texto:'oi',escala:1}]);palco.card({kind:'weather',temperature:20,city:'Recife'});palco.caption('oi');}");page.evaluate('()=>{for(let i=0;i<8;i++)quadro(.05)}')
            now=ve();self.assertIn(('quadro','nota'),now);self.assertIn(('cartao','cartao'),now);self.assertIn(('legenda','legenda'),now);self.assertEqual(now['quadro','nota']['titulo'],'Nota')
            page.evaluate("palco.topics.run([['show',{id:'acao-y',icon:'globe',title:'Pesquisa',state:'working'}]])");self.assertEqual(ve()['icone','acao-y']['titulo'],'Pesquisa')
            page.evaluate("palco.varrer([{onde:'quadro',id:'nota'},{onde:'icone',id:'acao-y'}])");self.assertTrue(ve()['icone','acao-y']['saindo']);page.wait_for_timeout(1700);now=ve();self.assertNotIn(('quadro','nota'),now);self.assertNotIn(('icone','acao-y'),now);self.assertIn(('cartao','cartao'),now)
            page.evaluate('palco.varrer()');page.wait_for_timeout(1700);self.assertEqual([key for key in ve() if key[0]!='prateleira'],[]);self.assertEqual(errors,[]);browser.close()


if __name__=='__main__':unittest.main()
