"""Agenda junta, calendario por link, CalDAV e o Google por uma pagina que imita a de verdade."""
import io
import os
import sys
import tempfile
import threading
import unittest
import zipfile
from datetime import date,datetime,timedelta
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM','offscreen');sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from core import agendas,conexoes,ics

AMANHA=datetime.now().astimezone().replace(hour=10,minute=0,second=0,microsecond=0)+timedelta(days=1)


class Ics(unittest.TestCase):
    def test_repeats_exceptions_all_day_and_zone(self):
        text='BEGIN:VCALENDAR\r\nX-WR-CALNAME:Aulas\r\nBEGIN:VEVENT\r\nUID:a\r\nDTSTART;TZID=America/Sao_Paulo:20270104T090000\r\nDTEND;TZID=America/Sao_Paulo:20270104T100000\r\nRRULE:FREQ=WEEKLY;COUNT=4\r\nEXDATE;TZID=America/Sao_Paulo:20270111T090000\r\nSUMMARY:Física\\, turma\r\n  A\r\nEND:VEVENT\r\nBEGIN:VEVENT\r\nUID:b\r\nDTSTART;VALUE=DATE:20270108\r\nSUMMARY:Feriado\r\nEND:VEVENT\r\nEND:VCALENDAR'
        data=ics.ler(text);rows=ics.entre(data,datetime(2027,1,1).astimezone(),datetime(2027,3,1).astimezone());self.assertEqual(data['nome'],'Aulas');self.assertEqual([(row['titulo'],row['inicio'].day,row['dia']) for row in rows],[('Física, turma A',4,False),('Feriado',8,True),('Física, turma A',18,False),('Física, turma A',25,False)])

    def test_written_event_reads_back(self):
        begin=datetime(2027,1,5,14).astimezone();uid,text=ics.evento('Reunião; longa, com acentuação e um título que passa de uma linha inteira',begin,begin+timedelta(hours=1),local='Sala 2',aviso=15);self.assertLessEqual(max(len(line.encode()) for line in text.split('\r\n')),75);row=ics.entre(ics.ler(text),begin-timedelta(days=1),begin+timedelta(days=1))[0];self.assertEqual((row['uid'],row['inicio'],row['local']),(uid,begin,'Sala 2'));self.assertIn('acentuação',row['titulo'])


class Ditos(unittest.TestCase):
    def test_days_and_hours_as_people_say(self):
        today=date(2027,1,1)
        for said,day,hour in (('amanhã às 15h',date(2027,1,2),'15:00'),('sexta 9:30',date(2027,1,8),'09:30'),('dia 20 às 3 da tarde',date(2027,1,20),'15:00'),('12/03',date(2027,3,12),None),('5 de maio ao meio-dia',date(2027,5,5),'12:00'),('em 3 dias às 8 e meia',date(2027,1,4),'08:30'),('2027-02-03T14:30',date(2027,2,3),'14:30'),('hoje',today,None)):
            self.assertEqual(agendas.dia(said,today),day,said);time=agendas.horario(said);self.assertEqual(time and time.strftime('%H:%M'),hour,said)

    def test_free_slots(self):
        begin=datetime(2030,1,7).astimezone();busy=[{'inicio':begin.replace(hour=9),'fim':begin.replace(hour=11),'dia':False},{'inicio':begin.replace(hour=14),'fim':begin.replace(hour=18),'dia':False}];self.assertEqual([(row['de'],row['ate']) for row in agendas.livres(busy,begin,begin+timedelta(days=1))],[('08:00','09:00'),('11:00','14:00'),('18:00','20:00')])


class Dav(BaseHTTPRequestHandler):
    guardados={}
    def log_message(self,*_):pass
    def _diz(self,body,code=207,**headers):raw=body.encode();self.send_response(code);[self.send_header(key,value) for key,value in headers.items()];self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)
    def _corpo(self):return self.rfile.read(int(self.headers.get('Content-Length') or 0)).decode()
    def do_PROPFIND(self):
        import base64
        self._corpo()
        if self.headers.get('Authorization')!='Basic '+base64.b64encode(b'ana@icloud.com:abcd').decode():return self._diz('',401)
        wrap=lambda inner:f'<?xml version="1.0"?><multistatus xmlns="DAV:" xmlns:C="urn:ietf:params:xml:ns:caldav">{inner}</multistatus>'
        if self.path=='/':return self._diz(wrap('<response><href>/</href><propstat><prop><current-user-principal><href>/eu/</href></current-user-principal></prop></propstat></response>'))
        if self.path=='/eu/':return self._diz(wrap('<response><href>/eu/</href><propstat><prop><C:calendar-home-set><href>/casa/</href></C:calendar-home-set></prop></propstat></response>'))
        self._diz(wrap('<response><href>/casa/</href><propstat><prop><resourcetype><collection/></resourcetype></prop></propstat></response><response><href>/casa/pessoal/</href><propstat><prop><displayname>Pessoal</displayname><resourcetype><collection/><C:calendar/></resourcetype><C:supported-calendar-component-set><C:comp name="VEVENT"/></C:supported-calendar-component-set></prop></propstat></response><response><href>/casa/tarefas/</href><propstat><prop><displayname>Lembretes</displayname><resourcetype><C:calendar/></resourcetype><C:supported-calendar-component-set><C:comp name="VTODO"/></C:supported-calendar-component-set></prop></propstat></response>'))
    def do_REPORT(self):
        from xml.sax.saxutils import escape
        self._corpo();self._diz('<?xml version="1.0"?><multistatus xmlns="DAV:" xmlns:C="urn:ietf:params:xml:ns:caldav">'+''.join(f'<response><href>{key}</href><propstat><prop><C:calendar-data>{escape(text)}</C:calendar-data></prop></propstat></response>' for key,text in Dav.guardados.items())+'</multistatus>')
    def do_PUT(self):Dav.guardados[self.path]=self._corpo();self._diz('',201)
    def do_GET(self):
        uid,text=ics.evento('Prova de física',AMANHA,AMANHA+timedelta(hours=2));self._diz(text if self.path=='/aulas.ics' else '<html>oi</html>',200)


