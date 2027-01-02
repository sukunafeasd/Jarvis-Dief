"""A tela da pessoa e montada janela por janela, sem mexer na do Jarvis, e com cada ponto no lugar."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from PIL import Image,ImageDraw
from core import visao

BOX=(0,0,400,300)


def janela(color,size,border=7,mark=None):
    """Como o PrintWindow devolve: com a moldura invisivel, preta, em volta."""
    image=Image.new('RGB',(size[0]+2*border,size[1]+border),'black');ImageDraw.Draw(image).rectangle((border,0,border+size[0]-1,size[1]-1),fill=color)
    if mark:image.putpixel((border+mark[0],mark[1]),(255,255,255))
    return image


class Montagem(unittest.TestCase):
    def test_windows_are_stacked_in_order_and_points_land_exactly(self):
        shots={1:(janela('red',(200,100),mark=(10,20)),43,50),2:(janela('blue',(400,300),mark=(0,0)),-7,0)}
        out=visao.por_janelas(BOX,[{'handle':1,'rect':(50,50,250,150)},{'handle':2,'rect':(0,0,400,300)}],uma=shots.get)
        self.assertEqual(out.getpixel((60,70)),(255,255,255));self.assertEqual(out.getpixel((50,50)),(255,0,0));self.assertEqual(out.getpixel((249,149)),(255,0,0));self.assertEqual(out.getpixel((250,150)),(0,0,255));self.assertEqual(out.getpixel((49,50)),(0,0,255))

    def test_desktop_appears_behind_when_windows_do_not_cover_the_screen(self):
        desk=Image.new('RGB',(400,300),'green');desk.putpixel((399,299),(0,0,0));shots={1:(janela('red',(200,100),mark=(1,1)),43,50)}
        out=visao.por_janelas(BOX,[{'handle':1,'rect':(50,50,250,150)}],uma=shots.get,fundo=lambda:(desk,0,0));self.assertEqual(out.getpixel((300,200)),(0,128,0));self.assertEqual(out.getpixel((100,100)),(255,0,0))

    def test_gives_up_instead_of_showing_a_blank_window(self):
        self.assertIsNone(visao.por_janelas(BOX,[],uma=None));self.assertIsNone(visao.por_janelas(BOX,[{'handle':1,'rect':(0,0,400,300)}],uma=lambda handle:(Image.new('RGB',(414,307)),-7,0)))

    def test_other_monitor_windows_are_ignored(self):
        shots={2:(janela('blue',(400,300),mark=(0,0)),-7,0)}
        out=visao.por_janelas(BOX,[{'handle':9,'rect':(1000,0,1400,300)},{'handle':2,'rect':(0,0,400,300)}],uma=shots.get);self.assertEqual(out.getpixel((200,200)),(0,0,255))


if __name__=='__main__':unittest.main()
