"""Entry screens: no accounts, installation or real elevation in these tests."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')


class EntryRedesignTests(unittest.TestCase):
    def surface(self,**options):
        try:import tkinter as tk;root=tk.Tk()
        except Exception as error:self.skipTest('Tk indisponivel: '+type(error).__name__)
        from core.entry_surface import EntrySurface
        self.addCleanup(root.destroy);return root,EntrySurface(root,scale=1,**options)

    def test_status_and_animation_do_not_invent_success(self):
        root,surface=self.surface()
        surface.report('IA','Configuração pendente','pending');surface.report('Arquivos','Arquivo indisponível','error')
        self.assertEqual(surface.states['files'],'error')
        surface.report('Arquivos','Tentando novamente','working');self.assertEqual(surface.active,'files')
        surface.report('Áudio','Sem dispositivo','warning');surface.report('Conexões','Pendente','pending')
        self.assertEqual(surface.states['checks'],'warning')
        count=len(surface.canvas.find_all())
        for frame in range(30):surface.animate(frame/10)
        self.assertEqual(count,len(surface.canvas.find_all()))

    def test_unknown_total_shows_no_percentage(self):
        root,surface=self.surface();surface.set_progress(None)
        self.assertEqual(surface.canvas.itemcget(surface.percent,'text'),'')
        surface.set_transfer(50,200,True)
        self.assertEqual(surface.canvas.itemcget(surface.percent,'text'),'25%');self.assertIn('retomado',surface.canvas.itemcget(surface.transfer_text,'text'))

    def test_actions_fit_and_answer_to_keyboard(self):
        root,surface=self.surface();calls=[]
        surface.set_actions([('Abrir novamente',lambda:calls.append(1),'primary'),('Reparar',lambda:calls.append(2),'secondary'),
            ('Voltar para 2.1.1',lambda:calls.append(3),'secondary'),('Ver registros',lambda:calls.append(4),'secondary')])
        self.assertGreater(surface.buttons[0].x,surface.s(226));self.assertLess(surface.buttons[-1].x+surface.buttons[-1].width,surface.width)
        surface._activate();surface._focus_step(1);surface._activate();surface._focus_step(-1);surface._focus_step(-1);surface._activate()
        self.assertEqual(calls,[1,2,4])

    def test_reduced_motion_keeps_information_and_stops_the_core(self):
        root,surface=self.surface(reduced=True);surface.report('Arquivos','Disponíveis','ok')
        with patch.object(surface.materials,'core') as core:surface.animate(5);surface.animate(9)
        core.assert_not_called();self.assertEqual(surface.states['files'],'ok')

    def test_works_without_pillow(self):
        import builtins
        original=builtins.__import__
        def missing(name,*args,**kwargs):
            if name.startswith(('PIL','PyQt6')):raise ImportError('indisponivel')
            return original(name,*args,**kwargs)
        with patch('builtins.__import__',side_effect=missing):
            root,surface=self.surface();surface.set_actions([('Reparar',lambda:None,'primary')]);surface.animate(1)
        self.assertFalse(surface.materials.available);self.assertTrue(surface.wires)

    def test_admin_rejection_retries_and_never_elevates_automatically(self):
        from PyQt6.QtWidgets import QApplication
        from core.elevation_dialog import ElevationDialog
        app = QApplication.instance() or QApplication([])
        calls = []
        dialog = ElevationDialog(lambda: calls.append(True) or False, reduced=True)
        try:
            dialog.show()
            app.processEvents()
            self.assertEqual(calls, [])
            dialog.elevate()
            self.assertEqual(len(calls), 1)
            self.assertTrue(dialog.continue_button.isEnabled())
            self.assertIn('não foi concedida', dialog.notice.text())
            self.assertFalse(dialog.timer.isActive())
            for width, height in ((580,560),(840,580),(960,720)):
                dialog.resize(width, height)
                app.processEvents()
                self.assertLessEqual(dialog.continue_button.geometry().right(), dialog.width())
                self.assertGreaterEqual(dialog.notice.height(), dialog.notice.heightForWidth(dialog.notice.width()))
        finally:
            dialog.close()


if __name__ == '__main__':
    unittest.main()
