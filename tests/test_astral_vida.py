"""O Astral com corpo: beirada, janela, tela cheia, olhar e avisos de mensagem."""
import os
import time
import unittest
from types import SimpleNamespace as NS
from unittest.mock import Mock,patch
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PyQt6.QtCore import QPoint,QRect,QSize
from PyQt6.QtWidgets import QApplication,QWidget
from core import astral_vida as av,cena_pc,tela,vigia

app=QApplication.instance() or QApplication([])


class Window(QWidget):
    """A janela do holograma, sem a cena 3D."""
    def __init__(self):super().__init__();self.view=Mock();self._drag=None;self.opacity=.68;self.setGeometry(QRect(300,200,176,176));self._animation=Mock()
    def destination_rect(self):return self.geometry()
    def animate_rect(self,rect):self.setGeometry(rect)
    def animate_opacity(self,value):self.opacity=value
    def destination_opacity(self):return self.opacity


class Body(unittest.TestCase):
    def setUp(self):
        self.owner=QWidget();self.owner.hud=NS(speaking=False,state='IDLE',_amp_disp=0.,motion_reduced=False);self.window=Window();self.control=NS(owner=self.owner,window=self.window,active=True,ready=True,strip=None);self.vida=av.VidaAstral(self.control);self.area=app.primaryScreen().availableGeometry();self.mouse=QPoint(400,10)
        for target in (patch.object(av.QCursor,'pos',side_effect=lambda:self.mouse),patch.object(av,'_janela_ativa',return_value=None),patch.object(av,'_cursor_de_texto',return_value=None)):target.start();self.addCleanup(target.stop)

    def test_hides_on_the_edge_and_peeks_when_needed(self):
        self.assertTrue(self.vida.beirada('direita'));self.assertGreater(self.window.geometry().right(),self.area.right());self.assertIn('beirada',self.vida.estado());high=self.window.y()
        self.owner.hud.speaking=True;self.vida.tick();self.assertLessEqual(self.window.geometry().right(),self.area.right());self.owner.hud.speaking=False;self.vida._saiu=time.monotonic()-9;self.vida.tick();self.assertGreater(self.window.geometry().right(),self.area.right())
        for _ in range(6):self.owner.hud.speaking=True;self.vida.tick();self.owner.hud.speaking=False;self.vida._saiu=-9;self.vida.tick()
        self.assertEqual(self.window.y(),high)

    def test_comes_out_when_the_mouse_gets_close(self):
        self.vida.beirada('esquerda');self.assertLess(self.window.x(),self.area.left());self.mouse=self.window.geometry().center();self.vida.tick();self.assertGreaterEqual(self.window.x(),self.area.left())

    def test_dragging_to_the_side_docks_and_to_the_middle_frees(self):
        self.mouse=QPoint(self.area.right(),300);self.vida.arrastado();self.assertEqual(self.vida.modo,'beirada');self.mouse=self.area.center();self.vida.arrastado();self.assertEqual(self.vida.modo,'livre')

    def test_follows_a_window_and_lets_go_when_it_closes(self):
        rect=[100,300,600,700]
        with patch.object(av,'_retangulo',side_effect=lambda handle:tuple(rect) if rect else None):
            self.assertTrue(self.vida.seguir(7));first=self.window.x();rect[0]+=60;rect[2]+=60;self.vida.tick();self.assertEqual(self.window.x(),first+60);rect.clear();self.vida.tick();self.assertEqual(self.vida.modo,'livre')

    def test_fades_in_full_screen_and_returns_as_it_was(self):
        # Padrao: vai para o canto, pequeno e meio apagado. O ajuste "some" o apaga de vez.
        before=self.window.geometry();front=patch.object(av,'_janela_ativa',return_value=(5,(0,0,800,600),True));front.start()
        for _ in range(16):self.vida.tick()
        self.assertAlmostEqual(self.window.opacity,.42);self.assertLessEqual(self.window.width(),150);self.owner.hud.speaking=True
        for _ in range(4):self.vida.tick()
        self.assertGreater(self.window.opacity,.6);front.stop();self.owner.hud.speaking=False
        for _ in range(4):self.vida.tick()
        self.assertAlmostEqual(self.window.opacity,.68);self.assertIsNone(self.vida.guardado);self.assertEqual(self.window.geometry(),before)

    def test_full_screen_follows_the_persons_choice(self):
        from core import ajustes
        for choice,opacity in (('some',.02),('fica',.68)):
            with patch.object(ajustes,'_config',lambda c=choice:{'aj_jogo':c}),patch.object(av,'_janela_ativa',return_value=(5,(0,0,800,600),True)):
                for _ in range(16):self.vida.tick()
                self.assertAlmostEqual(self.window.opacity,opacity)
            with patch.object(ajustes,'_config',lambda c=choice:{'aj_jogo':c}),patch.object(av,'_janela_ativa',return_value=None):
                for _ in range(8):self.vida.tick()
            self.assertAlmostEqual(self.window.opacity,.68)

    def test_moves_off_the_text_being_typed(self):
        spot=self.window.geometry().center()
        with patch.object(av,'_cursor_de_texto',return_value=(spot.x(),spot.y(),spot.x()+2,spot.y()+16)):
            for _ in range(3):self.vida.tick()
        self.assertFalse(self.window.geometry().contains(spot))

    def test_the_eye_follows_the_mouse_only_when_it_moves(self):
        self.vida.tick();count=self.window.view.run.call_count;self.vida.tick();self.assertEqual(self.window.view.run.call_count,count);self.mouse=QPoint(0,500);self.vida.tick();self.assertIn('palco.olhar',self.window.view.run.call_args.args[0])

    def test_undoing_the_mode_leaves_it_whole_on_screen(self):
        self.vida.beirada('direita');self.assertTrue(self.vida.soltar());self.assertLessEqual(self.window.geometry().right(),self.area.right());self.assertFalse(self.vida.soltar())


