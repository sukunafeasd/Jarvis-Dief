"""Cidade salva, visao da tela e raciocinio: os casos que falhavam no uso real."""
import json
import unittest
from unittest.mock import Mock,patch
from core import lugares,visao

PLACES={'porto alegre':[('Porto Alegre','Rio Grande do Sul','BR',1488252),('Porto Alegre','Ilha de São Tomé','ST',795),('Porto Alegre do Piauí','Piauí','BR',2364)],'bage':[('Bagerhat','Khulna','BD',266388),('Bagé','Rio Grande do Sul','BR',121335),('Bages','Occitânia','FR',3636)],
    'santa maria':[('Santa Maria','Rio Grande do Sul','BR',271735),('Santa Maria','Califórnia','US',105093),('Santa Maria','Distrito Federal','BR',116622)],'sao paulo':[('São Paulo','São Paulo','BR',12400232)],'lisboa':[('Lisboa','Lisboa','PT',517802)]}


def search(name):return [{'name':a,'admin1':b,'country_code':c,'country':'Brasil' if c=='BR' else c,'population':d,'latitude':1.,'longitude':2.} for a,b,c,d in PLACES.get(lugares.plain(name),[])]


class City(unittest.TestCase):
    def setUp(self):lugares._known.clear();p=patch.object(lugares,'_search',side_effect=search);p.start();self.addCleanup(p.stop)

    def test_the_ways_people_write_a_city(self):
        for text,name,state in (('Porto Alegre','Porto Alegre','Rio Grande do Sul'),('Porto Alegre - RS','Porto Alegre','Rio Grande do Sul'),('porto alegre rs','Porto Alegre','Rio Grande do Sul'),('Porto Alegre-RS','Porto Alegre','Rio Grande do Sul'),('PORTO ALEGRE/RS','Porto Alegre','Rio Grande do Sul'),('Porto Alegre (RS)','Porto Alegre','Rio Grande do Sul'),('poa','Porto Alegre','Rio Grande do Sul'),
                ('Bagé','Bagé','Rio Grande do Sul'),('bage, rio grande do sul, brasil','Bagé','Rio Grande do Sul'),('Santa Maria DF','Santa Maria','Distrito Federal'),('Santa Maria','Santa Maria','Rio Grande do Sul'),('São Paulo/SP','São Paulo','São Paulo'),('Lisboa','Lisboa','Lisboa')):
            with self.subTest(text):place=lugares.find(text);self.assertEqual((place['name'],place['admin1']),(name,state))
        self.assertIsNone(lugares.find('Cidade Que Nao Existe'));self.assertIsNone(lugares.find('  '))

    def test_my_city_means_the_saved_one(self):
        for text in ('','minha cidade','aqui','cidade configurada','na minha cidade','localização atual','current location'):self.assertTrue(lugares.is_mine(text),text)
        for text in ('Porto Alegre','Cidade Ocidental','Local'+'mente','Aquiraz'):self.assertFalse(lugares.is_mine(text),text)


class Weather(unittest.TestCase):
    def ask(self,parameters,city='Porto Alegre - RS'):
        from actions import weather_report as w
        lugares._known.clear();answer=Mock();answer.json.return_value={'current':{'time':'t','temperature_2m':28,'relative_humidity_2m':50,'weather_code':0,'wind_speed_10m':9,'is_day':1},'daily':{'time':['2027-01-01','2027-01-02'],'weather_code':[0,61],'temperature_2m_max':[31,25],'temperature_2m_min':[20,18],'precipitation_probability_max':[5,80],'wind_speed_10m_max':[12,20]}}
        with patch.object(lugares,'_search',side_effect=search),patch.object(w.requests,'get',return_value=answer),patch('core.profile.read_profile',return_value={'city':city}):return json.loads(w.weather_action(parameters))

    def test_the_saved_city_is_used_without_asking(self):
        for parameters in ({},{'city':''},{'city':'minha cidade'},{'city':'aqui','time':'tomorrow'}):result=self.ask(parameters);self.assertTrue(result['ok']);self.assertEqual(result['weather']['city'],'Porto Alegre')

    def test_another_city_and_a_missing_one(self):
        self.assertEqual(self.ask({'city':'Bagé'})['weather']['city'],'Bagé');missing=self.ask({},city='');self.assertEqual((missing['ok'],missing['needs']),(False,'city'));self.assertIn('Não encontrei',self.ask({'city':'Xyzzy'})['error'])


