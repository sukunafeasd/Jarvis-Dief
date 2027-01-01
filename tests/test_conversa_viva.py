"""Nenhuma ferramenta cala a conversa, e a tarefa longa anda ao lado."""
import asyncio
import threading
import time
from types import SimpleNamespace as N
import unittest
from unittest.mock import AsyncMock,Mock,patch
import main
from core import ajudante,gemini,poder,voz_ao_vivo


def assistant():
    live=main.JarvisLive.__new__(main.JarvisLive);live.session=N(send_tool_response=AsyncMock());live._interrupted=False;live._manual_rest=False;live._response_epoch=0;live._cancelled_tool_ids=set();live._tools_inflight=0;live._pending_vision=None;live._flush_pending_vision=AsyncMock();live.speak=Mock();return live


def call(name,identifier='1',**args):return main.types.FunctionCall(id=identifier,name=name,args=args)


class ToolsBeside(unittest.IsolatedAsyncioTestCase):
    async def test_slow_tool_answers_in_time_and_delivers_later(self):
        live=assistant();gate=asyncio.Event()
        async def slow(fc):await gate.wait();return main.types.FunctionResponse(id=fc.id,name=fc.name,response={'result':{'ok':True,'pronto':'sim'}})
        live._answer_tool=slow
        with patch.object(voz_ao_vivo,'prazo',return_value=.05):await live._run_tool_batch(live.session,[call('comando')],False,0)
        sent=live.session.send_tool_response.await_args.kwargs['function_responses'][0];self.assertTrue(sent.response['result']['em_andamento']);live.speak.assert_not_called()
        gate.set();await asyncio.sleep(.05);self.assertIn('"pronto": "sim"',live.speak.call_args[0][0]);self.assertIn('RESULTADO DE comando',live.speak.call_args[0][0])

    async def test_the_receive_loop_is_free_while_a_tool_runs(self):
        live=assistant()
        async def slow(fc):await asyncio.sleep(.4);return main.types.FunctionResponse(id=fc.id,name=fc.name,response={'result':'ok'})
        live._answer_tool=slow;started=time.monotonic();await live._start_tool_batch([call('tela')],False,0);self.assertLess(time.monotonic()-started,.2);live.session.send_tool_response.assert_not_awaited();await asyncio.sleep(.5);live.session.send_tool_response.assert_awaited_once()

    async def test_failure_is_an_answer_and_interruption_stops_the_queue(self):
        live=assistant()
        async def boom(fc):raise RuntimeError('quebrou')
        live._answer_tool=boom
        with patch('traceback.print_exc'):await live._run_tool_batch(live.session,[call('tela')],False,0)
        self.assertIn('quebrou',live.session.send_tool_response.await_args.kwargs['function_responses'][0].response['result']['error'])
        live._interrupted=True;live._answer_tool=AsyncMock();await live._run_tool_batch(live.session,[call('tela')],False,0);live._answer_tool.assert_not_awaited()


class GivingUp(unittest.TestCase):
    def test_short_refusals_stop_the_hands_and_nothing_else_does(self):
        for said in ('para','Cancela!','jarvis, para tudo','não desliga','cancela isso por favor'):self.assertTrue(main.GIVE_UP.match(poder.plain(said)),said)
        for said in ('para o canto direito','cancela a assinatura da Netflix','para que serve isso','pare de falar do dólar'):self.assertFalse(main.GIVE_UP.match(poder.plain(said)),said)


