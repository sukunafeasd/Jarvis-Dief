"""WhatsApp por dados: varias mensagens, todas as conversas, busca antiga e envio confirmado."""
import http.server
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch
from core import mensagens as m,poder,whatsapp_web as w,zap

# A mesma forma que a biblioteca real entrega, com uma conta de mentira dentro.
FALSO=r'''window.__envios=[];(()=>{const agora=Math.floor(Date.now()/1000),id=s=>({_serialized:s,toString(){return s}}),chats=[],msgs=new Map();
const conversa=(s,nome,nao,arquivada)=>{const c={id:id(s),name:nome,formattedTitle:nome,unreadCount:nao,t:agora-chats.length*60,archive:!!arquivada,mute:{isMuted:false},hasUnread:nao>0,banco:[],msgs:{_l:[],getModelsArray(){return this._l}}};chats.push(c);return c;};
let n=0;const poe=(c,minha,texto,x={},velha=false)=>{n++;const k={_serialized:(minha?'true_':'false_')+c.id._serialized+'_'+n,fromMe:minha,remote:c.id,...(x.de?{participant:id(x.de)}:{})};const o={id:k,type:'chat',body:texto,t:agora-9000+n,ack:minha?3:undefined,from:id(x.de||c.id._serialized),author:x.de?id(x.de):undefined,...x};msgs.set(k._serialized,o);c.banco.push(o);if(!velha)c.msgs._l.push(o);return o;};
const ana=conversa('551199@c.us','Ana Souza',5),joao=conversa('551198@c.us','João Pedro',1),fam=conversa('1203@g.us','Família',2),and=conversa('551197@c.us','Anderson',0),bia=conversa('551196@c.us','Bia antiga',0,true);conversa('status@broadcast','Status',9);conversa('77@newsletter','Canal',9);
for(let i=0;i<180;i++)poe(ana,i%2===0,i===12?'lembra da PRAIA de Ipanema?':'conversa '+i,{},true);['oi!','tá aí?','preciso de você','é urgente','me liga'].forEach(t=>poe(ana,false,t));
poe(joao,true,'blz');poe(joao,false,'',{type:'ptt',duration:17});poe(fam,false,'bora domingo?',{de:'551197@c.us'});poe(fam,false,'/9j/4AAQ',{type:'image',caption:'olha o bolo',de:'551196@c.us'});poe(fam,false,'',{type:'gp2'});poe(and,false,'valeu');poe(bia,false,'feliz ano novo');
const contatos=[...chats.map(c=>({id:c.id,name:c.name})),{id:id('551190@c.us'),name:'Carlos Oficina'}];
window.WPP={isReady:true,isFullReady:true,on(e,f){window.__avisa=f},loader:{},conn:{isAuthenticated:()=>!window.__fora,isMainReady:()=>!window.__fora,getAuthCode:async()=>({fullCode:'2@codigo'})},
 contact:{queryExists:async s=>s.startsWith('5511')?{wid:id(s)}:null},
 chat:{list:async()=>{if(sessionStorage.cai){sessionStorage.removeItem('cai');location.reload();return new Promise(()=>{});}return [...chats];},get:s=>chats.find(c=>c.id._serialized===String(s)),find:async s=>{const v=chats.find(c=>c.id._serialized===String(s));if(v)return v;const k=contatos.find(c=>c.id._serialized===String(s));if(!k)throw new Error('Chat not found');return conversa(String(s),k.name,0);},
  getMessages:async(s,o)=>{const c=chats.find(c=>c.id._serialized===String(s));let l=c.banco;if(o.id){const i=l.findIndex(m=>m.id._serialized===o.id);l=l.slice(0,i);}return l.slice(-Math.min(o.count,80));},markIsRead:async s=>{chats.find(c=>c.id._serialized===String(s)).unreadCount=0;},
  sendTextMessage:async(s,t)=>{if(t.includes('QUEDA')&&!sessionStorage.queda){sessionStorage.queda=1;location.reload();return new Promise(()=>{});}if(t.includes('ERRO'))throw new Error('falhou');const c=chats.find(c=>c.id._serialized===String(s)),o=poe(c,true,t,{ack:t.includes('RELOGIO')?0:1});window.__envios.push([String(s),t]);return {id:o.id,ack:o.ack};}},
 whatsapp:{functions:{msgFindSearch:async p=>({messages:[...msgs.values()].filter(m=>(m.body||'').toLowerCase().includes(p.searchTerm.toLowerCase())&&(!p.remote||m.id.remote._serialized===p.remote._serialized)),eof:true})},MsgStore:{get:s=>msgs.get(String(s))},ContactStore:{get:s=>contatos.find(c=>c.id._serialized===String(s)),getModelsArray:()=>contatos}}};
window.require=k=>{if(k!=='WAWebChatLoadMessages')throw new Error(k);return {loadEarlierMsgs:async c=>{const a=c.msgs._l[0],i=c.banco.indexOf(a),l=c.banco.slice(Math.max(0,i-50),i);c.msgs._l.unshift(...l);return l;}}};
window.__chega=(s,t)=>{const c=chats.find(c=>c.id._serialized===s);c.unreadCount++;window.__avisa(poe(c,false,t));};})();'''


