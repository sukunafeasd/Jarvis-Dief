"""Nenhuma tela preta entre a janela aparecer e a primeira pintura."""
import os
import subprocess
import sys
import time
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from PyQt6.QtCore import QCoreApplication
from PyQt6.QtWidgets import QApplication,QWidget
from core import painel_login,video


class SemPreto(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])

    def _esperar(self,ready,limit=3):
        until=time.monotonic()+limit
        while time.monotonic()<until and not ready():QCoreApplication.processEvents();time.sleep(.005)
        return ready()

    def _mostrar(self,pintura,atraso=0):
        calls=[];window=QWidget();window.resize(80,60);self.addCleanup(window.deleteLater)
        class Lento(QWidget):
            def paintEvent(self,event):time.sleep(atraso);calls.append('pintou')
        inner=Lento(window);inner.resize(80,60)
        with patch.object(video.os,'name','nt'),patch.object(video,'_dwm',lambda w,attribute,value:calls.append((attribute,value)) or True):
            hidden=video.sem_piscar(window,window.show,150,inner if pintura else None);shown=self._esperar(lambda:(13,0) in calls)
        self.assertTrue(hidden);self.assertTrue(shown);return calls

    def test_window_is_revealed_only_after_the_first_paint(self):
        calls=self._mostrar(True,.4);self.assertLess(calls.index((13,1)),calls.index('pintou'));self.assertLess(calls.index('pintou'),calls.index((13,0)))

    def test_window_without_a_watched_piece_still_comes_back(self):self.assertIn((13,0),self._mostrar(False))

    def test_window_shows_normally_when_it_cannot_be_hidden(self):
        window=QWidget();self.addCleanup(window.deleteLater)
        with patch.object(video.os,'name','nt'),patch.object(video,'_dwm',side_effect=OSError):self.assertFalse(video.sem_piscar(window,window.show))
        self.assertTrue(window.isVisible())

    def test_first_recorded_frame_does_not_load_every_image_format(self):
        code='import sys;from core import light_stage;s=light_stage.LightStage();s.world=s.source.resize((light_stage.WIDTH,s.source.height));s.frame(0);print(len([m for m in sys.modules if m.startswith("PIL.") and m.endswith("ImagePlugin")]))'
        out=subprocess.run([sys.executable,'-c',code],cwd=ROOT,capture_output=True,text=True,timeout=40);self.assertEqual(out.returncode,0,out.stderr[-400:]);self.assertLess(int(out.stdout),12)

    def test_site_loading_text_stays_hidden_until_the_card_exists(self):
        self.assertIn(':root:not(.jarvis-pronto) body',painel_login.CSS);self.assertIn("classList.add('jarvis-pronto')",painel_login.DRESS)


if __name__=='__main__':unittest.main()
