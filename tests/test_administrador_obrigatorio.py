"""Programas iniciados a partir do Jarvis conservam as permissões da pessoa."""
import os
import subprocess
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM','offscreen');sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from core import arrastar,sem_admin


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