class News(unittest.TestCase):
    def setUp(self):
        for key in vigia._visto:vigia._visto[key]=None;vigia._conta[key]=0
        tela._itens.clear();self.addCleanup(tela._itens.clear);self.mail=[{'id':'1','de':'Bia','assunto':'Oi','automatico':False}]
        for target in (patch.object(vigia.correio,'dados',return_value={'email':'x'}),patch.object(vigia.correio,'listar',side_effect=lambda *a:{'total':len(self.mail),'mensagens':self.mail}),patch('core.conta_painel.account',return_value=NS(connected=False)),patch.object(vigia,'_whats',return_value=None)):target.start();self.addCleanup(target.stop)

    def test_only_what_arrives_later_is_news(self):
        self.assertEqual(vigia.olhar(),(1,[]));self.mail.insert(0,{'id':'2','de':'Ana','assunto':'Chegou?','automatico':False});total,fresh=vigia.olhar();self.assertEqual((total,[row['de'] for row in fresh]),(2,['Ana']));self.assertEqual(vigia.olhar()[1],[])

    def test_ads_never_interrupt(self):
        vigia.olhar();self.mail.insert(0,{'id':'3','de':'Loja','assunto':'Promo','automatico':True});self.assertEqual(vigia.olhar()[1],[])

    def test_the_notice_leaves_by_itself(self):
        player=Mock();player.on_gui.side_effect=lambda run,seconds=5:run();player._win._spectro_controller=NS(active=False,window=None);timers=[]
        with patch.object(tela.threading,'Timer',side_effect=lambda seconds,run:timers.append(run) or Mock()):vigia.mostrar(player,2,[{'fonte':'email','de':'Ana','texto':'Oi'}])
        self.assertIn('aviso',tela.itens());timers[0]();self.assertNotIn('aviso',tela.itens())


class FileScene(unittest.TestCase):
    def setUp(self):tela._itens.clear();self.addCleanup(tela._itens.clear)

    def test_shows_what_really_happened(self):
        with patch.object(tela.threading,'Timer'):
            self.assertTrue(cena_pc.arquivos({'acao':'criar_pasta'},{'ok':True,'criadas':['/x/Fotos']},Mock()));item=tela.itens()['arquivos']['dados']['itens'][0];self.assertEqual((item['nome'],item['tipo'],item['estado']),('Fotos','pasta','novo'))
            cena_pc.arquivos({'acao':'apagar'},{'ok':True,'apagados':['a.pdf'],'onde':'Lixeira'},Mock());self.assertEqual(tela.itens()['arquivos']['dados']['itens'][0]['estado'],'apagado')
            tela._itens.clear();self.assertFalse(cena_pc.arquivos({'acao':'apagar'},{'ok':False,'error':'em uso'},Mock()));self.assertEqual(tela.itens(),{})


if __name__=='__main__':unittest.main()
