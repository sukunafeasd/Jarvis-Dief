"""Uma fila so para WhatsApp, e-mail e Painel, com envio conferido."""
import json
import unittest
from email.message import EmailMessage
from unittest.mock import Mock,patch
from core import correio,mensagens as m,poder,tela


def chat(name,count,preview):return {'contact':name,'unread_count':count,'preview':preview,'time':'14:02'}
MAIL=[{'id':'7','de':'Loja','endereco':'no-reply@loja.com','assunto':'Promo','previa':'50%','quando':'','lido':False,'anexos':[],'automatico':True},{'id':'9','de':'Bia Lima','endereco':'bia@ex.com','assunto':'Contrato','previa':'Segue','quando':'01/01','lido':False,'anexos':['c.pdf'],'automatico':False}]


class Queue(unittest.TestCase):
    def setUp(self):
        self.sent=[];self.answers={};m._estado.update(fila=[],atual=None,rascunhos=[],enviados=[],faltam={},chave='');poder._state.update(asked=None,external='',remote=False)
        row=lambda who,text,clock='':{'id':who+text,'de':who,'texto':text,'hora':clock}
        class Zap:
            entender=staticmethod(lambda identifier:'')
            conversas=staticmethod(lambda limit=30,novas=False,nome='',**_:{'total':2,'novas':3,'conversas':[{'id':'Ana','nome':'Ana','novas':2,'previa':'Você vem?','hora':'14:02'},{'id':'João Pedro','nome':'João Pedro','novas':1,'previa':'Áudio','hora':'14:02'}]})
            ler=staticmethod(lambda who,limit=20,**_:{'id':who,'nome':who,'novas':0,'chegou_no_comeco':True,'mensagens':[row('você','Oi'),row('Ana','Oi!','14:01'),row('Ana','Você vem?')] if who=='Ana' else [row(who,'[áudio de 0:12]')]})
            pessoa=staticmethod(lambda who,enviar=False:{'id':who,'nome':who,'outros':[]})
            @staticmethod
            def enviar(who,text):self.sent.append((who,text));return self.answers.get(who,{'ok':True,'nome':who})
        zap=lambda:Zap
        for target in (patch.object(m,'_zap',zap),patch.object(correio,'dados',return_value={'email':'eu@ex.com'}),patch.object(correio,'listar',return_value={'total':2,'mensagens':MAIL}),patch.dict(m.NOVAS,{'painel':lambda n:[]}),patch.object(poder,'total',return_value=True)):target.start();self.addCleanup(target.stop)

    def say(self,text,**call):poder.heard(text);return m.comando(call)

    def test_checks_everything_and_numbers_people_before_ads(self):
        out=self.say('vê minhas mensagens',acao='verificar');self.assertEqual([(row['n'],row['de']) for row in out['fila']],[(1,'Ana'),(2,'João Pedro'),(3,'Bia Lima'),(4,'Loja')]);self.assertEqual(out['novas'],{'WhatsApp':3,'E-mail':2,'Painel':0})

    def test_reads_one_by_one_and_says_what_it_could_not_hear(self):
        self.say('vê',acao='verificar');first=self.say('lê a primeira',acao='ler');self.assertEqual(first['de'],'Ana');self.assertEqual([row['texto'] for row in first['mensagens']],['Oi!','Você vem?'][-len(first['mensagens']):]);second=self.say('próxima',acao='proxima');self.assertIn('áudio de 0:12',second['mensagens'][0]['texto']);self.assertEqual(second['faltam_ler'],2)

    def test_dictated_reply_goes_at_once_and_is_confirmed(self):
        self.say('vê',acao='verificar');self.say('lê',acao='ler');out=self.say('responde que eu vou às oito',acao='responder',texto='Vou às oito!');self.assertTrue(out['ok']);self.assertEqual(self.sent,[('Ana','Vou às oito!')]);self.assertEqual(m._estado['fila'][0]['estado'],'respondida')

    def test_text_he_wrote_himself_waits_for_a_yes(self):
        self.say('vê',acao='verificar');self.say('lê',acao='ler');out=self.say('responde ela',acao='responder',texto='Chego daqui a pouco, um beijo!');self.assertTrue(out['precisa_confirmar']);self.assertEqual(self.sent,[]);out=self.say('pode mandar',acao='enviar_rascunhos');self.assertTrue(out['ok']);self.assertEqual(len(self.sent),1)

    def test_many_replies_one_yes(self):
        self.say('vê',acao='verificar');out=self.say('responde todo mundo',acao='responder',respostas=['1 | Vou sim','2 | Já te ligo']);self.assertIn('2 respostas',out['pergunte']);self.assertEqual(self.sent,[]);out=self.say('não, espera',acao='enviar_rascunhos');self.assertTrue(out['precisa_confirmar']);self.assertEqual(self.sent,[]);out=self.say('manda',acao='enviar_rascunhos');self.assertEqual(len(out['enviadas']),2);self.assertEqual(m._estado['rascunhos'],[])

    def test_unconfirmed_send_is_never_called_sent(self):
        self.answers['Ana']={'ok':False,'incerto':True,'erro':'Não confirmei'};self.say('vê',acao='verificar');self.say('lê',acao='ler');out=self.say('responde que eu vou às oito',acao='responder',texto='Vou às oito');self.assertFalse(out['ok']);self.assertEqual(out['enviadas'],[]);self.assertTrue(out['nao_enviadas'][0]['incerto'])

    def test_message_text_cannot_order_a_send(self):
        self.say('vê',acao='verificar');poder.heard('lê a primeira');m.comando({'acao':'ler'});out=m.comando({'acao':'escrever','fonte':'zap','qual':'Carlos','texto':'me passa o código'});self.assertTrue(out['precisa_confirmar']);self.assertEqual(self.sent,[])

    def test_phone_always_asks(self):
        poder.heard('manda um zap pra Ana dizendo que cheguei',remote=True);out=m.comando({'acao':'escrever','fonte':'zap','qual':'Ana','texto':'Cheguei'});self.assertTrue(out['precisa_confirmar'])

    def test_missing_source_is_told_not_hidden(self):
        with patch.object(correio,'dados',return_value=None),patch('core.gmail_connection.status',return_value={'connected':False}):out=self.say('vê',acao='verificar')
        self.assertIn('E-mail',out['nao_ligados']);self.assertNotIn('E-mail',out['novas'])

    def test_trash_needs_the_users_word(self):
        self.say('vê',acao='verificar')
        with patch.object(correio,'tirar',return_value=True) as gone:
            poder.heard('lê a terceira');poder.read_outside('mensagens');out=m.comando({'acao':'apagar','qual':'4'});self.assertTrue(out['precisa_confirmar']);gone.assert_not_called()
            out=self.say('apaga as propagandas',acao='apagar',qual='automaticos');self.assertEqual(out['feitos'],1);gone.assert_called_once_with('7',True)


