"""Instalacao rapida: essencial primeiro, resto depois, sem compilar nem reconferir."""
import json
import os
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import Mock,patch
from core import componentes,distribution,motor_pacotes

ROOT=Path(__file__).resolve().parents[1]


class Lock(unittest.TestCase):
    def setUp(self):self.lock=motor_pacotes.entries(ROOT/'requirements-win.lock')

    def test_essential_list_is_complete_and_much_smaller(self):
        first=motor_pacotes.essential(ROOT);sizes=motor_pacotes.sizes(ROOT);self.assertFalse(first-set(self.lock));self.assertEqual(set(sizes),set(self.lock))
        self.assertLess(sum(sizes[name] for name in first),.5*sum(sizes.values()))
        for name in ('pyqt6','pyqt6-webengine-qt6','google-genai','sounddevice','pywin32','pip','cryptography','webrtcvad-wheels'):self.assertIn(name,first)

    def test_every_declared_requirement_is_locked_with_a_hash(self):
        import re
        for line in (ROOT/'requirements.txt').read_text(encoding='utf-8').splitlines():
            text=line.split('#')[0].strip()
            if text:self.assertIn(motor_pacotes.name_of(text),self.lock,text)
        for name,text in self.lock.items():self.assertRegex(text,r'--hash=sha256:[a-f0-9]{64}',name)

    def test_source_only_packages_come_ready_to_install(self):
        import hashlib
        wheels=list((ROOT/'resources/rodas').glob('*.whl'));self.assertEqual(len(wheels),8)
        for path in wheels:self.assertIn(hashlib.sha256(path.read_bytes()).hexdigest(),self.lock[motor_pacotes.name_of(path.name.split('-')[0])])

    def test_the_audio_package_with_memory_corruption_is_gone(self):self.assertNotIn('av==19.0.1',self.lock['av'])

    def test_window_control_does_not_depend_on_visual_cpp_already_installed(self):
        # A 312 deixou de trazer mfc140u.dll; num Windows limpo o controle de janelas nao abria.
        self.assertIn('pywin32==311 ',self.lock['pywin32'])
        text=(ROOT/'tools/build_release.py').read_text(encoding='utf-8')
        for name in ('msvcp140.dll','msvcp140_1.dll','vcomp140.dll'):self.assertIn(name,text)


