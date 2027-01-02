"""Ele descobre o motivo, arruma por tras e tenta de novo; e nunca repete o que pode dar estrago."""
import asyncio
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock,patch

os.environ.setdefault('QT_QPA_PLATFORM','offscreen');sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from core import pc,resolver,spotify_app


def falha(text,**extra):return {'ok':False,'error':text,**extra}


class Motivos(unittest.TestCase):
    def setUp(self):
        for patcher in (patch.object(resolver.time,'sleep'),patch.object(resolver,'travado',return_value=False),patch.object(resolver,'online',return_value=True)):patcher.start();self.addCleanup(patcher.stop)

    def test_closed_program_is_opened_and_the_order_is_done(self):
        again=Mock(return_value={'ok':True,'janela':'Word'})
        with patch.object(pc,'_match_windows',side_effect=[[],[{'handle':1}],[{'handle':1}]]),patch.object(pc,'minimizadas',return_value=[]),patch.object(pc,'_open',return_value={'ok':True}) as opened:
            out=resolver.resolver('agir',{'acao':'clicar','alvo':'Salvar'},falha('Não achei "Salvar" na tela.'),again,dito='clica em salvar no word')
        opened.assert_called_once_with('word');again.assert_called_once();self.assertTrue(out['ok']);self.assertIn('Word estava fechado',out['resolvi'])

    def test_asking_to_bring_a_closed_program_opens_it_but_closing_never_does(self):
        with patch.object(resolver,'abrir_na_frente',return_value=True) as opened:
            out=resolver.resolver('programas',{'acao':'trazer_para_frente','nome':'Excel'},falha('Não há janela de "Excel" aberta.'),lambda *_:{'ok':True})
            self.assertTrue(out['ok']);opened.assert_called_once()
            out=resolver.resolver('programas',{'acao':'fechar','nome':'Excel'},falha('Não há janela de "Excel" aberta.'),Mock(side_effect=AssertionError));self.assertFalse(out['ok']);opened.assert_called_once()

    def test_internet_back_in_time_or_an_honest_reason(self):
        with patch.object(resolver,'online',side_effect=[False,False,True]):out=resolver.resolver('consulta',{'assunto':'dinheiro'},falha('timed out'),lambda *_:{'ok':True,'resultado':5})
        self.assertIn('internet',out['resolvi'])
        with patch.object(resolver,'online',return_value=False),patch.object(resolver,'esperar',return_value=None):out=resolver.resolver('consulta',{'assunto':'dinheiro'},falha('timed out'),Mock(side_effect=AssertionError))
        self.assertEqual(out['motivo'],'A internet deste computador caiu.');self.assertIn('pedir de novo',out['proximo_passo'])

    def test_file_that_moved_is_found_and_read_from_the_new_place(self):
        with tempfile.TemporaryDirectory() as folder:
            target=Path(folder)/'contas'/'boleto.txt';target.parent.mkdir();target.write_text('12,90',encoding='utf-8')
            with patch.object(pc,'_search',return_value={'achados':[str(target)]}):
                out=resolver.resolver('arquivos',{'acao':'ler','caminho':'documentos/boleto.txt'},falha('Não achei C:\\x\\boleto.txt. Use procurar para localizar.'),lambda _,args:pc.arquivos(args))
                self.assertTrue(out['ok']);self.assertIn('estava em',out['resolvi'])
                out=resolver.resolver('arquivos',{'acao':'apagar','caminho':'documentos/boleto.txt'},falha('Não achei C:\\x\\boleto.txt. Use procurar para localizar.'),Mock(side_effect=AssertionError))
                self.assertFalse(out['ok']);self.assertIn(str(target),out['proximo_passo']);self.assertTrue(target.exists())

    def test_read_only_file_is_released(self):
        with tempfile.TemporaryDirectory() as folder:
            target=Path(folder)/'nota.txt';target.write_text('x',encoding='utf-8');target.chmod(0o444)
            out=resolver.resolver('arquivos',{'acao':'renomear','caminho':str(target),'destino':'b.txt'},falha('O Windows negou o acesso. Use comando com admin=true se isso exigir administrador.'),lambda *_:{'ok':True})
            self.assertTrue(out['ok']);self.assertTrue(target.stat().st_mode&0o200)

    def test_button_below_is_reached_by_scrolling(self):
        browser=Mock();answers=[falha('Não achei "Finalizar" na página. Tenho: Início.'),{'ok':True,'mudou':True}]
        with patch('core.navegador.navegador',return_value=browser):out=resolver.resolver('navegar',{'acao':'clicar','item':'Finalizar'},falha('Não achei "Finalizar" na página. Tenho: Início.'),lambda *_:answers.pop(0))
        self.assertTrue(out['ok']);self.assertEqual(browser.rolar.call_count,2)

    def test_old_number_becomes_the_name(self):
        seen=[]
        with patch('core.olhos.last',return_value=NS(elements=[NS(number=7,name='Enviar arquivo')])):resolver.resolver('agir',{'acao':'clicar','alvo':'7'},falha('Esse número é de um olhar antigo. Use olhar de novo.'),lambda name,args:seen.append(args) or {'ok':True})
        self.assertEqual(seen[0]['alvo'],'Enviar arquivo')

    def test_dead_browser_restarts(self):
        browser=Mock()
        with patch('core.navegador.navegador',return_value=browser):out=resolver.resolver('navegar',{'acao':'abrir','onde':'x.com'},falha('O navegador não concluiu: Target page, context or browser has been closed'),lambda *_:{'ok':True})
        browser.fechar.assert_called_once();self.assertIn('reiniciei',out['resolvi'])

    def test_not_installed_says_so_and_offers(self):
        out=resolver.resolver('programas',{'acao':'abrir','nome':'VLC'},falha('Não achei "VLC" entre os programas, pastas ou sites.'),Mock(side_effect=AssertionError));self.assertIn('não está instalado',out['motivo']);self.assertIn('instalar',out['proximo_passo'])