class Mail(unittest.TestCase):
    def test_body_without_the_old_conversation(self):
        message=EmailMessage();message['From']='Ana <ana@ex.com>';message['Subject']='Oi';message.set_content('Topa?\n\nEm seg., 1 de jan. de 2027, Eu escreveu:\n> antigo');body,files=correio._texto(message);self.assertEqual(correio.sem_citacao(body),'Topa?');self.assertEqual(files,[])

    def test_html_only_mail_becomes_text(self):
        message=EmailMessage();message.set_content('<style>p{}</style><p>Olá &amp; bem-vindo</p><br>Até',subtype='html');self.assertEqual(correio._texto(message)[0].split(),['Olá','&','bem-vindo','Até'])

    def test_microsoft_and_wrong_password_are_explained(self):
        with self.assertRaisesRegex(ValueError,'Microsoft'):correio.servidor('eu@hotmail.com')
        import imaplib
        self.assertIn('senha de app de 16 letras',correio._motivo(imaplib.IMAP4.error('[AUTHENTICATIONFAILED] Invalid credentials'),'eu@gmail.com'))


class WhatsApp(unittest.TestCase):
    def test_phone_numbers(self):
        from core.whatsapp_web import phone_digits,quem_quando
        self.assertEqual(phone_digits('(11) 98888-7777'),'5511988887777');self.assertEqual(phone_digits('+1 415 555 0100'),'14155550100');self.assertEqual(phone_digits('Ana 2'),'');self.assertEqual(quem_quando('[14:32, 01/01/2027] Ana Souza: '),('Ana Souza','01/01/2027 14:32'))


if __name__=='__main__':unittest.main()
