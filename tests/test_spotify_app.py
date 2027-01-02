"""Spotify: achar a musica certa e so dizer que toca quando toca."""
import os
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM','offscreen');sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from core import conexoes,locais,navegador as nav,spotify_app as spot
from tests.test_redes import chromium

# A mesma estrutura da pagina real: enderecos com idioma, linhas, barra de baixo e aparelhos.
PAGINA='''<!doctype html><meta charset=utf-8><title>Spotify</title><nav><p id="listrow-title-spotify:playlist:AAAAAAAAAAAAAAAAAAAAA1">Treino pesado</p><button data-testid="user-widget-link">Ana</button></nav>
<main></main><div data-testid="now-playing-bar"><div data-testid="now-playing-widget"><a data-testid="context-item-link"></a><a data-testid="context-item-info-artist"></a></div><button data-testid="control-button-playpause" aria-label="Tocar"></button><button data-testid="control-button-skip-forward" aria-label="Avançar"></button><span data-testid="playback-position">0:00</span><button aria-label="Conectar a um dispositivo" id=ap></button></div><div id=painel></div>
<script>
const F=[['Construção (Ao Vivo)','Chico Buarque','3FIuBxOxuQ6kYy8JO0gq2a'],['Construção','Chico Buarque','7KHCdecBpKAljfKBsqd5uh'],['Cotidiano','Chico Buarque','1Eg2i3kesdGT8UdmA74RUf']];window.toca=null;window.onde='navegador';let s=0;
const bt=document.querySelector('[data-testid="control-button-playpause"]');
function comeca(t,a){if(window.mudo)return;window.toca=t;s=0;document.querySelector('[data-testid="context-item-link"]').textContent=t;document.querySelector('[data-testid="context-item-info-artist"]').textContent=a;bt.setAttribute('aria-label','Pausar');}
setInterval(()=>{if(bt.getAttribute('aria-label')==='Pausar'){s++;document.querySelector('[data-testid="playback-position"]').textContent='0:0'+s;}},250);
bt.onclick=()=>bt.setAttribute('aria-label',bt.getAttribute('aria-label')==='Pausar'?'Tocar':'Pausar');document.querySelector('[data-testid="control-button-skip-forward"]').onclick=()=>comeca('Cotidiano','Chico Buarque');
ap.onclick=()=>{painel.innerHTML='<aside aria-label="Conectar a um dispositivo"><button>Este navegador</button></aside>';setTimeout(()=>{const b=document.createElement('button');b.textContent=window.PC;b.onclick=()=>{window.onde='app';};if(window.PC)painel.firstChild.append(b);},400);};
setTimeout(()=>{const m=document.querySelector('main'),p=location.pathname;
 if(/^\\/search\\/.*playlists/.test(p))m.innerHTML='<div data-testid="search-category-card-0"><a href="/intl-pt/playlist/BBBBBBBBBBBBBBBBBBBBB2"><span data-encore-id="cardTitle">Treino 2027</span></a></div>';
 else if(/^\\/search/.test(p))m.innerHTML=F.map(([t,a,i])=>`<div data-testid="tracklist-row"><a href="/intl-pt/track/${i}">${t}</a><a href="/intl-pt/artist/6tOsSffQQIXmK8TqsDck8t">${a}</a><button aria-label="Tocar ${t} de ${a}"></button></div>`).join('');
 else m.innerHTML='<div data-testid="action-bar-row"><button data-testid="play-button" aria-label="Play"></button></div>';
 m.querySelectorAll('[data-testid="tracklist-row"] button').forEach((b,n)=>b.onclick=()=>comeca(F[n][0],F[n][1]));const g=m.querySelector('[data-testid="play-button"]');if(g)g.onclick=()=>comeca('Primeira da lista','Vários');},150);
</script>'''


class Site(BaseHTTPRequestHandler):
    antes=''
    def log_message(self,*_):pass
    def do_GET(self):raw=PAGINA.replace('<script>','<script>'+Site.antes,1).encode();self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)


