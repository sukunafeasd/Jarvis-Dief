"""Decisoes da entrada com pacotes, assinaturas e servidor HTTP reais."""
import base64
import hashlib
import http.server
import json
import os
from pathlib import Path
import ssl
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
import urllib.error
import zipfile

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from core import distribution
from core.clean_env import sanitize
from core.distribution import Installation,atomic_json,canonical
from core.entry_controller import EntryController,bounded,explain,staged_release
from core.release_identity import REPOSITORY


class PackageServer:
    """Serve arquivos com Range e pode cortar a conexao no meio."""
    def __init__(self,folder,ranges=True):
        self.requests=[];self.cut_after=None;owner=self
        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                name=self.path.rsplit('/',1)[-1];data=(folder/name).read_bytes();start=0
                value=self.headers.get('Range');owner.requests.append(value)
                if value and ranges:
                    start=int(value.split('=')[1].split('-')[0]);self.send_response(206)
                    self.send_header('Content-Range',f'bytes {start}-{len(data)-1}/{len(data)}')
                else:self.send_response(200)
                body=data[start:];self.send_header('Content-Length',str(len(body)));self.end_headers()
                cut=owner.cut_after if owner.cut_after and len(body)>owner.cut_after else None
                if cut:owner.cut_after=None
                self.wfile.write(body[:cut] if cut else body)
                if cut:self.wfile.flush();self.connection.close()
            def log_message(self,*args):pass
        self.server=http.server.ThreadingHTTPServer(('127.0.0.1',0),Handler)
        self.url=f'http://127.0.0.1:{self.server.server_port}/'
        threading.Thread(target=self.server.serve_forever,daemon=True).start()
    def close(self):self.server.shutdown();self.server.server_close()


