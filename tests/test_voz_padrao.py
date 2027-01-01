"""Voz padrao entregue ao lado do instalador, protegida e aplicada uma vez."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from core import integration_tokens,local_data,voz_padrao

KEY='chave-de-teste-0123456789abcdef'


class DefaultVoice(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory();self.addCleanup(folder.cleanup);self.folder=Path(folder.name);self.config={};self.tokens={}
        import memory.config_manager as config
        for item in (patch.object(local_data,'BASE',self.folder/'data'),patch.object(config,'load_api_keys',lambda:dict(self.config)),patch.object(config,'mutate_config',lambda change:change(self.config)),
                patch.object(integration_tokens,'read',lambda name:self.tokens.get(name,{})),patch.object(integration_tokens,'write',lambda name,value:self.tokens.update({name:value}))):item.start();self.addCleanup(item.stop)
    def deliver(self,text):(self.folder/'voz-padrao.json').write_text(text,encoding='utf-8');return voz_padrao.collect(self.folder,self.folder/'data')

    def test_the_voice_works_on_the_first_opening(self):
        self.config['speech_provider']='gemini';self.assertTrue(self.deliver(json.dumps({'fish_audio':KEY})));self.assertTrue(voz_padrao.adopt());self.assertEqual(self.tokens['fish_audio'],{'token':KEY});self.assertEqual(self.config['speech_provider'],'fish_audio')

    def test_a_personal_key_and_a_removal_are_respected(self):
        self.tokens['fish_audio']={'token':'pessoal'};self.deliver(json.dumps({'fish_audio':KEY}));self.assertFalse(voz_padrao.adopt());self.assertEqual(self.tokens['fish_audio'],{'token':'pessoal'})
        self.tokens['fish_audio']={};self.assertFalse(voz_padrao.adopt());self.assertEqual(self.tokens['fish_audio'],{})

    def test_damaged_or_strange_files_are_ignored(self):
        for text in ('','[]','{"fish_audio":5}','{"fish_audio":"tem espaco no meio dela"}','x'*5000):self.assertFalse(self.deliver(text),text[:20])
        self.assertFalse((self.folder/'data').exists())

    def test_no_key_lives_in_the_code_or_in_the_public_package(self):
        import re
        from tools.prepare_public_release import candidates
        root=Path(voz_padrao.__file__).resolve().parents[1];self.assertNotIn('voz-padrao.json',{path.name for path in candidates(root)})
        for path in [*root.glob('*.py'),*(root/'core').rglob('*.py'),*(root/'config').glob('*.json')]:self.assertNotRegex(path.read_text(encoding='utf-8'),re.compile('sk-'+r'fish-[A-Za-z0-9]{12}'),path.name)


if __name__=='__main__':unittest.main()