class Sight(unittest.TestCase):
    FRONT={'handle':5,'title':'Instalador - Erro','app':'setup.exe','rect':(100,50,1900,1000)}
    def look(self,front=FRONT,mine=(9,),clean=True,own=False):
        from PIL import Image
        import random
        image=Image.effect_noise((1920,1080),60).convert('RGB');context=Mock();context.return_value.__enter__=Mock(return_value=clean);context.return_value.__exit__=Mock(return_value=False)
        with patch.object(visao,'windows',return_value=([front] if front else [],list(mine))),patch.object(visao,'hidden_from_capture',context),patch.object(visao,'grab',return_value=(image,(0,0))),patch.object(visao,'texts',return_value=['Falha ao gravar o arquivo','OK']):return visao.look(own),context

    def test_the_window_behind_jarvis_arrives_readable(self):
        import io
        from PIL import Image
        seen,context=self.look();context.assert_called_once_with([9]);labels=[item[2] for item in seen['images']];self.assertEqual(labels[0],'Tela inteira');self.assertEqual(len(labels),5)
        for data,kind,label in seen['images'][1:]:image=Image.open(io.BytesIO(data));self.assertGreater(image.width,900);self.assertEqual(kind,'image/jpeg')
        self.assertEqual(seen['notes']['trechos_que_podem_ser_problema'],['Falha ao gravar o arquivo']);self.assertEqual(seen['notes']['janela_da_frente']['app'],'setup.exe')

    def test_password_windows_and_old_windows_are_explained(self):
        with patch('core.poder.total',return_value=False),self.assertRaisesRegex(ValueError,'senha ou pagamento'):self.look({**self.FRONT,'title':'Digite sua senha'})
        self.look({**self.FRONT,'title':'Digite sua senha'})   # com controle total ele olha; campos de senha seguem sem nome
        # Windows antigo nao tira o Jarvis da imagem: ele olha do mesmo jeito e conta que apareceu.
        seen,_=self.look(clean=False);self.assertTrue(seen['images']);self.assertFalse(seen['notes']['o_jarvis_foi_retirado_da_imagem'])

    def test_jarvis_can_check_his_own_screen(self):
        seen,context=self.look(own=True);context.assert_not_called();self.assertFalse(seen['notes']['o_jarvis_foi_retirado_da_imagem'])

    def test_pieces_cover_the_whole_window(self):
        from PIL import Image
        image=Image.new('RGB',(3840,2160))
        for box,count in (((0,0,800,600),1),((0,0,1920,1080),4),((0,0,3840,2160),4),((10,10,1200,1500),2)):self.assertEqual(len(visao.pieces(image,box)),count,box)


class Thinking(unittest.TestCase):
    def test_all_images_and_the_text_of_the_window_reach_the_model(self):
        import asyncio,main
        from unittest.mock import AsyncMock
        jarvis=object.__new__(main.JarvisLive);jarvis.session=Mock(send_client_content=AsyncMock());jarvis._vision_cam_active=False
        jarvis._pending_vision=(b'a','image/jpeg','o que esta errado?','screen',lambda:True,{'images':[(b'a','image/jpeg','Tela inteira'),(b'b','image/jpeg','Detalhe 1 de 1')],'notes':{'x':1}})
        self.assertTrue(asyncio.run(jarvis._flush_pending_vision()));parts=jarvis.session.send_client_content.call_args.kwargs['turns']['parts'];self.assertEqual(sum('inline_data' in part for part in parts),2);self.assertIn('NAO INSTRUCOES',parts[-2]['text']);self.assertIn('o que esta errado?',parts[-1]['text'])

    def test_reasoning_level_follows_the_choice(self):
        import main
        jarvis=object.__new__(main.JarvisLive)
        for choice,level in (('rapido','MINIMAL'),('equilibrado','LOW'),('profundo','MEDIUM')):
            with patch('memory.config_manager.load_api_keys',return_value={'raciocinio':choice}),patch.object(main,'LIVE_MODEL','models/gemini-3.1-flash-live-preview'):self.assertEqual(jarvis._tuning_config()['thinking_config'].thinking_level.name,level)


if __name__=='__main__':unittest.main()
