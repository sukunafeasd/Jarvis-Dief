"""A conta leva tudo para qualquer computador; segredo so sai cifrado."""
import base64
import json
import os
import sqlite3
from contextlib import closing
import tempfile
import unittest
import zlib
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
from core import cofre,nuvem as n
from core.painel_api import Offline,Refused


class Site:
    """O mesmo contrato do envio de arquivos do Painel: privado, com dono e substituicao."""
    def __init__(self):self.files={};self.keys={};self.clock=0;self.down=False;self.origins=[]
    def call(self,method,path,token,body=None):
        if self.down:raise Offline()
        if path=='/jarvis/backup/key':
            return {'key':base64.b64encode(self.keys.setdefault(token,os.urandom(32))).decode()},None
        if path.startswith('/files?'):return {'items':[item for item in self.files.values()]},None
        key=path.rsplit('/',1)[1]
        if key not in self.files:raise Refused('Arquivo nao encontrado.')
        return dict(self.files[key]),None
    def upload(self,token,fields,file):
        if self.down:raise Offline()
        self.origins.append(fields.get('jarvis_backup_origin'))
        self.clock+=1;key=fields.get('replace_file_id') or f'f{self.clock}';item=self.files.setdefault(key,{'id':key,'owner_id':token,'title':fields['title'],'visibility':fields['visibility'],'created_at':f't{self.clock:04d}'});item['replaced_at']=f't{self.clock:04d}';item['_data']=file[1];assert file[1].startswith(b'\x89PNG');return {'id':key}
    def download(self,token,path,limit):return self.files[path.rsplit('/',1)[1]]['_data']


