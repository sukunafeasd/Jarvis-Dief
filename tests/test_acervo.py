"""Fixar qualquer coisa, diminuir de verdade e mexer no que ja esta na tela."""
import json
import os
import tempfile
import time
import unittest
from datetime import datetime,timedelta
from pathlib import Path
from unittest.mock import patch
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import ui
from PyQt6.QtWidgets import QApplication
from core import acervo,acesso,fixos,pin_layout,tela

AGORA=datetime(2027,1,1,14,0).astimezone()


class Conteudo(unittest.TestCase):
    def line(self,said,**more):model=acervo.pedido(said);model['params'].update(more.pop('params',{}));model.update(more);model.pop('loading',None);return fixos.linha('x',model,(0,0,1,1),AGORA)

    def test_each_example_of_the_library_is_understood_and_drawn(self):
        from core import biblioteca
        with patch.object(biblioteca,'foto',return_value=('data:image/jpeg;base64,xx',(4,3),'Wiki')):
            for name,example in acervo.catalogo():
                with self.subTest(name=name):
                    model=fixos.pedido(example) or acervo.qualquer(example);self.assertTrue(model,example);row=fixos.linha('x',{**model,'loading':False},(0,0,1,1),AGORA);self.assertNotEqual(row['forte'],'Não consegui ler estes dados',example)

    def test_numbers_are_the_real_ones(self):
        row=self.line('meta viagem 1200 de 5000 reais');self.assertEqual((row['titulo'],row['numero'],row['forte']),('Viagem','24%','R$ 1.200'));self.assertIn('faltam R$ 3.800',row['fraco'])
        row=self.line('quanto falta para o Natal');self.assertEqual((row['titulo'],row['forte']),('Natal','dias'));self.assertGreater(int(row['numero']),300)
        name,day=acervo.dia_de('quanto falta para minha viagem dia 20/12',AGORA.date());self.assertEqual((name,day.isoformat()),('Viagem','2027-12-20'));self.assertEqual(acervo.dia_de('o carnaval',AGORA.date())[1].isoformat(),'2027-02-09');self.assertEqual(acervo.dia_de('dia das mães',AGORA.date())[1].isoformat(),'2027-05-09')
        # Lua cheia conhecida: 22/01/2027; nova: 7/01/2027.
        self.assertEqual(acervo.lua(datetime(2027,1,22,12).astimezone())[0],'Cheia');self.assertEqual(acervo.lua(datetime(2027,1,7,20).astimezone())[0],'Nova')
        row=self.line('hora em Tóquio');self.assertEqual(row['titulo'],'Tóquio');self.assertEqual(self.line('contador de copos de água',params={'valor':9,'dia':'2026-12-31'})['numero'],'0/8')

    def test_clock_and_world_clock_are_not_mixed(self):
        self.assertEqual(fixos.pedido('relógio')['kind'],'clock');self.assertEqual(fixos.pedido('hora')['kind'],'clock');self.assertEqual(fixos.pedido('hora em Londres')['peca'],'mundo');self.assertEqual(fixos.pedido('clima do Rio')['kind'],'weather')

    def test_missing_detail_becomes_a_question_and_nothing_is_refused(self):
        with self.assertRaisesRegex(ValueError,'quanto é a meta'):acervo.pedido('meta')
        with self.assertRaisesRegex(ValueError,'os itens da lista'):acervo.pedido('lista')
        self.assertEqual(acervo.qualquer('dragão')['peca'],'figura');self.assertEqual(acervo.qualquer('o preço do iPhone 17')['kind'],'search');self.assertEqual(acervo.qualquer('lembrar de levar o guarda-chuva hoje cedo')['kind'],'note')
        self.assertEqual(acervo.qualquer('senhas do wifi','visita: 1234')['kind'],'data')

    def test_changes_by_voice(self):
        water=acervo.pedido('contador de copos de água');water['params']=acervo.mexer(water,'mais um copo');water['params']=acervo.mexer(water,'bebi mais dois');self.assertEqual(water['params']['valor'],3)
        goal=acervo.pedido('meta viagem 1200 de 5000');self.assertEqual(acervo.mexer(goal,'guardei mais 300')['valor'],1500);self.assertEqual(acervo.mexer(goal,'gastei 200')['valor'],1000);self.assertEqual(acervo.mexer(goal,'agora tenho 2.000')['valor'],2000)
        shop=acervo.pedido('lista: leite, pão e café');shop['params']=acervo.mexer(shop,'comprei o pão');self.assertEqual(shop['params']['itens'],[['leite',0],['pão',1],['café',0]]);self.assertEqual(acervo.mexer(shop,'adiciona ovos na lista')['itens'][-1],['ovos',0])
        die=acervo.pedido('um dado');self.assertIn(acervo.mexer(die,'joga o dado')['valor'],range(1,7))


