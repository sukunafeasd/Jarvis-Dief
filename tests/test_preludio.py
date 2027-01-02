"""Os quatro segundos antes da abertura conferem de verdade e nunca prendem a entrada."""
import os
import sys
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM','offscreen');sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from PyQt6.QtCore import QCoreApplication
from PyQt6.QtWidgets import QApplication,QWidget
from core import preludio


class Janela(QWidget):
    def __init__(self,states,connected=True):
        super().__init__();self.ran=[];self.checks=0;self._states=list(states);self._conectado=connected
        self._update_service=SimpleNamespace(check=self._check,snapshot=lambda:self._states[0] if len(self._states)==1 else self._states.pop(0))
    def _check(self,download=False):self.checks+=1;return True
    def _stage_run(self,code):self.ran.append(code)
    def _panel_account(self):return SimpleNamespace(connected=self._conectado)


class Preludio(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])

    def passar(self,window,segundos,limite,voz=lambda:('ok','Pronta')):
        ended=[];start=time.monotonic()
        with patch.object(preludio,'voz',voz),patch.object(preludio,'memoria',lambda:('ok','Íntegra')),patch.object(preludio,'conexoes',lambda connected:('ok','3 ligadas')):
            item=preludio.Preludio(window,segundos,limite);item.comecar(lambda:ended.append(time.monotonic()-start))
            while not ended and time.monotonic()-start<9:QCoreApplication.processEvents();time.sleep(.005)
        self.assertEqual(len(ended),1);return item,ended[0]

    def test_waits_the_full_time_and_lights_every_arc_with_real_answers(self):
        window=Janela([{'state':'checking'},{'state':'checking'},{'state':'available','version':'9.9.9'}]);item,took=self.passar(window,3.2,6);self.assertEqual(window.checks,1);self.assertGreaterEqual(took,3.2);self.assertLess(took,4.4)
        self.assertEqual(set(item.respostas),{'versao','voz','memoria','conexoes'});self.assertIn('9.9.9 encontrada',item.respostas['versao'][1]);self.assertTrue(window.ran[-1].startswith('palco.preludio?.fim'))

    def test_slow_internet_never_holds_the_entrance(self):
        item,took=self.passar(Janela([{'state':'checking'}]),.8,3.4);self.assertLess(took,4.2);self.assertEqual(item.respostas['versao'],('aviso','Continua por trás'))

    def test_a_broken_check_is_said_and_does_not_stop_the_others(self):
        def broken():raise OSError('x')
        item,_=self.passar(Janela([{'state':'current'}]),2.9,5,broken);self.assertEqual(item.respostas['voz'],('aviso','Não respondeu'));self.assertEqual(item.respostas['memoria'][0],'ok')

    def test_nothing_personal_before_the_login(self):self.assertEqual(preludio.conexoes(False),('ok','Entram com a sua conta'))


if __name__=='__main__':unittest.main()
