"""As IAs ligadas: escolher um modelo que responde, dizer o motivo certo e revezar o estoque."""
import json
import os
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM','offscreen');sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from core import ajudante,conexoes
from core.servicos import Limite,Recusou,SemCredito,cerebros

# O que cada servico responde de verdade, copiado das mensagens deles.
OPENAI_SEM=(429,{'error':{'message':'You exceeded your current quota, please check your plan and billing details.','type':'insufficient_quota','code':'insufficient_quota'}})
CLAUDE_SEM=(400,{'type':'error','error':{'type':'invalid_request_error','message':'Your credit balance is too low to access the Anthropic API.'}})
OPENROUTER_SEM=(402,{'error':{'message':'Insufficient credits. Add more using https://openrouter.ai/settings/credits','code':402}})
XAI_SEM=(403,{'code':'permission-denied','error':"Your newly created team doesn't have any credits yet."})
GROQ_CHEIO=(429,{'error':{'message':'Rate limit reached for model `openai/gpt-oss-120b` on requests per day (RPD): Limit 100. Please try again in 7m12.5s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing','code':'rate_limit_exceeded'}})
SUMIU=(404,{'error':{'message':'The model does not exist','code':'model_not_found'}})
BOA=(200,{'choices':[{'message':{'content':'ok'}}]})


class Falsa(BaseHTTPRequestHandler):
    modelos=[];respostas={};vistos=[]
    def log_message(self,*_):pass
    def _diz(self,code,value):raw=json.dumps(value).encode();self.send_response(code);self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)
    def do_GET(self):self._diz(200,{'data':[{'id':name} for name in Falsa.modelos]}) if 'errada' not in self.headers.get('Authorization','') else self._diz(401,{'error':{'message':'Invalid API Key'}})
    def do_POST(self):
        body=json.loads(self.rfile.read(int(self.headers['Content-Length'])));Falsa.vistos.append(body['model']);self._diz(*Falsa.respostas.get(body['model'],Falsa.respostas.get('*',BOA)))