class NaJanela(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def setUp(self):
        self.folder=tempfile.TemporaryDirectory();self.addCleanup(self.folder.cleanup);config=Path(self.folder.name)/'config.json';config.write_text('{"user_name":"Ana","fixos_medida":2}')
        for item in (patch.object(ui,'API_FILE',config),patch.object(acesso,'liberado',lambda:True)):item.start();self.addCleanup(item.stop)
        self.window=w=ui.MainWindow(str(ui.BASE_DIR/'core/face_model.obj'));self.addCleanup(self._close);w._pins_restored=True;self.saved=[];w._pin_store.save=lambda pins:(w._pin_store.validate(pins),self.saved.append(json.loads(json.dumps(pins))));w._pins_3d=lambda:True;w._scene_stage.resize(1600,900);w._live_pins.tick=lambda *_:None
        class Player:
            _win=w
            @staticmethod
            def control_interface(action,value='',setting=''):
                import threading
                ask={'action':action,'value':value,'setting':setting,'done':threading.Event()};w._apply_interface_request(ask);return ask['result']
            @staticmethod
            def on_gui(work,seconds=3):return work()
        self.player=Player;tela._itens.clear()
    def _close(self):self.window.close();self.window.deleteLater();self.app.processEvents()
    def do(self,**p):return tela.comando(p,self.player)

    def test_default_is_small_and_smaller_really_shrinks(self):
        out=self.do(acao='fixar',nome='clima do Rio');self.assertTrue(out['ok'],out);box=next(iter(self.window._pin_previews.values()))['widget'].geometry();self.assertLess(box.width()*box.height(),1600*900*.055)
        for words in ({'acao':'mudar','nome':'clima','tamanho':'menor'},{'acao':'diminuir','nome':'clima'}):
            before=next(iter(self.window._pin_previews.values()))['widget'].geometry().width();out=self.do(**words);self.assertTrue(out['ok'],out);now=next(iter(self.window._pin_previews.values()))['widget'].geometry().width();self.assertLess(now,before*.85);self.assertEqual(out['agora'][0][0],now)
        for _ in range(6):out=self.do(acao='mudar',nome='clima',tamanho='menor')
        self.assertFalse(out['ok']);self.assertIn('menor tamanho',out['error']);self.assertIn('escala',self.saved[-1][0])
        big=self.do(acao='mudar',nome='clima',tamanho='grande');self.assertTrue(big['ok']);self.assertGreater(big['agora'][0][0],big['antes'][0][0]*1.5)

    def test_all_at_once_and_after_dragging(self):
        self.do(acao='fixar',itens=['lua','planta','agenda']);key='peca:lua';rect=self.window._pin_previews[key]['widget'].geometry();self.window._pin_dropped(key,rect.translated(60,40))
        before={k:v['widget'].geometry().width() for k,v in self.window._pin_previews.items()};out=self.do(acao='mudar',tamanho='menor');self.assertTrue(out['ok'],out);self.assertEqual(len(out['mudou']),3)
        for k,v in self.window._pin_previews.items():self.assertLess(v['widget'].geometry().width(),before[k])

    def test_pins_anything_and_changes_it(self):
        out=self.do(acao='fixar',itens=['lista: leite, pão','meta viagem 100 de 500','dragão','nota: ligar pro banco','nota: levar o casaco','quanto falta para o Natal']);self.assertEqual(len(out['fixei']),6,out);self.assertEqual(len(self.window._pin_previews),6)
        self.assertIn('1/2',self.do(acao='mudar',nome='lista',texto='comprei o leite')['agora']);self.assertIn('60%',self.do(acao='mudar',nome='viagem',texto='guardei 200')['agora']);self.assertIn('faltou',self.do(acao='fixar',itens=['lua','sol','planta']))
        out=self.do(acao='desafixar',nome='dragão');self.assertTrue(out['ok'],out);self.assertFalse(any('dragao' in key for key in self.window._pin_previews))

    def test_pins_what_is_already_on_the_free_screen(self):
        self.do(acao='mostrar',tipo='lista',titulo='Presentes',itens=['Ana | livro','Caio | bola']);out=self.do(acao='fixar',nome='isso');self.assertTrue(out['ok'],out);self.assertEqual(next(iter(self.window._pin_previews.values()))['data']['title'],'Presentes')

    def test_saved_size_and_position_are_kept_exactly(self):
        # O tamanho que a pessoa deixou e salvo e restaurado igual, mesmo depois de reabrir.
        self.do(acao='fixar',nome='lua');self.window._pin_previews['peca:lua']['placement']={'x':.1,'y':.1,'width':.34,'height':.44};self.window._pin_previews['peca:lua']['escala']=.6;ui.API_FILE.write_text('{"user_name":"Ana"}')
        flag={}
        with patch('memory.config_manager.mutate_config',lambda work,**_:work(flag)):
            self.window._encolher_antigos()
        self.assertEqual(self.window._pin_previews['peca:lua']['placement'],{'x':.1,'y':.1,'width':.34,'height':.44})
        self.assertEqual(self.window._pin_previews['peca:lua']['escala'],.6)

    def test_eight_fit_without_touching_each_other_nor_the_hologram(self):
        for w,h in ((1280,660),(1600,830),(1920,1000),(2560,1300)):
            entries={str(n):{'data':{'kind':kind}} for n,kind in enumerate(('weather','calendar','peca','peca','system','tasks','note','clock'))};boxes=list(pin_layout.arrange(entries,w,h,grande=True).values())
            for n,a in enumerate(boxes):
                self.assertTrue(0<=a[0] and a[0]+a[2]<=w and 0<=a[1] and a[1]+a[3]<=h,(w,h,a));self.assertFalse(pin_layout._centro(a,w,h),(w,h,a))
                for b in boxes[n+1:]:self.assertFalse(pin_layout._cruza(a,b,0),(w,h,a,b))


if __name__=='__main__':unittest.main()