class Juntas(unittest.TestCase):
    def setUp(self):
        self.server=ThreadingHTTPServer(('127.0.0.1',0),Dav);threading.Thread(target=self.server.serve_forever,daemon=True).start();self.url=f'http://127.0.0.1:{self.server.server_port}';Dav.guardados={};agendas._links.clear();self.env=patch.dict(os.environ,{'NO_PROXY':'127.0.0.1','no_proxy':'127.0.0.1'});self.env.start()
        self.account={'email':'ana@icloud.com','senha':'abcd','url':self.url}
    def tearDown(self):self.env.stop();self.server.shutdown();self.server.server_close()

    def test_apple_style_calendar_found_from_email_only(self):
        self.assertEqual(agendas.caldav_testar(self.account),'ana@icloud.com');self.assertEqual([item['nome'] for item in self.account['calendarios']],['Pessoal'])
        from core.servicos import Recusou
        with self.assertRaises(Recusou):agendas.caldav_testar({**self.account,'senha':'errada'})

    def test_create_is_only_true_when_it_appears(self):
        agendas.caldav_testar(self.account)
        with patch.object(conexoes,'ligada',lambda key:key=='icloud'),patch.object(conexoes,'dados',lambda key:self.account),patch.object(conexoes,'varias',lambda key:{'Aulas':{'url':self.url+'/aulas.ics'}} if key=='calendario' else {}),patch.object(agendas,'_locais',lambda a,b:[]):
            out=agendas.comando({'acao':'criar','titulo':'Dentista','quando':'amanhã às 10:30','onde':'Centro'});self.assertTrue(out['ok'],out);self.assertEqual(out['marcado']['agenda'],'iCloud');self.assertEqual(out['bate_com'],['Prova de física']);out=agendas.comando({'acao':'ver','quando':'amanhã'});self.assertEqual([(row['titulo'],row['agenda']) for row in out['compromissos']],[('Prova de física','Aulas'),('Dentista','Pessoal')])
            self.assertTrue(agendas.comando({'acao':'criar','titulo':'dentista','quando':'amanhã às 10:30'})['ja_estava']);self.assertEqual(len(Dav.guardados),1)
            with patch.object(Dav,'do_PUT',lambda self:(self._corpo(),self._diz('',201))):out=agendas.comando({'acao':'criar','titulo':'Fantasma','quando':'amanhã às 18h'});self.assertFalse(out['ok']);self.assertIn('não apareceu',out['error'])

    def test_a_broken_source_is_named_and_the_rest_still_works(self):
        with patch.object(conexoes,'ligada',lambda key:False),patch.object(conexoes,'varias',lambda key:{'Aulas':{'url':self.url+'/aulas.ics'},'Quebrado':{'url':self.url+'/nada'}} if key=='calendario' else {}),patch.object(agendas,'_locais',lambda a,b:[]):out=agendas.comando({'acao':'ver','quando':'amanhã'})
        self.assertEqual(len(out['compromissos']),1);self.assertEqual(list(out['nao_respondeu']),['Quebrado'])


