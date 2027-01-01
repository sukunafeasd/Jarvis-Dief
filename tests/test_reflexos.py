"""O basico dito de qualquer jeito e cumprido na hora; o resto segue para a conversa."""
import asyncio
import unittest
from unittest.mock import AsyncMock,MagicMock,patch
from core import parecido,reflexos
from tests.caminho import jarvis

ENCERRAR=('encerrar sessão','encessar sessao','encerra a sessão jarvis','pode encerrar','jarvis encerra','fecha o jarvis','se fecha','desliga jarvis','sai do programa','tchau jarvis','até amanhã jarvis','finaliza a seção por favor','jarvis, pode se desligar','ensserra a sessao','fechar o aplicativo','encerrar o jarvis agora')
OUTRA_COISA=('encerra o chrome','desliga o computador','fecha a janela','fecha','desliga','encerra a sessão do windows','tchau','até mais','não encerra a sessão','para','fecha tudo','sai do astral','boa noite','encerra a contagem','como encerro a sessão','desliga a luz da sala','termina o texto pra mim','fecha a conversa','quero sair hoje à noite','jarvis','oi jarvis','acaba com a dúvida','fecha o arquivo','para a música')


class Janela:
    def __init__(self,**pins):self._pin_previews=pins
    def _pin_key_of(self,said):
        from core.poder import plain
        text=plain(said);return next((key for key,item in self._pin_previews.items() if plain(item['data'].get('title')) and (plain(item['data']['title']) in text or text in plain(item['data']['title']))),'')
CLIMA={'data':{'kind':'weather','title':'Clima'}};AGUA={'data':{'kind':'peca','peca':'contador','title':'Copos de água'}};LISTA={'data':{'kind':'peca','peca':'lista','title':'Mercado','params':{'itens':[['leite',0],['pão',0]]}}}


class Entender(unittest.TestCase):
    def test_closing_said_in_many_ways_and_only_closing(self):
        for said in ENCERRAR:self.assertTrue(reflexos.despedida(said),said)
        for said in OUTRA_COISA:self.assertFalse(reflexos.despedida(said),said)

    def test_size_of_pins_in_loose_words(self):
        w=Janela(weather=CLIMA,agua=AGUA)
        for said in ('diminui o clima','deixa o clima menor','o clima tá muito grande','diminui esse clima aí jarvis','diminue o clima'):
            got=reflexos.entender(said,w);self.assertEqual((got or ['',{}])[0],'tela',said);self.assertEqual((got[1]['acao'],got[1]['tamanho'],got[1]['nome']),('mudar','menor','clima'),said)
        for said in ('diminui as coisas fixadas','as peças estão muito grandes','tá ocupando muito espaço essas coisas fixadas'):got=reflexos.entender(said,w);self.assertEqual(got[1],{'acao':'mudar','tamanho':'menor'},said)
        self.assertEqual(reflexos.entender('mais um pouco',w)[1],{'acao':'mudar','tamanho':'menor'});self.assertEqual(reflexos.entender('aumenta o clima',w)[1]['tamanho'],'maior')
        for said in ('diminui o volume','fica menor','diminui a letra do documento','meu salário é muito grande','não diminui o clima'):self.assertIsNone(reflexos.entender(said,w) if reflexos._ultimo.update(em=0) is None else None,said)

    def test_pin_unpin_count_and_check(self):
        w=Janela(weather=CLIMA,agua=AGUA,lista=LISTA)
        self.assertEqual(reflexos.entender('fixa a lua e o dólar aí',w)[1],{'acao':'fixar','itens':['a lua','o dólar']});self.assertEqual(reflexos.entender('desafixa tudo',w)[1],{'acao':'desafixar','nome':'tudo'});self.assertEqual(reflexos.entender('tira o clima fixado',w)[1],{'acao':'desafixar','nome':'clima'})
        self.assertEqual(reflexos.entender('bebi mais um copo de água',w)[1]['acao'],'mudar');self.assertEqual(reflexos.entender('comprei o leite',w)[1]['nome'],'Mercado');self.assertIsNone(reflexos.entender('comprei um carro',w));self.assertEqual(reflexos.entender('limpa a tela',w)[1],{'acao':'limpar'})
        for said in ('o que é o clima','fixa a ideia de que amanhã tem prova','me conta uma história da lua','tira uma foto'):self.assertIsNone(reflexos.entender(said,w),said)

    def test_near_words(self):
        self.assertEqual(reflexos.consertar('entra no modo stral'),'entra no modo astral');self.assertEqual(reflexos.consertar('modo escuro'),'modo escuro')
        from core import conexoes,eu,fixos
        self.assertEqual(eu.pagina('abre as conecsões'),'connections');self.assertEqual(eu.pagina('abilidades'),'skills');self.assertEqual(conexoes.achar('instagran'),'instagram');self.assertEqual(conexoes.achar('uatsap'),'whatsapp');self.assertEqual(fixos.pedido('noticias')['kind'],'news');self.assertEqual(fixos.pedido('notícas')['kind'],'news');self.assertIsNone(fixos.pedido('carro'))
        schema={'parameters':{'properties':{'acao':{'enum':['verificar','ler','responder']},'tamanho':{'enum':['menor','maior']},'nome':{}}}}
        self.assertEqual(parecido.arrumar({'action':'leia','name':'Ana','tamanho':'diminuir'},schema),{'acao':'ler','nome':'Ana','tamanho':'menor'});self.assertEqual(parecido.arrumar({'acao':'xyzk'},schema),{'acao':'xyzk'})


class PeloCaminhoReal(unittest.IsolatedAsyncioTestCase):
    async def test_end_session_closes_even_when_the_model_says_nothing(self):
        live=jarvis();live._speak_protocol=AsyncMock();live._save_session_summary=AsyncMock(side_effect=RuntimeError('sem rede'));live._response_busy=lambda:False
        with patch('os._exit') as leave,patch('core.administrador.close'):
            self.assertTrue(await live._route_protocol_user_once('encessar sessão'));live._speak_protocol.assert_awaited_once_with('Até logo.')
            for _ in range(60):
                await asyncio.sleep(.05)
                if leave.called:break
            leave.assert_called_once_with(0)

    async def test_reflex_says_what_really_happened(self):
        live=jarvis();live._speak_protocol=AsyncMock()
        with patch('core.reflexos.entender',return_value=('tela',{'acao':'mudar','nome':'clima','tamanho':'menor'})),patch('core.tela.comando',return_value={'ok':False,'error':'Já está no menor tamanho que ainda dá para ler.'}):self.assertTrue(await live._route_protocol_user_once('diminui o clima'))
        live._speak_protocol.assert_awaited_once_with('Já está no menor tamanho que ainda dá para ler.')

    async def test_almost_right_arguments_reach_the_tool_fixed(self):
        from google.genai import types
        live=jarvis();seen=[]
        with patch('core.mensagens.comando',lambda p,player=None:seen.append(p) or {'ok':True}):await live._answer_tool(types.FunctionCall(id='1',name='mensagens',args={'action':'leia','qual':'Ana'}))
        self.assertEqual(seen,[{'acao':'ler','qual':'Ana'}])


if __name__=='__main__':unittest.main()