class Limites(unittest.TestCase):
    def test_what_may_have_happened_is_never_repeated(self):
        never=Mock(side_effect=AssertionError('repetiu'))
        for name,args,result in (('mensagens',{'acao':'enviar_rascunhos'},falha('timed out')),('mensagens',{'acao':'responder'},falha('demorou demais')),('comando',{'script':'x'},falha('timeout')),('navegar',{'acao':'clicar'},falha('A página demorou demais para responder.')),('send_message',{},falha('connection reset')),('musica',{'acao':'tocar'},falha('timeout',execution_started=True))):
            with self.subTest(tool=name,args=args),patch.object(resolver,'online',return_value=True),patch.object(resolver.time,'sleep'):self.assertFalse(resolver.resolver(name,args,result,never)['ok'])
        never.assert_not_called()

    def test_questions_cancellations_and_success_are_left_alone(self):
        for result in ({'ok':True},{'ok':False,'precisa_confirmar':True},{'ok':False,'cancelled':True},{'ok':False,'uncertain':True},{'ok':False,'nao_ligado':True},'texto solto',None):self.assertIsNone(resolver.resolver('navegar',{},result,Mock(side_effect=AssertionError)))

    def test_he_gives_up_after_two_ways_and_tells_the_next_step(self):
        tries=[]
        with patch.object(resolver.time,'sleep'),patch.object(resolver,'online',return_value=True):out=resolver.resolver('consulta',{'assunto':'cep'},falha('HTTP 503'),lambda *_:tries.append(1) or falha('HTTP 503'))
        self.assertEqual(len(tries),1);self.assertTrue(out['proximo_passo']);self.assertTrue(out['motivo'])

    def test_the_person_talking_over_stops_it(self):
        out=resolver.resolver('consulta',{},falha('HTTP 503'),Mock(side_effect=AssertionError),parar=lambda:True);self.assertFalse(out['ok'])


class Musica(unittest.TestCase):
    def test_closed_spotify_opens_behind_and_says_it(self):
        found={'tipo':'track','id':'a','titulo':'Oceano','artista':'Djavan'}
        with patch.object(spotify_app,'executavel',return_value='C:/Spotify.exe'),patch.object(spotify_app,'aberto',return_value=False),patch.object(spotify_app,'abrir_escondido') as opened,patch.object(spotify_app,'pronto') as ready,patch.object(spotify_app,'achar',return_value=found),patch.object(spotify_app,'titulo',return_value=None),patch.object(spotify_app,'conectada',return_value=True),patch.object(spotify_app,'_pela_conta',return_value={'titulo':'Oceano','artista':'Djavan','no_app':True}) as account,patch.object(spotify_app,'_tocou',side_effect=lambda text,where:{'tocando':text,'onde':where}):
            out=spotify_app.tocar('Oceano do Djavan')
        opened.assert_called_once();ready.assert_called_once();self.assertEqual(account.call_args.args[1],'abrindo');self.assertEqual(out['tocando'],'Oceano - Djavan');self.assertIn('estava fechado',out['resolvi'])

    def test_when_it_really_does_not_start_the_reason_is_read_from_its_window(self):
        found={'tipo':'track','id':'a','titulo':'Oceano','artista':'Djavan'}
        with patch.object(spotify_app,'executavel',return_value='C:/Spotify.exe'),patch.object(spotify_app,'aberto',return_value=True),patch.object(spotify_app,'achar',return_value=found),patch.object(spotify_app,'titulo',return_value=None),patch.object(spotify_app,'conectada',return_value=False),patch.object(spotify_app,'_pelo_app',return_value=None),patch.object(spotify_app,'janela',return_value=(5,'Spotify')),patch('core.olhos.read_window',return_value=[NS(name='Entrar'),NS(name='Inscrever-se')]):
            out=spotify_app.tocar('Oceano')
        self.assertFalse(out['ok']);self.assertIn('entrar na conta',out['motivo']);self.assertIn('proximo_passo',out)


class NaConversa(unittest.IsolatedAsyncioTestCase):
    async def test_the_model_receives_the_solved_result(self):
        from main import JarvisLive,types
        owner=JarvisLive.__new__(JarvisLive);owner.ui=Mock();owner._cancelled_tool_ids=set();calls=[]
        async def body(call):
            calls.append(dict(call.args));return types.FunctionResponse(id=call.id,name=call.name,response={'result':json.dumps({'ok':True,'texto':'12'})})
        owner._execute_tool_body=body;call=types.FunctionCall(id='1',name='consulta',args={'assunto':'cep'});bad=types.FunctionResponse(id='1',name='consulta',response={'result':json.dumps(falha('HTTP 503'))})
        with patch.object(resolver,'online',return_value=True),patch.object(resolver.time,'sleep'):out=await owner._resolve_failure(call,bad)
        value=json.loads(out.response['result']);self.assertTrue(value['ok']);self.assertTrue(value['resolvi']);self.assertEqual(calls,[{'assunto':'cep'}])
        fine=types.FunctionResponse(id='1',name='consulta',response={'result':'{"ok":true}'});self.assertIs(await owner._resolve_failure(call,fine),fine)


if __name__=='__main__':unittest.main()
