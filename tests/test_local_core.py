"""Tarefas, comandos sem IA, lembretes, acentos, memoria e atualizacao em uso."""
from datetime import datetime,timedelta
import json
from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest.mock import Mock,patch
import urllib.error
import io

from core.accentuation import accent
from core.local_commands import parse,when
from core.local_tasks import Operation,TaskRefused,TaskRequest,TaskService


class TaskTests(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory();self.addCleanup(folder.cleanup);self.store=Path(folder.name)/'tasks.json'
        self.notes=[];self.asked=[]
        self.service=TaskService(self.store,ask=lambda task,answer:self.asked.append((task,answer)))
        def pin(context,text):context.step('Fixando');self.notes.append(text);return {'verified':True,'text':text}
        self.service.register(Operation('pin_note','Fixar nota',pin,{'text':{'required':True,'max':20}},reversible=True,undo=lambda result:self.notes.remove(result['text']),remote_candidate=True))
        self.service.register(Operation('erase','Apagar',lambda context:{'verified':True},approval='screen'))
        self.service.register(Operation('maybe','Enviar',lambda context:{}))
        self.service.register(Operation('broken','Falhar',lambda context:1/0))

    def run_task(self,name,origin='text',key='',**values):return self.service.wait(self.service.submit(TaskRequest(name,values,origin,key))['id'])

    def test_full_cycle_reports_real_steps_and_can_be_undone(self):
        seen=[];self.service.subscribe(lambda task:seen.append(task['state']));task=self.run_task('pin_note',text='olá')
        self.assertEqual(task['state'],'succeeded');self.assertEqual([s['text'] for s in task['steps']],['Fixando']);self.assertEqual(seen[0],'proposed');self.assertIn('running',seen)
        self.assertTrue(self.service.undo(task['id'])['undone']);self.assertEqual(self.notes,[])
        with self.assertRaises(TaskRefused):self.service.undo(task['id'])

    def test_repeated_request_does_not_execute_twice(self):
        first=self.run_task('pin_note',key='mesmo clique',text='a');second=self.run_task('pin_note',key='mesmo clique',text='a')
        self.assertEqual(first['id'],second['id']);self.assertEqual(self.notes,['a'])

    def test_remote_origin_is_recognized_and_refused(self):
        with self.assertRaises(TaskRefused) as refused:self.service.submit(TaskRequest('pin_note',{'text':'x'},'remote'))
        self.assertEqual(refused.exception.code,'origin_not_enabled');self.assertEqual(self.notes,[]);self.assertEqual(self.service.recent(),[])

    def test_unknown_operation_and_extra_parameters_are_refused(self):
        for request in (TaskRequest('shell',{'command':'x'}),TaskRequest('pin_note',{'text':'x','shell':'y'}),TaskRequest('pin_note',{'text':'x'*21}),TaskRequest('pin_note',{}),TaskRequest('pin_note',{'text':5})):
            with self.assertRaises(TaskRefused):self.service.submit(request)
        self.assertEqual(self.notes,[])

    def test_approval_only_comes_from_the_screen_and_only_once(self):
        task=self.service.submit(TaskRequest('erase'));self.assertEqual(task['state'],'awaiting_approval')
        self.asked[0][1](False);self.asked[0][1](True);self.assertEqual(self.service.get(task['id'])['state'],'cancelled')
        task=self.service.submit(TaskRequest('erase'));self.asked[1][1](True);self.assertEqual(self.service.wait(task['id'])['state'],'succeeded')

    def test_without_screen_nothing_that_needs_approval_runs(self):
        service=TaskService();ran=Mock(return_value={'verified':True});service.register(Operation('erase','Apagar',ran,approval='screen'))
        self.assertEqual(service.submit(TaskRequest('erase'))['error']['code'],'approval_unavailable');ran.assert_not_called()

    def test_unverified_result_is_never_success(self):self.assertEqual(self.run_task('maybe')['state'],'uncertain')

    def test_failure_keeps_type_but_not_private_message(self):
        task=self.run_task('broken');self.assertEqual((task['state'],task['error']['code']),('failed','ZeroDivisionError'));self.assertNotIn('division',json.dumps(task))

    def test_cancel_stops_at_the_next_step(self):
        started=threading.Event();release=threading.Event();after=Mock()
        def slow(context):started.set();release.wait(5);context.step('segunda');after();return {'verified':True}
        self.service.register(Operation('slow','Lenta',slow));task=self.service.submit(TaskRequest('slow'));started.wait(5)
        self.assertTrue(self.service.cancel(task['id']));release.set();self.assertEqual(self.service.wait(task['id'])['state'],'cancelled');after.assert_not_called()

    def test_task_running_when_the_app_closed_is_not_repeated(self):
        self.store.write_text(json.dumps({'schema':1,'tasks':[{'id':'a','operation':'pin_note','title':'x','origin':'text','parameters':{'text':'x'},'state':'running'}]}))
        service=TaskService(self.store);self.assertEqual(service.get('a')['state'],'interrupted');self.assertEqual(self.notes,[])


class CommandTests(unittest.TestCase):
    NOW=datetime(2026,12,31,12,0)

    def test_phrases_keep_original_text(self):
        self.assertEqual(parse('Fixe uma nota: Comprar Café'),('pin_note',{'text':'Comprar Café'}))
        self.assertEqual(parse('Jarvis, crie uma tarefa Revisar contrato'),('create_task',{'title':'Revisar contrato'}))
        self.assertEqual(parse('abra o Bloco de Notas'),('open_app',{'name':'Bloco de Notas'}))

    def test_compound_or_unknown_requests_are_not_guessed(self):
        for text in ('abra o chrome e pesquise gatos','abra a pasta de fotos','apague tudo','você acha que devo criar uma tarefa?',''):self.assertIsNone(parse(text),text)

    def test_relative_dates_in_portuguese(self):
        for text,expected in (('amanhã às 9h',datetime(2027,1,1,9)),('depois de amanhã às 14:30',datetime(2027,1,2,14,30)),('daqui a 20 minutos',datetime(2026,12,31,12,20)),
            ('sexta às 8 da noite',datetime(2027,1,1,20)),('dia 5 às 10h',datetime(2027,1,5,10)),('às 3',datetime(2027,1,1,3)),('quinta às 9h',datetime(2027,1,7,9))):
            self.assertEqual(when(text,self.NOW),expected,text)
        for text in ('hoje às 8h','amanhã','dia 31/02 às 9h','às 25h'):self.assertIsNone(when(text,self.NOW),text)


class ReminderTests(unittest.TestCase):
    def setUp(self):
        from core import reminders
        folder=tempfile.TemporaryDirectory();self.addCleanup(folder.cleanup);self.reminders=reminders
        item=patch.object(reminders,'STORE',Path(folder.name)/'reminders.json');item.start();self.addCleanup(item.stop);self.now=datetime.now().replace(second=0,microsecond=0)

    def test_two_reminders_in_the_same_minute_are_both_kept(self):
        at=self.now+timedelta(hours=1);self.reminders.create('remédio',at);self.reminders.create('ligar',at)
        self.assertEqual([i['message'] for i in self.reminders.upcoming()],['remédio','ligar'])

    def test_duplicate_is_not_created_again(self):
        at=self.now+timedelta(hours=1);first=self.reminders.create('Remédio',at);again=self.reminders.create('remédio',at)
        self.assertEqual(first['id'],again['id']);self.assertTrue(again['duplicate']);self.assertEqual(len(self.reminders.upcoming()),1)

    def test_overdue_is_delivered_once_even_with_two_processes(self):
        item=self.reminders.create('x',self.now+timedelta(minutes=1));later=self.now+timedelta(hours=5)
        self.assertEqual([i['id'] for i in self.reminders.due(later)],[item['id']])
        results=[];threads=[threading.Thread(target=lambda:results.append(bool(self.reminders.claim(item['id'])))) for _ in range(6)]
        for t in threads:t.start()
        for t in threads:t.join()
        self.assertEqual(sum(results),1);self.assertEqual(self.reminders.due(later),[])

    def test_past_empty_cancel_and_snooze(self):
        for message,at in (('x',self.now-timedelta(minutes=1)),('  ',self.now+timedelta(hours=1))):
            with self.assertRaises(ValueError):self.reminders.create(message,at)
        item=self.reminders.create('x',self.now+timedelta(hours=1));self.assertTrue(self.reminders.cancel(item['id']));self.assertIsNone(self.reminders.cancel(item['id']))
        item=self.reminders.create('y',self.now+timedelta(hours=1));new=self.reminders.snooze(item['id'],10,self.now);self.assertEqual(datetime.fromisoformat(new['at']),self.now+timedelta(minutes=10));self.assertEqual(len(self.reminders.upcoming()),1)

    def test_corrupt_store_does_not_break_the_panel(self):
        self.reminders.STORE.write_text('{');self.assertEqual(self.reminders.upcoming(),[])

    def test_tool_confirms_only_stored_reminders_and_lists_in_portuguese(self):
        from actions.reminder import reminder
        at=self.now+timedelta(days=1);value=json.loads(reminder({'action':'create','date':at.strftime('%Y-%m-%d'),'time':at.strftime('%H:%M'),'message':'médico'}))
        self.assertTrue(value['ok']);self.assertIn('amanhã',value['when']);self.assertEqual(json.loads(reminder({'action':'list'}))['items'][0]['message'],'médico')
        self.assertTrue(json.loads(reminder({'action':'cancel','message':'médico'}))['ok']);self.assertFalse(json.loads(reminder({'action':'cancel','message':'médico'}))['ok'])


class TextTests(unittest.TestCase):
    def test_accents_are_restored_without_touching_paths(self):
        self.assertEqual(accent('Nao encontrei a versao. Ja ha uma confirmacao da conexao.'),'Não encontrei a versão. Já há uma confirmação da conexão.')
        for text in ('C:/dados/nao/versao.txt','https://exemplo.com/versao','versão já está','e-mail nao-lido@exemplo.com'):self.assertEqual(accent(text),text)
        self.assertEqual(accent('SESSAO encerrada'),'SESSÃO encerrada')


class MemoryPauseTests(unittest.TestCase):
    def test_paused_memory_stores_nothing_and_clear_removes_history(self):
        from core import conversation_memory as history
        with tempfile.TemporaryDirectory() as folder,patch.object(history,'path',return_value=Path(folder)/'c.sqlite3'),patch('memory.config_manager.get_memory_paused') as paused:
            paused.return_value=False;self.assertTrue(history.record('user','primeiro',1))
            paused.return_value=True;self.assertFalse(history.record('user','segundo',2));self.assertTrue(history.observe_user('terceiro',3)['paused'])
            self.assertEqual(history.count(),1);history.clear();self.assertEqual(history.count(),0);self.assertEqual(history.recent(),[])


class KeyTests(unittest.TestCase):
    def test_key_travels_in_header_and_results_are_distinct(self):
        from core.ai_key import verify
        key='k'*39;seen=[]
        def opener(request,timeout):seen.append(request);return io.BytesIO(b'{}')
        self.assertEqual(verify(key,opener=opener)[0],'ok');self.assertNotIn(key,seen[0].full_url)
        for error,state in ((urllib.error.HTTPError('u',400,'',{},None),'invalid'),(urllib.error.HTTPError('u',403,'',{},None),'blocked'),(urllib.error.HTTPError('u',429,'',{},None),'quota'),(urllib.error.URLError('x'),'offline')):
            self.assertEqual(verify(key,opener=Mock(side_effect=error))[0],state)
        opener=Mock();self.assertEqual(verify('curta',opener=opener)[0],'invalid');opener.assert_not_called()


class UpdateServiceTests(unittest.TestCase):
    def wait(self,service,state):
        for _ in range(300):
            if service.snapshot()['state']==state:return service.snapshot()
            time.sleep(.01)
        self.fail(service.snapshot())

    def test_background_download_then_ready_without_touching_current(self):
        with tempfile.TemporaryDirectory() as folder:
            stage=Mock();service=__import__('core.update_service',fromlist=['x']).UpdateService('2.2.0',folder,fetch=lambda:{'version':'2.3.0'},stage=stage)
            self.assertTrue(service.check(download=True));self.assertEqual(self.wait(service,'ready')['version'],'2.3.0');stage.assert_called_once()

    def test_failure_explains_and_can_be_repeated(self):
        from core.update_service import UpdateService
        service=UpdateService('2.2.0','/tmp',fetch=Mock(side_effect=urllib.error.URLError('x')),stage=Mock());service.check();self.assertIn('Sem conexão',self.wait(service,'failed')['message']);self.assertTrue(service.check())

    def test_restart_request_stays_inside_sessions(self):
        from core.update_service import UpdateService
        with tempfile.TemporaryDirectory() as folder:
            service=UpdateService('2.2.0',folder);service._state['version']='2.3.0'
            with patch.dict('os.environ',{'DIEF_UPDATE_REQUEST':str(Path(folder)/'other/x.json')}):
                with self.assertRaises(ValueError):service.request_restart()
            with patch.dict('os.environ',{'DIEF_UPDATE_REQUEST':str(Path(folder)/'sessions/x.json')}):service.request_restart()
            self.assertEqual(json.loads((Path(folder)/'sessions/x.json').read_text()),{'version':'2.3.0'})


class FaultGuardTests(unittest.TestCase):
    def test_failure_is_recorded_without_message_and_announced_once(self):
        from core import fault_guard as guard
        with tempfile.TemporaryDirectory() as folder,patch.object(guard,'_seen',{}):
            notes=[]
            for _ in range(3):
                try:raise ValueError('segredo da pessoa')
                except ValueError as error:guard.record(folder,ValueError,error,error.__traceback__,notes.append)
            text=(Path(folder)/'falhas.log').read_text(encoding='utf-8')
            self.assertEqual(text.count('ValueError em '),3);self.assertNotIn('segredo',text);self.assertEqual(len(notes),1);self.assertNotIn('segredo',notes[0])


class DataToolTests(unittest.TestCase):
    def test_backup_carries_tasks_contacts_and_reminders_and_never_credentials(self):
        import sqlite3
        from core import resource_backups as backups
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);(root/'memory').mkdir()
            for name in ('organizer','resources','routines'):
                with sqlite3.connect(root/f'memory/{name}.sqlite3') as base:base.execute('create table t(x)')
            (root/'reminders.json').write_text('{"schema":1,"items":[]}');(root/'api_keys.json').write_text('{"gemini_api_key":"segredo","city":"Recife"}')
            with patch.object(backups,'ROOT',root),patch('memory.config_manager.CONFIG_FILE',root/'api_keys.json'),patch('memory.memory_manager.MEMORY_PATH',root/'memory/long_term.json'):result=backups.create(root/'copia.zip')
            for name in ('memory/organizer.sqlite3','memory/resources.sqlite3','memory/routines.sqlite3','reminders.json'):self.assertIn(name,result['files'])
            self.assertNotIn(b'segredo',(root/'copia.zip').read_bytes())

    def test_brazilian_spreadsheet_is_read_filtered_and_sorted(self):
        from actions.file_processor import file_processor
        with tempfile.TemporaryDirectory(dir=Path.home()) as folder:
            path=Path(folder)/'contas.csv';path.write_bytes('mês;situação;valor\njan;Não pago;10\nfev;pago;20\n'.encode('cp1252'))
            self.assertIn('mês, situação, valor',file_processor({'file_path':str(path),'action':'info'}))
            self.assertIn('1 linhas',file_processor({'file_path':str(path),'action':'filter','column':'situação','value':'PAGO'}))
            self.assertIn('1 linhas',file_processor({'file_path':str(path),'action':'filter','column':'valor','value':'20'}))

    def test_planets_answer_by_portuguese_name(self):
        from plugins.planet_knowledge import facts
        self.assertEqual([i['id'] for i in facts({'action':'compare','planet':'Terra','other':'jupiter'})['items']],['earth','jupiter'])


