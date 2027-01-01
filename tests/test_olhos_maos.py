"""Ver, numerar, achar e agir: o alvo certo, e a verdade sobre o que mudou."""
import unittest
from unittest.mock import Mock,patch
from core import maos,marcas,olhos
from core.olhos import Element,Scene

TELA=(0,0,1920,1080)


def item(name,kind='botão',rect=(10,10,110,40),window=1,active=True,source='windows'):return Element(name,kind,rect,active,source,window)


class Eyes(unittest.TestCase):
    def test_only_useful_things_are_numbered_in_reading_order(self):
        rows=[item('Salvar',rect=(500,500,600,530)),item('Abrir',rect=(10,10,110,40)),item('',kind='item'),item('Fundo',kind='texto',rect=(0,0,1900,1000),active=False),item('Fora',rect=(5000,10,5100,40)),item('Abrir',rect=(12,11,111,41))]
        kept=olhos.tidy(rows,TELA,1);self.assertEqual([(row.number,row.name) for row in kept],[(1,'Abrir'),(2,'Salvar')])

    def test_text_read_from_the_image_does_not_repeat_controls(self):
        rows=[item('Salvar arquivo',rect=(100,100,260,130)),item('Salvar arquivo','texto',(105,104,240,126),source='leitura'),item('Preço: 10','texto',(700,700,800,720),source='leitura')]
        self.assertEqual([row.name for row in olhos.tidy(rows,TELA,1)],['Salvar arquivo','Preço: 10'])

    def test_finds_by_number_and_by_words(self):
        scene=Scene(TELA,olhos.tidy([item('Salvar como',rect=(10,10,110,40)),item('Salvar',rect=(200,10,300,40)),item('Cancelar',rect=(400,10,500,40)),item('Ligar para Maria','link',(10,300,200,320))],TELA,1),{'handle':1,'title':'X','app':'x','rect':(0,0,800,600)})
        self.assertEqual(olhos.find('2',scene)[0].name,'Salvar');self.assertEqual(olhos.find('o botão salvar',scene)[0].name,'Salvar');self.assertEqual(olhos.find('maria',scene)[0].name,'Ligar para Maria')
        missing,near=olhos.find('excluir tudo',scene);self.assertIsNone(missing);self.assertIsNone(olhos.find('99',scene)[0])

    def test_numbered_picture_and_report(self):
        from PIL import Image
        scene=Scene(TELA,olhos.tidy([item('Salvar')],TELA,1),{'handle':1,'title':'Editor','app':'e.exe','rect':(0,0,800,600)},[],Image.new('RGB',(1920,1080),'white'));picture=olhos.numbered(scene);self.assertEqual(picture.size,(1920,1080));self.assertNotEqual(picture.getpixel((10,10)),(255,255,255))
        report=olhos.report(scene);self.assertEqual(report['itens'],['1 Salvar (botão)']);self.assertEqual(report['janela_da_frente']['programa'],'e.exe')

    def test_password_fields_never_reveal_a_name(self):
        field=Element('campo de senha','campo',(0,0,200,30),True,'windows',1,secret=True);self.assertEqual(olhos.tidy([field],TELA,1)[0].name,'campo de senha')


class Hands(unittest.TestCase):
    def test_positions(self):
        self.assertEqual(maos.spot('0.5,0.5',(0,0,1001,501)),(500,250));self.assertEqual(maos.spot('50%, 100%',(0,0,1001,501)),(500,500));self.assertIsNone(maos.spot('Salvar',TELA));self.assertEqual(maos.spot('0,0',(1920,0,3840,1080)),(1920,0))

    def test_keys(self):
        self.assertEqual(maos.codes('ctrl+shift+esc'),[0x11,0x10,0x1B]);self.assertEqual(maos.codes('Alt + Tab'),[0x12,0x09]);self.assertEqual(maos.codes('f5'),[0x74])
        with self.assertRaises(ValueError):maos.codes('ctrl+foguete')

    def scene(self,names,title='Editor'):return Scene(TELA,[item(name) for name in names],{'handle':1,'title':title,'app':'e.exe','rect':(0,0,800,600)})

    def test_reports_what_changed(self):
        before={'title':'Editor','names':{'salvar'},'shown':['Salvar']}
        with patch.object(maos.time,'sleep'),patch.object(olhos,'observe',return_value=self.scene(['Nome do arquivo','Confirmar'],'Salvar como')):out=maos.changes(before)
        self.assertEqual(out['janela_agora'],'Salvar como');self.assertEqual(out['apareceu'],['Nome do arquivo','Confirmar']);self.assertEqual(out['sumiu'],['Salvar'])
        with patch.object(maos.time,'sleep'),patch.object(olhos,'observe',return_value=self.scene(['Salvar'])):self.assertIn('Nada visível mudou',maos.changes(before,seconds=0)['nota'])

    def test_click_goes_to_the_center_of_the_target(self):
        scene=self.scene(['Salvar']);scene.elements[0].number=1;scene.at=maos.time.monotonic();olhos.remember(scene)
        with patch.object(maos,'WINDOWS',True),patch.object(olhos,'observe',return_value=scene),patch('core.visao.windows',return_value=([scene.front],[])),patch.object(maos,'front'),patch.object(maos,'click') as click,patch.object(maos,'changes',return_value={}),patch('core.presenca.clear',return_value=''),patch.object(maos,'_show'):
            answer=maos.comando({'acao':'clicar','alvo':'1'});self.assertEqual(answer,{'ok':True,'feito':'cliquei em Salvar'});click.assert_called_once_with(60,25,'left',1)
            self.assertFalse(maos.comando({'acao':'clicar','alvo':'77'})['ok'])

    def test_old_numbers_are_refused(self):
        scene=self.scene(['Salvar']);scene.at=maos.time.monotonic()-999;olhos.remember(scene)
        with self.assertRaisesRegex(ValueError,'olhar antigo'):maos.locate('1')


class Marks(unittest.TestCase):
    def test_regions(self):self.assertEqual(marcas.region('0.1,0.2,0.3,0.4',(0,0,1000,500)),(100,100,400,300));self.assertIsNone(marcas.region('Salvar',TELA))

    def test_marks_by_number_window_and_region(self):
        scene=Scene(TELA,[item('Salvar')],{'handle':1,'title':'Editor','app':'e.exe','rect':(0,0,800,600)});scene.elements[0].number=1;scene.at=marcas.time.monotonic();olhos.remember(scene)
        with patch('core.visao.windows',return_value=([scene.front],[])):self.assertEqual(marcas.alvos('1; janela'),[((10,10,110,40),'Salvar'),((0,0,800,600),'Editor')]);self.assertEqual(marcas.alvos('0,0,0.5,0.5')[0][0],(0,0,960,540))

    def test_moves_away_before_marking_and_tells(self):
        player=Mock();player.on_gui.side_effect=lambda run,seconds=5:run()
        with patch.object(marcas,'alvos',return_value=[((0,0,10,10),'Salvar')]),patch('core.presenca.clear',return_value='Saí da frente.'),patch.object(marcas,'quadro') as board:
            answer=marcas.comando({'forma':'circulo','alvo':'1'},player);self.assertTrue(answer['ok']);self.assertEqual(answer['aviso'],'Saí da frente.');board.return_value.add.assert_called_once()


if __name__=='__main__':unittest.main()
