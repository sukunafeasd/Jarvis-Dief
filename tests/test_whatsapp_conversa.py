"""Conversa do WhatsApp lida por inteiro: autor, hora, midia, historico e numero de telefone."""
import unittest
from core.whatsapp_web import open_verified_chat,read_chat_on_page,send_on_page

PAGE='''<div id="side"><input type="search" aria-label="Pesquisar conversas"></div><div id="pane-side"><div role="row"><span title="Família" onclick="abrir()">Família</span></div></div>
<div id="main"><header><span title="Outro">Outro</span></header><div id="rola" style="height:220px;overflow:auto"></div><footer><div role="textbox" contenteditable="true"></div><button aria-label="Enviar" onclick="envia()">Enviar</button></footer></div>
<script>let velhas=[...Array(30).keys()].map(i=>['false_f_'+i,'Ana','Antiga '+i]);const rola=document.querySelector('#rola');
function linha([id,quem,texto,extra]){const d=document.createElement('div');d.setAttribute('data-id',id);d.style.minHeight='60px';d.innerHTML=(texto?`<div data-pre-plain-text="[14:0${id.length%10}, 01/01/2027] ${quem}: "><span class="selectable-text">${texto}</span></div>`:'')+(extra||'');return d;}
function abrir(){document.querySelector('#main header span').setAttribute('title','Família');rola.replaceChildren(...velhas.splice(-6).map(linha),linha(['false_f_a','Beto','','<span data-icon="audio-play"></span><span aria-label="Mensagem de voz">0:17</span>']),linha(['false_f_b','Ana','','<img src="data:," style="width:200px;height:90px">']),linha(['true_f_c','Eu','Já vi!']));rola.scrollTop=9999;}
rola.addEventListener('scroll',()=>{if(rola.scrollTop<5&&velhas.length){const mais=velhas.splice(-10).map(linha);rola.prepend(...mais);}});
function envia(){const e=document.querySelector('footer [contenteditable]');rola.append(linha(['true_f_z','Eu',e.textContent]));e.textContent='';}</script>'''


