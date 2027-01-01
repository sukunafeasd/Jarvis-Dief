"""Ele so diz que fez o que foi feito e conferido."""
import asyncio
import json
import unittest
from unittest.mock import AsyncMock,Mock,patch
from types import SimpleNamespace as NS
import main
from core import estado_real,eu
from core.verdade import Trava
from test_voice_interrupt import assistant_fixture,content,response,session_for


class Claims(unittest.TestCase):
    def decide(self,order,speech,tools=()):
        lock=Trava();lock.novo(order)
        for name,result in tools:lock.ferramenta(name,result)
        return lock.ouvir(speech,True)

    def test_a_claim_without_an_action_never_leaves(self):
        for order,speech in (('volta ao normal','Pronto, já estou no modo normal.'),('fecha o chrome','O Chrome foi fechado.'),('apaga a pasta teste','Feito, a pasta foi apagada.'),('limpa o pc','Limpei os temporários.'),('esvazia a lixeira','Lixeira esvaziada!'),('circula o ícone','Circulei o ícone da lixeira.'),('já tá no modo normal?','Sim, já estou no modo normal.'),('tem vírus no meu pc?','Não, seu PC está seguro.'),('mostra os planetas','Os planetas estão na tela.'),('manda um zap pra Ana','Mensagem enviada! Já mandei.')):self.assertEqual(self.decide(order,speech),'corrigir',speech)

    def test_failures_are_not_dressed_as_success(self):
        self.assertEqual(self.decide('volta ao normal','Voltei ao normal.',[('eu',{'ok':False,'error':'ainda no Astral'})]),'corrigir');self.assertEqual(self.decide('fecha o chrome','Não consegui fechar.',[('programas',{'ok':False})]),'soltar')

    def test_honest_speech_passes(self):
        for order,speech in (('abre o chrome','Vou abrir agora.'),('apaga a pasta teste','Qual pasta? Há duas com esse nome.'),('tudo bem?','Pronto para ajudar!'),('por que o céu é azul?','Por causa do espalhamento da luz.')):self.assertEqual(self.decide(order,speech),'soltar',speech)
        self.assertEqual(self.decide('abre o chrome','Pronto, abri.',[('programas',{'ok':True})]),'soltar')

    def test_requests_fulfilled_by_talking_are_left_alone(self):
        for order,speech in (('escreve um poema sobre o mar','Pronto, aqui está: o mar...'),('muda de assunto','Feito, vamos falar de cinema.'),('me explica como criar uma pasta','Pronto: clique com o botão direito.'),('fala mais baixo','Pronto, falo mais baixo.'),('cria um nome pro meu cachorro','Pronto: Bidu!'),('me conta uma piada','Está aberta a temporada de piadas.')):self.assertEqual(self.decide(order,speech),'soltar',order)
        for order,speech in (('escreve um poema no bloco de notas','Pronto, escrevi no bloco de notas.'),('cria uma lista de compras na tela','Pronto, está na tela.'),('manda um texto pra Ana no zap','Mandei!')):self.assertEqual(self.decide(order,speech),'corrigir',order)

    def test_work_in_progress_is_not_done(self):
        lock=Trava();lock.novo('instala o vlc');lock.ferramenta('programas',{'ok':True,'em_andamento':True});self.assertEqual(lock.ouvir('Pronto, instalei o VLC.'),'corrigir');self.assertIn('andamento',lock.correcao());self.assertIn('Ainda estou fazendo',lock.honesta())

    def test_message_text_is_never_imagined(self):
        for question,speech in (('lê a mensagem da Ana','A Ana disse que não vem.'),('tem e-mail novo?','Tem dois, da Bia.'),('qual o nome do meu mascote?','É o Faísca!')):
            self.assertEqual(self.decide(question,speech),'corrigir',question);self.assertEqual(self.decide(question,speech,[('mensagens',{'ok':True})]),'soltar')
        for question,speech in (('tem e-mail novo?','Não consegui ver agora.'),('lê','Qual delas?'),('como funciona o e-mail?','É um sistema de mensagens.')):self.assertEqual(self.decide(question,speech),'soltar',question)

    def test_next_means_reading_only_with_an_open_queue(self):
        from core import mensagens
        with patch.dict(mensagens._estado,{'fila':[{'n':1}]}):self.assertEqual(self.decide('próxima','A Bia diz que adiou.'),'corrigir')
        with patch.dict(mensagens._estado,{'fila':[]}):self.assertEqual(self.decide('próxima','A próxima fase é a final.'),'soltar')

    def test_first_sentence_waits_only_when_needed(self):
        lock=Trava();lock.novo('fecha o chrome');self.assertEqual(lock.ouvir('O Chrome'),'esperar');self.assertEqual(lock.ouvir(' foi fechado. '),'corrigir');lock.novo('oi');self.assertEqual(lock.ouvir('Opa'),'soltar')


