"""O Jarvis sabe do site, do EXE, da conta e do mascote, sem inventar."""
import json
import unittest
from unittest.mock import Mock,patch
from core import painel_info as info,painel_vivo as vivo,tela
from core.painel_api import Offline,SessionEnded

PET={'identity':{'name':'Faísca','personality':'engracado','adopted_at':'2026-10-02T10:00:00+00:00'},'loadout':{'body':'body_form_nox','eyes':'eyes_gold','head':'head_crown','outfit':'outfit_core','hands':'hands_none','room_wall':'wall_matrix'},'status':{'emotion':'animado','mood':92,'energy':40},'progression':{'level':7,'xp':3600,'bond':12,'streak':4},'presence':{'kind':'home'},'inventory':['body_form_nox'],'room':{'furniture':['furniture_bed']}}


class Account:
    connected=True;identifier='u1';token='t';name='Teste';person={'role':'member','coins':500}
    def describe(self):return {'nome':'Teste','nivel':3,'moedas':500}
    def owns(self,theme):return 'Matrix' in theme


class Knowledge(unittest.TestCase):
    def setUp(self):
        vivo._cache.clear();self.calls=[];self.pages={'/companion/me':PET,'/notifications':{'items':[{'title':'Novo evento','body':'Sexta','read':False,'created_at':'2027-01-01T00:00:00+00:00'}],'unread':1},'/dm/conversations':{'items':[]}}
        def call(method,path,token=None,body=None,timeout=None):
            self.calls.append((method,path))
            if path not in self.pages:raise Offline()
            value=self.pages[path]
            if isinstance(value,Exception):raise value
            return value,None
        for target in (patch.object(vivo,'account',return_value=Account()),patch('core.conta_painel.account',return_value=Account()),patch.object(vivo._client,'call',side_effect=call)):target.start();self.addCleanup(target.stop)

    def test_mascot_by_its_own_name_with_what_it_wears(self):
        out=info.comando({'acao':'mascote'});self.assertEqual((out['nome'],out['forma'],out['nivel'],out['sequencia_de_dias']),('Faísca','Nox',7,4));self.assertIn('Coroa de Bits (cabeça)',out['vestindo']);self.assertNotIn('Mãos livres',str(out['vestindo']));self.assertEqual(out['onde_esta'],'em casa, no quarto');self.assertEqual(out['no_quarto'],['Cápsula de Descanso'])

    def test_mascot_out_for_a_walk(self):
        self.pages['/companion/me']={**PET,'presence':{'kind':'outing','returns_at':'2099-01-01T12:00:00+00:00'}};self.assertIn('passeando em trilha noturna',info.comando({'acao':'mascote'})['onde_esta'])

    def test_reading_never_writes(self):
        for action in ('conta','mascote','avisos','missoes','hoje','jogos'):info.comando({'acao':action})
        self.assertEqual({method for method,_ in self.calls},{'GET'});self.assertFalse([path for _,path in self.calls if '/dm/with' in path])

    def test_offline_and_ended_session_are_told(self):
        self.pages.clear();out=info.comando({'acao':'mascote'});self.assertFalse(out['ok']);self.assertIn('internet',out['error']);self.pages['/companion/me']=SessionEnded();self.assertIn('Reconecte',info.comando({'acao':'mascote'})['error'])

    def test_explains_the_site_and_admits_what_it_does_not_know(self):
        for question,word in (('esqueci o pin do cofre','senha do login'),('overlay do exe','Ctrl+Alt+O'),('como ganhar moedas','vitórias'),('quem é o nego drama','gaúcho'),('como troco minha senha','Perfil')):self.assertIn(word,json.dumps(info.explicar(question),ensure_ascii=False),question)
        self.assertEqual(info.explicar('byte')['mascotes'][0]['nome'],'Byte');self.assertFalse(info.explicar('foguete lunar')['ok'])

    def test_shop_prices_come_from_the_site_code(self):
        out=info.loja('temas até 560');self.assertTrue(all(item['preco']<=560 for item in out['itens']));self.assertEqual(out['suas_moedas'],500);self.assertEqual(info.loja('coroa de bits')['itens'][0]['preco'],720);self.assertFalse(info.loja('helicóptero')['ok'])

    def test_opens_the_right_page(self):
        with patch('core.pc._start') as start:
            for said,path in (('loja','/shop'),('meu mascote','/companion'),('mensagens privadas','/dm'),('baixar o aplicativo','/exe')):info.comando({'acao':'abrir','assunto':said});self.assertTrue(start.call_args.args[0].endswith(path),said)
        self.assertFalse(info.comando({'acao':'abrir','assunto':'geladeira'})['ok'])

    def test_panel_settings_are_his_own_unless_the_site_is_named(self):
        from core import eu,poder
        with patch('core.pc._start') as start,patch.object(eu,'comando',return_value={'ok':True}) as own:
            poder.heard('abre as configurações do painel');info.comando({'acao':'abrir','assunto':'configurações'},Mock());own.assert_called_once();start.assert_not_called()
            poder.heard('abre as configurações do site');info.comando({'acao':'abrir','assunto':'configurações'},Mock());own.assert_called_once();self.assertTrue(start.call_args.args[0].endswith('/settings'))

    def test_mascot_comes_to_the_screen_dressed(self):
        tela._itens.clear();self.addCleanup(tela._itens.clear);out=info.comando({'acao':'chamar_mascote','assunto':'dança'},None);self.assertTrue(out['ok']);item=tela.itens()['mascote'];self.assertEqual((item['mascote']['forma'],item['mascote']['gesto'],item['mascote']['loadout']['head']),('nox','dance','head_crown'))

    def test_prompt_summary_never_waits_for_the_network(self):
        self.assertEqual(vivo.resumo(),{});self.assertEqual(self.calls,[]);vivo.mascote();self.assertEqual(vivo.resumo()['nome'],'Faísca')


if __name__=='__main__':unittest.main()
