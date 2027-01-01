"""Cada pedido do modelo chega na ferramenta certa, passando por tudo o que existe no meio."""
import unittest
from unittest.mock import patch
from PIL import Image
from tests.caminho import jarvis,usar


def tela():
    image=Image.new('RGB',(1200,700),'white');image.paste((20,90,200),(900,600,1060,650));return image


class Eyes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.live=jarvis()

    def setUp(self):
        from core import olhos,visao
        self.front={'handle':9,'title':'Relatório - Word','app':'WINWORD.EXE','rect':(0,0,1200,700)};self.camera=[];self.asked=[]
        def camera():self.camera.append(1);raise RuntimeError('Camera index 0 could not be opened.')
        def ask(messages,functions):self.asked.append(messages);return {'content':'{"achei":true,"caixa":[857,750,928,883],"nome":"botão Salvar"}' if 'JSON' in messages[0]['content'] else 'Um documento do Word com um erro de ortografia.'}
        for item in (patch.object(visao,'windows',lambda:([self.front],[])),patch.object(visao,'monitor',lambda point=None:(0,0,1200,700)),patch.object(visao,'_por_mss',lambda box:tela()),patch.object(olhos,'read_window',lambda *a,**k:[olhos.Element('Arquivo','botão',(10,10,70,34),True,'windows',9)]),patch.object(olhos,'read_text',lambda *a:[]),patch('core.ajudante.ask',ask),patch('main._capture_camera',camera)):item.start();self.addCleanup(item.stop)
        self.live._vision_busy=False;self.live._vision_last_time=0

    def test_looking_at_the_screen_never_touches_the_camera(self):
        for said,args in (('olha minha tela',{}),('tem erro aí?',{'onde':'tela'}),('olha isso aqui',{'onde':'janela','procurar':'erro'}),('o que é isso?',{'onde':'camera'}),('olha a tela',{'onde':'monitor'})):
            out=usar(self.live,'olhar',said,**args);self.assertTrue(out.get('ok'),(said,out));self.assertEqual(out['janela_da_frente']['titulo'],'Relatório - Word',said);self.assertIn('Um documento do Word',out['o_que_esta_na_tela']);self.assertIn('1 Arquivo (botão)',out['itens'])
        self.assertEqual(self.camera,[]);self.assertTrue(self.live.session.send_realtime_input.await_count)

    def test_camera_opens_only_when_the_person_speaks_of_it(self):
        out=usar(self.live,'olhar','me vê pela câmera',onde='camera');self.assertEqual(self.camera,[1]);self.assertNotIn('janela_da_frente',out)

    def test_finds_by_sight_what_no_text_names(self):
        from core import maos
        usar(self.live,'olhar','olha a tela');x,y,item,_=maos.locate('ícone de salvar azul');self.assertTrue(900<=x<=1060 and 600<=y<=650,(x,y));self.assertEqual(item.source,'visao')

    def test_second_and_third_way_to_capture(self):
        from core import visao
        black=lambda box:Image.new('RGB',(1200,700));boom=lambda box:(_ for _ in ()).throw(OSError('negado'))
        with patch.object(visao.os,'name','nt'),patch.object(visao,'_por_mss',boom),patch.object(visao,'_por_pillow',black),patch.object(visao,'_por_gdi',lambda box:tela()):image,_=visao.grab();self.assertEqual((image.getpixel((950,620)),visao.ultima['por']),((20,90,200),'gdi'))
        with patch.object(visao.os,'name','nt'),patch.object(visao,'_por_mss',boom),patch.object(visao,'_por_pillow',boom),patch.object(visao,'_por_gdi',boom),self.assertRaisesRegex(ValueError,'não deixou capturar'):visao.grab()


class Everything(unittest.TestCase):
    """Nenhuma ferramenta que o modelo ve pode cair no vazio nem no galho de outra."""
    def test_each_declared_tool_reaches_its_own_handler(self):
        import main
        live=jarvis();names={item['name'] for item in main.TOOL_DECLARATIONS}|{item['name'] for item in live._action_registry.get_tool_declarations()}|{item['name'] for item in live._plugin_registry.get_tool_declarations()};calls=[]
        def run(name,args,*a,**k):calls.append(name);return '{"ok":true}'
        direct=('save_memory','recall_memory','undo','olhar','fazer','habilidade','close_camera','system_status','manage_monitor','shutdown_jarvis','screen_process','mais_ferramentas')
        with patch.object(live._action_registry,'run',run),patch.object(live._plugin_registry,'run',lambda name,args,**k:run(name,args)):
            for name in sorted(names):
                if name in direct:continue
                calls.clear();usar(live,name,'teste');self.assertIn(name,calls,name)


if __name__=='__main__':unittest.main()
