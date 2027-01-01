"""Escuta: volume baixo, silencio absoluto, bloqueio e aparelho que some."""
import asyncio
import threading
import time
import unittest
from types import SimpleNamespace
from unittest.mock import Mock,patch
import numpy as np
from core import ouvido
from core.ouvido import Gain,Health,Watch

RATE=16000


def speech(level,seconds=3.,noise=6,seed=1):
    """Silabas com pausa, no volume pedido, sobre um chiado de sala."""
    n=int(RATE*seconds);t=np.arange(n)/RATE;rng=np.random.default_rng(seed);voice=sum(np.sin(2*np.pi*f*t)*a for f,a in ((140,1),(420,.8),(1250,.5),(2400,.3)))
    gate=(np.sin(2*np.pi*2.2*t)>-.2).astype(float);x=voice/np.sqrt(np.mean(voice**2))*level*gate+rng.normal(0,noise,n);return np.clip(x,-32767,32767).astype(np.int16)


def blocks(x,size=1024):return [x[i:i+size] for i in range(0,len(x)-size,size)]
rms=lambda x:float(np.sqrt(np.mean(np.asarray(x,dtype=np.float64)**2)))


class Volume(unittest.TestCase):
    def test_a_quiet_microphone_reaches_a_level_the_recognition_understands(self):
        gain=Gain();out=[gain.process(b) for b in blocks(speech(150,6))];loud=np.percentile([rms(b) for b in out[-30:]],80);self.assertGreater(loud,1300);self.assertGreater(gain.value,6)

    def test_a_good_microphone_is_not_touched(self):
        gain=Gain();source=blocks(speech(3000,4));out=[gain.process(b) for b in source];self.assertLess(gain.value,1.1);np.testing.assert_array_equal(out[-1],source[-1])

    def test_noise_alone_is_never_amplified(self):
        gain=Gain();x=np.random.default_rng(2).normal(0,60,RATE*8).astype(np.int16)
        for block in blocks(x):gain.process(block)
        self.assertLess(gain.value,1.2)

    def test_a_noisy_room_limits_the_boost(self):
        gain=Gain()
        for block in blocks(speech(400,6,noise=90)):gain.process(block)
        self.assertLessEqual(gain.value*90,ouvido.NOISE_CAP*1.4)

    def test_sudden_loud_speech_never_wraps_or_clips_hard(self):
        gain=Gain()
        for block in blocks(speech(120,5)):gain.process(block)
        out=gain.process(np.full(1024,9000,dtype=np.int16));self.assertTrue((out>0).all());self.assertLessEqual(int(out.max()),32767)

    def test_the_shape_of_the_audio_block_is_kept(self):
        gain=Gain();gain.value=4.;self.assertEqual(gain.process(np.ones((1024,1),dtype=np.int16)*50).shape,(1024,1))


class Problems(unittest.TestCase):
    def setUp(self):self.now=100.;self.health=Health(lambda:self.now);self.said=[]
    def watch(self,names=()):return Watch(self.health,lambda:list(names),self.said.append,clock=lambda:self.now)
    def pass_time(self,seconds,value):
        for _ in range(int(seconds/.25)):self.now+=.25;self.health.note(np.full(1024,value,dtype=np.int16)) if value is not None else None

    def test_a_working_microphone_is_left_alone(self):
        self.pass_time(10,3);self.assertIsNone(self.watch(['Outro']).check());self.assertEqual(self.said,[])

    def test_digital_silence_tries_another_microphone_and_then_explains(self):
        watch=self.watch(['Fone','Webcam'])
        with patch.object(ouvido,'privacy',return_value='liberado'):
            self.pass_time(5,0);self.assertEqual(watch.check(),('abrir','Fone'));self.pass_time(5,0);self.assertEqual(watch.check(),('abrir','Webcam'));self.pass_time(5,0);self.assertEqual(watch.check(),('avisar','mudo'));self.assertEqual(watch.check(),('avisar','mudo'))
        self.assertEqual(sum('silêncio. Veja' in line for line in self.said),1)

    def test_windows_privacy_is_named_and_its_screen_opens_once(self):
        watch=self.watch(['Fone'])
        with patch.object(ouvido,'privacy',return_value='bloqueado'),patch.object(ouvido,'open_privacy') as screen:
            self.pass_time(5,0);self.assertEqual(watch.check(),('avisar','bloqueado'));watch.check();screen.assert_called_once()
        self.assertIn('Windows está bloqueando',self.said[0])

    def test_a_device_that_vanishes_is_reopened(self):
        watch=self.watch();self.pass_time(2,5);self.now+=3;self.assertEqual(watch.check(),('abrir',''));self.pass_time(1,5);self.assertIsNone(watch.check());self.assertIn('SYS: Microfone funcionando de novo.',self.said)


