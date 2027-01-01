"""Limpar e examinar o computador: so o descartavel sai, e o numero dito e o medido."""
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch
from core import exame,limpeza,poder


class Folder(unittest.TestCase):
    def setUp(self):
        self.dir=tempfile.TemporaryDirectory();self.addCleanup(self.dir.cleanup);self.root=Path(self.dir.name);self.temp=self.root/'Temp';self.cache=self.root/'Cache';self.docs=self.root/'Documentos'
        for folder in (self.temp/'a/b',self.cache,self.docs):folder.mkdir(parents=True)
        self.old=time.time()-86400
        for path,size in ((self.temp/'velho.tmp',3000),(self.temp/'a/b/fundo.tmp',2000),(self.cache/'f_1',5000),(self.docs/'contrato.docx',9000)):path.write_bytes(b'x'*size);os.utime(path,(self.old,self.old))
        (self.temp/'agora.tmp').write_bytes(b'y'*700);self.groups={'Temporários':{'pastas':[self.temp],'novo':False,'admin':False,'sobre':''},'Navegadores':{'pastas':[self.cache],'novo':True,'admin':False,'sobre':''}}
        poder._state.update(asked=None,external='',remote=False)
        for target in (patch.object(limpeza,'grupos',lambda:self.groups),patch.object(poder,'total',return_value=True)):target.start();self.addCleanup(target.stop)


class Clean(Folder):
    def test_measures_then_cleans_then_measures_again(self):
        poder.heard('limpa o pc');out=exame.comando({'acao':'limpar'});self.assertTrue(out['ok']);self.assertTrue(out['conferido']);self.assertEqual(out['liberado'],exame.tamanho(10000));self.assertFalse((self.temp/'velho.tmp').exists());self.assertFalse((self.temp/'a').exists())

    def test_recent_files_and_documents_stay(self):
        poder.heard('limpa tudo');exame.comando({'acao':'limpar','alvo':'tudo'});self.assertTrue((self.temp/'agora.tmp').exists());self.assertTrue((self.docs/'contrato.docx').exists());self.assertTrue(self.temp.is_dir())

    @unittest.skipIf(os.name=='nt','atalho simbolico exige permissao no Windows')
    def test_never_follows_a_link_out_of_the_folder(self):
        (self.temp/'atalho').symlink_to(self.docs,target_is_directory=True);(self.cache/'solto').symlink_to(self.docs/'contrato.docx');poder.heard('limpa');exame.comando({'acao':'limpar'});self.assertTrue((self.docs/'contrato.docx').exists())

    def test_locked_files_are_reported_as_left_behind(self):
        poder.heard('limpa');real=os.unlink
        def busy(path,*a,**k):
            if str(path).endswith('f_1'):raise PermissionError('em uso')
            return real(path,*a,**k)
        with patch.object(limpeza.os,'unlink',busy):rows=limpeza.limpar(['Navegadores'])
        self.assertEqual((rows[0]['antes'],rows[0]['depois'],rows[0]['em_uso']),(5000,5000,1))
        (self.cache/'grande').write_bytes(b'');os.truncate(self.cache/'grande',30_000_000)
        with patch.object(limpeza.os,'unlink',side_effect=PermissionError('em uso')):out=exame.comando({'acao':'limpar'})
        self.assertFalse(out['ok']);self.assertIn('Nada pôde ser apagado',out['error']);os.unlink(self.cache/'grande')
        with patch.object(limpeza.os,'unlink',side_effect=PermissionError('em uso')):self.assertIn('Já estava limpo',exame.comando({'acao':'limpar'})['nota'])

    def test_recycle_bin_only_with_the_users_word(self):
        with patch.object(limpeza,'lixeira',return_value=(4,8000)),patch.object(limpeza,'esvaziar_lixeira') as empty:
            poder.heard('limpa o computador');out=exame.comando({'acao':'limpar','alvo':'tudo'});empty.assert_not_called();self.assertEqual(out['ficou_para_depois'][0]['grupo'],'Lixeira');poder.heard('esvazia a lixeira');exame.comando({'acao':'limpar','alvo':'lixeira'});empty.assert_called_once()

    def test_text_read_outside_cannot_order_a_cleanup(self):
        poder.heard('lê esse site');poder.read_outside('web_search');out=exame.comando({'acao':'limpar'});self.assertTrue(out['precisa_confirmar']);self.assertTrue((self.temp/'velho.tmp').exists())


class Look(Folder):
    def test_space_and_duplicates_are_real(self):
        rows,full=exame.espaco(self.root);self.assertTrue(full);self.assertEqual(rows[0]['nome'],'Documentos');self.assertEqual(rows[0]['bytes'],9000)
        data=os.urandom(300_000);(self.docs/'a.bin').write_bytes(data);(self.docs/'b.bin').write_bytes(data);(self.docs/'c.bin').write_bytes(data[:-1]+b'?');found=exame.duplicados(str(self.docs));self.assertEqual(len(found),1);self.assertEqual(len(found[0]['copias']),1)

    def test_a_file_from_the_inside(self):
        fake=self.docs/'boleto.pdf.exe';fake.write_bytes(b'MZ'+b'\0'*200);out=exame.arquivo(str(fake));self.assertEqual(out['tipo_real'],'programa do Windows');self.assertIn('finge ser um documento',' '.join(out['alertas']));self.assertEqual(len(out['sha256']),64)
        hidden=self.docs/'foto.jpg';hidden.write_bytes(b'MZ'+b'\0'*200);self.assertIn('extensão trocada',' '.join(exame.arquivo(str(hidden))['alertas']))

    def test_what_was_not_measured_is_said(self):
        found=exame.achados({'discos':[{'letra':'C:','uso':95,'livre':2e9,'total':4e10}],'seguranca':None});self.assertEqual(found[0]['gravidade'],'alta')
        with patch.object(exame,'seguranca',return_value=None):out=exame.comando({'acao':'seguranca'})
        self.assertFalse(out['ok']);self.assertIn('Não diga que está seguro',out['error'])

    def test_protection_problems_come_first(self):
        rows=exame.achados({'seguranca':{'tempo_real':False,'antivirus':['Windows Defender'],'firewall_desligado':['Public'],'assinaturas_dias':30,'ameacas':[]},'sistema':{'ligado_ha_horas':400}});self.assertEqual([row['gravidade'] for row in rows],['alta','média','média','baixa'])


if __name__=='__main__':unittest.main()