class Flow(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory();self.addCleanup(folder.cleanup);self.root=Path(folder.name);self.app=self.root/'app';self.app.mkdir();(self.root/'runtime').mkdir();(self.root/'runtime/uv.exe').write_bytes(b'x');self.python=self.root/'env/abc/Scripts/python.exe';self.python.parent.mkdir(parents=True);self.python.touch()
        digest='0'*64;(self.app/'requirements-win.lock').write_text(''.join(f'{name}==1 \\\n    --hash=sha256:{digest}\n' for name in ('pip','pyqt6','pandas','yt-dlp')),encoding='utf-8');(self.app/'requirements-essencial.txt').write_text('# nota\npip\npyqt6\n',encoding='utf-8')
        self.calls=[];self.run=[]
        def install(root,python,application,names,progress,stop,low=False):self.calls.append((sorted(names),low));return True
        for item in (patch.object(motor_pacotes,'install',side_effect=install),patch.object(motor_pacotes,'clean'),patch.object(distribution,'run',side_effect=lambda command,*a,**k:self.run.append(command))):item.start();self.addCleanup(item.stop)
        self.folder=self.root/'env/abc'

    def state_missing(self,command,*_,**__):
        self.run.append(command)
        if '--check-state' in command:raise RuntimeError('sem registro')

    def test_only_the_essential_is_installed_before_opening(self):
        distribution.prepare_dependencies(self.python,self.app,Mock(),threading.Event(),root=self.root,deep=True);self.assertEqual(self.calls,[(['pip','pyqt6'],False)]);self.assertEqual(componentes.read(self.folder)['estado'],'essencial');self.assertFalse(any('--inspect' in part for command in self.run for part in command))
        self.calls.clear();distribution.prepare_dependencies(self.python,self.app,Mock(),threading.Event(),root=self.root);self.assertEqual(self.calls,[])

    def test_the_rest_arrives_afterwards_and_is_recorded(self):
        distribution.prepare_dependencies(self.python,self.app,Mock(),threading.Event(),root=self.root);self.calls.clear();self.assertTrue(distribution.finish_components(self.python,self.app,threading.Event(),self.root));self.assertEqual(self.calls,[(['pandas','yt-dlp'],True)]);self.assertTrue(componentes.complete(self.folder));self.assertTrue(any('--record-state' in command for command in self.run))
        self.assertFalse(distribution.finish_components(self.python,self.app,threading.Event(),self.root))

    def test_closing_keeps_the_essential_and_continues_next_time(self):
        distribution.prepare_dependencies(self.python,self.app,Mock(),threading.Event(),root=self.root)
        with patch.object(motor_pacotes,'install',side_effect=InterruptedError()),self.assertRaises(InterruptedError):distribution.finish_components(self.python,self.app,threading.Event(),self.root)
        self.assertEqual(componentes.read(self.folder)['estado'],'essencial');self.assertTrue(distribution.essential_ready(self.folder,self.app));(self.app/'requirements-win.lock').write_text('pip==2 \\\n    --hash=sha256:'+'1'*64+'\n',encoding='utf-8');self.assertFalse(distribution.essential_ready(self.folder,self.app))

    def test_an_engine_failure_uses_the_compatible_way(self):
        with patch.object(motor_pacotes,'install',side_effect=distribution.PreparationError('tcp connect error')),patch('core.dependency_integrity.repair'),patch.object(distribution,'run',side_effect=self.state_missing):distribution.prepare_dependencies(self.python,self.app,Mock(),threading.Event(),root=self.root)
        self.assertTrue(any('pip' in command and 'install' in command for command in self.run));self.assertIn('tcp connect error',(self.root/'logs/launcher.log').read_text(encoding='utf-8'))

    def test_progress_is_real_and_names_what_is_downloading(self):
        seen=[];progress=Mock(download=lambda *value:seen.append(value));cache=self.root/'cache';cache.mkdir();move=motor_pacotes.Transfer(['pyqt6','pandas'],{'pyqt6':80,'pandas':20},cache,progress)
        for line in ('Downloading pyqt6 (78MiB)','Downloading pandas (9MiB)',' Downloaded pyqt6','Prepared 2 packages in 1s','Installed 2 packages in 1s'):move.line(line);move.poll()
        self.assertEqual(seen[0],(0,100,['pyqt6']));self.assertEqual(seen[-1][0],100);self.assertEqual([value[0] for value in seen],sorted(value[0] for value in seen))


class Waiting(unittest.TestCase):
    def test_a_tool_that_needs_a_missing_component_explains_and_does_not_fail_blind(self):
        from core.action_outcome import dispatch_problem
        with patch.object(componentes,'read',return_value={'estado':'preparando','feito':62,'total':100}):value=json.loads(dispatch_problem('handler_exception',started=True,exception=ModuleNotFoundError('pandas')))
        self.assertEqual((value['error_code'],value['execution_started']),('component_preparing',False));self.assertIn('62%',value['error'])
        with patch.object(componentes,'read',return_value={'estado':'completo','feito':0,'total':0}):self.assertEqual(json.loads(dispatch_problem('handler_exception',exception=ModuleNotFoundError('x')))['error_code'],'handler_exception')

    def test_large_libraries_load_only_when_used(self):
        from core.depois import Later
        module=Later('json');self.assertEqual(module.loads('1'),1);self.assertTrue(module);self.assertFalse(Later('biblioteca_que_nao_existe'))
        import subprocess,sys
        code="import sys;sys.path.insert(0,'.');import actions.browser_control,actions.screen_processor;print([n for n in ('cv2','playwright') if n in sys.modules])"
        self.assertEqual(subprocess.run([sys.executable,'-c',code],cwd=ROOT,capture_output=True,text=True,env={**os.environ,'QT_QPA_PLATFORM':'offscreen'}).stdout.strip(),'[]')


@unittest.skipUnless(__import__('importlib.util').util.find_spec('imageio_ffmpeg') or __import__('shutil').which('ffmpeg'),'ffmpeg ausente')
class Media(unittest.TestCase):
    def test_audio_and_video_work_with_the_bundled_ffmpeg(self):
        from actions.file_processor import _process_audio,_process_video
        from core import ffmpeg
        with tempfile.TemporaryDirectory() as folder:
            video=Path(folder)/'clipe.mp4';ffmpeg.run('-f','lavfi','-i','testsrc=size=320x240:rate=10:duration=3','-f','lavfi','-i','sine=440:duration=3','-shortest',video)
            self.assertIn('320x240',_process_video(video,'info',{}))
            for action,params,name in (('extract_audio',{},'clipe_audio.mp3'),('trim',{'start':'0','end':'1'},'clipe_trim.mp4'),('extract_frame',{'timestamp':'00:00:01'},'clipe_frame_000001.jpg'),('compress',{'quality':35},'clipe_compressed_crf35.mp4'),('convert',{'format':'mkv'},'clipe_converted.mkv')):
                text=_process_video(video,action,params);self.assertNotIn('Falha',text);self.assertGreater((Path(folder)/name).stat().st_size,100,text)
            audio=Path(folder)/'clipe_audio.mp3';self.assertIn('3s',_process_audio(audio,'info',{}));self.assertIn('Salvo',_process_audio(audio,'convert',{'format':'wav'}));self.assertIn('Salvo',_process_audio(audio,'trim',{'start':0,'end':1}));self.assertIn('fim precisa',_process_audio(audio,'trim',{'start':5,'end':1}))
            broken=Path(folder)/'x.mp4';broken.write_text('nada');self.assertIn('Falha',_process_video(broken,'info',{}))


if __name__=='__main__':unittest.main()