class Tocar(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=ThreadingHTTPServer(('127.0.0.1',0),Site);threading.Thread(target=cls.server.serve_forever,daemon=True).start();cls.temp=tempfile.TemporaryDirectory(ignore_cleanup_errors=True);cls.nav=nav.Navegador(Path(cls.temp.name)/'p')
        cls.fixes=[patch.dict('os.environ',{'DIEF_NAVEGADOR':chromium()}),patch.object(nav,'_shared',cls.nav),patch.object(spot,'BASE',f'http://127.0.0.1:{cls.server.server_port}'),patch.object(conexoes,'ligada',lambda key:key=='spotify_web')]
        for item in cls.fixes:item.start()
    @classmethod
    def tearDownClass(cls):
        cls.nav.fechar()
        for item in cls.fixes:item.stop()
        cls.server.shutdown()
    def setUp(self):Site.antes='';spot._fonte['onde']=''
    def js(self,code):
        async def work(page,_):return await page.evaluate(code)
        return self.nav.usar(work,10,propria='spotify')

    def test_plays_hidden_when_there_is_no_app_and_obeys_pause_and_next(self):
        out=locais.musica('tocar','construção do chico buarque');self.assertEqual(out['tocando'],'Construção - Chico Buarque');self.assertTrue(out['conferido']);self.assertIn('Jarvis',out['onde']);self.assertIn('spotify',self.nav._presas)
        self.assertEqual(locais.tocando(),'Construção - Chico Buarque');self.assertTrue(locais.musica('pausar')['pausado']);self.assertIsNone(locais.tocando());self.assertEqual(locais.musica('proxima')['tocando'],'Cotidiano')

    def test_the_app_receives_the_order_without_opening_a_window(self):
        import platform
        Site.antes=f'window.PC={platform.node()!r};'
        with patch.object(spot,'executavel',lambda:'C:/Spotify.exe'),patch.object(spot,'aberto',lambda:False),patch.object(spot,'abrir_escondido') as opened,patch.object(spot,'_pelo_app') as window:
            out=locais.musica('tocar','cotidiano');opened.assert_called_once();window.assert_not_called()
        self.assertEqual(out['tocando'],'Cotidiano - Chico Buarque');self.assertIn('aplicativo',out['onde']);self.assertEqual(self.js('()=>window.onde'),'app')

    def test_the_app_button_is_the_second_way(self):
        with patch.object(spot,'executavel',lambda:'C:/Spotify.exe'),patch.object(spot,'aberto',lambda:True),patch.object(spot,'_pela_conta',side_effect=ValueError('caiu')),patch.object(spot,'_pelo_app',return_value='Chico Buarque - Cotidiano'):out=spot.tocar('cotidiano')
        self.assertEqual(out['tocando'],'Chico Buarque - Cotidiano')

    def test_never_says_it_plays_when_it_does_not(self):
        Site.antes='window.mudo=true;'
        with patch.object(spot,'_esperar_som',side_effect=_nada):out=spot.tocar('cotidiano')
        self.assertFalse(out['ok']);self.assertIn('Cotidiano',out['achei']);self.assertNotIn('tocando',out)

    def test_playlists_mine_first(self):
        self.assertEqual(spot.achar('minha playlist de treino')['titulo'],'Treino pesado');self.assertEqual(spot.achar('playlist de treino')['titulo'],'Treino 2027')
        self.assertEqual(spot.tocar('minhas curtidas')['tocando'],'Primeira da lista - Vários')

    def test_what_was_asked(self):
        for said,wanted in (('algo do Djavan',('artist','Djavan',False)),('música de dormir',('playlist','dormir',False)),('a música Evidências',('track','Evidências',False)),('o álbum Clube da Esquina',('album','Clube da Esquina',False)),('toca a playlist de treino no spotify',('playlist','treino',False))):
            with self.subTest(said):self.assertEqual(spot.pedido(said),wanted)
        rows=[{'titulo':'Evidências (Karaokê)','artista':'X'},{'titulo':'Evidências - Ao Vivo','artista':'Chitãozinho & Xororó'},{'titulo':'Evidências','artista':'Chitãozinho & Xororó'}]
        self.assertEqual(spot.escolher('evidencias',rows),rows[2]);self.assertEqual(spot.escolher('evidencias ao vivo',rows),rows[1]);self.assertIsNone(spot.escolher('garota de ipanema',rows))

    def test_the_right_button_of_the_app_window(self):
        from core.olhos import Element
        window=(0,0,1200,800);score=spot._nota_botao({'titulo':'Cotidiano','tipo':'track'});pick=lambda rows:max(rows,key=lambda item:score(item,window)).name if any(score(item,window) for item in rows) else None
        rows=[Element('Play','botão',(300,300,356,356)),Element('Tocar Outra de Alguém','botão',(300,500,330,530)),Element('Tocar','botão',(580,740,612,772))];self.assertEqual(pick(rows),'Play')
        self.assertEqual(pick(rows+[Element('Tocar Cotidiano de Chico Buarque','botão',(300,420,330,450))]),'Tocar Cotidiano de Chico Buarque');self.assertIsNone(pick(rows[1:]))


async def _nada(*_,**__):return None


if __name__=='__main__':unittest.main()
