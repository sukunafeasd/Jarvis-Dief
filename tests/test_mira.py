"""Onde clicar: o controle que faz o que a pessoa quer, e nao o texto que ela disse."""
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM','offscreen');sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from PIL import Image,ImageDraw
from core import mira,olhos
from core.olhos import Element,Scene

TELA=(0,0,1600,900);FRENTE={'handle':7,'title':'Músicas','app':'player.exe','rect':TELA}


def cena(*rows,app='player.exe',image=None,frente=7):
    items=[Element(name,kind,rect,kind!='texto','windows' if kind!='lido' else 'leitura',window) for name,kind,rect,window in ((*row,7)[:4] for row in rows)]
    for n,item in enumerate(items,1):item.number=n;item.kind='texto' if item.kind=='lido' else item.kind
    return Scene(TELA,items,{**FRENTE,'app':app,'handle':frente},[],image,0)


def lista(*musicas,play='Tocar'):
    """Uma lista com o play na ponta de cada linha."""
    rows=[('Tocar','botão',(40,60,110,130))]
    for n,name in enumerate(musicas):y=200+n*60;rows+=[(play,'botão',(60,y,90,y+30)),(name,'link',(120,y+2,420,y+26)),('Mais opções','botão',(1400,y,1430,y+30)),('Curtir','botão',(1300,y,1330,y+30))]
    return cena(*rows)


class Intencao(unittest.TestCase):
    def test_what_the_person_wants_to_happen(self):
        for alvo,para,dito,wanted in (
            ('play da música Evidências','','',('tocar','evidencias')),('Evidências','tocar a música','',('tocar','evidencias')),('Evidências','','toca evidências aí pra mim',('tocar','evidencias')),
            ('contrato.pdf','apagar esse arquivo','',('apagar','contrato pdf')),('aba Contratos','fechar','',('fechar','contratos')),('botão Salvar','','',('','salvar')),('foto da praia','','muda o nome da foto da praia',('editar','praia')),
            # A fala e sobre outra coisa: nao contamina o alvo.
            ('Configurações','','toca uma música',('','configuracoes'))):
            with self.subTest(alvo+' '+para+dito):self.assertEqual(mira.intencao(alvo,para,dito),wanted)


class Controles(unittest.TestCase):
    def tiro(self,scene,alvo,para='',dito=''):
        with patch.object(mira,'olhando',return_value=(None,'')),patch.object(mira,'_desvenda',return_value=None):return mira.resolver(alvo,scene,para,dito)[0]

    def test_play_is_the_button_of_that_row(self):
        scene=lista('Construção','Evidências','Oceano')
        shot=self.tiro(scene,'Evidências','tocar a música');self.assertEqual(shot.item.rect,(60,260,90,290));self.assertEqual(shot.ancora.name,'Evidências')
        self.assertEqual(self.tiro(scene,'Oceano','','curte a oceano').item.rect,(1300,320,1330,350));self.assertEqual(self.tiro(scene,'três pontinhos da Construção').item.rect,(1400,200,1430,230))

    def test_button_that_says_whose_it_is_wins(self):
        scene=cena(('Tocar Evidências de Chitãozinho','botão',(60,500,90,530)),('Evidências','link',(120,200,300,220)),('Tocar','botão',(60,200,90,230)))
        self.assertEqual(self.tiro(scene,'Evidências','tocar').item.name,'Tocar Evidências de Chitãozinho')

    def test_exact_name_still_goes_straight(self):
        scene=lista('Oceano');scene.elements.append(Element('Baixar','botão',(900,20,990,50),True,'windows',7,99));self.assertEqual(self.tiro(scene,'Baixar').item.name,'Baixar');self.assertEqual(self.tiro(scene,'Oceano','abrir a página dela').item.name,'Oceano')

    def test_row_without_button_gets_the_mouse_first_then_two_clicks(self):
        scene=cena(('1','texto',(60,200,80,220)),('Evidências','link',(120,200,300,220)),app='Spotify.exe')
        with patch.object(mira,'_desvenda',return_value=mira.Tiro(Element('Tocar Evidências','botão',(60,200,80,220)))) as hover:shot=mira.resolver('Evidências',scene,'tocar')[0];hover.assert_called_once();self.assertEqual(shot.item.name,'Tocar Evidências')
        shot=self.tiro(scene,'Evidências','tocar');self.assertEqual((shot.item.name,shot.gesto),('Evidências','duplo_clique'))

    def test_desktop_icon_opens_with_two_clicks(self):
        scene=cena(('Lixeira','item',(10,10,90,110),3),('Arquivo','item',(300,300,360,320),7));self.assertEqual(self.tiro(scene,'Lixeira').gesto,'duplo_clique');self.assertEqual(self.tiro(scene,'Arquivo').gesto,'clicar')