GMAIL='''<html><body><script>addEventListener('hashchange',draw);function draw(){const h=location.hash;if(h.startsWith('#all/'))document.body.innerHTML=`<h2 class="hP">Proposta</h2><div class="adn"><span class="gD" name="Ana" email="ana@x.com"></span><span class="g3" title="1 de jan. de 2027 10:00"></span><div class="a3s">Oi Dief, fecha em 300?<div class="gmail_quote">texto antigo</div></div></div><span role="link" class="ams bkH" onclick="abre()">Responder</span>`;else if(h.startsWith('#search/'))document.body.innerHTML=`<table><tr class="zA zE"><td><span data-legacy-thread-id="abcdef12345"></span><span class="yW"><span email="ana@x.com" name="Ana"></span></span><span class="y6">Proposta</span><span class="y2"> - fecha em 300</span><span class="xW"><span title="hoje"></span></span></td></tr></table>`;}
function abre(){const d=document.createElement('div');d.innerHTML='<div role="textbox" g_editable="true" contenteditable="true" style="min-height:40px;width:300px"></div><div role="button" class="aoO" onclick="manda()">Enviar</div>';document.body.append(d);}
function manda(){fetch('/mail/enviado',{method:'POST',body:document.querySelector('[g_editable]').innerText}).then(()=>{const a=document.createElement('div');a.textContent='Mensagem enviada';document.body.append(a);});}
if(location.search.includes('view=cm')){abre();}else draw();</script></body></html>'''


class Google(BaseHTTPRequestHandler):
    enviados=[];fora=False
    def log_message(self,*_):pass
    def _diz(self,raw,kind='text/html; charset=utf-8',code=200):raw=raw.encode() if isinstance(raw,str) else raw;self.send_response(code);self.send_header('Content-Type',kind);self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)
    def do_POST(self):Google.enviados.append(self.rfile.read(int(self.headers.get('Content-Length') or 0)).decode());self._diz('ok')
    def do_GET(self):
        path=self.path.split('?')[0]
        if Google.fora:return self._diz('<html>entrar</html>',code=401)
        if path=='/mail/feed/atom':return self._diz('<?xml version="1.0"?><feed xmlns="http://purl.org/atom/ns#"><title>Gmail - Inbox for dief@gmail.com</title><fullcount>3</fullcount><entry><title>Proposta</title><summary>fecha em 300</summary><link href="http://mail.google.com/mail?account_id=x&amp;message_id=abcdef12345&amp;view=conv"/><issued>2027-01-01T13:00:00Z</issued><author><name>Ana</name><email>ana@x.com</email></author></entry></feed>','application/atom+xml')
        if path=='/cal/exporticalzip':
            box=io.BytesIO()
            with zipfile.ZipFile(box,'w') as bundle:bundle.writestr('dief.ics',ics.evento('Dentista',AMANHA,AMANHA+timedelta(hours=1))[1])
            return self._diz(box.getvalue(),'application/zip')
        if path.startswith('/mail/'):return self._diz('<title>Fazer login</title><div role=main>Entre</div>' if Google.fora else GMAIL)
        self._diz('nada',code=404)


class GoogleWeb(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ['DIEF_NAVEGADOR']='/opt/pw-browsers/chromium';cls.folder=tempfile.TemporaryDirectory();cls.server=ThreadingHTTPServer(('127.0.0.1',0),Google);threading.Thread(target=cls.server.serve_forever,daemon=True).start()
        from core import google_web
        from core.navegador import Navegador
        cls.g=google_web;cls.browser=Navegador(Path(cls.folder.name)/'navegador');url=f'http://127.0.0.1:{cls.server.server_port}';cls.patches=[patch.object(google_web,'navegador',lambda:cls.browser),patch.object(google_web,'MAIL',url+'/mail/'),patch.object(google_web,'AGENDA',url+'/cal/')];[item.start() for item in cls.patches]
    @classmethod
    def tearDownClass(cls):
        cls.browser.fechar();[item.stop() for item in cls.patches];cls.server.shutdown();cls.server.server_close();os.environ.pop('DIEF_NAVEGADOR',None)
        try:cls.folder.cleanup()
        except OSError:pass

    @unittest.skipUnless(Path('/opt/pw-browsers/chromium').exists(),'navegador de teste ausente')
    def test_mail_and_calendar_by_the_signed_in_session(self):
        g=self.g;self.assertEqual(g.conta(),'dief@gmail.com');box=g.novas();self.assertEqual((box['total'],box['mensagens'][0]['de'],box['mensagens'][0]['id']),(3,'Ana','web:abcdef12345'));mail=g.ler('web:abcdef12345');self.assertEqual((mail['assunto'],mail['de'],mail['texto']),('Proposta','Ana','Oi Dief, fecha em 300?'))
        self.assertEqual(g.procurar('proposta')['mensagens'][0]['assunto'],'Proposta');done=g.responder('web:abcdef12345','Fecho em 300, sim.');self.assertEqual((done['nome'],Google.enviados[-1].strip()),('Ana','Fecho em 300, sim.'));g._cache.clear();rows=g.eventos(AMANHA-timedelta(days=1),AMANHA+timedelta(days=1));self.assertEqual(rows[0]['titulo'],'Dentista')
        Google.fora=True
        try:
            with self.assertRaisesRegex(ValueError,'Entre de novo'):g.novas()
        finally:Google.fora=False


if __name__=='__main__':unittest.main()