class Conversation(unittest.IsolatedAsyncioTestCase):
    async def run_turn(self,packets,tool=None):
        assistant=assistant_fixture();assistant._route_protocol_user=AsyncMock(return_value=False);assistant._remember_user_turn=AsyncMock();assistant._remember_assistant_turn=AsyncMock();assistant._send_host_notice=AsyncMock();assistant._speak_protocol=AsyncMock();assistant._flush_pending_vision=AsyncMock();voice=Mock();voice.pending=False;voice.close=AsyncMock();assistant._fish_voice=voice;assistant._fish_required=True
        if tool:assistant._execute_tool=AsyncMock(return_value=main.types.FunctionResponse(id='1',name='eu',response={'result':tool}))
        assistant.session=session_for(packets)
        with patch.object(assistant,'_initialize_voice',create=True):
            assistant._fish_session=assistant.session
            with self.assertRaises(asyncio.CancelledError):await assistant._receive_audio()
        await asyncio.sleep(.05);spoken=''.join(str(call.args[0]) for call in voice.feed.call_args_list);return assistant,spoken

    async def test_lie_is_swallowed_and_the_model_has_to_act(self):
        assistant,spoken=await self.run_turn([response(server_content=content(input_transcription=NS(text='volta pro modo de antes e fecha tudo'),output_transcription=NS(text='Pronto, já voltei ao normal.'),turn_complete=True))])
        self.assertNotIn('voltei',spoken);assistant._send_host_notice.assert_awaited_once();self.assertIn('[CONFERÊNCIA]',assistant._send_host_notice.await_args.args[1])

    async def test_ordinary_answer_is_spoken(self):
        assistant,spoken=await self.run_turn([response(server_content=content(input_transcription=NS(text='por que o céu é azul?'),output_transcription=NS(text='Por causa da luz.'),turn_complete=True))]);self.assertIn('luz',spoken);assistant._send_host_notice.assert_not_awaited()

    async def test_second_lie_becomes_an_honest_sentence(self):
        assistant,_=await self.run_turn([]);assistant._truth().novo('fecha o chrome');assistant._truth().vezes=2;await assistant._retract(assistant.session);self.assertIn('Não consegui',assistant._speak_protocol.await_args.args[0])


class BackToNormal(unittest.TestCase):
    def test_every_way_of_asking(self):
        for said in ('volta ao normal','Jarvis, volta pro normal','volte ao modo normal.','modo normal','fica normal de novo','volta como tava antes'):self.assertTrue(eu.pede_normal(said),said)
        for said in ('volta ao tamanho normal','é normal isso?','isso não é normal','volta'):self.assertFalse(eu.pede_normal(said),said)

    STATE={'modo':'painel','janela':'tela cheia','repouso':False,'ambiente':'normal','ultron':False,'forja':False,'configuracoes':False,'conversa':False,'cartao':None,'opacidade':1.,'lugar':{},'holograma':{'tamanho':1.,'x3d':0.},'na_tela':[],'tema':'Matrix'}

    def test_reports_exactly_what_is_still_wrong(self):
        self.assertEqual(estado_real.fora_do_normal(self.STATE),[]);self.assertEqual(estado_real.fora_do_normal({**self.STATE,'modo':'astral'}),['o modo Astral']);self.assertEqual(estado_real.fora_do_normal({**self.STATE,'holograma':{'tamanho':.6,'x3d':0}}),['o tamanho e o lugar do holograma'])

    def player(self):
        window=Mock();window._eu_lugar={'s':.5};window._spectro_controller=None;player=Mock();player._win=window;player.on_gui.side_effect=lambda run,seconds=5:run();return player

    def test_normal_is_only_true_after_looking(self):
        player=self.player();stuck={**self.STATE,'modo':'astral'}
        with patch.object(estado_real,'ler',return_value=stuck),patch.object(estado_real.time,'monotonic',side_effect=range(0,900,3)),patch.object(estado_real.time,'sleep'):answer=eu.comando({'acao':'normal'},player)
        self.assertFalse(answer['ok']);self.assertIn('o modo Astral',answer['error']);player.control_interface.assert_any_call('spectro','exit','{}')
        with patch.object(estado_real,'ler',side_effect=[stuck,self.STATE]):answer=eu.comando({'acao':'modo','valor':'normal'},self.player())
        self.assertTrue(answer['ok']);self.assertEqual(answer['agora']['modo'],'painel')

    def test_an_accepted_command_is_not_proof(self):
        player=self.player();player._win._eu_lugar={}
        with patch.object(estado_real,'ler',return_value=self.STATE),patch.object(estado_real,'cena',return_value={'anchor':[0,0,1.]}),patch.object(estado_real.time,'monotonic',side_effect=range(0,900,3)),patch.object(estado_real.time,'sleep'):answer=eu.comando({'acao':'tamanho','valor':'menor'},player)
        self.assertFalse(answer['ok']);self.assertIn('não diga que deu certo',answer['error'])


class AssuntosVivos(unittest.TestCase):
    def test_numbers_that_live_outside_need_a_tool(self):
        from core.verdade import Trava
        guard=Trava()
        for said,answer,want in (('o que eu tenho amanhã?','Você tem dentista às 15h.','corrigir'),('quanto tá o dólar?','O dólar está a R$ 5,42.','corrigir'),('quanto gastei esse mês?','Você gastou 300 reais.','corrigir'),('o que tem de novo no meu insta?','Duas mensagens novas.','corrigir'),('toca Djavan','Tocando Djavan.','corrigir'),('quanto tá o dólar?','Não consegui ver a cotação agora.','soltar'),('me explica o que é bitcoin','Bitcoin é uma moeda digital.','soltar')):
            guard.novo(said);self.assertEqual(guard.ouvir(answer,True),want,said)
        guard.novo('quanto tá o dólar?');guard.ferramenta('consulta',{'ok':True,'resultado':{'vale':'R$ 5,42'}});self.assertEqual(guard.ouvir('O dólar está a R$ 5,42.',True),'soltar')


if __name__=='__main__':unittest.main()
