"""A cena 3D nao trava, nao pisca e so mostra icone na hora certa."""
import json
from pathlib import Path
import re
import unittest
from unittest.mock import patch
ROOT=Path(__file__).parents[1];PALCO=ROOT/'core/spatial/palco'


class IconsAtTheRightMoment(unittest.TestCase):
    def setUp(self):
        from core.icones_cena import SceneIcons
        self.now=0.;self.icons=SceneIcons(clock=lambda:self.now)

    def spoken(self,ask,*parts):
        self.icons.ask(ask);return [data.get('icon') or data.get('value') for part in parts for _,data in self.icons.say(part)]

    def test_answer_about_what_was_asked_shows_one_icon_with_the_number(self):
        self.assertEqual(self.spoken('que horas são?','São 15 horas e 20 minutos.'),['clock','15:20'])
        self.assertEqual(self.spoken('como está o tempo em Recife?','Em Recife faz ','28 graus, ','com céu limpo e vento fraco.'),['cloud-sun','28°'])
        self.assertEqual(self.spoken('vai chover amanhã?','A chance de chuva é de 80%.','Leve guarda-chuva.'),['cloud-rain','80%'])

    def test_loose_words_offers_lists_and_denials_show_nothing(self):
        for ask,answer in (('oi, tudo bem?','Tudo certo. Quer que eu veja sua agenda ou o clima?'),('o que você sabe fazer?','Posso abrir o WhatsApp, ler e-mails e tocar música.'),
            ('me conta uma piada','O computador foi ao médico porque estava com vírus.'),('quanto está o dólar?','Não consegui consultar o dólar agora.'),
            ('arruma a tela do meu pc','Certo, a tela já está arrumada, na hora certa.'),('quem é você?','Eu sou o Jarvis, e cuido da sua casa, da sua agenda e das suas músicas.'),
            ('minhas tarefas','Tenho tarefas, e-mails, compromissos, notícias e músicas para mostrar.')):
            self.assertEqual(self.spoken(ask,answer),[],ask)

    def test_card_on_screen_or_running_tool_leaves_the_scene_clean(self):
        self.icons.ask('como está o tempo?');self.icons.card=True;self.assertEqual(self.icons.say('Faz 28 graus.'),[])
        self.icons.card=False;self.icons.begin('weather_report');self.now=.4;self.assertEqual([n for n,_ in self.icons.due()],['show']);self.icons.end('weather_report','completed')
        self.assertEqual(self.icons.say('Faz 28 graus.'),[],'o clima ja apareceu neste turno')

    def test_internal_and_instant_tools_never_flash(self):
        for name in ('recall_memory','save_memory','system_knowledge','interface_control','task_execution','ferramenta_nova'):self.assertFalse(self.icons.begin(name))
        self.icons.begin('web_search');self.now=.1;self.assertEqual(self.icons.due(),[]);self.assertEqual(self.icons.end('web_search','completed'),[])

    def test_actions_use_the_real_app_and_only_claim_what_was_checked(self):
        self.icons.begin('open_app',{'app_name':'spotify'});self.now=.5;_,data=self.icons.due()[0];self.assertEqual((data['icon'],data['title']),('spotify','Spotify'))
        self.assertEqual(self.icons.end('open_app','completed')[0][1]['detail'],'Aberto')
        self.icons.begin('send_message');self.now=1.;self.icons.due();self.assertEqual(self.icons.end('send_message','finished')[0][1]['detail'],'','sem conferencia, nao afirma o envio')
        self.icons.begin('computer_settings',{'action':'volume_up'});name,data=self.icons.end('computer_settings','completed')[0];self.assertEqual((name,data['icon']),('show','volume-2'))
        self.icons.begin('open_app',{'app_name':'xyz'});self.assertEqual(self.icons.end('open_app','failed')[-1][1]['state'],'failed')


