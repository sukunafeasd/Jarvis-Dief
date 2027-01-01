"""Ligar o Google do começo ao fim, em um Google de mentira com os enderecos de verdade."""
import http.server
import os
import shutil
import ssl
import stat
import subprocess
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch
from core import conexoes,google_web,login_vivo,navegador as nav

CHROMIUM='/opt/pw-browsers/chromium'
CONTA='<header><a aria-label="Conta do Google: {n} ({e})" href="https://accounts.google.com/SignOutOptions?x=1">o</a></header><main><p>dentro</p></main><footer>f</footer>'


class Google(http.server.BaseHTTPRequestHandler):
    fora=();quem=('Ana','ana@gmail.com')
    def log_message(self,*a):pass
    def _out(self,code,body='',headers=()):
        self.send_response(code)
        for key,value in headers:self.send_header(key,value)
        self.send_header('Content-Type','text/html; charset=utf-8');self.end_headers();self.wfile.write(body.encode())
    def do_GET(self):
        host=(self.headers.get('Host') or '').split(':')[0];cookie=self.headers.get('Cookie') or '';logged='SAPISID=' in cookie
        if host=='accounts.google.com':
            if self.path.startswith('/entrou'):return self._out(302,headers=[('Location','https://myaccount.google.com/'),*(('Set-Cookie',f'{name}={self.quem[1]}; Domain=.google.com; Path=/; Secure; Max-Age=90000') for name in ('SID','SAPISID'))])
            if logged:return self._out(302,headers=[('Location','https://myaccount.google.com/')])
            return self._out(200,'<title>Fazer login</title><script>setTimeout(()=>location="/entrou",500)</script>')
        if not logged or host in self.fora:return self._out(302,headers=[('Location','https://accounts.google.com/ServiceLogin')] if host not in self.fora else [('Location','https://workspace.google.com/')])
        account=next(part.split('=')[1] for part in cookie.split('; ') if part.startswith('SID='));title=f'Caixa de entrada (2) - {account} - Gmail' if host.startswith('mail') else host
        rows='<table><tr class="zA"><td class="yW"><span email="bia@x.com" name="Bia">Bia</span></td><td><span data-legacy-thread-id="18aaaaaaaaaaaaaa">x</span><span class="bog">Nota do mês</span></td></tr></table>' if host.startswith('mail') else ''
        self._out(200,f'<title>{title}</title>'+CONTA.format(n='Ana',e=account)+rows)


@unittest.skipUnless(Path(CHROMIUM).is_file() and shutil.which('openssl') and os.name!='nt','sem navegador para o ensaio')
class Connect(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder=tempfile.TemporaryDirectory();base=Path(cls.folder.name);subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-keyout',base/'k.pem','-out',base/'c.pem','-days','2','-subj','/CN=google'],check=True,capture_output=True)
        cls.server=http.server.ThreadingHTTPServer(('127.0.0.1',0),Google);context=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);context.load_cert_chain(base/'c.pem',base/'k.pem');cls.server.socket=context.wrap_socket(cls.server.socket,server_side=True);threading.Thread(target=cls.server.serve_forever,daemon=True).start()
        exe=base/'navegador';exe.write_text(f'#!/bin/sh\nexec {CHROMIUM} --no-proxy-server --ignore-certificate-errors --host-resolver-rules="MAP * 127.0.0.1:{cls.server.server_port}" "$@"\n');exe.chmod(exe.stat().st_mode|stat.S_IXUSR);cls.exe=str(exe)

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        try:cls.folder.cleanup()
        except OSError:pass

    def setUp(self):
        Google.fora=();Google.quem=('Ana','ana@gmail.com');self.home=tempfile.TemporaryDirectory();self.browser=nav.Navegador(self.home.name+'/perfil');self.steps=[]
        for item in (patch.dict(os.environ,{'DIEF_NAVEGADOR':self.exe,'DIEF_NAVEGADOR_INVISIVEL':'1'}),patch.object(nav,'_shared',self.browser),patch.object(conexoes,'ARQUIVO',Path(self.home.name)/'conexoes.json',create=True)):item.start();self.addCleanup(item.stop)
        self.addCleanup(self._fim)

    def _fim(self):
        try:self.browser.fechar()
        except ValueError:pass
        shutil.rmtree(self.home.name,ignore_errors=True)

    def entrar(self,**extra):
        with patch.object(login_vivo,'provar',lambda *a,**k:self._provar(*a,**{**k,'pausa':.2})):return self.browser.entrar('google',lambda state,text:self.steps.append((state,text)),segundos=30,**extra)
    _provar=staticmethod(login_vivo.provar)

    def test_opens_each_part_says_who_and_keeps_the_session(self):
        found=self.entrar();self.assertEqual((found['conta'],found['partes']),('ana@gmail.com',{'Gmail':True,'Agenda':True,'Drive':True}),found);self.assertIsNone(self.browser._login)
        self.assertEqual(self.steps[-1],('provado','Google ligado: ana@gmail.com.'));self.assertIn('SAPISID',{item['name'] for item in self.browser.cookies('google.com')})
        # A lista rapida nao respondeu: le a propria caixa, em vez de pedir login de novo.
        with patch.object(google_web,'_feed',side_effect=ValueError('O Google respondeu 500')):self.assertEqual(google_web.conta(),'ana@gmail.com');rows=google_web.novas();self.assertEqual((rows['total'],rows['mensagens'][0]['de']),(1,'Bia'))
        # Segunda vez, ja com login: nao fecha calado, prova de novo.
        again=self.entrar();self.assertEqual((again['conta'],all(again['partes'].values())),('ana@gmail.com',True))

    def test_switching_accounts_really_switches(self):
        self.entrar();Google.quem=('Beto','beto@gmail.com');self.assertEqual(self.entrar(trocar=True)['conta'],'beto@gmail.com')

    def test_part_that_does_not_open_is_told_apart(self):
        Google.fora=('drive.google.com',)
        with patch.object(login_vivo,'provar',lambda *a,**k:self._provar(*a,**{**k,'pausa':.1,'segundos':5})):found=self.browser.entrar('google',segundos=30)
        self.assertEqual(found['partes'],{'Gmail':True,'Agenda':True,'Drive':False});self.assertTrue(any('Drive: parou em workspace.google.com' in step for step in found['passos']),found['passos'])

    def test_leftover_browser_holding_the_profile_is_released(self):
        self.browser.perfil.mkdir(parents=True);stuck=subprocess.Popen([self.exe,f'--user-data-dir={self.browser.perfil}','--headless=new','--no-sandbox','about:blank'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);time.sleep(1.5)
        self.assertEqual(self.entrar()['conta'],'ana@gmail.com');self.assertIsNotNone(stuck.wait(5))


class Words(unittest.TestCase):
    def test_same_browser_name_in_the_window_and_in_the_background(self):
        with patch.object(nav,'_versao',return_value=141):self.assertIn('Edg/141',nav._agente(r'C:\x\msedge.exe'));self.assertNotIn('Edg',nav._agente(r'C:\x\chrome.exe'))

    def test_connection_only_counts_when_something_opened(self):
        class Fake:
            def entrar(self,*a,**k):return {'conta':'ana@gmail.com','partes':{'Gmail':False,'Agenda':False},'passos':['Gmail: parou em x']}
        with patch('core.navegador.navegador',return_value=Fake()),self.assertRaisesRegex(ValueError,'não abriu o Gmail'):conexoes._janela('google',{},lambda *a:None,None)


if __name__=='__main__':unittest.main()
