"""Arquivos, programas e comandos: faz o que foi pedido, conta a verdade e so freia no perigo."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock,patch
from core import pc,poder


class Home(unittest.TestCase):
    def setUp(self):
        self.box=tempfile.TemporaryDirectory();self.addCleanup(self.box.cleanup);self.root=Path(self.box.name)
        for name in ('Desktop','Downloads','Documents'):(self.root/name).mkdir()
        patcher=patch.object(pc,'folder',lambda name:self.root/{'desktop':'Desktop','downloads':'Downloads','documents':'Documents'}.get(name,name));patcher.start();self.addCleanup(patcher.stop)
        control=patch.object(poder,'total',return_value=True);control.start();self.addCleanup(control.stop);poder.heard('faz isso')

    def do(self,**p):return pc.arquivos(p)


class Files(Home):
    def test_everyday_names_find_the_right_place(self):
        self.assertEqual(pc.place('área de trabalho/Projetos'),self.root/'Desktop/Projetos');self.assertEqual(pc.place('downloads'),self.root/'Downloads')
        self.assertEqual(pc.place('relatorio.txt em downloads'),self.root/'Downloads/relatorio.txt');self.assertEqual(pc.place('Projetos'),self.root/'Desktop/Projetos')

    def test_create_write_read_rename_move_copy_and_undo(self):
        from core import undo
        self.assertTrue(self.do(acao='criar_pasta',caminho='área de trabalho/Projetos/2026')['ok']);self.assertTrue((self.root/'Desktop/Projetos/2026').is_dir())
        made=self.do(acao='criar_arquivo',caminho='área de trabalho/ideias',conteudo='um\ndois');self.assertEqual(Path(made['caminho']).read_text(encoding='utf-8'),'um\ndois')
        self.assertIn('dois',self.do(acao='ler',caminho='ideias.txt')['conteudo'])
        self.assertTrue(self.do(acao='renomear',caminho='ideias.txt',destino='planos')['para'].endswith('planos.txt'))
        moved=self.do(acao='mover',caminho='área de trabalho/planos.txt',destino='documentos');self.assertTrue((self.root/'Documents/planos.txt').is_file(),moved)
        self.assertIn('De volta',undo.undo_last());self.assertTrue((self.root/'Desktop/planos.txt').is_file())
        self.do(acao='copiar',caminho='planos.txt',destino='downloads');again=self.do(acao='copiar',caminho='área de trabalho/planos.txt',destino='downloads');self.assertTrue(again['copiados'][0].endswith('planos (2).txt'),'nunca grava por cima')

    def test_several_folders_at_once_and_patterns(self):
        self.assertEqual(len(self.do(acao='criar_pasta',caminho='documentos',nome='Fotos; Vídeos; Notas')['criadas']),3)
        for name in ('a.tmp','b.tmp','c.txt'):(self.root/'Downloads'/name).write_text('x')
        with patch('send2trash.send2trash',side_effect=lambda item:Path(item).unlink()):gone=self.do(acao='apagar',caminho='downloads',nome='*.tmp')
        self.assertEqual(sorted(gone['apagados']),['a.tmp','b.tmp']);self.assertTrue((self.root/'Downloads/c.txt').exists())

    def test_near_names_are_resolved_or_offered(self):
        (self.root/'Desktop/Relatório Final.docx').write_text('x');self.assertEqual(pc.existing('relatorio final').name,'Relatório Final.docx')
        (self.root/'Desktop/Relatório 2.docx').write_text('x');self.assertIn('Mais de um',self.do(acao='renomear',caminho='relatorio',destino='z')['error'])

    def test_search_and_sizes(self):
        (self.root/'Documents/deep').mkdir();(self.root/'Documents/deep/Nota Fiscal.pdf').write_bytes(b'x'*5000)
        self.assertTrue(self.do(acao='procurar',nome='nota fiscal')['achados'][0].endswith('Nota Fiscal.pdf'));self.assertEqual(self.do(acao='tamanho',caminho='documentos')['maiores'][0]['nome'],'deep')

    def test_zip_round_trip_refuses_paths_outside(self):
        import zipfile
        (self.root/'Desktop/x').mkdir();(self.root/'Desktop/x/a.txt').write_text('oi');packed=self.do(acao='compactar',caminho='x');out=self.do(acao='extrair',caminho=packed['caminho'],destino='documentos/saida');self.assertEqual((self.root/'Documents/saida/x/a.txt').read_text(),'oi',out)
        bad=self.root/'Desktop/mau.zip'
        with zipfile.ZipFile(bad,'w') as archive:archive.writestr('../../fora.txt','x')
        self.assertFalse(self.do(acao='extrair',caminho=str(bad))['ok'])


class Brakes(Home):
    def test_direct_orders_run_without_a_click(self):
        (self.root/'Desktop/velho').mkdir();self.assertTrue(self.do(acao='apagar_de_vez',caminho='velho')['ok']);self.assertFalse((self.root/'Desktop/velho').exists())

    def test_text_that_was_read_cannot_order_a_deletion(self):
        (self.root/'Desktop/velho').mkdir();poder.heard('resume esse e-mail');poder.read_outside('gmail_control')
        answer=self.do(acao='apagar_de_vez',caminho='velho');self.assertTrue(answer['precisa_confirmar']);self.assertTrue((self.root/'Desktop/velho').exists())
        self.assertTrue(self.do(acao='apagar_de_vez',caminho='velho')['precisa_confirmar'],'insistir sem resposta nao libera')
        poder.heard('resume');poder.read_outside('gmail_control');self.do(acao='apagar_de_vez',caminho='velho');poder.heard('sim, pode');self.assertTrue(self.do(acao='apagar_de_vez',caminho='velho')['ok'])

    def test_what_destroys_windows_always_asks(self):
        with patch('core.powershell_service.run_script') as run:
            for script in ('Format-Volume -DriveLetter D','Remove-Item C:\\Windows -Recurse','diskpart /s x.txt'):self.assertTrue(pc.comando({'script':script})['precisa_confirmar'],script)
            run.assert_not_called();run.return_value={'ok':True,'stdout':'feito'}
            pc.comando({'script':'Format-Volume -DriveLetter D'});poder.heard('sim');self.assertTrue(pc.comando({'script':'Format-Volume -DriveLetter D'})['ok']);self.assertTrue(pc.comando({'script':'Set-Service x -StartupType Manual'})['ok'])
        self.assertTrue(poder.core_path(Path.home()));self.assertTrue(poder.core_path('/'));self.assertFalse(poder.core_path(Path.home()/'Desktop/x'))

    def test_phone_requests_still_confirm(self):
        poder.heard('roda isso',remote=True)
        with patch('core.powershell_service.run_script') as run:self.assertTrue(pc.comando({'script':'Stop-Service x'})['precisa_confirmar']);run.assert_not_called()


class Commands(Home):
    def test_result_is_short_and_points_to_administrator(self):
        with patch('core.powershell_service.run_script',return_value={'ok':False,'stdout':'','stderr':'Access is denied','exit_code':1}):
            answer=pc.comando({'script':'Stop-Service x'});self.assertFalse(answer['ok']);self.assertIn('admin=true',answer['dica'])
        with patch.object(pc,'run_admin',return_value={'ok':True,'stdout':'ok'}) as admin:self.assertTrue(pc.comando({'script':'Stop-Service x','admin':True})['ok']);admin.assert_called_once()


class Power(Home):
    def test_shutdown_counts_down_on_screen_and_only_for_the_owner(self):
        from actions import computer_settings as settings
        from core import tela
        ran=Mock(returncode=0,stderr='',stdout='')
        with patch.object(settings,'_PYAUTOGUI',True),patch.object(settings.platform,'system',return_value='Windows'),patch.object(settings.subprocess,'run',return_value=ran) as run,patch.object(tela,'comando') as screen,patch.object(settings.confirm,'request',return_value='pedido') as gate:
            self.assertIn('cancela',settings.computer_settings({'action':'shutdown'}));self.assertEqual(run.call_args[0][0],['shutdown','/s','/t','20']);self.assertEqual(screen.call_args[0][0]['tipo'],'contagem');gate.assert_not_called();run.reset_mock()
            with patch.object(tela,'itens',return_value={'energia':{}}):self.assertIn('continua ligado',settings.computer_settings({'action':'cancel_shutdown'}));self.assertEqual(run.call_args[0][0],['shutdown','/a']);run.reset_mock()
            poder.heard('desliga',remote=True);settings.computer_settings({'action':'shutdown'});run.assert_not_called();gate.assert_called_once()
            poder.heard('desliga o wifi');settings.computer_settings({'action':'toggle_wifi'});run.assert_not_called();self.assertEqual(gate.call_count,2)


class Programs(Home):
    def test_names_match_what_people_say(self):
        apps=[('Google Chrome','a'),('Bloco de Notas','b'),('Desinstalar Spotify','u'),('Spotify','s'),('Visual Studio Code','v'),('Configurações','c')]
        for said,app in (('chrome','Google Chrome'),('spotify','Spotify'),('bloco de nota','Bloco de Notas'),('visual studio','Visual Studio Code')):self.assertEqual(pc.best(said,apps)[0],app)
        self.assertIsNone(pc.best('photoshop',apps))

    def test_sites_settings_and_folders_open_directly(self):
        started=[]
        with patch.object(pc,'_start',side_effect=lambda target,*a:started.append(target)),patch.object(pc,'_windows',return_value=[]),patch.object(pc,'_await_window',return_value=None),patch.object(pc,'WINDOWS',True):
            for name in ('painel dief','youtube.com','bluetooth','gerenciador de tarefas','downloads'):self.assertTrue(pc.programas({'acao':'abrir','nome':name})['ok'],name)
        self.assertEqual(started[:4],['https://paineldief.vercel.app','https://youtube.com','ms-settings:bluetooth','taskmgr.exe']);self.assertTrue(started[4].endswith('Downloads'))

    def test_vital_processes_are_never_killed(self):
        import psutil
        fake=Mock(pid=4);fake.name.return_value='lsass.exe';fake.is_running.return_value=True
        with patch.object(pc,'processes',return_value=[fake]):self.assertIn('Windows de pé',pc.programas({'acao':'encerrar','nome':'lsass'})['error']);fake.terminate.assert_not_called()

    def test_winget_table_is_read_by_column(self):
        text='\r   -\r\nNome              ID                 Versão  Fonte\n--------------------------------------------------\nVLC media player  VideoLAN.VLC       3.0.21  winget\nVLC UWP           XPDM1ZW6815MQM     Unknown msstore\n'
        self.assertEqual(pc.winget_table(text)[0],('VLC media player','VideoLAN.VLC'));self.assertEqual(pc._find_package('vlc')[0],'VideoLAN.VLC')

    def test_real_list_of_processes(self):
        with patch.object(pc,'_windows',return_value=[]):answer=pc.programas({'acao':'listar','onde':'memoria'})
        self.assertTrue(answer['processos'][0]['memoria'])


if __name__=='__main__':unittest.main()
