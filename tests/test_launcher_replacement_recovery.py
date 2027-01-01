"""Troca do inicializador com arquivos reais; so o processo de teste e simulado."""
import hashlib
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch,Mock

from core import launcher_update
from core.distribution import Installation,atomic_json


def digest(data):return hashlib.sha256(data).hexdigest()


class LauncherRepairTests(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory();self.addCleanup(folder.cleanup)
        self.root=Path(folder.name);self.install=Installation(self.root)
        self.target=self.root/'DIEF JARVIS.exe';self.stop=threading.Event()

    def pending(self,data=b'new',declared=None):
        path=self.root/('launcher-next-'+'a'*32+'.exe');path.write_bytes(data)
        atomic_json(self.install.state_file,{'current':'2.1.1','pending_launcher':{'name':path.name,'sha256':declared or digest(b'new')}})
        return path

    def test_tested_replacement_keeps_previous_copy(self):
        self.target.write_bytes(b'old');path=self.pending()
        self.assertEqual(launcher_update.apply_pending(self.install,check=lambda *_:True),'updated')
        self.assertEqual(self.target.read_bytes(),b'new')
        self.assertEqual((self.root/'DIEF JARVIS.previous.exe').read_bytes(),b'old')
        self.assertFalse(path.exists());self.assertIsNone(self.install.state()['pending_launcher'])
        self.assertEqual(json.loads((self.root/'logs/launcher-update.json').read_text())['result'],'updated')

    def test_candidate_that_fails_its_own_test_never_replaces(self):
        self.target.write_bytes(b'old');path=self.pending()
        self.assertEqual(launcher_update.apply_pending(self.install,check=lambda *_:False),'rejected')
        self.assertEqual(self.target.read_bytes(),b'old')
        self.assertFalse(path.exists());self.assertIsNone(self.install.state()['pending_launcher'])

    def test_corrupt_candidate_is_not_even_executed(self):
        self.target.write_bytes(b'old');self.pending(b'tampered');check=Mock()
        self.assertEqual(launcher_update.apply_pending(self.install,check=check),'rejected')
        check.assert_not_called();self.assertEqual(self.target.read_bytes(),b'old')

    def test_locked_target_restores_name_and_retries_next_time(self):
        self.target.write_bytes(b'old');path=self.pending();real=launcher_update.os.replace
        def replace(source,destination):
            if Path(source)==path:raise PermissionError('busy')
            return real(source,destination)
        with patch.object(launcher_update.os,'replace',side_effect=replace),patch.object(launcher_update.time,'sleep'):
            self.assertEqual(launcher_update.apply_pending(self.install,check=lambda *_:True),'failed')
        self.assertEqual(self.target.read_bytes(),b'old')
        self.assertIsNotNone(self.install.state()['pending_launcher']);self.assertTrue(path.exists())

    def test_invalid_names_and_hashes_are_refused(self):
        atomic_json(self.install.state_file,{'current':'2.1.1','pending_launcher':{'name':'..\\evil.exe','sha256':'a'*64}})
        with self.assertRaises(ValueError):launcher_update.apply_pending(self.install)
        with self.assertRaises(ValueError):launcher_update.restart(self.root,'2.0.13; arbitrary')

    def test_restart_waits_for_this_process_and_passes_exact_version(self):
        with patch.object(launcher_update.subprocess,'Popen') as launch:
            command=launcher_update.restart(self.root,'2.0.13')
        self.assertEqual(command[1:3],['--root',str(self.root)])
        self.assertIn('--after-pid',command);self.assertEqual(command[-2:],['--update-version','2.0.13'])
        self.assertEqual(launch.call_args.kwargs['env']['PYINSTALLER_RESET_ENVIRONMENT'],'1')

    def test_probe_requires_window_surface_and_tls_before_success_marker(self):
        from core.launcher_probe import run
        for failure in ('window','surface','tls'):
            window=Mock();tkinter=Mock();surface=Mock()
            tkinter.Tk=Mock(side_effect=RuntimeError('broken Tk') if failure=='window' else None,return_value=window)
            surface.EntrySurface=Mock(side_effect=RuntimeError('broken surface') if failure=='surface' else None)
            with self.subTest(failure=failure),patch.dict('sys.modules',{'tkinter':tkinter,'core.entry_surface':surface}),\
                patch('ssl.create_default_context',side_effect=FileNotFoundError('codex-rejected-cas.pem') if failure=='tls' else None):
                with self.assertRaises((RuntimeError,FileNotFoundError)):run(self.root,'a'*32)
            self.assertFalse((self.root/'sessions'/('launcher-'+'a'*32+'.ready')).exists())
            if failure!='window':window.destroy.assert_called_once()

    def test_external_setup_cannot_overwrite_installed_executable(self):
        import desktop_launcher
        self.target.write_bytes(b'installed launcher')
        source=self.root/'external.exe';source.write_bytes(b'older external launcher')
        with patch('sys.frozen',True,create=True),patch('sys.executable',str(source)):
            desktop_launcher.install_launcher(self.root,self.root/'shortcuts')
        self.assertEqual(self.target.read_bytes(),b'installed launcher')

    def test_current_app_still_repairs_old_launcher_without_touching_data(self):
        atomic_json(self.install.state_file,{'current':'2.1.1','pending':False})
        self.target.write_bytes(b'old')
        data=self.root/'data';data.mkdir();(data/'memory').write_bytes(b'keep')
        release={'version':'2.1.1','launcher':{'name':'setup.exe','size':3,'sha256':digest(b'new'),'url':'x'}}
        external=self.root/'external.exe';external.write_bytes(b'something else')
        def fetch(item,path,*args):Path(path).write_bytes(b'new')
        with patch('sys.frozen',True,create=True),patch('sys.executable',str(external)),patch('core.distribution.download',side_effect=fetch) as download:
            self.assertTrue(self.install.ensure_launcher(release,lambda *args:None,self.stop))
            self.assertFalse(self.install.ensure_launcher(release,lambda *args:None,self.stop))
            self.assertEqual(download.call_count,1)
        self.assertEqual(self.target.read_bytes(),b'old')
        self.assertEqual((data/'memory').read_bytes(),b'keep')
        self.assertEqual(self.install.state()['pending_launcher']['sha256'],digest(b'new'))

    def test_running_setup_is_reused_instead_of_downloaded(self):
        atomic_json(self.install.state_file,{'current':'2.1.1'});self.target.write_bytes(b'old')
        external=self.root/'setup.exe';external.write_bytes(b'new')
        release={'version':'2.1.1','launcher':{'name':'setup.exe','size':3,'sha256':digest(b'new'),'url':'x'}}
        with patch('sys.frozen',True,create=True),patch('sys.executable',str(external)),patch('core.distribution.download') as download:
            self.assertTrue(self.install.ensure_launcher(release,lambda *args:None,self.stop))
        download.assert_not_called();self.assertTrue(external.exists())

    def test_failed_download_does_not_damage_installed_launcher(self):
        atomic_json(self.install.state_file,{'current':'2.1.1'});self.target.write_bytes(b'old')
        external=self.root/'external.exe';external.write_bytes(b'x')
        with patch('sys.frozen',True,create=True),patch('sys.executable',str(external)),patch('core.distribution.download',side_effect=TimeoutError()):
            with self.assertRaises(TimeoutError):
                self.install.ensure_launcher({'version':'2.1.1','launcher':{'name':'a.exe','size':9,'sha256':'a'*64}},lambda *args:None,self.stop)
        self.assertEqual(self.target.read_bytes(),b'old')
        self.assertNotIn('pending_launcher',self.install.state())
        self.assertEqual(list(self.root.glob('stage-*')),[])


if __name__=='__main__':unittest.main()