class Cloud(unittest.TestCase):
    def setUp(self):
        self.site=Site();fast=patch.object(n,'ESPERA',0);fast.start();self.addCleanup(fast.stop);self.a=self.pc();self.write(self.a,user_name='Ana',city='Porto Alegre',legendas=True,gemini_api_key='AIzaSEGREDO',input_device='Mic A',plugin_config={'casa':{'url':'http://casa','api_key':'x'},'voz':{'velocidade':'1'}});(self.a.root/'memory').mkdir();(self.a.root/'memory/long_term.json').write_text('{"gosta":"café"}',encoding='utf-8')
        with closing(sqlite3.connect(self.a.root/'memory/resources.sqlite3')) as db, db:
            db.execute('create table t(x)')
            db.execute("insert into t values('nota')")
        cofre.write(self.a.root/'secrets/correio.bin',b'{"senha":"abcd1234"}')

    def pc(self,who='ana'):
        folder=tempfile.TemporaryDirectory();self.addCleanup(folder.cleanup);return n.Nuvem(NS(connected=True,token=who,identifier=who,name='Ana'),self.site,folder.name)

    def write(self,pc,**values):
        path=pc.root/'api_keys.json';data=json.loads(path.read_text()) if path.exists() else {};data.update(values);path.write_text(json.dumps(data))

    def read(self,pc):return json.loads((pc.root/'api_keys.json').read_text())

    def inside(self):return zlib.decompress(n.desembrulhar(next(iter(self.site.files.values()))['_data'])).decode()

    def legacy(self,*,wal=False):
        body=self.a.empacotar(None,self.a._chave_da_conta());body.pop('cofre_conta')
        key=os.urandom(32);salt=os.urandom(16);params={'n':1<<12,'r':8,'p':1}
        encrypted={}
        for name,value in self.a.coletar()[1].items():
            encrypted[name]={'t':0,'c':n._fechar(key,json.dumps(value).encode(),name)}
        body['cofre']={'kdf':{**params,'sal':base64.b64encode(salt).decode()},
            'chave':n._fechar(n._kek('senha-antiga-9',salt,params),key,'chave'),'itens':encrypted}
        if wal:
            database=body['comum']['banco:memory/resources.sqlite3']
            data=base64.b64decode(database['v'])
            database['v']=base64.b64encode(data[:18]+b'\x02\x02'+data[20:]).decode()
        png=n.embrulhar(n.cartao(),zlib.compress(json.dumps(body).encode()))
        self.site.upload('ana',{'title':n.TITULO,'visibility':'private'},('jarvis-nuvem.png',png,'image/png'))

    def test_new_computer_gets_everything_but_keeps_its_own_hardware(self):
        self.a.sincronizar();b=self.pc();self.write(b,user_name='',city='',input_device='Mic B');b.sincronizar();got=self.read(b)
        self.assertEqual((got['user_name'],got['city'],got['legendas'],got['input_device']),('Ana','Porto Alegre',True,'Mic B'));self.assertIn('café',(b.root/'memory/long_term.json').read_text(encoding='utf-8'))
        self.assertEqual(got['gemini_api_key'],'AIzaSEGREDO')
        self.assertEqual(json.loads(cofre.read(b.root/'secrets/correio.bin'))['senha'],'abcd1234')
        self.assertEqual(got['plugin_config']['casa']['api_key'],'x')
        with closing(sqlite3.connect(b.root/'memory/resources.sqlite3')) as db:
            self.assertEqual(db.execute('select x from t').fetchall(), [('nota',)])

    def test_secrets_never_reach_the_site_in_the_clear(self):
        self.a.sincronizar();text=self.inside();self.assertNotIn('AIzaSEGREDO',text);self.assertNotIn('abcd1234',text);self.assertNotIn('http://casa',text)
        self.assertTrue(json.loads(text)['cofre_conta'])

    def test_old_pin_is_only_needed_once_to_import_an_old_backup(self):
        self.legacy();b=self.pc();out=b.sincronizar();self.assertGreaterEqual(out['trancados'],3);self.assertFalse((b.root/'secrets/correio.bin').exists())
        with self.assertRaisesRegex(ValueError,'incorreto'):b.abrir_com_pin('errada-123')
        b.abrir_com_pin('senha-antiga-9');b.salvar_agora()
        c=self.pc();restored=c.sincronizar(enviar=False)
        self.assertEqual(restored['trancados'],0);self.assertEqual(self.read(c)['gemini_api_key'],'AIzaSEGREDO')
        self.assertEqual(json.loads(cofre.read(c.root/'secrets/correio.bin'))['senha'],'abcd1234')

    def test_wal_backup_restores_and_manual_save_succeeds(self):
        self.legacy(wal=True);b=self.pc()
        result=b.salvar_agora()
        self.assertTrue(result['mandou'])
        self.assertEqual(self.site.origins[-1],'manual')
        with closing(sqlite3.connect(b.root/'memory/resources.sqlite3')) as db:
            self.assertEqual(db.execute('select x from t').fetchall(), [('nota',)])
        self.assertNotIn('senha-antiga-9',self.inside())

    def test_two_computers_change_different_things_and_both_stay(self):
        self.a.sincronizar();b=self.pc();b.sincronizar();self.write(b,city='Canoas');self.write(self.a,legendas=False);b.sincronizar();self.a.sincronizar();b.sincronizar()
        for pc in (self.a,b):got=self.read(pc);self.assertEqual((got['city'],got['legendas']),('Canoas',False))

    def test_quiet_computers_send_nothing(self):
        self.a.sincronizar();b=self.pc();b.sincronizar();self.a.sincronizar();b.sincronizar();before=self.site.clock
        for pc in (self.a,b,self.a,b):pc.sincronizar()
        self.assertEqual(self.site.clock,before);self.assertEqual(len(self.site.files),1)

    def test_disconnecting_an_account_disconnects_everywhere(self):
        self.a.sincronizar();b=self.pc();b.sincronizar();cofre.write(self.a.root/'secrets/correio.bin',b'{}');self.a.sincronizar();b.sincronizar();self.assertEqual(cofre.read(b.root/'secrets/correio.bin'),b'{}')

    def test_a_forged_card_cannot_choose_paths(self):
        for name in ('arquivo:../../Startup/x.cmd','arquivo:main.py','segredo:../x.bin','segredo:conta_painel.bin','segredo:nuvem.bin','banco:x.sqlite3','outro:x','config:../x'):self.assertFalse(n._conhecida(name),name)
        b=self.pc();done,_=b.aplicar({'v':1,'comum':{'arquivo:../fora.txt':{'t':9e9,'v':'eA=='},'config:input_device':{'t':9e9,'v':'Mic X'}}});self.assertFalse((b.root.parent/'fora.txt').exists());self.assertNotIn('input_device',self.read(b))

    def test_damage_and_silence_change_nothing_here(self):
        self.a.sincronizar();item=next(iter(self.site.files.values()));good=item['_data'];at=good.index(n.TAREFA);item['_data']=good[:at+40]+bytes([good[at+40]^1])+good[at+41:];item['replaced_at']='t9999';before=self.read(self.a)
        with self.assertRaisesRegex(ValueError,'danificado'):self.a.sincronizar()
        self.assertEqual(self.read(self.a),before);self.site.down=True
        with self.assertRaises(Offline):self.a.sincronizar()

    def test_account_change_cannot_send_the_current_profiles_credentials(self):
        self.a.sincronizar();self.a.account.identifier='other';self.a.account.token='other'
        with self.assertRaisesRegex(ValueError,'A conta mudou'):self.a.salvar_agora()
        self.assertNotIn('other',self.site.keys)


if __name__=='__main__':unittest.main()
