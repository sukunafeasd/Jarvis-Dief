"""Exploracao: entrar, trocar de astro, contar e sair de verdade, dito de qualquer jeito."""
import json
import os
import re
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM','offscreen');ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from core import eu,exploracao,reflexos
from core.environment_director import EnvironmentDirector


class Jogador:
    def __init__(self):self._win=SimpleNamespace(_environment=EnvironmentDirector(),_pin_previews={},_stage_run=lambda code:self.ran.append(code));self.ran=[]
    def control_interface(self,action,value='',setting=''):self._win._environment.command(value);return {'ok':True}
    def on_gui(self,work,*_):return work()


def esperar(player,test,*_):
    scene=player._win._environment;state={'exploracao':scene.override=='exploration','planeta':scene.planet};return test(state),state


class Explorar(unittest.TestCase):
    def test_leaving_always_wins_over_the_word_exploration(self):
        for said in ('sair da exploração','sai da exploracao','fecha o modo exploração','volta pra base','pode sair','voltar','sai daqui'):
            with self.subTest(said=said):self.assertEqual(exploracao.destino(said,True,'mars'),'sair')
        self.assertEqual(exploracao.destino('sai da exploração',False),'sair')

    def test_asking_for_a_planet_in_many_ways(self):
        for said,want in (('me mostra marte','mars'),('quero ver saturno','saturn'),('explora jupter','jupiter'),('vamos pra netuno','neptune'),('abre o sistema solar','sistema'),('modo exploração','sistema'),('entra no modo exploração',"sistema")):
            with self.subTest(said=said):self.assertEqual(exploracao.destino(said),want)
        for said,want in (('marte','mars'),('agora a lua','moon'),('próximo','jupiter'),('anterior','moon'),('mostra todos','sistema')):
            with self.subTest(said=said):self.assertEqual(exploracao.destino(said,True,'mars'),want)

    def test_ordinary_talk_is_not_a_trip(self):
        for said in ('fixa a lua na tela','quando é a próxima lua cheia','abre o explorador de arquivos','que horas o sol se põe','toca marte do fulano','não quero sair','mostra meus arquivos'):
            with self.subTest(said=said):self.assertIsNone(exploracao.destino(said))

    def test_mode_goes_in_confirms_and_really_leaves(self):
        player=Jogador()
        with patch('core.estado_real.esperar',esperar):
            result=eu.modo(player,'explora marte');self.assertTrue(result['ok']);self.assertEqual(result['na_tela'],'Marte');self.assertIn(result['curiosidade'],exploracao.fatos('mars')['curiosidades'])
            self.assertTrue(eu.modo(player,'sair da exploração')['saiu']);self.assertIsNone(player._win._environment.override)

    def test_it_never_says_it_left_while_still_there(self):
        with patch('core.estado_real.esperar',lambda *_:(False,{})):self.assertIn('ainda está na tela',exploracao.ir(Jogador(),'sair')['error'])

    def test_reflex_answers_right_away_and_tells_a_new_fact_each_time(self):
        player=Jogador();window=player._win;tool,args=reflexos.entender('me mostra saturno',window);self.assertEqual((tool,args['acao'],args['_explora']),('eu','modo','saturn'))
        window._environment.command('saturno');tool,args=reflexos.entender('conta mais uma curiosidade',window);self.assertEqual(args,{'acao':'curiosidade','valor':'saturn'})
        with patch.object(eu,'estado_real'):first,second=(eu.comando(args,player)['curiosidade'] for _ in range(2))
        self.assertNotEqual(first,second);self.assertEqual(reflexos.dizer('eu',args,{'ok':True,'curiosidade':first}),first)

    def test_screen_and_voice_read_the_same_facts(self):
        page=(ROOT/'core/spatial/planet-facts.mjs').read_text(encoding='utf-8');self.assertEqual(json.loads(re.search(r'PLANET_FACTS=(\{.*\});',page)[1]),exploracao.fatos())
        scene=(ROOT/'core/spatial/palco/explora.mjs').read_text(encoding='utf-8');order=json.loads(re.search(r'ORDEM=(\[[^\]]+\])',scene)[1].replace("'",'"'));self.assertEqual(tuple(order),exploracao.ORDEM)
        for identifier,data in exploracao.fatos().items():self.assertGreaterEqual(len(data['curiosidades']),4,identifier);self.assertTrue(all(data.get(key) for key in ('frase','diameter','distancia','gravidade','temperatura','dia','year','luas')),identifier)


if __name__=='__main__':unittest.main()