class EntryCase(unittest.TestCase):
    def setUp(self):
        temporary=tempfile.TemporaryDirectory();self.addCleanup(temporary.cleanup)
        self.base=Path(temporary.name);self.root=self.base/'installed';self.artifacts=self.base/'artifacts';self.artifacts.mkdir()
        self.stop=threading.Event();self.events=[]
        self.key=Ed25519PrivateKey.generate()
        public=base64.b64encode(self.key.public_key().public_bytes(serialization.Encoding.Raw,serialization.PublicFormat.Raw)).decode()
        real=distribution.verified_manifest
        patcher=patch.object(distribution,'verified_manifest',side_effect=lambda value:real(value,public));patcher.start();self.addCleanup(patcher.stop)
        patcher=patch('core.entry_controller.VERSION','2.0.0');patcher.start();self.addCleanup(patcher.stop)
        self.server=PackageServer(self.artifacts);self.addCleanup(self.server.close)
        patcher=patch.object(distribution,'official_url',side_effect=lambda value:self.server.url+value.rsplit('/',1)[-1]);patcher.start();self.addCleanup(patcher.stop)

    def release(self,number,extra=b''):
        application=self.artifacts/f'DIEF-JARVIS-{number}-application.zip';runtime=self.artifacts/'runtime.zip';launcher=self.artifacts/'setup.exe'
        with zipfile.ZipFile(application,'w') as file:
            for name,value in {'main.py':'print(1)','requirements.txt':'fixture\n','VERSION.json':json.dumps({'version':number}),'core/startup.py':'x=1',
                'config/defaults.json':'{}','config/__init__.py':'','memory/config_manager.py':'VERSION="'+number+'"','core/big.bin':os.urandom(600000)+extra}.items():file.writestr(name,value)
        if not runtime.exists():
            with zipfile.ZipFile(runtime,'w') as file:file.writestr('python.exe',b'fake-runtime')
        launcher.write_bytes(b'launcher '+number.encode())
        def item(path):return {'name':path.name,'size':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
        body={'schema':1,'repository':REPOSITORY,'version':number,'application':item(application),'runtime':item(runtime),'launcher':item(launcher)}
        return distribution.with_urls({'release':body,'signature':base64.b64encode(self.key.sign(canonical(body))).decode()})

    def controller(self,fetch=None,fetch_version=None):
        def offline(*_):raise urllib.error.URLError('offline')
        return EntryController(self.root,lambda *entry:self.events.append(entry),self.stop,fetch=fetch or offline,fetch_version=fetch_version or offline)

    def installed(self,number='2.0.0'):
        controller=self.controller(fetch=lambda:self.release(number));controller.first_install();controller.installation.confirm()
        return controller


class EntryPlanTests(EntryCase):
    def test_empty_folder_offers_installation_without_network(self):
        started=time.monotonic();plan=self.controller().plan()
        self.assertEqual(plan.action,'install');self.assertLess(time.monotonic()-started,1)

    def test_valid_installation_opens_offline_and_never_queries_network(self):
        self.installed()
        def forbidden():raise AssertionError('a abertura consultou a rede')
        self.assertEqual(self.controller(fetch=forbidden).plan().action,'open')

    def test_newer_installer_offers_its_version_and_still_opens_offline(self):
        self.installed()
        with patch('core.entry_controller.VERSION','2.2.0'):
            plan=self.controller(fetch=lambda:self.release('2.2.0')).plan()
            self.assertEqual((plan.action,plan.release['version']),('update','2.2.0'))
            offline=self.controller().plan();self.assertEqual((offline.action,offline.title),('unavailable','Sem conexão com o servidor'));self.assertIn('A 2.0.0 continua instalada',offline.detail)
            app=self.controller().installation.application('2.0.0');(app/'main.py').unlink()
            damaged=self.controller(fetch=lambda:self.release('2.2.0')).plan();self.assertEqual(damaged.action,'update');self.assertIn('incompleta',damaged.title)
            self.assertEqual(self.controller().plan().action,'repair')

    def test_installed_launcher_does_not_insist_on_a_version_that_failed(self):
        self.installed();controller=self.controller(fetch=lambda:self.release('2.2.0'));controller.installation.update_state(rejected='2.2.0')
        with patch('core.entry_controller.VERSION','2.2.0'):
            self.assertEqual(controller.plan().action,'update')
            with patch('core.entry_controller.sys.executable',str(self.root/'DIEF JARVIS.exe')):self.assertEqual(controller.plan().action,'open')

    def test_missing_or_truncated_file_offers_repair_and_names_it(self):
        controller=self.installed();app=controller.installation.application('2.0.0')
        (app/'core/startup.py').unlink();(app/'core/big.bin').write_bytes(b'short')
        plan=self.controller().plan()
        self.assertEqual(plan.action,'repair');self.assertIn('core/startup.py',plan.detail);self.assertIn('2 arquivo',plan.detail)

    def test_repair_is_offline_and_preserves_personal_data(self):
        controller=self.installed();app=controller.installation.application('2.0.0')
        personal=self.root/'data/config/api_keys.json';personal.write_text('{"user_name":"Teste"}')
        (app/'main.py').unlink();(self.root/'runtime/python.exe').unlink();self.server.requests.clear()
        repairing=self.controller();self.assertEqual(repairing.plan().action,'repair');repairing.repair()
        self.assertEqual(self.controller().plan().action,'open');self.assertEqual(self.server.requests,[])
        self.assertEqual(personal.read_text(),'{"user_name":"Teste"}');self.assertEqual(list(self.root.glob('replaced-*')),[])

    def test_repair_without_saved_packages_downloads_same_version(self):
        controller=self.installed();app=controller.installation.application('2.0.0');release=self.release('2.0.0')
        import shutil;shutil.rmtree(self.root/'packages');(app/'main.py').unlink()
        repairing=self.controller(fetch_version=lambda number:release);repairing.repair()
        self.assertEqual(self.controller().plan().action,'open')

    def test_corrupt_state_is_rebuilt_from_complete_versions(self):
        self.installed()
        (self.root/'installation.json').write_text('{"current":')
        plan=self.controller().plan()
        self.assertEqual((plan.action,plan.report['current']),('open','2.0.0'))
        self.assertTrue(plan.report['notes']);self.assertTrue((self.root/'installation.json.corrupt').exists())

    def test_corrupt_transaction_does_not_block_opening(self):
        self.installed();(self.root/'transaction.json').write_text('not json')
        self.assertEqual(self.controller().plan().action,'open')

    def test_files_written_as_administrator_ask_for_access_not_reinstall(self):
        self.installed()
        with patch.object(Installation,'_application_problems',side_effect=PermissionError()):
            plan=self.controller().plan()
        self.assertEqual(plan.action,'unlock');self.assertIn('administrador',plan.detail)

    def test_leftovers_are_removed_but_data_is_not(self):
        self.installed();(self.root/'jarvis-stage-old').mkdir();(self.root/'stage-1').mkdir()
        (self.root/'data/memory/x').write_text('keep')
        self.controller()
        self.assertFalse((self.root/'jarvis-stage-old').exists());self.assertFalse((self.root/'stage-1').exists())
        self.assertEqual((self.root/'data/memory/x').read_text(),'keep')

    def test_environment_is_kept_per_dependency_set_for_offline_rollback(self):
        controller=self.installed();install=controller.installation;first=install.environment(install.application('2.0.0'))
        other=self.root/'versions/9.9.9';other.mkdir();(other/'requirements.txt').write_text('outra')
        self.assertNotEqual(first,install.environment(other))
        legacy=self.root/'environment';(legacy/'Scripts').mkdir(parents=True);(legacy/'Scripts/python.exe').touch()
        atomic_json(legacy/'dependency-state.json',{'requirements_sha256':hashlib.sha256(b'outra').hexdigest()})
        self.assertEqual(install.environment(other),legacy)

    def test_quick_start_requires_a_confirmed_healthy_launch(self):
        controller=self.installed();install=controller.installation;app=install.application('2.0.0')
        folder=install.environment(app);(folder/'Scripts').mkdir(parents=True);(folder/'Scripts/python.exe').touch();(folder/'dependency-state.json').touch()
        self.assertFalse(controller.environment_ready(app))
        controller.mark_starting();self.assertFalse(controller.environment_ready(app))
        controller.mark_healthy(app);self.assertTrue(controller.environment_ready(app))
        self.assertEqual(controller.failed_to_open(),'choose');self.assertFalse(controller.environment_ready(app))
        self.assertEqual(install.state()['current'],'2.0.0')


class UpdateTests(EntryCase):
    def staged(self,number='2.1.0'):
        from core.update_stage import stage
        controller=self.installed();release=self.release(number)
        stage(self.root,release,lambda *a:None,self.stop)
        return controller,release

    def test_update_prepared_by_the_app_is_applied_offline(self):
        self.staged();self.server.requests.clear()
        controller=self.controller();plan=controller.plan()
        self.assertEqual((plan.action,plan.release['version']),('update','2.1.0'))
        controller.update(plan.release)
        self.assertEqual(self.server.requests,[]);self.assertEqual(controller.installation.state()['current'],'2.1.0')
        self.assertTrue(controller.installation.state()['pending']);self.assertIsNone(staged_release(controller.installation))

    def test_new_version_that_does_not_open_returns_to_previous(self):
        self.staged();controller=self.controller();controller.update(controller.plan().release)
        self.assertEqual(controller.failed_to_open(),'restored')
        state=controller.installation.state();self.assertEqual((state['current'],state['rejected']),('2.0.0','2.1.0'))
        self.assertEqual(self.controller().plan().action,'open')

    def test_staged_manifest_changed_on_disk_is_ignored(self):
        self.staged();path=self.root/'packages/releases/2.1.0.json'
        value=json.loads(path.read_text());value['release']['launcher']['sha256']='0'*64;path.write_text(json.dumps(value))
        self.assertEqual(self.controller().plan().action,'open')

    def test_staged_package_changed_on_disk_is_not_installed(self):
        _,release=self.staged();path=self.root/'packages'/(release['application']['sha256']+'.zip')
        data=bytearray(path.read_bytes());data[-1]^=1;path.write_bytes(bytes(data))
        def refused(*_):raise urllib.error.URLError('offline')
        controller=self.controller();plan=controller.plan()
        with patch.object(distribution,'_download_once',side_effect=refused),patch.object(self.stop,'wait',return_value=False):
            with self.assertRaises(urllib.error.URLError):controller.update(plan.release)
        self.assertEqual(controller.installation.state()['current'],'2.0.0')

    def test_download_resumes_after_connection_drop(self):
        release=self.release('2.0.0');self.server.cut_after=300000
        controller=self.controller(fetch=lambda:release)
        with patch.object(self.stop,'wait',return_value=False):controller.first_install()
        ranges=[value for value in self.server.requests if value]
        self.assertEqual(ranges,['bytes=300000-']);self.assertEqual(controller.installation.state()['current'],'2.0.0')

    def test_download_resumes_in_a_later_execution(self):
        release=self.release('2.0.0');item=release['application'];target=self.base/'a.zip'
        full=(self.artifacts/item['name']).read_bytes();(self.base/'a.zip.part').write_bytes(full[:1000])
        distribution.download(item,target,lambda _:None,self.stop)
        self.assertEqual(self.server.requests,['bytes=1000-']);self.assertEqual(target.read_bytes(),full)

    def test_corrupt_partial_is_discarded_and_reported(self):
        item=self.release('2.0.0')['application'];target=self.base/'a.zip';(self.base/'a.zip.part').write_bytes(b'x'*1000)
        with self.assertRaisesRegex(ValueError,'Integridade'):distribution.download(item,target,lambda _:None,self.stop)
        self.assertFalse(target.exists());self.assertFalse((self.base/'a.zip.part').exists())
        distribution.download(item,target,lambda _:None,self.stop);self.assertTrue(target.exists())

    def test_wrong_platform_and_32_bit_executables_are_refused(self):
        release=self.release('2.0.0');body={**release['signed']['release'],'platform':'windows-arm64'}
        with self.assertRaisesRegex(ValueError,'arquitetura'):
            distribution.with_urls({'release':body,'signature':base64.b64encode(self.key.sign(canonical(body))).decode()})
        path=self.base/'x86.exe';path.write_bytes(b'MZ'+b'\0'*58+(64).to_bytes(4,'little')+b'PE\0\0'+(0x14c).to_bytes(2,'little'))
        with self.assertRaisesRegex(ValueError,'64 bits'):distribution.require_x64(path)

    def test_dependencies_prepared_ahead_install_without_index(self):
        folder=self.base/'wheels';folder.mkdir();(folder/'local.lock').touch();(folder/'complete.json').touch()
        command=distribution.pip_command('python',Path('official.lock'),wheels=folder)
        self.assertIn('--no-index',command);self.assertNotIn('--index-url',command);self.assertIn('--require-hashes',command)
        self.assertIn('--index-url',distribution.pip_command('python',Path('official.lock'),wheels=self.base/'none'))


class NetworkTests(unittest.TestCase):
    def test_unusable_tls_variables_are_removed_from_this_process_only(self):
        env={'SSLKEYLOGFILE':r'\\.\aswMonFltProxy\FFFF','SSL_CERT_FILE':'/nao/existe.pem','PATH':'x'}
        self.assertEqual(sanitize(env),['SSLKEYLOGFILE','SSL_CERT_FILE']);self.assertEqual(env,{'PATH':'x'})
        with patch.dict(os.environ,{'SSLKEYLOGFILE':'/nao/existe/keys.log'}):
            with self.assertRaises(FileNotFoundError):ssl.create_default_context()
            sanitize();ssl.create_default_context()

    def test_valid_certificate_bundle_is_respected(self):
        with tempfile.NamedTemporaryFile() as file:
            env={'SSL_CERT_FILE':file.name};self.assertEqual(sanitize(env),[]);self.assertEqual(env['SSL_CERT_FILE'],file.name)

    def test_stalled_lookup_is_bounded_and_cancellable(self):
        release=threading.Event();stop=threading.Event();started=time.monotonic()
        with self.assertRaises(TimeoutError):bounded(release.wait,stop,.3)
        self.assertLess(time.monotonic()-started,2);stop.set()
        with self.assertRaises(InterruptedError):bounded(release.wait,stop,5)
        release.set()

    def test_messages_explain_cause_without_leaking_details(self):
        cases=[(urllib.error.URLError('secret-host'),'Sem conexão'),(FileNotFoundError('codex-rejected-cas.pem'),'Arquivo do instalador'),
            (ssl.SSLCertVerificationError('x'),'Conexão segura'),(urllib.error.HTTPError('https://t?token=secret',503,'secret',{},None),'Servidor'),
            (distribution.PreparationError('ERROR: THESE PACKAGES DO NOT MATCH THE HASHES'),'Componentes')]
        for error,title in cases:
            shown=explain(error);self.assertIn(title,shown[0]);self.assertNotIn('secret',' '.join(shown))

    def test_incomplete_test_package_says_what_to_do(self):
        from cryptography.exceptions import InvalidSignature
        from core import release_identity
        errors=(InvalidSignature(),ValueError('Tamanho do artefato local divergente.'))
        with patch.object(release_identity,'TEST_CHANNEL',True):
            for error in errors:title,text=explain(error);self.assertIn('incompleto',title);self.assertIn('ZIP inteiro',text)
        with patch.object(release_identity,'TEST_CHANNEL',False):
            for error in errors:self.assertEqual(explain(error)[0],'Pacote rejeitado')


if __name__=='__main__':unittest.main()
