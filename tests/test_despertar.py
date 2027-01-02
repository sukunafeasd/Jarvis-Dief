"""A abertura: imagem e trilha com os mesmos instantes, e a entrada sempre termina."""
import os
import re
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM','offscreen');ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from core import ajustes,stage_shell


class Trilha(unittest.TestCase):
    def times(self,text,name):return {key:float(value) for key,value in re.findall(r"'?(\w+)'?:([\d.]+)",re.search(name+r'\s*=\s*\{([^}]*)\}',text)[1])}

    def test_sound_and_image_share_the_same_instants(self):
        scene=(ROOT/'core/spatial/palco/despertar.mjs').read_text(encoding='utf-8');music=(ROOT/'tools/gerar_trilha.py').read_text(encoding='utf-8');self.assertEqual(self.times(scene,'T'),self.times(music,'T'))
        short=self.times(scene,'CURTA');hit,dawn=map(float,re.search(r'hit=([\d.]+);dawn=([\d.]+)',music).groups());self.assertEqual((short['palavra'],short['mundo']),(hit,dawn))
        for name in ('espera','abertura','curta','forja_entra','forja_sai','forja_pronta'):self.assertEqual((ROOT/f'core/spatial/palco/som/{name}.opus').read_bytes()[:4],b'OggS')


class NaCena(unittest.TestCase):
    """A abertura inteira, quadro a quadro: cada peca entra na sua hora e nenhuma fica para tras."""
    def test_every_piece_enters_and_leaves(self):
        import functools,http.server,threading
        from playwright.sync_api import sync_playwright
        class Mudo(http.server.SimpleHTTPRequestHandler):
            extensions_map={**http.server.SimpleHTTPRequestHandler.extensions_map,'.mjs':'text/javascript'}
            def log_message(self,*_):pass
        server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Mudo,directory=str(ROOT)));threading.Thread(target=server.serve_forever,daemon=True).start();self.addCleanup(server.shutdown)
        with sync_playwright() as play:
            browser=play.chromium.launch(args=['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']);page=browser.new_page(viewport={'width':640,'height':360});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
            page.goto(f'http://127.0.0.1:{server.server_port}/core/spatial/palco.html?manual=1&q=0&tema=matrix');page.wait_for_function('document.body.dataset.ready||document.body.dataset.error',timeout=60000);self.assertIsNone(page.evaluate('document.body.dataset.error??null'))
            clock=[0.]
            def ate(t):page.evaluate('s=>{for(let t=0;t<s-1e-6;t+=.05)quadro(.05);}',t-clock[0]);clock[0]=t
            acesas=lambda:page.evaluate("(()=>{const e=palco.espetaculo;return Object.keys({cacos:1,tunel:1,letras:1,raios:1}).filter(k=>e.root?.visible&&e[k].visible).join()})()")
            page.evaluate("async()=>{palco.entry.awaken({name:'Dief',pessoa:{nome:'Dief',cargo:'x'}});await new Promise(r=>setTimeout(r,900));}")
            ate(2.9);self.assertEqual(acesas(),'');ate(3.3);self.assertIn('cacos',acesas());ate(6.5);self.assertEqual(acesas(),'');ate(9.3);self.assertEqual(acesas(),'tunel,letras');ate(10.4);self.assertIn('letras',acesas());self.assertFalse(page.evaluate('palco.holo.root.visible'))
            ate(14);self.assertEqual(acesas(),'');self.assertTrue(page.evaluate('palco.holo.root.visible&&!palco.entry.playing&&!palco.tremor'));self.assertEqual(page.evaluate('palco.holo.form'),'nucleo')
            # Pular no meio da palavra devolve tudo na hora.
            page.evaluate("async()=>{palco.entry.awaken({name:'Dief',rapido:true});await new Promise(r=>setTimeout(r,300));}");ate(15.8);self.assertIn('letras',acesas());page.evaluate('palco.entry.settle()');ate(15.9);self.assertEqual(acesas(),'');self.assertTrue(page.evaluate('palco.holo.root.visible'));self.assertEqual(errors,[]);browser.close()


class Casca(stage_shell.StageShell):
    def __init__(self,**config):
        self.ran=[];self._ui_sounds=SimpleNamespace(enabled=True,muted=False,gain=1.);self.hud=SimpleNamespace(motion_reduced=False);self.config=config
    def _stage_run(self,code):self.ran.append(code)
    def _stage_config(self):return {'user_name':'Dief'}
    def _account_card(self):return {'nome':'Dief Teste','cargo':'Administração','foto':''}


class Abertura(unittest.TestCase):
    def setUp(self):
        for item in (patch.object(stage_shell,'_Pular',lambda shell:SimpleNamespace(fim=lambda:None)),patch.object(stage_shell.QTimer,'singleShot')):self.addCleanup(item.stop);self.timer=item.start()

    def abrir(self,mode,first):
        shell=Casca()
        with patch.object(ajustes,'valor',lambda key:mode if key=='entrada' else 'nao'),patch.object(ajustes,'silencio',lambda *_:False),patch('core.video.first_today',lambda:first):shell._stage_awaken();shell._stage_awaken()
        opening=[code for code in shell.ran if 'awaken(' in code];self.assertEqual(len(opening),1);return shell,opening[0]

    def test_the_person_chooses_how_long_the_opening_is(self):
        for mode,first,short in (('completa',False,False),('primeira',True,False),('primeira',False,True),('curta',True,True)):
            with self.subTest(mode=mode,first=first):self.assertIn('"rapido": '+str(short).lower(),self.abrir(mode,first)[1])

    def test_it_ends_even_if_the_scene_never_answers(self):
        self.abrir('completa',True);self.assertEqual(self.timer.call_args[0][0],19000)

    def test_music_obeys_the_panel_sounds(self):
        shell=Casca()
        with patch.object(ajustes,'silencio',lambda *_:False):
            shell._stage_sound();self.assertIn('ajustar(0.55)',shell.ran[-1]);shell._ui_sounds.muted=True;shell._stage_sound();self.assertIn('ajustar(0)',shell.ran[-1])
        shell._ui_sounds.muted=False
        with patch.object(ajustes,'silencio',lambda *_:True):shell._stage_sound();self.assertIn('ajustar(0)',shell.ran[-1])


if __name__=='__main__':unittest.main()