class Models(unittest.TestCase):
    def test_new_models_first_with_the_old_one_behind(self):
        self.assertEqual(gemini.LIVE_MODELS[0],'models/gemini-live-1');self.assertIn('models/gemini-3.1-flash-live-preview',gemini.LIVE_MODELS)
        with patch('memory.config_manager.load_api_keys',return_value={'modelo_de_voz':'gemini-3.1-flash-live-preview'}):self.assertEqual(gemini.live_order()[0],'models/gemini-3.1-flash-live-preview')

    def test_only_new_models_receive_behavior(self):
        rows=[{'name':'tela'},{'name':'comando'}];self.assertEqual(voz_ao_vivo.declaracoes(rows,'models/gemini-3.1-flash-live-preview'),rows);self.assertEqual([row['behavior'] for row in voz_ao_vivo.declaracoes(rows,'models/gemini-live-1')],['BLOCKING','NON_BLOCKING'])
        self.assertEqual(voz_ao_vivo.agenda('comando','models/gemini-live-1'),'WHEN_IDLE');self.assertIsNone(voz_ao_vivo.agenda('comando','models/gemini-3.1-flash-live-preview'))

    def test_a_refusal_is_never_mistaken_for_a_bad_key(self):
        new,old='models/gemini-live-1','models/gemini-3.1-flash-live-preview'
        self.assertTrue(voz_ao_vivo.recusado(new,'received 1007 (invalid frame payload data) Request contains an invalid argument.'))
        self.assertFalse(voz_ao_vivo.recusado(new,'received 1007 API key not valid. Please pass a valid API key.'));self.assertFalse(voz_ao_vivo.recusado(old,'received 1007 (invalid frame payload data)'))
        gemini._cooldown.clear()
        with patch('memory.config_manager.load_api_keys',return_value={}):
            self.assertEqual(gemini.live_model(),new);gemini.set_aside(new);self.assertEqual(gemini.live_model(),'models/gemini-4-live');gemini.set_aside('models/gemini-4-live');self.assertEqual(gemini.live_model(),old)
        gemini._cooldown.clear()

    def test_a_silent_model_is_replaced_on_the_second_time(self):
        gemini._stalls.clear()
        with patch.object(gemini,'_cool') as rest:self.assertFalse(gemini.note_live_stall('m',0));self.assertTrue(gemini.note_live_stall('m',60));rest.assert_called_once()
        gemini._stalls.clear();self.assertFalse(gemini.note_live_stall('m',0));self.assertFalse(gemini.note_live_stall('m',9999))


def reply(name,args,identifier='c1'):
    import json
    return {'tool_calls':[{'id':identifier,'type':'function','function':{'name':name,'arguments':json.dumps(args)}}]}


class Helper(unittest.TestCase):
    def run_task(self,replies,execute=None,asked='organiza meus downloads'):
        script=iter(replies);seen=[]
        def question(messages,functions,resting=None):seen.append([dict(item) for item in messages]);return next(script)
        task=ajudante.Tarefa('organizar',execute or (lambda name,args:{'result':{'ok':True}}),[],asked,question=question);return task,task.run(),seen

    def test_works_until_done(self):
        ran=[];task,result,seen=self.run_task([reply('arquivos',{'acao':'listar'}),reply('arquivos',{'acao':'mover'}),reply('terminar',{'situacao':'pronto','resumo':'Organizei.'})],lambda name,args:ran.append((name,args['acao'])) or {'result':{'ok':True}})
        self.assertEqual(ran,[('arquivos','listar'),('arquivos','mover')]);self.assertEqual(result['situacao'],'pronto');self.assertEqual(seen[1][-1]['role'],'tool')

    def test_does_not_repeat_the_same_step_forever(self):
        ran=[];_,_,seen=self.run_task([reply('agir',{'acao':'clicar','alvo':'1'})]*3+[reply('terminar',{'situacao':'impossivel','resumo':'x'})],lambda name,args:ran.append(1) or {'result':{'ok':True}});self.assertEqual(len(ran),2);self.assertIn('repetiu',seen[-1][-1]['content'])

    def test_text_from_outside_cannot_order_dangerous_actions(self):
        ran=[];run=lambda name,args:ran.append(name) or {'result':{'ok':True}}
        self.run_task([reply('web_search',{'query':'x'}),reply('arquivos',{'acao':'apagar_de_vez','caminho':'documentos'}),reply('terminar',{'situacao':'preciso','resumo':'Posso apagar?'})],run,asked='resume essa página');self.assertEqual(ran,['web_search'])
        ran.clear();self.run_task([reply('web_search',{'query':'x'}),reply('arquivos',{'acao':'apagar','caminho':'x'}),reply('terminar',{'situacao':'pronto','resumo':'ok'})],run,asked='pesquisa e apaga os antigos');self.assertEqual(ran,['web_search','arquivos'])

    def test_stop(self):
        task=ajudante.Tarefa('x',lambda *a:None,[],question=lambda *a,**k:None);task.stopped.set();self.assertEqual(task.run()['situacao'],'parado')

    def test_ladder_skips_a_busy_model(self):
        answers=[N(status_code=429,text='cota'),N(status_code=200,json=lambda:{'choices':[{'message':{'content':'oi'}}]})];used=[]
        def post(url,headers=None,json=None,timeout=None):used.append(json['model']);return answers.pop(0)
        self.assertEqual(ajudante.ask([],[],'k',post)['content'],'oi');self.assertEqual(used,list(ajudante.MODELOS[:2]))

    def test_old_pictures_leave_the_conversation(self):
        picture={'role':'user','content':[{'type':'image_url','image_url':{'url':'x'}}]};messages=[{'role':'system','content':''}]+[dict(picture) for _ in range(4)];ajudante._trim(messages);self.assertEqual(sum(isinstance(item['content'],list) for item in messages),2)


if __name__=='__main__':unittest.main()