class Listening(unittest.TestCase):
    """O laco real de escuta com um aparelho falso."""
    def run_listen(self,device,seconds=2.2,names=()):
        import main
        opened=[]
        class Stream:
            def __init__(self,**options):
                opened.append(options['device']);self.callback=options['callback'];self.alive=False
                if device(options['device']) is None:raise OSError('sem aparelho')
                self.make=device(options['device'])
            def start(self):
                self.alive=True
                def feed():
                    while self.alive:
                        block=self.make()
                        if block is not None:self.callback(block.reshape(-1,1),len(block),None,None)
                        time.sleep(.02)
                threading.Thread(target=feed,daemon=True).start()
            def stop(self):self.alive=False
            def close(self):self.alive=False
        jarvis=object.__new__(main.JarvisLive);jarvis.ui=Mock();jarvis.ui.muted=False;jarvis._manual_rest=False;jarvis._wake_enabled=False;jarvis._awake=True;jarvis._wake_detector=None;jarvis._speaking_lock=threading.Lock();jarvis._is_speaking=False;jarvis._phone_active=False;jarvis._ptt_enabled=False;jarvis._ptt_held=False;jarvis._tail_until=0.
        jarvis._loop=None;jarvis._reconnect_event=None
        from core.echo import EchoGuard
        from core.voice_interrupt import VoiceInterruptGate
        jarvis._echo=EchoGuard();jarvis._voice_interrupt=VoiceInterruptGate()
        async def go():
            jarvis.out_queue=asyncio.Queue(maxsize=4000);task=asyncio.create_task(jarvis._listen_audio());await asyncio.sleep(seconds);task.cancel()
            await asyncio.gather(task,return_exceptions=True);return [jarvis.out_queue.get_nowait()['data'] for _ in range(jarvis.out_queue.qsize())]
        with patch.object(main.sd,'InputStream',Stream),patch.object(main.audio_devices,'resolve',side_effect=lambda name,kind:name or None),patch.object(main.audio_devices,'list_devices',return_value=list(names)),patch.object(main.audio_devices,'system_inputs',return_value=0),patch.object(main,'get_input_device',return_value=''),patch.object(ouvido,'SILENT_SECONDS',.4),patch.object(ouvido,'privacy',return_value='liberado'):
            sent=asyncio.run(go())
        return jarvis,opened,sent

    def test_quiet_speech_is_sent_louder(self):
        source=blocks(speech(150,30));position=iter(source*4);jarvis,opened,sent=self.run_listen(lambda name:lambda:next(position))
        self.assertEqual(opened,[None]);self.assertGreater(len(sent),40);self.assertGreater(np.percentile([rms(np.frombuffer(x,np.int16)) for x in sent[-20:]],80),700)

    def test_a_blocked_default_moves_to_a_microphone_that_works(self):
        good=blocks(speech(2500,4));jarvis,opened,sent=self.run_listen(lambda name:(lambda:good[1]) if name=='Fone' else (lambda:np.zeros(1024,dtype=np.int16)),3.,['Fone'])
        self.assertEqual(opened,[None,'Fone']);self.assertGreater(rms(np.frombuffer(sent[-1],np.int16)),500);self.assertTrue(any('Experimentando "Fone"' in str(call) for call in jarvis.ui.write_log.call_args_list))

    def test_without_a_microphone_the_conversation_stays_and_the_person_is_told(self):
        jarvis,opened,sent=self.run_listen(lambda name:None,.8);self.assertEqual(sent,[]);jarvis.ui.notice.assert_called_once();self.assertIn('Não encontrei nenhum microfone',jarvis.ui.notice.call_args[0][0])


if __name__=='__main__':unittest.main()