class Olhando(unittest.TestCase):
    """Sem controles informados: a linha vem do texto lido e os botoes, do desenho."""
    @classmethod
    def setUpClass(cls):
        cls.image=Image.new('RGB',TELA[2:],'#121212');draw=ImageDraw.Draw(cls.image);cls.rows=[]
        for n,name in enumerate(('Construção','Evidências','Oceano','Anunciação')):
            y=200+n*62;draw.ellipse((60,y,92,y+32),outline='#888',width=2);draw.polygon([(71,y+8),(71,y+24),(84,y+16)],fill='#fff');draw.rectangle((1300,y+6,1320,y+26),fill='#999');cls.rows.append((name,'lido',(130,y+6,130+len(name)*11,y+26)))
            draw.rectangle((130,y+8,130+len(name)*11,y+24),fill='#555')
    def scene(self):return cena(*self.rows,image=self.image)

    def test_drawings_are_measured_exactly(self):
        boxes=mira.pecas(self.image,(0,240,1600,310),[row[2] for row in self.rows]);self.assertEqual(len(boxes),2,boxes);a,b=boxes;self.assertTrue(abs((a[0]+a[2])/2-76)<3 and abs((a[1]+a[3])/2-278)<3,a);self.assertTrue(abs((b[0]+b[2])/2-1310)<3,b)

    def test_model_only_picks_the_number_and_the_row_is_never_wrong(self):
        seen=[]
        def ask(messages,_):seen.append(messages[1]['content'][0]['text']);return {'content':'{"porque":"play da linha","numero":1,"gesto":"clicar","nome":"play"}'}
        for name,y in (('Evidências',278),('Anunciação',402)):
            shot,_=mira.olhando('tocar '+name,self.scene(),ask);self.assertTrue(abs(shot.item.center[0]-76)<3 and abs(shot.item.center[1]-y)<3,shot)
        self.assertEqual(len(seen),2)

    def test_answer_that_makes_no_sense_is_not_a_click(self):
        for reply in ('não sei','{"numero":99}','{"achei":false,"vejo":"uma lista"}','{"caixa":[1,2]}',''):
            with self.subTest(reply):self.assertIsNone(mira.olhando('zebra roxa',self.scene(),lambda *_:{'content':reply})[0])


class DeuCerto(unittest.TestCase):
    def test_small_change_is_noticed_and_dangerous_is_never_repeated(self):
        from core import maos
        a=Image.new('L',(320,180),20);b=a.copy();ImageDraw.Draw(b).rectangle((10,10,40,40),fill=200);self.assertEqual(mira.mudou(a,a),0);self.assertGreater(mira.mudou(a,b),.01);self.assertIsNone(mira.mudou(a,None))
        scene=lista('Oceano');row=next(item for item in scene.elements if item.name=='Oceano');clicks=[]
        with patch.object(mira,'retrato',return_value=a),patch.object(maos,'click',lambda *k,**kw:clicks.append((k,kw))),patch.object(maos,'changes',return_value={'apareceu':['Pausar']}),patch.object(maos,'_show'):
            shot=mira.Tiro(scene.elements[1],intencao='tocar',ancora=row);out=maos._insistir(shot,scene,None,{},{'nota':'nada'},a,(75,215));self.assertEqual(clicks[0][1],{'times':2});self.assertIn('segunda_tentativa',out)
            clicks.clear()
            for intent in ('apagar','enviar','adicionar'):shot.intencao=intent;self.assertEqual(maos._insistir(shot,scene,None,{},{'nota':'nada'},a,(75,215)),{'nota':'nada'})
            self.assertEqual(clicks,[])


if __name__=='__main__':unittest.main()
