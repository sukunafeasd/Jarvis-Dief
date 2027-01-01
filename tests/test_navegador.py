"""O navegador do Jarvis: login percebido sozinho, depois tudo invisivel na mesma sessao."""
import http.server
import json
import os
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch
from core import navegador as nav

LOGIN='<title>Entrar</title><form method=post action=/login><input name=u aria-label="Usuário"><button>Entrar</button></form>'
CASA='''<title>Caixa de Ana</title><main><h1>Olá, Ana</h1><p>Você tem 2 pedidos a caminho.</p><a href="/pedido/7">Pedido 7</a>
<input aria-label="Buscar" onkeydown="if(event.key==='Enter')document.querySelector('#r').textContent='Resultado para '+this.value"><p id=r></p>
<button onclick="document.querySelector('#r').textContent='Pedido cancelado'">Cancelar pedido</button><button onclick="void 0">Botão morto</button>
<button onclick="confirm('Tem certeza?')">Apagar conta</button><input type=password aria-label="Senha"><label><input type=checkbox checked> Receber avisos</label><button style="display:none">Escondido</button></main>'''


class Site(http.server.BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def _out(self,code,body='',**headers):
        self.send_response(code)
        for key,value in headers.items():self.send_header(key.replace('_','-'),value)
        self.send_header('Content-Type','text/html; charset=utf-8');self.end_headers();self.wfile.write(body.encode())
    def do_GET(self):
        logged='sessao=abc' in (self.headers.get('Cookie') or '')
        if self.path=='/login':return self._out(200,LOGIN)
        if not logged:return self._out(302,Location='/login')
        if self.path.startswith('/pedido/'):return self._out(200,'<title>Pedido 7</title><main><p>'+'Chega sexta-feira. '*20+'</p></main>')
        self._out(200,CASA)
    def do_POST(self):self.rfile.read(int(self.headers.get('Content-Length') or 0));self._out(302,Location='/',Set_Cookie='sessao=abc; Max-Age=86400; Path=/')


def chromium():
    for path in ('/opt/pw-browsers/chromium',r'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe'):
        if Path(path).is_file():return path
    return None


@unittest.skipUnless(chromium(),'sem navegador para o ensaio')
class Session(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=http.server.ThreadingHTTPServer(('127.0.0.1',0),Site);threading.Thread(target=cls.server.serve_forever,daemon=True).start();cls.home=f'http://127.0.0.1:{cls.server.server_port}';cls.folder=tempfile.TemporaryDirectory()
        cls.env=patch.dict(os.environ,{'DIEF_NAVEGADOR':chromium(),'DIEF_NAVEGADOR_INVISIVEL':'1'});cls.env.start();cls.sites=patch.dict(nav.SITES,{'teste':('Teste',cls.home+'/login','127.0.0.1',('sessao',))});cls.sites.start();cls.browser=nav.Navegador(cls.folder.name+'/perfil');cls.steps=[]
        def person():
            # A pessoa digita na janela de login; o Jarvis so observa.
            for _ in range(80):
                time.sleep(.25);process=cls.browser._login
                port=next((part.split('=')[1] for part in process.args if 'debugging-port' in part),None) if process else None
                if not port or not nav._porta(int(port)):continue
                try:
                    from urllib.request import urlopen
                    page=next(item for item in json.loads(urlopen(f'http://127.0.0.1:{port}/json/list',timeout=2).read()) if item['type']=='page');done=nav._cdp(page['webSocketDebuggerUrl'],'Runtime.evaluate',{'expression':'(()=>{const i=document.querySelector("input"),b=document.querySelector("button");if(!i||!b)return false;i.value="ana";b.click();return true;})()','returnByValue':True})
                    if done.get('result',{}).get('value') is True:return
                except Exception:continue
        threading.Thread(target=person,daemon=True).start();cls.entered=cls.browser.entrar('teste',lambda state,text:cls.steps.append(state),segundos=40)

    @classmethod
    def tearDownClass(cls):
        cls.browser.fechar();cls.env.stop();cls.sites.stop();cls.server.shutdown();time.sleep(.3)
        try:cls.folder.cleanup()
        except OSError:pass

    def test_login_is_noticed_and_survives_in_the_background(self):
        self.assertTrue(self.entered);self.assertEqual(self.steps,['esperando','entrou','provado']);self.assertTrue(self.browser.conectado('teste'));out=self.browser.abrir(self.home+'/');self.assertEqual(out['pagina'],'Caixa de Ana');self.assertIn('2 pedidos',out['texto'])

    def test_reads_clicks_and_types_without_a_window(self):
        out=self.browser.abrir(self.home+'/');names=' | '.join(out['itens']);self.assertIn('link: Pedido 7',names);self.assertIn('campo: Senha (senha)',names);self.assertIn('marcar: Receber avisos [ligado]',names);self.assertNotIn('Escondido',names)
        self.assertIn('Resultado para tênis azul',self.browser.escrever('Buscar','tênis azul',True)['texto']);number=next(row.split()[0] for row in self.browser.ler()['itens'] if 'Cancelar' in row);done=self.browser.clicar(number);self.assertTrue(done['mudou']);self.assertIn('Pedido cancelado',done['texto']);page=self.browser.clicar('pedido 7');self.assertEqual(page['pagina'],'Pedido 7')

    def test_says_when_nothing_changed_and_never_confirms_for_the_person(self):
        self.browser.abrir(self.home+'/');dead=self.browser.clicar('Botão morto');self.assertFalse(dead['mudou']);self.assertIn('não mudou',dead['nota']);self.assertEqual(self.browser.clicar('Apagar conta')['aviso_da_pagina'],['Tem certeza?'])
        with self.assertRaisesRegex(ValueError,'Senha quem digita'):self.browser.escrever('Senha','123')
        with self.assertRaisesRegex(ValueError,'Não achei'):self.browser.clicar('Comprar foguete')

    def test_requests_use_the_same_session(self):
        code,_,data=self.browser.pedir(self.home+'/pedido/7');self.assertEqual(code,200);self.assertIn('sexta-feira',data.decode())


class Names(unittest.TestCase):
    def test_how_people_call_a_site(self):
        for said,part in (('gmail','mail.google.com'),('instagram','www.instagram.com'),('globo.com','https://globo.com'),('https://a.b/c','https://a.b/c'),('meus pedidos do mercado livre','my_purchases'),('receita de bolo','google.com/search')):self.assertIn(part,nav.endereco(said),said)

    def test_half_finished_login_is_not_a_login(self):
        cookie=lambda name,domain:{'name':name,'domain':domain,'value':'x'}
        self.assertFalse(nav._dentro('google','google.com',('SAPISID','SID'),[cookie('SID','.google.com')],[]));self.assertTrue(nav._dentro('google','google.com',('SAPISID','SID'),[cookie('SID','.google.com'),cookie('SAPISID','.google.com')],[]));self.assertFalse(nav._dentro('instagram','instagram.com',('sessionid',),[cookie('sessionid','.instagram.com')],['https://www.instagram.com/accounts/login/two_step']));self.assertFalse(nav._dentro('instagram','instagram.com',('sessionid',),[cookie('sessionid','.outro.com')],[]))


if __name__=='__main__':unittest.main()