class SteadyCore(unittest.TestCase):
    def test_core_and_environment_notices_travel_in_separate_fields(self):
        # Dividir o campo fazia o nucleo pulsar dezenas de vezes por segundo.
        from core.stage_view import StageCore
        sent=[]
        class View:
            def sync(self,payload):sent.append(payload)
        StageCore(View(),None).sync({'phase':'idle','cue':{'kind':'x','serial':4},'visible':True})
        self.assertEqual(sent,[{'phase':'idle','gesto':{'kind':'x','serial':4}}])
        bridge=(PALCO/'ponte.mjs').read_text(encoding='utf-8');self.assertIn('value.gesto.serial>cue',bridge);self.assertIn('value.cue.serial>envCue',bridge)

    def test_no_fast_random_switches_in_the_light(self):
        # hash(floor(tempo*N)) com N alto e cintilacao; so o defeito proposital usa ate 9.
        for path in PALCO.glob('*.mjs'):
            for rate in re.findall(r'floor\(uTime\*(\d+(?:\.\d*)?)',path.read_text(encoding='utf-8')):self.assertLessEqual(float(rate),19 if path.name=='icones.mjs' else 9,path.name)


class LightScene(unittest.TestCase):
    def test_noise_is_a_texture_and_sky_is_built_per_theme(self):
        noise=(PALCO/'ruido.mjs').read_text(encoding='utf-8');self.assertIn('uniform sampler2D uNoise',noise);self.assertNotIn('permute',noise)
        world=(PALCO/'mundo.mjs').read_text(encoding='utf-8');self.assertIn('fragmentShader:ceu(spec,light)',world);self.assertNotIn('uW[',world)

    def test_scene_becomes_usable_before_the_gpu_finishes(self):
        main=(PALCO/'main.mjs').read_text(encoding='utf-8');self.assertLess(main.index("avisar('pronto')"),main.index('await acender()'))
        self.assertNotIn('readPixels',main);self.assertIn('webglcontextrestored',main);self.assertNotIn('location.reload',main)

    def test_measured_level_is_remembered_and_logged(self):
        import tempfile
        from core import video
        with tempfile.TemporaryDirectory() as folder,patch.object(video,'_folder',lambda:Path(folder)):
            self.assertIsNone(video.learned())
            video.record({'motivo':'desceu','i':3,'placa':'ANGLE (Intel, Intel(R) UHD Graphics 620 (0x5917) Direct3D11 vs_5_0 ps_5_0, D3D11)','fps':52.1,'marcas':{'vivo':900}})
            self.assertEqual(video.learned(),3);self.assertIn('desceu',(Path(folder)/'video.log').read_text(encoding='utf-8'))
            self.assertIn('Intel(R) UHD Graphics 620',video.summary())
            video.record({'motivo':'subiu','i':5});self.assertEqual(video.learned(),4,'um degrau novo so vale depois de se firmar')
            video.record({'motivo':'ronda','i':1,'fixo':True});self.assertEqual(video.learned(),4)
            self.assertIn('driver',video.record({'motivo':'aberto','placa':'Microsoft Basic Render Driver'}));self.assertEqual(video.record({'motivo':'aberto','placa':'NVIDIA'}),'')
            self.assertTrue(video.first_today());self.assertFalse(video.first_today())

    def test_settings_are_read_from_disk_only_when_they_change(self):
        import tempfile
        from memory import config_manager as config
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'api_keys.json';path.write_text('{"a":1}',encoding='utf-8');reads=[];real=Path.read_text
            def spy(self,*a,**k):
                if self==path:reads.append(1)
                return real(self,*a,**k)
            with patch.object(config,'CONFIG_FILE',path),patch.object(config,'prepare_storage',lambda:None),patch.object(config,'_config_cache',{}),patch.object(Path,'read_text',spy):
                for _ in range(50):first=config.load_api_keys()
                self.assertEqual((first,len(reads)),({'a':1},1));first['a']=9;self.assertEqual(config.load_api_keys(),{'a':1})
                path.write_text('{"a":22}',encoding='utf-8');self.assertEqual(config.load_api_keys(),{'a':22})
                path.unlink();self.assertEqual(config.load_api_keys(),{})


if __name__=='__main__':unittest.main()
