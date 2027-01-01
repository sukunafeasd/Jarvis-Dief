"""A abertura do dia e as noticias: curtas, sem espera, no tempo exato da fala."""
import asyncio
import json
import re
import time
import unittest
from datetime import datetime,timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock,patch
from core import abertura

HOJE=datetime.now().replace(hour=10,minute=0,second=0,microsecond=0)
CLIMA={'city':'Porto Alegre','temperature':27.4,'condition':'Parcialmente nublado','rain':40,'forecast':[{'min':21.6,'max':31.2}]}
AGENDA={'items':[{'title':'Dentista','due':(HOJE+timedelta(hours=4,minutes=30)).isoformat()},{'title':'Academia','due':(HOJE+timedelta(hours=9)).isoformat()}]}
NOVAS=[{'titulo':'Dólar cai de novo','resumo':'Fechou em cinco e trinta e oito com mais dinheiro de fora entrando.','fonte':'Valor','imagem':''},{'titulo':'Ônibus sem motorista','resumo':'São duas linhas no centro, de graça no primeiro mês.','fonte':'Folha','imagem':''}]


class Falso:
    """O Jarvis por fora: fila de audio que toca em tempo real e palco que anota a hora de cada ordem."""
    def __init__(self,voz=True):
        self.session=SimpleNamespace(send_client_content=AsyncMock());self._manual_rest=False;self._response_epoch=3;self._fish_voice=object() if voz else None;self.audio_in_queue=asyncio.Queue();self._played_audio_seconds=0.;self._is_speaking=False;self._interrupted=False;self._turn_done_event=asyncio.Event();self.ordens=[];self.tocou=[];self.ocupado=False
        window=SimpleNamespace(_stage_run=lambda code:self.ordens.append((time.monotonic(),code)));window._call_sig=SimpleNamespace(emit=lambda work:work());self.ui=SimpleNamespace(_win=window,write_log=lambda text:None,play_sound=lambda name:None)
    def _response_busy(self):return self.ocupado or self._is_speaking or not self.audio_in_queue.empty()
    def _tail_active(self):return False
    async def tocar(self):
        while True:
            data=await self.audio_in_queue.get();self._is_speaking=True
            if not self.tocou or time.monotonic()-self.tocou[-1][1]>.02:self.tocou.append([time.monotonic(),0])
            await asyncio.sleep(len(data)/abertura.BYTES);self._played_audio_seconds+=len(data)/abertura.BYTES;self.tocou[-1][1]=time.monotonic()
            if self.audio_in_queue.empty():self._is_speaking=False
    def chamadas(self,name=''):
        out=[]
        for at,code in self.ordens:
            found=re.match(r'palco\.dia\?\.(\w+)\((.*)\)$',code,re.S)
            if not name or found[1]==name:out.append((at,found[1],json.loads('['+found[2]+']')))
        return out