class RecallCategoryTests(unittest.TestCase):
    def test_asking_for_a_subject_lists_what_is_saved_in_it(self):
        from core import memory_recall as recall
        facts={'projects':{'site':{'value':'Está montando o site da Loja Exemplo'},'horta':{'value':'Quer automatizar a horta'}},'preferences':{'cafe':{'value':'Prefere café sem açúcar'}}}
        with tempfile.TemporaryDirectory() as folder,patch('memory.memory_manager.load_memory',return_value=facts),patch('core.conversation_memory.path',return_value=Path(folder)/'x'):
            question='o que você lembra sobre projetos';result=recall.retrieve(recall.recall_request(question),question)
            self.assertEqual({i['id'] for i in result['items']},{'projects/site','projects/horta'})
            question='lembra das minhas preferências?';result=recall.retrieve(recall.recall_request(question),question)
            self.assertEqual([i['id'] for i in result['items']],['preferences/cafe'])
        for text in ('o que você lembra sobre o projeto da Forja','busca nas lembranças','quais são as pessoas'):self.assertIsNone(recall.category_request(text),text)


class FirstUseTests(unittest.TestCase):
    def test_history_opened_before_the_panel_does_not_block_local_commands(self):
        from core import local_operations as operations
        with tempfile.TemporaryDirectory() as folder,patch.object(operations,'_service',None),patch.object(operations,'ROOT',Path(folder)):
            self.assertEqual(operations.service().recent(),[])         # Atividade, no primeiro uso
            ui=Mock();ui.control_interface.return_value={'ok':True,'screen':{'pinned_previews':[{'kind':'note'}]}}
            self.assertEqual(operations.run_text(ui,'fixe uma nota: teste'),'Nota fixada no painel.')
            self.assertEqual(operations.service().recent()[0]['state'],'succeeded')

    def test_reminder_with_time_is_not_a_memory_search(self):
        from core.memory_recall import recall_request
        for text in ('me lembre de revisar o EXE amanhã às 9h','lembre de regar as plantas sexta às 8 da noite'):self.assertIsNone(recall_request(text),text)
        for text in ('lembra do projeto da horta','me lembre o que combinamos sobre a loja'):self.assertIsNotNone(recall_request(text),text)


