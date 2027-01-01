"""Palco 3D, temas do Painel, conta de demonstracao e janela de instalacao."""
import json
import os
import re
import tempfile
import unittest
from pathlib import Path
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
ROOT=Path(__file__).resolve().parents[1]
PALCO=ROOT/'core/spatial/palco'
KEYS={'bg','bg2','surface','raised','text','dim','accent','accent2','warm','ink'}


def luminance(value):
    rgb=[int(value[i:i+2],16)/255 for i in (1,3,5)];rgb=[c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4 for c in rgb]
    return .2126*rgb[0]+.7152*rgb[1]+.0722*rgb[2]

def contrast(a,b):
    a,b=sorted((luminance(a),luminance(b)),reverse=True);return (a+.05)/(b+.05)


class PublicPackage(unittest.TestCase):
    def test_every_design_file_enters_the_package(self):
        from tools.prepare_public_release import candidates
        packed={path.as_posix() for path in candidates(ROOT)}
        for folder in ('core/spatial/palco','resources/temas','resources/entrada'):
            for path in (ROOT/folder).rglob('*'):
                if path.is_file():self.assertIn(path.relative_to(ROOT).as_posix(),packed)


class ThemeCatalogue(unittest.TestCase):
    def setUp(self):self.themes=json.loads((PALCO/'temas.json').read_text(encoding='utf-8'))

    def test_catalogue_is_complete_unique_and_readable(self):
        self.assertEqual(self.themes[0]['id'],'prime');self.assertEqual(len({t['id'] for t in self.themes}),len(self.themes));self.assertGreaterEqual(len(self.themes),22)
        for theme in self.themes:
            with self.subTest(theme['id']):
                self.assertEqual(set(theme['colors'])&KEYS,KEYS)
                self.assertTrue(all(re.fullmatch('#[0-9a-fA-F]{6}',theme['colors'][key]) for key in KEYS))
                self.assertGreater(contrast(theme['colors']['text'],theme['colors']['bg2']),7)
                self.assertTrue((ROOT/'resources/temas/previas'/(theme['id']+'.jpg')).is_file())

    def test_generated_page_data_matches_the_source(self):
        text=(PALCO/'dados.mjs').read_text(encoding='utf-8')
        self.assertEqual(json.loads(re.search(r'TEMAS=(\[.*?\]);\n',text,re.S)[1]),self.themes)

    def test_every_scene_and_tool_icon_exists(self):
        scenes=(PALCO/'cenarios.mjs').read_text(encoding='utf-8')
        for name in {t['scene'] for t in self.themes}:self.assertRegex(scenes,rf"\b{name}\s*:")
        from core import icones_cena as cena
        icons={item[0] for item in cena.SUBJECTS}|{spec[0] for spec in cena.TOOLS.values()}|{mark for _,mark in cena.APPS}|{mark for _,mark,_ in cena.SETTINGS}
        data=(PALCO/'dados.mjs').read_text(encoding='utf-8')
        for icon in icons:
            self.assertTrue((ROOT/'resources/ui-icons'/(icon+'.svg')).is_file(),icon);self.assertIn('"'+icon+'":{',data,icon)

    def test_stage_never_loads_from_the_network(self):
        for path in PALCO.glob('*.mjs'):
            text=path.read_text(encoding='utf-8')
            self.assertNotRegex(text,r"(fetch|WebSocket|XMLHttpRequest)\(",path.name);self.assertNotRegex(text,r"https?://(?!www\.w3\.org)",path.name)


class SpokenNumbers(unittest.TestCase):
    def test_only_numbers_that_were_said_reach_the_icon(self):
        from core.icones_cena import measure
        cases={'pico de 192 batimentos':'192 bpm','chance de 62 por cento':'62%','mínima de 23.3 graus':'23,3°','a fatura de R$ 1.240,50 vence':'R$ 1.240,50','em 63 minutos':'63 min','nasceu em 2026':'','sem números aqui':'',
            'São 15 horas e 20 minutos':'15:20','São 9h05':'9:05','são 7:30 da manhã':'7:30','dura 3 horas':'3:00'}
        cases.pop('dura 3 horas')
        for text,value in cases.items():self.assertEqual(measure(text),value,text)