class Conversation(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        from playwright.async_api import async_playwright
        self.pw=await async_playwright().start();self.browser=await self.pw.chromium.launch(headless=True);self.page=await self.browser.new_page();await self.page.set_content(PAGE)

    async def asyncTearDown(self):await self.browser.close();await self.pw.stop()

    async def test_author_time_and_kind_of_media(self):
        out=await read_chat_on_page(self.page,'Família',4);self.assertTrue(out['ok'],out);last=out['messages']
        self.assertEqual([row.get('kind') for row in last],[None,'áudio','foto',None]);self.assertEqual(last[1]['duration'],'0:17');self.assertTrue(last[1]['media_without_text']);self.assertEqual(last[0]['author'],'Ana');self.assertRegex(last[0]['sent_at'],r'^01/01/2027 14:0\d$');self.assertEqual(last[3]['direction'],'outgoing')

    async def test_scrolls_back_until_it_has_what_was_asked(self):
        out=await read_chat_on_page(self.page,'Família',28);texts=[row['text'] for row in out['messages'] if row['text'].startswith('Antiga')];self.assertGreaterEqual(len(out['messages']),25);self.assertEqual(texts,sorted(texts,key=lambda text:int(text.split()[1])));self.assertEqual(len(texts),len(set(texts)))

    async def test_reply_is_only_sent_when_it_shows_up(self):
        self.assertTrue((await send_on_page(self.page,'Família','Chego às oito!'))['ok']);await self.page.evaluate('window.envia=()=>{}');out=await send_on_page(self.page,'Família','Essa não foi');self.assertFalse(out['ok']);self.assertFalse(out['uncertain']);self.assertEqual((await self.page.locator('footer [contenteditable]').inner_text()).strip(),'')

    async def test_a_number_outside_the_contacts(self):
        async def serve(route):
            good='5511988887777' in route.request.url;await route.fulfill(content_type='text/html; charset=utf-8',body='<link rel="icon" href="data:,"><div id="main"><header><span title="+55 11 98888-7777">+55 11 98888-7777</span></header><footer></footer></div>' if good else '<link rel="icon" href="data:,"><div role="dialog">O número de telefone é inválido</div>')
        await self.page.route('https://web.whatsapp.com/**',serve);self.assertEqual((await open_verified_chat(self.page,'(11) 98888-7777'))['recipient'],'+55 11 98888-7777');bad=await open_verified_chat(self.page,'(11) 90000-0000');self.assertFalse(bad['ok']);self.assertIn('não tem WhatsApp',bad['error'])


# Desenho novo: sem rodape, sem prefixo true_, editor que so aceita digitacao, nomes em ingles.
NOVA='''<div id="side"><div role="search"><div role="textbox" contenteditable="true" aria-label="Search input textbox"></div></div></div><div id="pane-side"><div role="row"><span title="Ana" onclick="abrir()">Ana</span></div></div>
<div id="main"><header><div role="heading">Outra</div></header><div id="rola" style="height:300px;overflow:auto"></div><div class="pe" style="display:flex"><div id="campo" role="textbox" aria-placeholder="Type a message" contenteditable="true" style="width:400px;min-height:30px"><p><br></p></div><div role="button" id="botao" style="width:40px;height:30px"><span data-icon="wds-ic-send-filled">.</span></div></div></div>
<script>const campo=document.querySelector('#campo'),rola=document.querySelector('#rola');let texto='',n=0;window.ENTER=true;window.GRUPO=false;
function abrir(){document.querySelector('#main [role=heading]').textContent='Ana';rola.innerHTML='<div data-id="3EB0AA"><div class="message-in"><span class="selectable-text">Você vem?</span></div></div>';if(window.GRUPO)document.querySelector('.pe').remove();}
// Como um editor de verdade: troca direta do HTML e desfeita; so o teclado vale.
campo.addEventListener('beforeinput',e=>{if(e.inputType==='insertReplacementText'||window.SO_TECLADO&&!window.tecla&&e.inputType==='insertText'&&(e.data||'').length>1)e.preventDefault();});
function manda(){const t=campo.innerText.trim();if(!t||window.PRESO)return;campo.innerHTML='<p><br></p>';const d=document.createElement('div');d.setAttribute('data-id','3EB0'+(++n));d.innerHTML='<div class="message-out"><span class="selectable-text"></span><span data-icon="msg-check"></span></div>';d.querySelector('.selectable-text').textContent=t;if(!window.LENTA)rola.append(d);}
campo.addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();if(window.ENTER)manda();}});document.querySelector('#botao').onclick=manda;</script>'''


class NewLayout(unittest.IsolatedAsyncioTestCase):
    """O site muda sem aviso; responder precisa continuar funcionando."""
    async def asyncSetUp(self):
        from playwright.async_api import async_playwright
        from core import whatsapp_web
        whatsapp_web._tentativas.clear();whatsapp_web._aberta.clear();self.pw=await async_playwright().start();self.browser=await self.pw.chromium.launch(headless=True);self.page=await self.browser.new_page();await self.page.set_content(NOVA)
    async def asyncTearDown(self):await self.browser.close();await self.pw.stop()

    async def saiu(self):return await self.page.locator('.message-out .selectable-text').all_inner_texts()

    async def test_reads_direction_and_replies_without_footer_or_prefix(self):
        out=await read_chat_on_page(self.page,'Ana',3);self.assertEqual([row['direction'] for row in out['messages']],['incoming']);out=await send_on_page(self.page,'Ana','Vou sim, chego às 8!');self.assertEqual((out['ok'],out['stage']),(True,'confirmed'),out);self.assertEqual(await self.saiu(),['Vou sim, chego às 8!'])

    async def test_editor_that_only_accepts_typing(self):
        await self.page.evaluate('window.SO_TECLADO=true');out=await send_on_page(self.page,'Ana','Letra por letra');self.assertTrue(out['ok'],out);self.assertEqual(await self.saiu(),['Letra por letra'])

    async def test_enter_turned_off_goes_by_the_button(self):
        await self.page.evaluate('window.ENTER=false');out=await send_on_page(self.page,'Ana','Pelo botão');self.assertTrue(out['ok'],out);self.assertEqual(await self.saiu(),['Pelo botão'])

    async def test_failure_leaves_no_draft_and_the_next_try_works(self):
        await self.page.evaluate('window.PRESO=true');out=await send_on_page(self.page,'Ana','Primeira');self.assertFalse(out['ok']);self.assertEqual((await self.page.locator('#campo').inner_text()).strip(),'');await self.page.evaluate('window.PRESO=false');self.assertTrue((await send_on_page(self.page,'Ana','Segunda'))['ok']);self.assertEqual(await self.saiu(),['Segunda'])

    async def test_the_persons_draft_comes_back(self):
        await self.page.evaluate("abrir();document.querySelector('#campo').innerHTML='<p>meu rascunho</p>'");out=await send_on_page(self.page,'Ana','Oi');self.assertTrue(out['ok'],out);self.assertEqual(await self.saiu(),['Oi']);self.assertEqual((await self.page.locator('#campo').inner_text()).strip(),'meu rascunho')

    async def test_accepted_but_not_read_back_is_told_apart(self):
        await self.page.evaluate('window.LENTA=true');out=await send_on_page(self.page,'Ana','Lenta');self.assertEqual((out['ok'],out['stage']),(True,'accepted'))

    async def test_search_results_that_repeat_the_chat(self):
        await self.page.evaluate('''()=>{const p=document.querySelector('#pane-side'),linha=(t,n)=>`<div role="row" style="height:30px"><span title="${t}" onclick="window.clicou=${n};abrir()">${t}</span></div>`;p.innerHTML='<div>Conversas</div>'+linha('Ana',1)+'<div>Mensagens</div>'+linha('Ana',2)+linha('Ana',3);}''')
        out=await send_on_page(self.page,'Ana','Oi');self.assertTrue(out['ok'],out);self.assertEqual(await self.page.evaluate('window.clicou'),1)

    async def test_replying_after_reading_does_not_search_again(self):
        await read_chat_on_page(self.page,'Ana',3);await self.page.evaluate("document.querySelector('#pane-side').innerHTML=''");out=await send_on_page(self.page,'Ana','Direto');self.assertTrue(out['ok'],out)

    async def test_group_where_only_admins_write(self):
        from unittest.mock import patch
        from core import whatsapp_web
        await self.page.evaluate('window.GRUPO=true');real=whatsapp_web.composer
        with patch.object(whatsapp_web,'composer',lambda page:real(page,.6)):out=await send_on_page(self.page,'Ana','Oi')
        self.assertFalse(out['ok']);self.assertIn('só administradores',out['error'])


if __name__=='__main__':unittest.main()