class Cerebros(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.server=ThreadingHTTPServer(('127.0.0.1',0),Falsa);threading.Thread(target=cls.server.serve_forever,daemon=True).start();cls.url=f'http://127.0.0.1:{cls.server.server_port}'
    @classmethod
    def tearDownClass(cls):cls.server.shutdown()
    def setUp(self):Falsa.vistos=[];Falsa.respostas={};cerebros._descanso.clear()
    def provar(self,provider,models,**answers):
        Falsa.modelos=models;Falsa.respostas={key.replace('_','*') if key=='_' else key:value for key,value in answers.items()};data={'provedor':provider,'token':'chave-de-teste'}
        with patch.dict(cerebros.PROVEDORES,{provider:{**cerebros.PROVEDORES[provider],'url':self.url}}):return cerebros.testar(data),data

    def test_a_model_that_vanished_does_not_fail_the_connection(self):
        name,data=self.provar('groq',['openai/gpt-oss-120b','qwen/qwen3.6-27b','whisper-large-v3','llama-guard'],**{'openai/gpt-oss-120b':SUMIU})
        self.assertEqual(name,'qwen/qwen3.6-27b');self.assertEqual(data['reservas'],['openai/gpt-oss-120b'])

    def test_free_account_never_asks_a_paid_model(self):
        name,_=self.provar('openrouter',['openai/gpt-6','anthropic/claude-5','z-ai/glm-5.3:free','google/gemma-4-31b-it:free'],**{'openai/gpt-6':OPENROUTER_SEM})
        self.assertEqual(name,'z-ai/glm-5.3:free');self.assertTrue(all(item.endswith(':free') or item=='openrouter/free' for item in Falsa.vistos))

    def test_no_credit_is_said_as_no_credit_and_points_to_the_free_ones(self):
        for provider,models,answer in (('openai',['gpt-5.2'],OPENAI_SEM),('anthropic',['claude-sonnet-5'],CLAUDE_SEM),('xai',['grok-5'],XAI_SEM),('deepseek',['deepseek-flash'],OPENROUTER_SEM)):
            with self.subTest(provider),self.assertRaises(SemCredito) as found:self.provar(provider,models,_=answer)
            self.assertIn('sem crédito',str(found.exception));self.assertIn('Groq',str(found.exception))

    def test_full_quota_keeps_the_key(self):
        name,data=self.provar('groq',['openai/gpt-oss-120b'],_=GROQ_CHEIO)
        self.assertIn('entra quando renovar',name);self.assertEqual(data['modelo'],'openai/gpt-oss-120b');self.assertNotIn('cansada',data)

    def test_wrong_key_and_key_of_another_house(self):
        with patch.dict(cerebros.PROVEDORES,{'groq':{**cerebros.PROVEDORES['groq'],'url':self.url}}):
            with self.assertRaisesRegex(Recusou,'Copie de novo'):cerebros.testar({'provedor':'groq','token':'errada'})
            with self.assertRaisesRegex(ValueError,'é da OpenRouter'):cerebros.testar({'provedor':'groq','token':'sk-or-v1-'+'a'*40})

    def test_any_other_ai_by_address(self):
        Falsa.modelos=['meu-modelo','outro'];data={'provedor':'outra_ia','token':'x','url':self.url+'/chat/completions','modelo':'outro'}
        self.assertEqual(cerebros.testar(data),'outro');self.assertEqual(cerebros._base('outra_ia',data),self.url)
        with self.assertRaisesRegex(ValueError,'endereço completo'):cerebros.testar({'provedor':'outra_ia','token':'x','url':'minha ia'})

    def test_every_free_ai_adds_to_one_stock(self):
        saved={'groq':{'token':'g','modelo':'gpt-oss-120b','reservas':['qwen-3']},'openrouter':{'token':'o','modelo':'google/gemma-4-31b-it:free'},'openai':{'token':'p','modelo':'gpt-5.2'}}
        with patch.object(conexoes,'ligada',lambda key:key in saved),patch.object(conexoes,'dados',lambda key:saved.get(key)),patch('core.gemini.api_key',lambda:'k'),patch.object(cerebros,'escolhido',lambda:'gemini'):
            names=[row[2] for row in cerebros.rotas()];self.assertTrue(names[0].startswith('gemini'));self.assertEqual(names[-4:],['gpt-oss-120b','qwen-3','google/gemma-4-31b-it:free','gpt-5.2'])
            self.assertNotIn('gpt-oss-120b',[row[2] for row in cerebros.rotas(imagem=True)])
            for url,_,model,_ in cerebros.rotas():
                if model.startswith('gemini'):cerebros.descansar(url,model,60)
            self.assertEqual(cerebros.rotas()[0][2],'gpt-oss-120b')

    def test_the_next_ai_answers_the_same_request(self):
        rows=[('https://a/chat/completions',{},'a',{}),('https://b/chat/completions',{},'b',{}),('https://c/chat/completions',{},'c',{})];asked=[]
        def post(url,**_):
            asked.append(url[8]);code,body={'a':GROQ_CHEIO,'b':OPENROUTER_SEM,'c':(200,{'choices':[{'message':{'content':'<think>hum</think> pronto'}}]})}[url[8]]
            return SimpleNamespace(status_code=code,text=json.dumps(body),headers={},json=lambda:body)
        with patch.object(cerebros,'rotas',lambda imagem=False:rows):
            self.assertEqual(ajudante.ask([{'role':'user','content':'oi'}],[],post=post)['content'],'pronto');self.assertEqual(asked,['a','b','c'])
            ajudante.ask([{'role':'user','content':'oi'}],[],post=post);self.assertEqual(asked[3:],['c'])

    def test_waits_what_the_service_told(self):
        answer=lambda text,**head:SimpleNamespace(text=text,headers=head)
        self.assertEqual(cerebros.quanto(answer('try again in 7m12.5s')),432.5);self.assertEqual(cerebros.quanto(answer('x',**{'retry-after':'20'})),20);self.assertGreaterEqual(cerebros.quanto(answer('limit free-models-per-day')),1800);self.assertEqual(cerebros.quanto(answer('slow down')),8)

    def test_real_lists_of_the_services(self):
        """Nomes de verdade, vistos em janeiro de 2027."""
        for provider,names,first in (
            ('nvidia',['bigcode/starcoder2-15b','nvidia/embed-qa-4','nvidia/llama-3.1-nemotron-safety-guard-8b-v3','z-ai/glm-5.3-flash','qwen/qwen4-35b-a3b'],'z-ai/glm-5.3-flash'),
            ('sambanova',['GLM-5.3','MiniMax-M3.1-Flash','gemma-4-31B-it','gpt-oss-120b'],'gpt-oss-120b'),
            ('huggingface',['Qwen/Qwen4-35B-A3B','zai-org/GLM-5.3-Flash','openai/gpt-oss-120b','meta-llama/Llama-3.1-8B-Instruct'],'openai/gpt-oss-120b')):
            Falsa.modelos=names
            with self.subTest(provider):self.assertEqual(cerebros.modelos(provider,'x',self.url)[0],first)


if __name__=='__main__':unittest.main()