class Pagina(http.server.BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def do_GET(self):self.send_response(200);self.send_header('Content-Type','text/html');self.end_headers();self.wfile.write(b'<title>WhatsApp</title><canvas width=9 height=9></canvas>')


class Inside(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory();root=Path(cls.temp.name);web=root/'web';web.mkdir();(web/'wa.js').write_text(FALSO,encoding='utf-8');(web/'zap.js').write_text((Path(w.__file__).parent/'web/zap.js').read_text(encoding='utf-8'),encoding='utf-8')
        cls.server=http.server.ThreadingHTTPServer(('127.0.0.1',0),Pagina);threading.Thread(target=cls.server.serve_forever,daemon=True).start();(root/'perfil').mkdir()
        cls.via=w.WhatsAppWeb();cls.patches=[patch.object(w,'WEB',web),patch.object(w,'PROFILE',root/'perfil'),patch.object(w,'ensure_profile_location',lambda:None),patch.object(w,'ENDERECO',f'http://127.0.0.1:{cls.server.server_port}/'),patch.object(zap,'transport',cls.via),patch.object(w,'transport',cls.via),patch('memory.config_manager.get_plugin_enabled',return_value=True),patch.object(zap,'entender',lambda identifier,via=None:'chego às oito')]
        for item in cls.patches:item.start()
    @classmethod
    def tearDownClass(cls):
        try:cls.via.fechar()
        finally:
            for item in cls.patches:item.stop()
            cls.server.shutdown();cls.temp.cleanup()

    def setUp(self):m._estado.update(fila=[],atual=None,rascunhos=[],enviados=[],faltam={},chave='');poder._state.update(asked=None,external='',remote=False)
    def say(self,text,**call):poder.heard(text);return m.comando(call)
    def js(self,code):
        import asyncio
        return asyncio.run_coroutine_threadsafe(self.via.page.evaluate(code),self.via.loop).result(10)

    def test_1_every_new_message_of_a_conversation_is_read(self):
        out=self.say('vê meu zap',acao='verificar',fonte='zap');self.assertEqual([(row['de'],row.get('novas',1)) for row in out['fila']],[('Ana Souza',5),('João Pedro',1),('Família',2)])
        read=self.say('lê a da Ana',acao='ler',qual='Ana');self.assertEqual([row['texto'] for row in read['mensagens']][-5:],['oi!','tá aí?','preciso de você','é urgente','me liga']);self.assertTrue(read['marcada_como_lida'])

    def test_2_all_conversations_at_once(self):
        self.js("()=>{for(const c of ['551198@c.us','1203@g.us'])WPP.chat.get(c).unreadCount=2;}")
        out=self.say('lê tudo',acao='ler',qual='todas',fonte='zap');names=[row['de'] for row in out['conversas']];self.assertIn('João Pedro',names);self.assertIn('Família',names);self.assertNotIn('faltam_ler',out)
        text=str(out);self.assertIn('chego às oito',text);self.assertIn('olha o bolo',text);self.assertNotIn('/9j/',text)

    def test_3_two_hundred_messages_and_further_back(self):
        out=self.say('lê as últimas 150 da Ana',acao='ler',fonte='zap',qual='Ana',quantidade=150);self.assertGreaterEqual(len(out['mensagens']),140);self.assertIn('me liga',out['mensagens'][-1]['texto'])
        self.say('lê as últimas 20',acao='ler',fonte='zap',qual='Ana',quantidade=20);older=self.say('mais pra trás',acao='mais_antigas',quantidade=30);self.assertEqual(len(older['mensagens']),30);self.assertNotIn('me liga',str(older));again=self.say('mais',acao='mais_antigas',quantidade=30);self.assertNotEqual(older['mensagens'][0],again['mensagens'][0])

    def test_4_finds_an_old_word_anywhere(self):
        out=self.say('o que a Ana falou da praia',acao='procurar',fonte='zap',texto='praia');self.assertEqual(out['mensagens'][0]['conversa'],'Ana Souza');self.assertIn('Ipanema',out['mensagens'][0]['texto'])

    def test_5_lists_every_conversation_even_archived(self):
        out=self.say('quais conversas eu tenho',acao='conversas',fonte='zap');names=[row['de'] for row in out['fila']];self.assertIn('Bia antiga',names);self.assertIn('Anderson',names);self.assertNotIn('Status',names);self.assertNotIn('Canal',names)

    def test_6_answers_and_only_then_says_sent(self):
        out=self.say('responde a Ana que eu já ligo',acao='responder',fonte='zap',qual='Ana',texto='Já te ligo');self.assertTrue(out['ok'],out);self.assertEqual(self.js('()=>__envios.pop()'),['551199@c.us','Já te ligo'])
        out=self.say('manda pro Carlos que cheguei',acao='escrever',qual='Carlos',texto='Cheguei');self.assertTrue(out['ok'],out);self.assertEqual(self.js('()=>__envios.pop()'),['551190@c.us','Cheguei'])

    def test_7_clock_icon_is_not_called_sent_nor_repeated(self):
        before=self.js('()=>__envios.length');out=self.say('manda RELOGIO pra Ana',acao='escrever',fonte='zap',qual='Ana',texto='RELOGIO');self.assertFalse(out['ok']);self.assertIn('Não tenho certeza',out['error']);self.assertEqual(self.js('()=>__envios.length'),before+1)

    def test_8_two_people_become_a_question(self):
        out=self.say('manda oi pro An',acao='escrever',fonte='zap',qual='An',texto='oi');self.assertIn('Qual delas',out['error'])
        out=self.say('lê o zap da Anna Sousa',acao='ler',fonte='zap',qual='Anna Sousa');self.assertIn('Ana Souza',out['error'])

    def test_9_new_message_arrives_by_itself(self):
        zap.novidades();self.js("()=>__chega('551197@c.us','cheguei aí')");news=zap.novidades();self.assertEqual((news[0]['nome'],news[0]['texto']),('Anderson','cheguei aí'));self.assertEqual(zap.novidades(),[])


    def test_y_page_that_falls_while_reading_comes_back_alone(self):
        self.js("()=>{sessionStorage.cai=1}");out=self.say('vê meu zap',acao='verificar',fonte='zap');self.assertEqual(out['novas'],{'WhatsApp':8},out)

    def test_z_send_cut_in_the_middle_is_checked_and_goes_once(self):
        out=self.say('manda QUEDA pra Ana',acao='escrever',fonte='zap',qual='Ana',texto='QUEDA de luz');self.assertTrue(out['ok'],out);self.assertEqual(self.js('()=>__envios.map(e=>e[1])'),['QUEDA de luz'])

    def test_zz_lost_answer_does_not_send_twice(self):
        """A mensagem saiu, mas a resposta se perdeu: ele confere na conversa em vez de repetir."""
        real=self.via.dentro;calls=[]
        def lost(name,*args,**kw):
            out=real(name,*args,**kw);calls.append(name)
            if name=='enviar':raise ValueError('O WhatsApp demorou demais para responder.')
            return out
        with patch.object(self.via,'dentro',lost):out=zap.enviar('Ana','já estou indo')
        self.assertTrue(out['ok'],out);self.assertEqual(calls.count('enviar'),1)


if __name__=='__main__':unittest.main()
