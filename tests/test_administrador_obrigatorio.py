"""Como administrador: ele so abre assim, avisa com clareza, e nao passa esse poder adiante."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM','offscreen');sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import desktop_launcher
from core import arrastar,sem_admin,shell_link


class Tela:
    def __init__(self):self.calls=[]
    def __getattr__(self,name):return lambda *args,**kw:self.calls.append((name,args))


def entrada(**args):
    entry=desktop_launcher.Entry.__new__(desktop_launcher.Entry);entry.args=SimpleNamespace(**{'prepare_only':False,'validate_artifacts':None,**args});entry.root=Path('C:/Jarvis');entry.surface=Tela();entry.window=SimpleNamespace(update_idletasks=lambda:None,attributes=lambda *_:None);entry.result=1;entry.closed=False;entry.fechou=0
    def close():entry.fechou+=1
    entry.close=close;return entry


class SemPermissao(unittest.TestCase):
    def precisa(self,admin,**args):
        with patch.object(desktop_launcher.os,'name','nt'),patch.object(sys,'frozen',True,create=True),patch('core.elevation.is_admin',lambda:admin):return entrada(**args).precisa_admin()

    def test_only_a_normal_opening_without_admin_stops_at_the_screen(self):
        self.assertTrue(self.precisa(False));self.assertFalse(self.precisa(True));self.assertFalse(self.precisa(False,prepare_only=True));self.assertFalse(self.precisa(False,validate_artifacts=Path('x')))

    def test_screen_offers_restart_and_leave(self):
        entry=entrada()
        with patch('core.elevation.conta_comum',lambda:False):entry.sem_admin()
        title,text,actions=next(args for name,args in entry.surface.calls if name=='perguntar');self.assertIn('administrador',title);self.assertEqual([item[0] for item in actions],['Reiniciar como administrador','Sair'])

    def test_restart_keeps_the_same_installation_and_waits_for_this_one_to_leave(self):
        entry=entrada();asked=[]
        with patch.object(sys,'argv',['x.exe','--light']),patch('core.elevation.reabrir_elevado',lambda arguments:asked.append(arguments) or True):entry.pedir_admin()
        self.assertEqual(asked[0][:3],['--light','--root',str(entry.root)]);self.assertEqual(asked[0][-2:],['--after-pid',str(os.getpid())]);self.assertEqual((entry.fechou,entry.result),(1,0))

    def test_refusing_comes_back_to_the_screen_instead_of_opening(self):
        entry=entrada()
        with patch.object(sys,'argv',['x.exe']),patch('core.elevation.reabrir_elevado',lambda _:False):entry.pedir_admin()
        self.assertEqual(entry.fechou,0);self.assertTrue(any(name=='perguntar' and 'confirmação' in args[1] for name,args in entry.surface.calls))

    def test_shortcut_gets_the_run_as_admin_bit_once_and_only_real_shortcuts(self):
        with tempfile.TemporaryDirectory() as folder:
            link=Path(folder)/'a.lnk';link.write_bytes(b'L\x00\x00\x00'+bytes(16)+b'\x9b\x00\x08\x00'+bytes(60));self.assertTrue(shell_link.como_administrador(link));self.assertEqual(link.read_bytes()[0x14:0x18],b'\x9b\x20\x08\x00');before=link.read_bytes();self.assertTrue(shell_link.como_administrador(link));self.assertEqual(link.read_bytes(),before)
            other=Path(folder)/'b.lnk';other.write_bytes(b'MZ'+bytes(100));self.assertFalse(shell_link.como_administrador(other));self.assertFalse(shell_link.como_administrador(Path(folder)/'nada.lnk'))


class SemRepassar(unittest.TestCase):
    def test_programs_open_as_the_person_when_elevated(self):
        ran=[]
        with patch.object(sem_admin,'elevado',lambda:True),patch.object(sem_admin,'_como_a_pessoa',lambda command,folder=None:ran.append(command) or 7),patch.object(sem_admin,'_original',lambda *a:ran.append(('comum',)+a)):
            sem_admin.startfile('spotify:track:abc');sem_admin.startfile('C:/Meus Jogos/x.exe','open','--modo 1');sem_admin.startfile('services.msc');sem_admin.startfile('x.exe','runas');self.assertEqual(sem_admin.lancar(['C:/A B/spotify.exe','--minimized']),7)
        self.assertEqual(ran[0],'rundll32.exe shell32.dll,ShellExec_RunDLL spotify:track:abc');self.assertEqual(ran[1],'rundll32.exe shell32.dll,ShellExec_RunDLL "C:/Meus Jogos/x.exe" --modo 1');self.assertEqual(ran[2],('comum','services.msc'));self.assertEqual(ran[3],('comum','x.exe','runas'));self.assertEqual(ran[4],'"C:/A B/spotify.exe" --minimized')

    def test_if_windows_refuses_it_still_opens(self):
        ran=[]
        def refuse(*_):raise OSError('x')
        with patch.object(sem_admin,'elevado',lambda:True),patch.object(sem_admin,'_como_a_pessoa',refuse),patch.object(sem_admin,'_original',lambda *a:ran.append(a)),patch.object(subprocess,'Popen',lambda command,**kw:ran.append(command)):
            sem_admin.startfile('https://x.com');sem_admin.lancar(['a.exe'])
        self.assertEqual(ran,[('https://x.com',),['a.exe']])

    def test_dropped_file_reaches_the_conversation(self):
        got=[];window=SimpleNamespace(_terminal=None,_drop_zone=SimpleNamespace(_set_file=got.append));self.assertTrue(arrastar.entregar(window,[str(Path(__file__).parent),__file__]));self.assertEqual(got,[__file__])


if __name__=='__main__':unittest.main()
