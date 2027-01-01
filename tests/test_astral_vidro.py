"""O Astral e vidro: nada opaco por cima do Windows, e olhar e marcar nao caem."""
import asyncio
import http.server
import json
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock,patch
from PIL import Image

ROOT=Path(__file__).resolve().parents[1];CHROMIUM='/opt/pw-browsers/chromium'


class Files(http.server.SimpleHTTPRequestHandler):
    extensions_map={**http.server.SimpleHTTPRequestHandler.extensions_map,'.mjs':'text/javascript'}
    def __init__(self,*a,**k):super().__init__(*a,directory=str(ROOT),**k)
    def log_message(self,*a):pass


@unittest.skipUnless(Path(CHROMIUM).is_file(),'sem navegador para o ensaio')
class Glass(unittest.IsolatedAsyncioTestCase):
    async def test_solo_pages_let_the_desktop_through(self):
        import io
        from playwright.async_api import async_playwright
        server=http.server.ThreadingHTTPServer(('127.0.0.1',0),Files);threading.Thread(target=server.serve_forever,daemon=True).start()
        pw=await async_playwright().start();browser=await pw.chromium.launch(executable_path=CHROMIUM,args=['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
        async def shot(so,rows):
            page=await browser.new_page(viewport={'width':640,'height':400});await page.goto(f'http://127.0.0.1:{server.server_port}/core/spatial/palco.html?manual=1&so={so}&tema=matrix');await page.wait_for_function('document.body.dataset.ready||document.body.dataset.error',timeout=50000)
            if rows:await page.evaluate('r=>palco.quadro.set(r)',rows)
            for _ in range(8):await page.evaluate('()=>window.quadro&&window.quadro(.066)')
            await page.wait_for_timeout(500);image=Image.open(io.BytesIO(await page.screenshot(omit_background=True))).convert('RGBA');await page.close();return image
        try:
            layer,core=await asyncio.gather(shot('tela&q=2',[{'id':'a','titulo':'','texto':'Oi','tipo':'texto','escala':1,'estilo':'','lugar':None}]),shot('nucleo&q=1',None))
            for name,image in (('camada',layer),('holograma',core)):
                alpha=image.getchannel('A');w,h=image.size
                for point in ((3,3),(w-4,3),(3,h-4),(w-4,h-4)):self.assertLess(alpha.getpixel(point),12,(name,point))
            clear=layer.getchannel('A').histogram()[0]/(640*400);self.assertGreater(clear,.5)
        finally:await browser.close();await pw.stop();server.shutdown()


class SelfCheck(unittest.TestCase):
    def test_black_sheet_is_noticed_and_dark_desktops_are_not_blamed(self):
        from core.tela_janelas import tapou
        white=Image.new('RGB',(320,200),(220,222,230));black=Image.new('RGB',(320,200),(0,0,0));busy=white.copy();busy.paste((0,0,0),(100,50,220,150));box=[(100/320,50/200,220/320,150/200)]
        self.assertTrue(tapou(white,black,[]));self.assertFalse(tapou(white,busy,box));self.assertIsNone(tapou(black,black,[]));self.assertIsNone(tapou(white,white.resize((300,200)),[]))


class Seeing(unittest.TestCase):
    def test_one_broken_source_does_not_blind_it(self):
        from core import olhos,visao
        def boom(*a,**k):raise OSError('acesso negado')
        front={'handle':7,'title':'Bloco de Notas','app':'notepad.exe','rect':(0,0,300,200)}
        with patch.object(visao,'windows',return_value=([front],[])),patch.object(visao,'grab',return_value=(Image.new('RGB',(300,200),'white'),(0,0))),patch.object(olhos,'read_window',boom),patch.object(olhos,'shell_windows',boom),patch.object(olhos,'read_text',return_value=[]):scene=olhos.observe()
        self.assertEqual((scene.front['title'],scene.image.size),('Bloco de Notas',(300,200)))

    def test_description_answers_or_gives_up_in_time(self):
        import time
        from core import olhos
        seen=[];image=[(b'x','image/jpeg','tela')]
        def ask(messages,tools):seen.append(messages);return {'content':'Um aviso de erro no Word.'}
        with patch('core.ajudante._images',return_value=[]):
            self.assertEqual(olhos.descrever(image,'que erro é esse?',['1 botão OK'],ask),'Um aviso de erro no Word.');self.assertIn('1 botão OK',json.dumps(seen,ensure_ascii=False));begin=time.monotonic();self.assertEqual(olhos.descrever(image,'x',(),lambda *a:time.sleep(3),.3),'');self.assertLess(time.monotonic()-begin,1.5)

    def test_marking_does_not_need_a_clear_path_but_clicking_does(self):
        from core import presenca
        player=SimpleNamespace(control_interface=lambda *a:{'ok':True})
        with patch.object(presenca.os,'name','nt'),patch.object(presenca,'_own_at',return_value=True),patch.object(presenca,'astral',return_value=True),patch.object(presenca.time,'sleep'):
            self.assertEqual(presenca.clear(player,(5,5),exigir=False),'Mudei de lado para não cobrir.')
            with self.assertRaisesRegex(ValueError,'cobrindo esse ponto'):presenca.clear(player,(5,5))


class Eyes(unittest.IsolatedAsyncioTestCase):
    SEEN={'images':[(b'a','image/jpeg','tela'),(b'b','image/jpeg','perto')],'notes':{'itens':['1 botão OK']}}
    def jarvis(self):
        import main
        live=main.JarvisLive.__new__(main.JarvisLive);live.session=SimpleNamespace(send_realtime_input=AsyncMock(),send_client_content=AsyncMock());live._pending_vision=None;return main,live

    async def test_new_voice_models_get_frames_and_the_text_in_the_result(self):
        main,live=self.jarvis()
        with patch.object(main,'LIVE_MODEL','models/gemini-live-1'):out=await live._show_eyes(self.SEEN,'Um erro no Word.','?','tela')
        self.assertEqual((live.session.send_realtime_input.await_count,out['o_que_esta_na_tela'],live._pending_vision),(2,'Um erro no Word.',None));self.assertEqual(out['itens'],['1 botão OK'])

    async def test_older_models_keep_the_image_turn(self):
        main,live=self.jarvis()
        with patch.object(main,'LIVE_MODEL','models/gemini-2.5-flash-native-audio-preview-12-2025'):await live._show_eyes(self.SEEN,'','?','tela')
        live.session.send_realtime_input.assert_not_awaited();self.assertIsNotNone(live._pending_vision)


if __name__=='__main__':unittest.main()