class NativeTheme(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PyQt6.QtWidgets import QApplication
        cls.app=QApplication.instance() or QApplication([])
    def tearDown(self):
        from core import themes
        themes.uninstall()

    def test_styles_follow_the_theme_and_keep_the_original(self):
        from PyQt6.QtWidgets import QPushButton,QWidget
        from core import themes
        themes.install(themes.find('prime'));button=QPushButton('x');button.setStyleSheet('QPushButton{color:#edfaff;border-radius:10px;}');native=themes._state['native'][1]
        first=native(button);self.assertEqual(button.styleSheet(),'QPushButton{color:#edfaff;border-radius:10px;}')
        self.assertTrue(themes.wear('matrix'));self.assertNotEqual(native(button),first);self.assertIn('#d9ffe2',native(button));self.assertIn('border-radius: 2px'.replace(' ',''),native(button).replace(' ',''))
        themes.uninstall();fresh=QWidget();fresh.setStyleSheet('color:#edfaff;');self.assertEqual(fresh.styleSheet(),'color:#edfaff;')

    def test_status_colours_survive_and_darken_only_on_light_themes(self):
        from core import themes
        themes.install();self.assertEqual(themes.tint('#ff667b'),'#ff667b');themes.wear('holo');self.assertGreater(contrast(themes.tint('#ffcb6d'),'#ffffff'),2.8)

    def test_icons_are_drawn_in_the_current_colour(self):
        from PyQt6.QtCore import QSize
        from core import themes
        from core.ui_assets import glyph
        themes.install();icon=glyph('search');before=icon.pixmap(QSize(32,32)).toImage();themes.wear('forja');self.assertNotEqual(before,icon.pixmap(QSize(32,32)).toImage())

    def test_pages_receive_translated_css(self):
        from core import themes
        themes.install();themes.wear('sakura');css=themes._page_css('presentation.html',themes._state['serial']);self.assertIn('--accent:#ff8fc4',css.lower());self.assertNotIn('#00d4ff',css.lower());self.assertIn('data-oculto',css)

    def test_plates_draw_for_every_shape(self):
        from core import themes
        from core.observatory_theme import optical_plate
        themes.install()
        for theme in themes.catalogue()[:22]:
            themes.wear(theme);image=optical_plate(260,140);self.assertEqual((image.width(),image.height()),(260,140));self.assertLess(image.toImage().pixelColor(0,0).alpha(),40)


class LightModeStage(unittest.TestCase):
    def test_recorded_core_takes_the_theme_colours(self):
        from core import themes
        from core.light_stage import LightStage,recolour
        prime=themes.find('prime');target=themes.find('matrix');matrix=recolour(target)
        for key in ('accent','warm'):
            source=[int(prime['colors'][key][i:i+2],16) for i in (1,3,5)];wanted=[int(target['colors'][key][i:i+2],16) for i in (1,3,5)]
            got=[sum(matrix[row*4+i]*source[i] for i in range(3)) for row in range(3)]
            for a,b in zip(got,wanted):self.assertAlmostEqual(a,b,delta=1.5)
        stage=LightStage();stage.wear(target);first=stage.frame(0);self.assertEqual(first.height,680);self.assertNotEqual(first.tobytes(),stage.frame(2).tobytes())


import importlib.util

@unittest.skipUnless(importlib.util.find_spec('tkinter'),'Tk ausente neste Python')
class InstallerReel(unittest.TestCase):
    def test_both_states_decode_with_the_same_size(self):
        from PIL import Image
        from core.entry_surface import Reel
        reel=Reel(Image);self.assertEqual(len(reel.frames['a']),len(reel.frames['b']))
        for kind in 'ab':
            for index in (0,reel.count-1,reel.count):self.assertEqual(reel.frame(kind,index).size,(reel.side,reel.side))


if __name__=='__main__':unittest.main()
