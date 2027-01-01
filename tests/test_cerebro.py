"""O modelo recebe pouco, certo e sobre ele mesmo; o resto chega quando faz falta."""
import asyncio
import json
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import AsyncMock,Mock,patch
from core import ferramentas_ia as tools,manual_ia
ROOT=Path(__file__).parents[1]


def real_declarations():
    import main
    from core.action_loader import discover_actions
    from core.plugin_loader import discover_plugins
    core={item['name'] for item in main.TOOL_DECLARATIONS};actions=discover_actions(ROOT/'actions',core);names=core|{item['name'] for item in actions.get_tool_declarations()}
    return main.TOOL_DECLARATIONS+actions.get_tool_declarations()+discover_plugins(ROOT/'plugins',names).get_tool_declarations()


class WhatTheModelReceives(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.real=real_declarations();cls.direct,cls.rare=tools.split(cls.real)

    def config(self,**extra):
        import main
        runner=main.JarvisLive.__new__(main.JarvisLive);registry=Mock();registry.get_tool_declarations.return_value=[item for item in self.real if item['name'] not in {d['name'] for d in main.TOOL_DECLARATIONS}];empty=Mock();empty.get_tool_declarations.return_value=[]
        runner._action_registry,runner._plugin_registry=registry,empty;runner._resume_handle=None;runner._enhanced_live=runner._tuned_live=False
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'c.json';path.write_text(json.dumps({'user_name':'Dief','assistant_name':'JARVIS',**extra}),encoding='utf-8')
            with patch.object(main,'API_CONFIG_PATH',path):return runner,runner._build_config()

    def test_everything_fits_in_a_small_budget(self):
        _,config=self.config();text=config.system_instruction;size=sum(len(item.model_dump_json(exclude_none=True)) for item in config.tools[0].function_declarations)
        self.assertLess(len(text),16000,'as instrucoes cresceram de novo');self.assertLess(size,34000,'as ferramentas cresceram de novo')
        self.assertNotIn('{',text.split('[AGORA]')[0],'sobrou um campo sem preencher')

    def test_he_knows_himself(self):
        from core.release_identity import VERSION
        _,config=self.config();text=config.system_instruction
        for fact in ('versão '+VERSION,'Equipe Dief','meu olho','Fish Audio' if 'Fish Audio' in text else 'voz do próprio Gemini','tema ','Astral','Protocolo Ultron','Forja','Exploração','Configurações','Contas ligadas','neste computador, separados por conta'):self.assertIn(fact,text)
        self.assertNotIn('demonstração',text)

    def test_every_tool_is_reachable_and_keeps_its_vocabulary(self):
        from core.resource_policy import usavel
        names={item['name'] for item in self.direct}|set(self.rare);self.assertEqual(names-{tools.GATEWAY},{item['name'] for item in self.real}-tools.INTERNAL-{name for name in tools.RARE if not usavel(name)},'as internas ficam fora: cada pedido tem um caminho so')
        original={item['name']:item for item in self.real}
        for item in self.direct:
            if item['name']==tools.GATEWAY:continue
            before=(original[item['name']].get('parameters') or {}).get('properties') or {};after=(item.get('parameters') or {}).get('properties') or {}
            self.assertEqual(set(before),set(after),item['name'])
            for key,value in before.items():
                self.assertEqual((value.get('type'),value.get('enum')),(after[key].get('type'),after[key].get('enum')),item['name']+'.'+key)
                if str(value.get('description','')).count('|')>3:self.assertGreater(after[key]['description'].count('|'),3,item['name']+'.'+key)
        self.assertEqual({d.get('name') for d in self.real}-set(tools.DAILY)-set(tools.RARE)-tools.INTERNAL,set(),'classifique a ferramenta nova em ferramentas_ia')

    def test_new_senses_and_hands_really_reach_the_model(self):
        # Um arquivo de ferramenta sem funcao e descartado em silencio pelo carregador.
        self.assertEqual(tools.OWN-{item['name'] for item in self.direct},set())
        _,config=self.config();self.assertLessEqual(tools.OWN,{item.name for item in config.tools[0].function_declarations})

    def test_choice_table_only_offers_what_exists(self):
        table=tools.capabilities([{'name':'web_search'},{'name':'reminder'}]);self.assertIn('web_search',table);self.assertNotIn('spotify_control',table);self.assertNotIn(tools.GATEWAY,table)


class RareTools(unittest.TestCase):
    rare={'flight_finder':{'name':'flight_finder','description':'voos','parameters':{'type':'OBJECT','properties':{'origem':{'type':'STRING'},'destino':{'type':'STRING'}},'required':['origem']}}}

    def runner(self):
        import main
        from google.genai import types
        runner=main.JarvisLive.__new__(main.JarvisLive);runner._rare_tools=self.rare;runner._manual=manual_ia.Manual()
        runner._execute_tool=AsyncMock(side_effect=lambda call:types.FunctionResponse(id=call.id,name=call.name,response={'result':{'ok':True}}));return runner

    def answer(self,runner,name,args):return asyncio.run(runner._answer_tool(SimpleNamespace(id='7',name=name,args=args)))

    def test_shortcut_shows_the_format_and_runs_through_the_same_guards(self):
        runner=self.runner();shown=self.answer(runner,tools.GATEWAY,{'acao':'ver','nome':'flight_finder'});self.assertEqual(shown.response['result']['argumentos']['required'],['origem']);runner._execute_tool.assert_not_awaited()
        result=self.answer(runner,tools.GATEWAY,{'acao':'usar','nome':'flight_finder','argumentos':'{"origem":"POA"}'});call=runner._execute_tool.await_args[0][0]
        self.assertEqual((call.name,call.args),('flight_finder',{'origem':'POA'}));self.assertEqual((result.name,result.id),(tools.GATEWAY,'7'))

    def test_wrong_calls_explain_what_is_missing_and_run_nothing(self):
        runner=self.runner()
        for args in ({'acao':'usar','nome':'powershell_control','argumentos':'{}'},{'acao':'usar','nome':'flight_finder','argumentos':'{}'},{'acao':'usar','nome':'flight_finder','argumentos':'oi'},{'acao':'usar','nome':'flight_finder','argumentos':'{"origem":"POA","x":1}'}):
            result=self.answer(runner,tools.GATEWAY,args).response['result'];self.assertFalse(result['ok']);self.assertTrue(result['error'])
        runner._execute_tool.assert_not_awaited()

    def test_rules_of_a_tool_arrive_once_with_its_first_result(self):
        runner=self.runner();first=self.answer(runner,'organizer',{'action':'list'});self.assertIn('reminder',first.response['como_usar'])
        self.assertNotIn('como_usar',self.answer(runner,'organizer',{'action':'list'}).response)

    def test_manual_only_covers_real_tools(self):
        self.assertEqual(set(manual_ia.NOTES)-set(tools.DAILY)-set(tools.RARE),set())
        for name,note in manual_ia.NOTES.items():self.assertLess(len(note),620,name)


class QuickAnswers(unittest.TestCase):
    def test_clock_answers_with_two_fields_instead_of_the_whole_scene(self):
        from actions.system_knowledge import system_knowledge
        value=json.loads(system_knowledge({'action':'agora'}));self.assertRegex(value['hora'],r'^\d\d:\d\d$');self.assertIn('feira' if value['dia'] not in ('sábado','domingo') else value['dia'],value['dia']);self.assertLess(len(json.dumps(value)),200)
        about=json.loads(system_knowledge({'action':'sobre'}))['result'];self.assertTrue(about['versao'] and about['tema'] and about['voz'])

    def test_first_clause_is_spoken_before_the_sentence_ends(self):
        from core.fish_audio import FishVoiceSession
        voice=FishVoiceSession.__new__(FishVoiceSession);voice._streaming=True;voice._flush=voice._started_text=False
        voice.buffer='Em Porto Alegre faz 28 graus agora, com céu limpo e vento';self.assertEqual(voice.buffer[:voice._segment_end()],'Em Porto Alegre faz 28 graus agora,')
        voice.buffer='Bom, em Porto Alegre';self.assertEqual(voice._segment_end(),0,'pedaco curto demais soa cortado')
        voice.buffer='Custa 1.240,50 reais por mes nesta loja';self.assertEqual(voice._segment_end(),0,'virgula de numero nao corta')
        voice._started_text=True;voice.buffer='Em Porto Alegre faz 28 graus agora, com céu limpo';self.assertEqual(voice._segment_end(),0)


if __name__=='__main__':unittest.main()