class DockKeyboardTests(unittest.TestCase):
    def test_typing_goes_to_the_field_and_clicks_do_not_steal_it(self):
        import os
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from PyQt6.QtCore import Qt
        from PyQt6.QtTest import QTest
        from PyQt6.QtWidgets import QApplication
        from core.command_dock import CommandDock
        app=QApplication.instance() or QApplication([]);dock=CommandDock();dock.show();app.processEvents()
        self.assertTrue(dock.type_text('o'));self.assertEqual(dock.input.text(),'o')
        for button in (dock.clip,dock.mic,dock.log,*dock.modes.values()):self.assertEqual(button.focusPolicy(),Qt.FocusPolicy.TabFocus)
        dock.close()


class EntryPointTests(unittest.TestCase):
    def test_main_builds_the_panel_and_starts_the_session(self):
        """O EXE executa main(); um nome ausente aqui so apareceria no computador da pessoa."""
        import sys
        import main
        hook,thread_hook=sys.excepthook,threading.excepthook
        self.addCleanup(lambda:(setattr(sys,'excepthook',hook),setattr(threading,'excepthook',thread_hook)))
        started=threading.Event()
        class Session:
            _stop_keyword=None
            def __init__(self,ui):pass
            async def run(self):started.set()
        with patch.object(main,'JarvisUI') as ui,patch.object(main,'JarvisLive',Session):
            # A sessao nasce em outra linha; os substitutos precisam durar ate la.
            main.main();self.assertTrue(started.wait(5))
        ui.return_value.root.mainloop.assert_called_once()

    def test_contextual_search_in_connected_service_answers(self):
        from actions.browser_control import browser_control
        value=json.loads(browser_control({'action':'search','query':'x'},session_memory=Mock(search_target=Mock(return_value='Gmail'))))
        self.assertFalse(value['ok']);self.assertIn('gmail_control',value['error'])


if __name__=='__main__':unittest.main()
