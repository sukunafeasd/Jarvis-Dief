import contextlib
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from core import google_services as google
from core import windows_autostart as startup
from core.live_pins import specification


class BirthdayTests(unittest.TestCase):
    def test_default_excludes_automatic_birthdays_not_custom_events(self):
        api = Mock()
        api.events.return_value.list.return_value.execute.return_value = {
            'items': [{'id':'birthday','eventType':'birthday'},
                      {'id':'trip','eventType':'fromGmail'},
                      {'id':'party','summary':'Aniversario da empresa'}],
            'nextPageToken': 'next'}
        with patch.object(google, 'service', return_value=api):
            result = google.calendar({'action':'list'})
        types = api.events.return_value.list.call_args.kwargs['eventTypes']
        self.assertNotIn('birthday', types)
        self.assertIn('fromGmail', types)
        self.assertEqual([item['id'] for item in result['items']], ['trip','party'])
        self.assertFalse(result['complete'])
        self.assertEqual(result['next_page_token'], 'next')

    def test_explicit_birthdays_survive_pin_specification(self):
        api = Mock()
        api.events.return_value.list.return_value.execute.return_value = {
            'items':[{'id':'birthday','eventType':'birthday'}]}
        spec = specification({'kind':'calendar','refresh':{
            'provider':'google_calendar','parameters':{'action':'list','include_birthdays':True}}})
        with patch.object(google, 'service', return_value=api):
            result = google.calendar(spec['parameters'])
        self.assertNotIn('eventTypes', api.events.return_value.list.call_args.kwargs)
        self.assertEqual(result['items'][0]['id'], 'birthday')


class Registry:
    """Registro em memoria com a mesma interface usada de winreg."""
    HKEY_CURRENT_USER='user';KEY_SET_VALUE=2;REG_SZ=1
    def __init__(self):self.values={}
    def OpenKey(self,hive,path,*_):
        if path not in self.values:raise FileNotFoundError(path)
        return contextlib.nullcontext(self.values[path])
    def CreateKeyEx(self,hive,path,*_):return contextlib.nullcontext(self.values.setdefault(path,{}))
    def QueryValueEx(self,key,name):
        if name not in key:raise FileNotFoundError(name)
        return key[name],1
    def SetValueEx(self,key,name,_,kind,value):key[name]=value
    def DeleteValue(self,key,name):
        if name not in key:raise FileNotFoundError(name)
        del key[name]


class AutostartTests(unittest.TestCase):
    def test_profile_reports_verified_state_not_optimistic_success(self):
        from core.settings_hub import SettingsHub
        hub = SimpleNamespace(autostart=Mock(), autostart_notice=Mock(), window=Mock())
        with patch.object(startup, 'set_enabled', side_effect=PermissionError), \
                patch.object(startup, 'enabled', return_value=True):
            SettingsHub._set_windows_autostart(hub, False)
        hub.autostart.setChecked.assert_called_once_with(True)
        self.assertIn('Não consegui', hub.autostart_notice.setText.call_args.args[0])

    def test_profile_can_disable_verified_task(self):
        from core.settings_hub import SettingsHub
        hub = SimpleNamespace(autostart=Mock(), autostart_notice=Mock(), window=Mock())
        with patch.object(startup, 'set_enabled') as register, \
                patch.object(startup, 'enabled', return_value=False):
            SettingsHub._set_windows_autostart(hub, False)
        register.assert_called_once_with(False)
        hub.autostart.setChecked.assert_called_once_with(False)
        self.assertIn('desativado', hub.autostart_notice.setText.call_args.args[0])

    def test_managed_installation_uses_launcher_outside_version_folder(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            with patch.object(startup, 'PROJECT', root/'versions'/'1.0.0'), \
                    patch.dict(startup.os.environ, {'DIEF_MANAGED_ROOT':str(root)}):
                self.assertEqual(startup.launch_root(), root)

    def test_unrelated_managed_root_is_refused(self):
        with tempfile.TemporaryDirectory() as temp, \
                patch.dict(startup.os.environ, {'DIEF_MANAGED_ROOT':temp}):
            with self.assertRaises(ValueError):
                startup.launch_root()

    def test_default_does_not_override_opt_out(self):
        with tempfile.TemporaryDirectory() as temp, \
                patch.object(startup, 'PREFERENCE', Path(temp)/'autostart.json'), \
                patch.dict(startup.os.environ, {}, clear=True), \
                patch.object(startup, 'set_enabled') as register:
            startup.PREFERENCE.write_text('{"enabled":false}')
            startup.ensure_default()
        register.assert_not_called()

    def windows(self):
        folder=tempfile.TemporaryDirectory();self.addCleanup(folder.cleanup);root=Path(folder.name)
        (root/'DIEF JARVIS.exe').touch();registry=Registry()
        for item in (patch.dict('sys.modules',{'winreg':registry}),patch.object(startup,'os',SimpleNamespace(name='nt',path=startup.os.path,environ={})),
                patch.object(startup,'PREFERENCE',root/'autostart.json'),patch.object(startup,'launch_root',return_value=root),
                patch.object(startup,'remove_legacy',return_value=True)):
            item.start();self.addCleanup(item.stop)
        return root,registry

    def test_enable_and_disable_need_no_administrator_and_are_confirmed(self):
        root,registry=self.windows()
        with patch('core.elevation.is_admin',return_value=False):
            startup.set_enabled(True);self.assertTrue(startup.enabled())
            self.assertEqual(registry.values[startup.RUN_KEY][startup.VALUE],'"'+str(root/'DIEF JARVIS.exe')+'"')
            startup.set_enabled(False);self.assertFalse(startup.enabled())
        self.assertEqual(json.loads(startup.PREFERENCE.read_text()),{'enabled':False})

    def test_choice_made_in_task_manager_is_respected(self):
        root,registry=self.windows();startup.set_enabled(True)
        registry.values[startup.APPROVED_KEY]={startup.VALUE:b'\x03'+b'\0'*11}
        self.assertFalse(startup.enabled())
        startup.ensure_default();self.assertFalse(startup.enabled())
        startup.set_enabled(True);self.assertTrue(startup.enabled())

    def test_nothing_is_enabled_without_a_recorded_choice(self):
        root,registry=self.windows();startup.ensure_default();self.assertFalse(startup.enabled())

    def test_unconfirmed_change_is_not_saved(self):
        self.windows()
        with patch.object(startup,'enabled',return_value=False),self.assertRaises(RuntimeError):startup.set_enabled(True)
        self.assertFalse(startup.PREFERENCE.exists())

    def test_old_elevated_task_that_cannot_be_removed_is_reported(self):
        self.windows()
        with patch.object(startup,'remove_legacy',return_value=False),self.assertRaisesRegex(PermissionError,'Agendador'):startup.set_enabled(False)

