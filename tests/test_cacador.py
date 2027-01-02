"""O cacador acha a piscada, diz o que veio antes e nao confunde com a tela mudando de assunto."""
import sys
import time
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from core import cacador


class Caca(unittest.TestCase):
    def _ver(self,frames,step=1/60):
        detector=cacador.Detector()
        for index,frame in enumerate(frames):detector.ver(frame,100+index*step)
        return detector.achadas

    def test_one_black_frame_is_found_with_its_size_and_length(self):
        lit,dark=[60]*100,[60]*50+[0]*50;found=self._ver([lit]*5+[dark]*2+[lit]*5);self.assertEqual(len(found),1);self.assertEqual(found[0]['parte'],50);self.assertLess(found[0]['ms'],60)

    def test_a_screen_that_became_dark_is_not_a_flash(self):self.assertEqual(self._ver([[60]*100]*5+[[0]*100]*60),[])

    def test_moving_picture_is_not_a_flash(self):
        frames=[[60 if (cell+index)%100<80 else 20 for cell in range(100)] for index in range(60)];self.assertEqual(self._ver(frames),[])

    def test_report_names_what_happened_right_before(self):
        cacador._acoes.clear();at=time.perf_counter();cacador._acoes.append((at-.2,'mostrar Configurações'));cacador._acoes.append((at-5,'antigo'));self.assertEqual(cacador._antes(at),['mostrar Configurações'])
        text=cacador.frase({'piscadas':[{'ms':16,'parte':100,'antes':['mostrar Configurações']}],'quadros':900,'segundos':45});self.assertIn('1 piscada: 1 depois de mostrar Configurações',text)

    def test_runs_in_background_and_writes_the_log(self):
        lines=[];box=[];frames=iter([[60]*100]*3+[[0]*100]+[[60]*100]*400)
        with patch('core.video.anotar',lines.append):
            hunter=cacador.Cacador();self.assertTrue(hunter.comecar(.4,box.append,lambda:next(frames)));self.assertFalse(hunter.comecar(.4))
            until=time.monotonic()+3
            while not box and time.monotonic()<until:time.sleep(.01)
        self.assertEqual(len(box[0]['piscadas']),1);self.assertTrue(any('PISCADA' in line for line in lines))


if __name__=='__main__':unittest.main()
