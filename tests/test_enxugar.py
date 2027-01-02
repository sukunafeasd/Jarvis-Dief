"""A limpeza das bibliotecas tira so o que nunca e lido, e a conferencia sabe disso."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from core import dependency_integrity,enxugar

SAI=('googleapiclient/discovery_cache/documents/youtube.v3.json','PyQt6/Qt6/resources/qtwebengine_devtools_resources.debug.pak','PyQt6/Qt6/translations/qtwebengine_locales/zh-CN.pak','PyQt6/Qt6/translations/qtbase_de.qm','scipy/stats/tests/data/x.npz','pandas/tests/io/a.py')
FICA=('googleapiclient/discovery_cache/documents/gmail.v1.json','googleapiclient/discovery_cache/documents/drive.v3.json','googleapiclient/discovery_cache/documents/index.json','PyQt6/Qt6/resources/qtwebengine_resources.pak','PyQt6/Qt6/resources/icudtl.dat','PyQt6/Qt6/resources/v8_context_snapshot.bin','PyQt6/Qt6/translations/qtwebengine_locales/pt-BR.pak','PyQt6/Qt6/translations/qtwebengine_locales/en-US.pak','PyQt6/Qt6/translations/qtbase_pt_BR.qm','PyQt6/Qt6/bin/opengl32sw.dll','scipy/stats/_stats.py','sympy/testing/runtests.py','numpy/_core/tests/_natype.py','tests/meu.py')


class Limpeza(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);self.root=Path(temp.name);self.env=self.root/'env/abc';self.site=self.env/'Lib/site-packages';self.store=self.root/'packages/uv/archive-v0/x1'
        for base in (self.site,self.store):
            for name in SAI+FICA:path=base/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(b'x'*100)

    def test_only_what_is_never_read_leaves_from_both_places(self):
        self.assertTrue(enxugar.uma_vez(self.root,self.env));saved=json.loads((self.env/'enxuto.json').read_text());self.assertEqual(saved['bytes'],100*len(SAI))
        for base in (self.site,self.store):
            for name in SAI:self.assertFalse((base/name).exists(),name)
            for name in FICA:self.assertTrue((base/name).exists(),name)
        self.assertFalse(enxugar.uma_vez(self.root,self.env))

    def test_stopping_half_way_tries_again_next_time(self):
        self.assertFalse(enxugar.uma_vez(self.root,self.env,lambda:True));self.assertFalse((self.env/'enxuto.json').exists())

    def test_integrity_check_still_notices_a_real_loss(self):
        enxugar.enxugar(self.root,self.env);import hashlib,base64
        code=base64.urlsafe_b64encode(hashlib.sha256(b'x'*100).digest()).rstrip(b'=').decode()
        class Entry(str):
            hash=SimpleNamespace(mode='sha256',value=code)
            def as_posix(self):return str(self)
        package=SimpleNamespace(files=[Entry(name) for name in SAI+FICA],metadata={'Name':'pacote'},locate_file=lambda entry:self.site/str(entry))
        with patch.object(dependency_integrity.sys,'prefix',str(self.env)),patch.object(dependency_integrity.importlib.metadata,'distributions',lambda:[package]):
            self.assertEqual(dependency_integrity.broken_distributions(self.root/'c.json'),[]);(self.site/FICA[0]).unlink();self.assertEqual(dependency_integrity.broken_distributions(self.root/'d.json'),['pacote'])


if __name__=='__main__':unittest.main()