async def voz(text):
    """Meio segundo para sintetizar; cada palavra dura 40 ms no ensaio."""
    await asyncio.sleep(.25);data=b'\0'*(int(len(text.split())*.04*abertura.BYTES)//2*2)
    for at in range(0,len(data),9600):yield data[at:at+9600]


class Textos(unittest.TestCase):
    def test_short_and_true(self):
        with self.subTest('clima'):self.assertEqual(abertura.texto('weather',CLIMA),'Em Porto Alegre, 27 graus, parcialmente nublado. Hoje vai de 22 a 31, com 40 por cento de chance de chuva.')
        with self.subTest('agenda'):self.assertEqual(abertura.texto('calendar',AGENDA,HOJE),'São 2 compromissos hoje. O próximo é Dentista, às 14h30.');self.assertEqual(abertura.texto('calendar',{'items':[]}),'Sua agenda está livre hoje.')
        self.assertEqual(abertura.texto('tasks',{'items':[]}),'');self.assertIn('começando por Pagar',abertura.texto('tasks',{'count':3,'items':[{'title':'Comprar pão'},{'title':'Pagar','due':'2020-01-01'}]}))
        self.assertEqual(abertura.texto('whatsapp',{'items':[{'title':'Ana','value':'5'},{'title':'João','value':'2'}]}),'No WhatsApp, 7 mensagens novas, de Ana e João.')
        self.assertEqual(abertura.saudacao('Bia Lima',HOJE),'Bom dia, Bia.')

    def test_summary_comes_from_the_article_and_is_short(self):
        items=[{'title':'Banco Central corta juros em meio ponto e surpreende mercado - G1','detail':'x','_texto':'O Banco Central reduziu a taxa básica. A decisão foi unânime e vale a partir de amanhã.'},{'title':'Outra','detail':'Só a manchete mesmo aqui, com um texto comprido o bastante para virar frase.'}];asked=[]
        def ask(messages):asked.append(messages[1]['content']);return {'content':'```json\n[{"n":1,"t":"Juros caem meio ponto","r":"O Banco Central baixou a taxa básica por unanimidade, e o crédito deve ficar mais barato já a partir de amanhã."}]```'}
        rows=abertura.resumir(items,ask);self.assertEqual(rows[0]['titulo'],'Juros caem meio ponto');self.assertIn('unanimidade',rows[0]['resumo']);self.assertIn('unânime',asked[0]);self.assertEqual(rows[1]['titulo'],'Outra');self.assertTrue(rows[1]['resumo'].endswith('.'))
        down=abertura.resumir(items,lambda messages:(_ for _ in ()).throw(ConnectionError()));self.assertEqual(down[0]['titulo'],'Banco Central corta juros em meio ponto e surpreende mercado');self.assertEqual(down[0]['resumo'],'O Banco Central reduziu a taxa básica.')
        self.assertLess(len(abertura.fala_da_noticia(rows[0]).split()),32)


class Ritmo(unittest.IsolatedAsyncioTestCase):
    async def run_day(self,live,rows,**more):
        player=asyncio.ensure_future(live.tocar())
        with patch('core.fish_audio.pcm',voz),patch('memory.config_manager.load_api_keys',return_value={'user_name':'Ana'}):
            try:return await abertura.dia(live,await abertura.Coleta(rows).comecar(),**more)
            finally:player.cancel()

    async def test_everything_flows_without_waiting_and_picture_matches_voice(self):
        live=Falso();rows={'weather':lambda:CLIMA,'calendar':lambda:AGENDA,'tasks':lambda:{'items':[]},'gmail':lambda:(_ for _ in ()).throw(OSError('caiu')),'news':lambda:{'model':{'items':[{}]}}}
        with patch.object(abertura,'noticias',return_value=NOVAS):done=await self.run_day(live,rows)
        self.assertEqual([name for _,name,_ in live.chamadas() if name not in ('fonte',)],['comecar','capitulo','capitulo','noticia','noticia','recolher']);self.assertEqual(done.estado['gmail'],'falhou')
        self.assertEqual([row['id'] for row in live.chamadas('comecar')[0][2][0]['fontes']],['weather','calendar','tasks','gmail','news']);self.assertEqual(live.chamadas('capitulo')[0][2][0]['numero'],'27°')
        # Do fim de uma fala ao comeco da outra, nunca mais de um segundo; e a duracao mandada ao palco e a que tocou.
        gaps=[b[0]-a[1] for a,b in zip(live.tocou,live.tocou[1:])];self.assertEqual(len(live.tocou),5);self.assertLess(max(gaps),1.,gaps)
        for (at,_,args),(start,end) in zip([*live.chamadas('capitulo'),*live.chamadas('noticia')],live.tocou[1:]):self.assertAlmostEqual(args[1]['dur'],end-start,delta=.3);self.assertAlmostEqual(at+args[1].get('atraso',.12),start,delta=.2)
        self.assertEqual([args[1]['n'] for _,_,args in live.chamadas('noticia')],[3,4])

    async def test_slow_source_goes_last_instead_of_holding_everyone(self):
        live=Falso()
        def slow():time.sleep(1.6);return CLIMA
        await self.run_day(live,{'weather':slow,'calendar':lambda:AGENDA});self.assertEqual([args[0]['tipo'] for _,_,args in live.chamadas('capitulo')],['calendar','weather'])

    async def test_speaking_over_it_stops_at_once_and_pulls_everything_back(self):
        live=Falso();task=asyncio.ensure_future(self.run_day(live,{'weather':lambda:CLIMA,'news':lambda:{'model':{'items':[{}]}}}))
        with patch.object(abertura,'noticias',return_value=NOVAS):
            while not live.chamadas('capitulo'):await asyncio.sleep(.02)
            live._response_epoch+=1;begin=time.monotonic()
            with self.assertRaises(abertura.Parou):await task
        self.assertLess(time.monotonic()-begin,.4);self.assertEqual(live.chamadas()[-1][1],'recolher');self.assertEqual(live.chamadas('noticia'),[])

    async def test_without_the_fish_voice_his_own_voice_reads(self):
        live=Falso(voz=False)
        async def speak(**_):live._played_audio_seconds+=1;live._turn_done_event.set()
        live.session.send_client_content=AsyncMock(side_effect=speak);await self.run_day(live,{'weather':lambda:CLIMA});self.assertEqual(live.session.send_client_content.await_count,2);self.assertIn('Porto Alegre',str(live.session.send_client_content.await_args))


if __name__=='__main__':unittest.main()
