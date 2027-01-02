"""A Forja na cena: explode, pede por voz, constroi, mostra o resultado, refaz e devolve o holograma."""
import functools
import http.server
import os
import sys
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from core.forge_controller import ForgeController
from core.forge_status import project_snapshot


class Silencioso(http.server.SimpleHTTPRequestHandler):
    extensions_map={**http.server.SimpleHTTPRequestHandler.extensions_map,'.mjs':'text/javascript'}
    def log_message(self,*_):pass


class Cena(unittest.TestCase):
    def test_the_whole_trip(self):
        from playwright.sync_api import sync_playwright
        server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Silencioso,directory=str(ROOT)));threading.Thread(target=server.serve_forever,daemon=True).start();self.addCleanup(server.shutdown)
        with sync_playwright() as play:
            browser=play.chromium.launch(args=['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']);page=browser.new_page(viewport={'width':640,'height':360});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
            page.goto(f'http://127.0.0.1:{server.server_port}/core/spatial/palco.html?manual=1&q=0&tema=matrix');page.wait_for_function('document.body.dataset.ready||document.body.dataset.error',timeout=60000)
            anda=lambda s:page.evaluate('s=>{for(let t=0;t<s;t+=.05)quadro(.05);}',s);ve=lambda c:page.evaluate(c);avisos=lambda:ve('location.hash')
            estado=lambda **k:page.evaluate('v=>palco.forja.estado(v)',{'activities':[{'id':'x','title':k.pop('titulo'),'detail':'','status':k.pop('como')}],**k})
            ve('enterForgeTransition()');anda(1.5);self.assertEqual(ve('palco.forja.fase'),'carga');self.assertTrue(ve('palco.holo.root.visible'))
            anda(3);self.assertEqual(ve('forgeTransitionPhase'),'blackout');self.assertFalse(ve('palco.holo.root.visible'));self.assertLess(ve('palco.rig.worldGain'),.05)
            estado(state='idle',project='',titulo='Aguardando seu pedido',como='pending');self.assertEqual(ve("document.querySelector('.forja-diz').dataset.on"),'sim');self.assertIsNone(ve("document.querySelector('.forja-painel').dataset.on??null"))
            estado(state='running',project='Loja',titulo='Atualizando os arquivos',como='running',arquivos=['index.html']);anda(3);p=ve('palco.forja.p');self.assertGreater(p,.1);self.assertIsNone(ve("document.querySelector('.forja-diz').dataset.on??null"));self.assertIn('index.html',ve("document.querySelector('.forja-painel').textContent"))
            estado(state='idle',project='Loja',titulo='Prévia pronta',como='completed',has_preview=True,generation_verified=True);ve("palco.forja.revelar({x:200,y:40,w:400,h:260},'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==')");page.wait_for_timeout(200);anda(5)
            self.assertEqual(ve('palco.forja.abre'),1);self.assertIn('/forja/aberta/',avisos());self.assertEqual(ve("document.querySelector('.forja-moldura').dataset.on"),'sim');self.assertTrue(ve('palco.forja.foto.visible'))
            estado(state='running',project='Loja',titulo='Criação em andamento',como='running');anda(2.4);self.assertEqual(ve('palco.forja.abre'),0);self.assertLess(ve('palco.forja.p'),.6);self.assertGreater(ve('palco.forja.p'),.35);self.assertIsNone(ve("document.querySelector('.forja-moldura').dataset.on??null"))
            self.assertIsNone(ve("document.querySelector('.forja-painel button')"))  # sem botões: só voz
            ve('exitForgeTransition()');anda(3.2);self.assertEqual(ve('forgeTransitionPhase'),'normal');self.assertTrue(ve('palco.holo.root.visible'));self.assertFalse(ve('palco.forja.root.visible'));self.assertFalse(ve('palco.escuro'));self.assertEqual(ve("document.querySelectorAll(':is(.forja-painel,.forja-diz,.forja-moldura)[data-on]').length"),0)
            # Cancelar no meio da explosao tambem devolve tudo.
            ve('enterForgeTransition()');anda(2);ve('exitForgeTransition({reduced:true})');anda(.3);self.assertEqual(ve('forgeTransitionPhase'),'normal');self.assertTrue(ve('palco.holo.root.visible'));self.assertEqual(ve('palco.tremor||0'),0)
            self.assertEqual(errors,[]);browser.close()


class Controlador(unittest.TestCase):
    def owner(self,**extra):
        item=NS(phase='ready',generation=1,_snapshot={},_signature='',_validating=None,_validated_revisions=set(),_showing=True,reveal_timer=Mock(),preview=Mock(address='http://127.0.0.1:5000/a'),_area=lambda:'area',window=NS(_forge_runtime=None,_scene_stage=None),_scene=Mock(),**extra);return item

    def test_preview_leaves_while_he_works_and_returns_when_it_ends(self):
        owner=self.owner();base={'project':{'id':'p','name':'Loja'},'preview_url':'http://127.0.0.1:5000/a','preview_validation':'passed','authenticated':True}
        ForgeController._update(owner,{**base,'phase':'running'});owner.preview.show_address.assert_called_with('');self.assertFalse(owner._showing);self.assertIn('"running"',owner._scene.call_args.args[0])
        owner.preview.address='';ForgeController._update(owner,{**base,'phase':'idle'});owner.preview.show_address.assert_called_with('http://127.0.0.1:5000/a')

    def test_result_only_enters_after_the_blocks_open(self):
        owner=NS(phase='ready',window=NS(on_forge_command=Mock()),_place_preview=Mock())
        ForgeController.on_scene(owner,'aberta');owner._place_preview.assert_called_once();ForgeController.on_scene(owner,'sair');owner.window.on_forge_command.assert_called_once_with({'action':'exit'})
        owner.phase='exiting';ForgeController.on_scene(owner,'aberta');owner._place_preview.assert_called_once()

    def test_files_show_only_names_of_the_current_step(self):
        state={'phase':'running','authenticated':True,'activities':[{'title':'File changes','detail':'velho.css'},{'title':'Turn completed'},{'title':'File changes','detail':'C:\\Users\\alguem\\site\\index.html, src/app.js'},{'title':'Command execution','detail':'cmd --secret x'}]}
        shown=project_snapshot(state);self.assertEqual(shown['arquivos'],['index.html','app.js']);self.assertNotIn('alguem',str(shown));self.assertNotIn('secret',str(shown))

    def test_a_pending_order_already_counts_as_work(self):self.assertEqual(project_snapshot({'phase':'idle','command_pending':True})['state'],'running')


if __name__=='__main__':unittest.main()
