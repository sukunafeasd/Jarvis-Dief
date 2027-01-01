"""Abrir telas: prontas de fundo, com movimento e sem prender o resto."""
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import ui
from PyQt6.QtCore import QEvent,Qt
from PyQt6.QtGui import QKeyEvent
from PyQt6.QtWidgets import QApplication,QLabel,QPushButton,QVBoxLayout,QWidget
from core import acesso


class Opening(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])

    def setUp(self):
        self.folder=tempfile.TemporaryDirectory();self.addCleanup(self.folder.cleanup);self.config=Path(self.folder.name)/'config.json';self.config.write_text('{"user_name":"Ana"}')
        for item in (patch.object(ui,'API_FILE',self.config),patch.object(acesso,'liberado',lambda:True)):item.start();self.addCleanup(item.stop)
        self.window=ui.MainWindow(str(ui.BASE_DIR/'core/face_model.obj'));self.window.isVisible=lambda:True;self.addCleanup(self._close)

    def _close(self):
        hub=self.window._settings_hub if getattr(self.window,'_settings_hub',None) else None
        if hub:hub._leaving=True;hub.close();hub.deleteLater()
        self.window.close();self.window.deleteLater();self.app.processEvents()

    def spin(self,seconds,until=lambda:False):
        end=time.monotonic()+seconds
        while time.monotonic()<end and not until():self.app.processEvents();time.sleep(.002)

    def test_is_built_little_by_little_and_opening_is_immediate(self):
        self.window._aquecer_configs();hub=self.window._settings_hub;self.assertFalse(hub.pronta);self.assertFalse(hub.isVisible());self.spin(6,lambda:hub.pronta);self.assertTrue(hub.pronta);self.assertEqual(hub.tabs.count(),10)
        self.spin(3,lambda:not hub._calor.isActive());begin=time.perf_counter();self.window._toggle_drawer(True);took=time.perf_counter()-begin;self.assertIs(self.window._settings_hub,hub);self.assertTrue(hub.isVisible());self.assertLess(took,.25)
        self.spin(.25);self.assertTrue(hub._camada.isVisible());self.spin(2,lambda:not hub._camada.isVisible());self.assertFalse(hub._camada.isVisible())

    def test_same_screen_comes_back_with_what_changed(self):
        self.window._toggle_drawer(True);hub=self.window._settings_hub;self.spin(.1);hub.open_page('tuning');hub.close();self.assertFalse(hub.isVisible());self.config.write_text('{"user_name":"Beto"}')
        self.window._toggle_drawer(True);self.assertIs(self.window._settings_hub,hub);self.assertEqual((hub.name.text(),hub.navigation.currentRow(),hub.pending_changes()),('Beto',0,False));from core import conexoes;self.assertIn(hub.services_page._avisar,conexoes._ouvintes)

    def test_opening_while_still_building_finishes_it(self):
        self.window._aquecer_configs();self.window._open_settings_tab('connections');hub=self.window._settings_hub;self.assertTrue(hub.pronta);self.assertEqual(hub.navigation.currentRow(),hub.page_indices['connections'])

    def test_reduced_motion_opens_still(self):
        self.config.write_text('{"reduce_motion":true}');self.window._toggle_drawer(True);self.spin(.1);self.assertIsNone(getattr(self.window._settings_hub,'_camada',None))

    def test_new_account_or_theme_drops_the_hidden_screen(self):
        self.window._toggle_drawer(True);hub=self.window._settings_hub;self.window._descartar_configs();self.assertIs(self.window._settings_hub,hub);hub._leaving=True;hub.close();self.window._descartar_configs();self.assertIsNone(self.window._settings_hub)

    def test_global_filter_ignores_what_it_does_not_use(self):
        label=QLabel(self.window);event=QEvent(QEvent.Type.Paint)
        with patch.object(ui.MainWindow,'isAncestorOf',side_effect=AssertionError('caro')):self.assertFalse(self.window.eventFilter(label,event))
        key=QKeyEvent(QEvent.Type.KeyPress,Qt.Key.Key_F11,Qt.KeyboardModifier.NoModifier)
        with patch.object(self.window,'_fullscreen_key') as full:self.assertTrue(self.window.eventFilter(self.window,key));full.assert_called_once()


class Pieces(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])

    def test_cards_fly_apart_and_never_twice(self):
        from core.entradas import Entrada,blocos
        host=QWidget();host.resize(600,500);page=QWidget(host);page.resize(600,500);box=QVBoxLayout(page)
        for name in ('um','dois','três'):button=QPushButton(name);button.setMinimumHeight(90);box.addWidget(button)
        host.show();self.app.processEvents();parts=blocos(page,host);self.assertEqual(len(parts),4);cards=[item.lugar for item in parts[1:]];self.assertFalse(any(a.intersects(b) for i,a in enumerate(cards) for b in cards[i+1:]));self.assertEqual(sorted(item.atraso for item in parts[1:]),[item.atraso for item in parts[1:]])
        done=[];layer=Entrada(host);layer.tocar(host.rect(),None,parts,.12,lambda:done.append(1));end=time.monotonic()+2
        while not done and time.monotonic()<end:self.app.processEvents();time.sleep(.004)
        self.assertEqual((done,layer.isVisible(),layer.blocos),([1],False,[]))


if __name__=='__main__':unittest.main()
