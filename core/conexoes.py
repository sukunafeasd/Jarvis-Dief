"""Todas as conexoes do Jarvis em um lugar: o que existe, como ligar, testar e desligar.

Cada uma usa o caminho mais curto que o servico permite: uma janela de login que se fecha
sozinha, uma chave percebida na area de transferencia, um QR, a rede de casa ou nada, quando
o programa ja esta neste computador. So fica ligada depois de responder de verdade. Os dados
secretos vao cifrados para o cofre; aqui ficam so nome da conta, hora e estado.
"""
import json
import re
import threading
import time
from core import integration_tokens as cofre
from core import local_data
from core.poder import plain

ARQUIVO='conexoes.json'
CATEGORIAS=('Comece por aqui','Conversas','Redes sociais','Agenda e tarefas','Trabalho','Música e vídeo','Compras','Casa','Inteligência','Neste computador','Ferramentas do Jarvis')
# Plugins antigos que faziam o mesmo que uma conexao daqui: so a conexao aparece.
REPETIDOS={'gmail_control':'google','gmail_compose':'google','google_calendar':'google','google_drive':'google','notion_service':'notion','github_mcp':'github','home_automation':'home_assistant','whatsapp_web':'whatsapp','outlook_service':'outlook_web','spotify_control':'spotify_web','structured_browser':'google','skill_library':''}
# Como liga: janela (login no site), chave (colar), senha (de app), qr, rede (casa), link (varios), auto (ja esta aqui)
CATALOGO={}


def _c(identifier,nome,categoria,jeito,para,icone,cor,**extra):CATALOGO[identifier]={'id':identifier,'nome':nome,'categoria':categoria,'jeito':jeito,'para':para,'icone':icone,'cor':cor,**extra}


_c('google','Google','Comece por aqui','janela','Gmail, Agenda e Drive de uma vez. Lê, responde, marca e baixa.','google','#4d9bff',falas=('gmail','agenda do google','google agenda','drive','google drive','youtube'))
_c('whatsapp','WhatsApp','Comece por aqui','qr','Lê todas as conversas, acha mensagem antiga, ouve áudio e responde.','whatsapp','#25e879',falas=('zap','whats'),passos=('No celular, abra o WhatsApp, menu, Aparelhos conectados.','Toque em Conectar um aparelho e leia o código da janela.'))
_c('email','E-mail','Conversas','senha','Gmail, Yahoo, iCloud, UOL e outros, com senha de app. Não depende de janela nenhuma.','mail','#ff8a8a',falas=('correio','yahoo','uol'),campos=(('email','Endereço','voce@gmail.com',False),('senha','Senha de app','16 letras, não é a sua senha normal',True)),link='https://myaccount.google.com/apppasswords?continue=jarvis',passos=('Abra a página de senhas de app do Google.','Crie uma com o nome Jarvis e copie. Eu pego sozinho.'),padrao=r'(?:[a-z]{4}\s?){4}')
_c('telegram','Jarvis no Telegram','Comece por aqui','chave','Fale com o Jarvis de qualquer lugar: ele responde, olha o computador e manda arquivos.','telegram','#35aee2',falas=('telegram bot','bot do telegram','telegram'),campos=(('token','Código do robô','123456789:AA…',True),),link='https://t.me/BotFather',passos=('Abra o BotFather, mande /newbot e escolha um nome.','Copie o código que ele enviar. Eu pego sozinho.','Leia o QR com o celular e toque em Iniciar.'),padrao=r'\d{8,12}:[A-Za-z0-9_-]{35}')
_c('discord_web','Discord','Conversas','janela','Lê suas conversas inteiras, procura e responde.','discord','#7c89ff',falas=('discord',))
_c('telegram_web','Telegram','Conversas','janela','Lê suas conversas inteiras, procura e responde.','telegram','#35aee2',falas=('telegram web','conversas do telegram'))
_c('outlook_web','Outlook e Hotmail','Conversas','janela','Abre e lê sua caixa da Microsoft.','microsoftoutlook','#3aa0ff',falas=('outlook','hotmail'))
_c('instagram','Instagram','Redes sociais','janela','Lê e responde o direct, vê notificações e perfis.','instagram','#ff6aa2',falas=('insta','direct'))
_c('facebook','Facebook e Messenger','Redes sociais','janela','Lê e responde o Messenger, grupos e Marketplace.','facebook','#5b9dff',falas=('face','messenger','marketplace'))
_c('x','X (Twitter)','Redes sociais','janela','Lê e responde mensagens, linha do tempo e publicações.','xtwitter','#f1f5f9',falas=('twitter',))
_c('linkedin','LinkedIn','Redes sociais','janela','Lê e responde mensagens, vagas e contatos.','linkedin','#4aa3ff')
_c('tiktok','TikTok','Redes sociais','janela','Lê e responde mensagens, vídeos e perfis.','tiktok','#7af3f0')
_c('reddit','Reddit','Redes sociais','janela','Seus fóruns e respostas.','reddit','#ff7a45')
_c('pinterest','Pinterest','Redes sociais','janela','Ideias e pastas salvas.','pinterest','#ff5f6d')
_c('icloud','Calendário da Apple','Agenda e tarefas','senha','Lê e marca compromissos no iCloud.','icloud','#8fc8ff',falas=('icloud','apple','calendario da apple'),campos=(('email','Conta Apple','voce@icloud.com',False),('senha','Senha de app','abcd-efgh-ijkl-mnop',True)),link='https://account.apple.com/account/manage',passos=('Abra a sua conta Apple, em Início de sessão e segurança.','Em Senhas de apps, crie uma com o nome Jarvis e copie.'),padrao=r'[a-z]{4}-[a-z]{4}-[a-z]{4}-[a-z]{4}')
_c('calendario','Outro calendário','Agenda e tarefas','link','Qualquer link .ics: escola, trabalho, time, Outlook.','calendar-days','#ffd58a',varias=True,falas=('ics','link de calendario'),campos=(('url','Link do calendário','https://… ou webcal://…',False),('nome','Nome','Faculdade',False)),passos=('No serviço do calendário, copie o endereço de assinatura (.ics).',),padrao=r'(?:https|webcal)://\S+')
_c('todoist','Todoist','Agenda e tarefas','chave','Cria, mostra e conclui suas tarefas.','todoist','#ff6b5e',campos=(('token','Chave','40 letras e números',True),),link='https://app.todoist.com/app/settings/integrations/developer',passos=('Abra a página de desenvolvedor do Todoist.','Toque em Copiar chave de API. Eu pego sozinho.'),padrao=r'(?<![0-9a-f])[0-9a-f]{40}(?![0-9a-f])')
_c('notion','Notion','Trabalho','chave','Procura, lê, cria e completa páginas.','notion','#f4f8ff',campos=(('token','Chave','ntn_…',True),),link='https://www.notion.so/profile/integrations/form/new-integration',passos=('Crie uma integração com o nome Jarvis e copie a chave. Eu pego sozinho.','Nas páginas que ele pode ver: menu ···, Conexões, Jarvis.'),padrao=r'(?:ntn|secret)_[A-Za-z0-9]{40,60}')
_c('github','GitHub','Trabalho','chave','Avisos, issues, pull requests e automações.','github','#f4f8ff',campos=(('token','Chave','ghp_…',True),),link='https://github.com/settings/tokens/new?description=Jarvis&scopes=repo,notifications,read:user',passos=('A página já abre preenchida. Role até o fim e toque em Generate token.','Copie a chave. Eu pego sozinho.'),padrao=r'gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{60,}')
_c('trello','Trello','Trabalho','janela','Quadros e cartões.','trello','#4aa3ff')
_c('canva','Canva','Trabalho','janela','Abre e procura seus designs.','canva','#5de2e7')
_c('gancho','Ganchos','Trabalho','link','Manda avisos para Discord, Slack, IFTTT, Make, Zapier ou n8n.','webhook','#c6a1ff',varias=True,falas=('webhook','slack','ifttt','make','zapier','n8n'),campos=(('url','Endereço do gancho','https://…',True),('nome','Nome','Canal do time',False)),passos=('No Discord: editar canal, Integrações, Webhooks, Copiar URL. Nos outros, copie o endereço do webhook.',),padrao=r'https://\S+')
_c('spotify_web','Spotify','Música e vídeo','janela','Toca o que você pedir em segundo plano: no aplicativo ou escondido, sem abrir janela.','spotify','#1ed760',falas=('spotify','musica'))
_c('netflix','Netflix','Música e vídeo','janela','Procura e abre o que assistir.','netflix','#ff4d57')
_c('twitch','Twitch','Música e vídeo','janela','Quem está ao vivo e canais seguidos.','twitch','#b18cff')
_c('mercadolivre','Mercado Livre','Compras','janela','Pedidos, entregas e busca de preço. Compra só com a sua confirmação.','mercadopago','#ffe14d',falas=('ml','meli'))
_c('amazon','Amazon','Compras','janela','Pedidos, entregas e busca de preço. Compra só com a sua confirmação.','amazon','#ffb84d')
_c('ifood','iFood','Compras','janela','Pedidos e restaurantes. Pede só com a sua confirmação.','ifood','#ff5a5f')
_c('home_assistant','Home Assistant','Casa','rede','A casa inteira: luzes, ar, cortinas, sensores e cenas.','homeassistant','#36c5ff',falas=('casa inteligente',),campos=(('url','Endereço','http://homeassistant.local:8123',False),('token','Chave de longa duração','eyJ…',True)),passos=('Eu procuro o Home Assistant na rede.','No seu perfil, em Segurança, crie um token com o nome Jarvis e copie.'),padrao=r'eyJ[\w-]{10,}\.[\w-]{20,}\.[\w-]{20,}')
_c('hue','Philips Hue','Casa','rede','Luzes e cômodos da ponte Hue.','philipshue','#ffd58a',falas=('hue','ponte hue'),passos=('Eu acho a ponte na rede.','Aperte o botão redondo dela quando eu pedir.'))
_c('aparelho','Aparelhos Wi-Fi','Casa','rede','WLED, Shelly e Tasmota: acho e ligo sem senha.','wifi','#7df0c4',varias=True,falas=('wled','shelly','tasmota','aparelhos da casa'))
_c('celular','Avisos no celular','Comece por aqui','qr','Lembretes, mensagens e tarefas prontas chegam no seu celular. Sem conta.','bell-ring','#7ee0ff',falas=('ntfy','notificacao no celular'),passos=('Instale o aplicativo ntfy no celular.','Leia o QR e toque em Inscrever.'))
_c('gemini','Gemini','Inteligência','chave','A conversa por voz. Chave gratuita do Google.','googlegemini','#a38bff',falas=('ia','chave do gemini'),campos=(('token','Chave','AIza… ou AQ.…',True),),link='https://aistudio.google.com/apikey',passos=('Abra a página de chaves do Google AI Studio.','Toque em Criar chave e copie. Eu pego sozinho.'),padrao=r'AIza[\w-]{35}|AQ\.[\w-]{40,}')
# As IAs: as gratis primeiro. O estoque delas soma, e uma cobre a outra.
for _id,_icone,_cor in (('groq','zap','#ff9a6a'),('openrouter','openrouter','#b9c4ff'),('nvidia','nvidia','#8fdc2e'),('mistral','mistralai','#ffb25e'),('zai','zdotai','#7ee0ff'),('sambanova','layers','#ff8f6a'),('cohere','orbit','#8ff0d0'),('huggingface','huggingface','#ffd24d'),('cloudflare','cloudflare','#ffa14d'),('cerebras','cpu','#ff9a6a'),('openai','openai','#8ff0d0'),('anthropic','anthropic','#f0b48f'),('deepseek','brain','#7ea6ff'),('xai','xtwitter','#e5ecf5'),('outra_ia','circle-plus','#c6a1ff')):
    from core.servicos.cerebros import PROVEDORES as _P
    _i=_P[_id];_chave_campo=('token','Chave','Cole aqui',True)
    _c(_id,_i['nome'],'Inteligência','chave',_i['gratis'] or {'cerebras':'Crédito de teste por 30 dias; pede cartão.','outra_ia':'Qualquer IA que fale o formato da OpenAI: endereço e chave.'}.get(_id,'Paga por uso, com a sua conta.'),_icone,_cor,cerebro=True,gratis=bool(_i['gratis']),
        campos=(('conta','ID da conta','32 letras e números, na página inicial do painel',False),_chave_campo) if _id=='cloudflare' else (('url','Endereço','https://…/v1',False),_chave_campo,('modelo','Modelo (se souber)','deixe vazio para eu escolher',False)) if _id=='outra_ia' else (_chave_campo,),
        link=_i['pagina'],passos=('Entre com a sua conta e abra a página de chaves.','Escolha o modelo pronto Workers AI e crie.','Copie o ID da conta na página inicial e cole aqui. A chave eu pego sozinho.') if _id=='cloudflare' else ('Copie o endereço e a chave que a IA te deu.',) if _id=='outra_ia' else ('Entre com a sua conta e crie uma chave com o nome Jarvis.','Copie a chave. Eu pego sozinho e testo.'),
        **({'padrao':r'(?<![\w-])(?:'+_i['chave']+r')(?![\w-])'} if _i['chave'] else {}))
_c('ollama','Ollama','Neste computador','auto','Modelos que rodam aqui, sem internet e sem custo.','ollama','#f4f8ff',cerebro=True)
_c('lmstudio','LM Studio','Neste computador','auto','Modelos que rodam aqui, sem internet e sem custo.','cpu','#9ad0ff',cerebro=True)
_c('obs','OBS Studio','Neste computador','auto','Grava, transmite, troca cena e salva o replay por voz.','obsstudio','#e8eefc',falas=('obs','gravar tela','live'))
_c('jogos','Jogos','Neste computador','auto','Abre o que você tem na Steam e na Epic.','steam','#8fc8ff',falas=('steam','epic'))
_c('pastas','Pastas da nuvem','Neste computador','auto','OneDrive, Google Drive, Dropbox e Obsidian deste computador.','cloud','#8fd3ff',falas=('onedrive','dropbox','obsidian'))

# O que era plugin e nao tem par entre as conexoes vive aqui, no mesmo desenho.
_c('voz_fish','Voz Fish Audio','Inteligência','plugin','A voz do Jarvis. Use a sua chave e escolha qualquer voz.','audio-lines','#7ee0ff',plugin='fish_audio',configura=True,falas=('fish','voz'))
_c('forja','Codex e Modo Forja','Inteligência','painel','Cria programas e sites com a sua conta do ChatGPT ou chave da OpenAI.','hammer','#ffb25e',falas=('codex','forja'))
_c('mcp','Servidor MCP','Trabalho','plugin','Liga ferramentas de outro programa por um endereço MCP que você aprovou.','blocks','#c6a1ff',plugin='mcp_bridge',configura=True,falas=('mcp',))
_c('iphone','Vincular ao Celular','Neste computador','atalho','Chamadas, mensagens e fotos do celular pelo aplicativo do Windows.','smartphone','#8fd3ff',abre='connect_iphone',falas=('iphone','vincular ao celular'))
_c('remoto','Acesso remoto','Neste computador','atalho','Use o Jarvis pelo navegador do celular, na mesma rede.','radio','#7df0c4',abre='_open_remote',falas=('acesso remoto',))
for _id,_nome,_para,_icone,_cor in (
    ('document_reader','Leitor de documentos','PDF, Word, Excel, slides e fotos com texto.','file-text','#8fc8ff'),('file_library','Busca nos seus arquivos','Acha pelo que está escrito dentro.','search','#9ad0ff'),
    ('office_resources','Word, Excel e imagens','Cria e converte arquivos.','file-pen','#7ea6ff'),('local_transcription','Transcrição de áudio','Gravação vira texto aqui mesmo, sem internet.','mic','#ff9ad0'),
    ('markitdown','Documento em texto','Tira o texto puro de qualquer documento.','file-type','#b9c4ff'),('deep_research','Pesquisa profunda','Junta várias fontes em um relatório.','telescope','#c6a1ff'),
    ('personal_routines','Rotinas','Repete sozinho o que você combinar.','repeat','#7df0c4'),('local_resources','Contatos, notas e projetos','Sua agenda de pessoas e anotações, neste computador.','contact','#ffd58a'),
    ('calendar_planning','Planejador de horários','Acha espaço livre e conflitos.','calendar-clock','#ffd58a'),('task_execution','Tarefas em etapas','Acompanha um plano longo até o fim.','list-checks','#8ff0d0'),
    ('qdrant_memory','Memória por semelhança','Lembra pelo sentido, não só pela palavra.','brain','#a38bff'),('planet_knowledge','Planetas e espaço','Fatos e medidas da NASA.','orbit','#8fc8ff'),
    ('context7','Documentação de código','Consulta a versão certa de cada biblioteca.','book-open','#f4f8ff'),('desktop_accessibility','Mãos no Windows','Clica e escreve dentro dos programas.','mouse-pointer-click','#4ff0a0'),
    ('desktop_resources','Área de transferência e som','O que foi copiado, volume e microfone.','clipboard','#9ad0ff'),('resource_monitor','Vigia de arquivos','Avisa quando um arquivo muda.','eye','#ffb25e'),
    ('resource_backups','Cópia de segurança','Guarda os dados do Jarvis.','archive','#8fd3ff'),('resource_diagnostics','Diagnóstico','Confere peças e dependências.','stethoscope','#ff8a8a'),('resource_updates','Versões novas','Vê se há atualização das peças.','refresh-cw','#7ee0ff'),
    ('playwright_mcp','Navegador avançado','Controle fino de páginas por MCP.','app-window','#b18cff'),('windows_mcp','Windows avançado','Controles extras do Windows por MCP.','monitor-cog','#5b9dff')):_c('p_'+_id,_nome,'Ferramentas do Jarvis','plugin',_para,_icone,_cor,plugin=_id)
_LIGADOS={'plugin','painel','atalho'}


def acrescentar(plugins):
    """Plugins que a pessoa instalou e que esta lista ainda nao conhecia."""
    known={item.get('plugin') for item in CATALOGO.values()}|set(REPETIDOS);new=[]
    for row in plugins or ():
        name=str(row.get('name') or '')
        if name and name not in known and 'p_'+name not in CATALOGO:_c('p_'+name,name.replace('_',' ').capitalize(),'Ferramentas do Jarvis','plugin',' '.join(str(row.get('description') or 'Instalado por você.').split())[:120],'blocks','#9ad0ff',plugin=name);new.append('p_'+name)
    return new


_lock=threading.RLock();_ouvintes=[];_auto={'em':0.,'achados':{}};_agindo={}


def _path():return local_data.data_file(ARQUIVO)


def _ler():
    try:value=json.loads(_path().read_text(encoding='utf-8'));return value if isinstance(value,dict) else {}
    except (OSError,ValueError):return {}


def _mexer(work):
    with _lock:
        value=_ler();before=json.dumps(value,sort_keys=True);result=work(value)
        if json.dumps(value,sort_keys=True)!=before:local_data.atomic_write(_path(),json.dumps(value,ensure_ascii=False,indent=1).encode('utf-8'))
        return result


def ao_mudar(listener):_ouvintes.append(listener)


def _avisar(identifier):
    for listener in list(_ouvintes):
        try:listener(identifier)
        except Exception as error:print('[Conexoes] aviso:',type(error).__name__)


# -- o que esta ligado ----------------------------------------------------------------
def dados(identifier):
    """Os dados secretos de uma conexao; vazio quando nao ha."""
    try:return cofre.read('cx_'+identifier)
    except Exception:return {}


def varias(kind):
    """Conexoes que podem ser muitas (ganchos, calendarios, aparelhos): nome -> dados."""
    return {name:item for name,item in dados(kind).items() if isinstance(item,dict)}


def guardar_varias(kind,name,value):
    with _lock:rows=varias(kind);name=str(name).strip()[:60] or CATALOGO[kind]['nome'];rows[name]=value;cofre.write('cx_'+kind,rows)
    marcar(kind,', '.join(rows)[:160])


def tirar_uma(kind,name):
    with _lock:rows=varias(kind);rows.pop(name,None);cofre.write('cx_'+kind,rows)
    if rows:marcar(kind,', '.join(rows)[:160])
    else:_esquecer(kind)


def marcar(identifier,conta='',partes=None):
    """`partes`: o que abriu de verdade em contas com varios servicos, como {'Gmail':True}."""
    def work(value):
        kept=partes if partes is not None else (value.get(identifier) or {}).get('partes')
        value[identifier]={'conta':str(conta)[:160],'em':round(time.time()),'ok':True,**({'partes':kept} if kept else {})}
    _mexer(work);_avisar(identifier)


def expirou(identifier,text):
    """O servico recusou: continua na lista, pedindo um clique."""
    def work(value):
        if identifier in value:value[identifier].update(ok=False,erro=str(text)[:200])
    _mexer(work);_avisar(identifier)


def _esquecer(identifier):_mexer(lambda value:value.pop(identifier,None));_avisar(identifier)


def _proprias(identifier):
    """Conexoes que ja existiam e guardam o estado em outro lugar: (ligada, conta) ou None."""
    if identifier=='email':
        from core import correio
        now=correio.status();return now['connected'],now['email']
    if identifier=='whatsapp':
        from core.whatsapp_web import PROFILE
        return bool(_ler().get('whatsapp')) or PROFILE.exists(),''
    if identifier=='gemini':
        from memory.config_manager import load_api_keys
        return bool(load_api_keys().get('gemini_api_key')),''
    return None


def achados(fresh=False):
    """O que ja esta neste computador e funciona sem conta nenhuma."""
    if not fresh and _auto['em'] and time.monotonic()-_auto['em']<120:return _auto['achados']
    from core.servicos import cerebros,obs
    out={}
    try:
        for name,item in cerebros.achar_locais().items():out[name]=', '.join(item['modelos'][:3])
    except Exception:pass
    try:
        found=obs.achar()
        if found:out['obs']='Pronto para usar' if found.get('ligado') else 'Falta ligar o controle'
    except Exception:pass
    try:
        from core import locais
        games=locais.jogos()
        if games:out['jogos']=f'{len(games)} jogos'
        folders=locais.nuvens()
        if folders:out['pastas']=', '.join(folders)
    except Exception:pass
    _auto.update(em=time.monotonic(),achados=out);return out


_prontos={}


def _pronto(name):
    """A peca esta instalada? (sim/nao, explicacao). Guardado por um minuto."""
    at,value=_prontos.get(name,(0,None))
    if value is None or time.monotonic()-at>60:
        try:
            from core.extension_suite import CATALOG,status
            from core.resource_policy import LOCAL,local_status
            if name in CATALOG:row=status(name);value=(bool(row['installed']),str(row['message']))
            elif name in LOCAL:row=local_status(name);value=(bool(row['local_available']),str(row['message']))
            else:value=(True,'')
        except Exception as error:print('[Conexoes]',name,type(error).__name__);value=(True,'')
        _prontos[name]=(time.monotonic(),value)
    return value


def _ferramenta(item):
    from memory.config_manager import get_plugin_enabled
    if item['jeito']!='plugin':return 'ligada','Abrir'
    if not get_plugin_enabled(item['plugin']):return 'desligada',''
    ready,_=_pronto(item['plugin']);return ('ligada','Pronta') if ready else ('falta','Falta instalar')


def _trancada(item):
    """O serviço está marcado como ativo, mas faltam dados locais."""
    return item['jeito']!='janela' and not dados(item['id'])


def ligada(identifier):
    item=CATALOGO.get(identifier)
    if not item:return False
    own=_proprias(identifier)
    if own is not None:return own[0]
    if item['jeito'] in _LIGADOS:return _ferramenta(item)[0]=='ligada'
    if item['jeito']=='auto':return identifier in achados()
    return bool((_ler().get(identifier) or {}).get('ok')) and not _trancada(item)


def estado(identifier,known=None):
    """Para a tela e para o modelo: estado, conta e o que fazer."""
    item=CATALOGO[identifier];known=known if known is not None else _ler();kept=known.get(identifier) or {};own=_proprias(identifier);out={'id':identifier,'nome':item['nome'],'categoria':item['categoria'],'para':item['para']}
    if identifier in _agindo:return {**out,'estado':'ligando','conta':_agindo[identifier]}
    if item['jeito'] in _LIGADOS:now,text=_ferramenta(item);return {**out,'estado':now,'conta':text}
    if item['jeito']=='auto':
        found=_auto['achados'];here=identifier in found;return {**out,'estado':'falta' if here and found[identifier].startswith('Falta') else 'ligada' if here else 'ausente','conta':found.get(identifier,'')}
    if own is not None:on,account=own;return {**out,'estado':'expirou' if on and kept.get('ok') is False else 'ligada' if on else 'desligada','conta':account or kept.get('conta',''),**({'erro':kept['erro']} if on and kept.get('ok') is False and kept.get('erro') else {})}
    if not kept:return {**out,'estado':'desligada','conta':''}
    if kept.get('ok') and _trancada(item):return {**out,'estado':'falta','conta':'Configure esta conexão neste computador.'}
    return {**out,'estado':'ligada' if kept.get('ok') else 'expirou','conta':kept.get('conta',''),**({'partes':kept['partes']} if kept.get('partes') and kept.get('ok') else {}),**({'erro':kept['erro']} if kept.get('erro') and not kept.get('ok') else {})}


def lista(tudo=False):
    """As contas e servicos; com `tudo`, tambem as ferramentas que ja moram no Jarvis."""
    known=_ler();return [estado(identifier,known) for identifier,item in CATALOGO.items() if tudo or item['jeito'] not in _LIGADOS]
def ligadas():return [row for row in lista() if row['estado'] in ('ligada','expirou')]


def achar(said):
    """'meu insta', 'agenda do google', 'luzes hue' -> id, ou None."""
    text=plain(said);words=set(text.split())
    if text in CATALOGO:return text
    for identifier,item in CATALOGO.items():
        if text==plain(item['nome']) or text in item.get('falas',()):return identifier
    options=[(len(name),identifier) for identifier,item in CATALOGO.items() for name in (plain(item['nome']),*item.get('falas',())) if set(name.split())<=words]
    if options:return max(options)[1]
    from core.parecido import melhor
    return melhor(said,{identifier:(item['nome'],*item.get('falas',())) for identifier,item in CATALOGO.items()},.78)


# -- ligar -------------------------------------------------------------------------------
def _servico(identifier):
    from importlib import import_module
    return import_module('core.servicos.'+identifier)


def _abrir(url):
    import webbrowser
    webbrowser.open(url)


def _janela(identifier,values,avisar,_parar):
    from core.navegador import SITES,navegador
    browser=navegador()
    if identifier not in SITES:raise ValueError('Esse site não está no catálogo.')
    found=browser.entrar(identifier,lambda state,text:avisar(state,text),trocar=bool((values or {}).get('trocar')))
    if not found:raise ValueError('A janela fechou antes de o login terminar. É só tentar de novo.')
    parts=found.get('partes') or {};account=found.get('conta') or ''
    if parts and not any(parts.values()):
        from core import erros
        erros.anotar('Google','; '.join(found.get('passos',()))[:240]);raise ValueError('Você entrou, mas o Google não abriu o Gmail, a Agenda nem o Drive. Confira a internet e toque em Entrar de novo.')
    if identifier=='google' and not account:
        from core import google_web
        try:account=google_web.conta()
        except ValueError:pass
    # A janela provou que abriu: fica ligada. Guardar a copia cifrada nao pode derrubar isso.
    marcar(identifier,account,parts)
    try:browser.guardar(identifier,0)
    except Exception as error:print('[Conexoes] copia da sessao:',type(error).__name__)
    return account or CATALOGO[identifier]['nome']


def _chave(identifier,values,_avisar,_parar):
    if CATALOGO[identifier].get('cerebro'):
        from core.servicos import cerebros
        data={'provedor':identifier,**{key:values[key] for key in ('token','conta','url','modelo') if values.get(key)}};account=cerebros.testar(data)
    else:data={'token':values['token']};account=_servico(identifier).testar(data)
    cofre.write('cx_'+identifier,data);marcar(identifier,account);return account


def _telegram(_id,values,avisar,parar):
    from core.servicos import telegram
    data={'token':values['token']};telegram.testar(data)
    if not telegram.parear(data,lambda link:avisar('qr',link),parar=parar):raise ValueError('O celular não abriu o robô a tempo. Leia o QR e toque em Iniciar.')
    cofre.write('cx_telegram',data);marcar('telegram','@'+data['robo']);return '@'+data['robo']


def _celular(_id,_values,avisar,_parar):
    from core.servicos import celular
    data=dados('celular') or celular.novo();cofre.write('cx_celular',data);avisar('qr',celular.link(data));marcar('celular','Leia o QR uma vez');return 'os avisos já podem chegar no celular'


def _email(_id,values,_avisar,_parar):
    from core import correio
    account=correio.conectar(values['email'],values['senha'])['email'];_mexer(lambda value:value.pop('email',None));_avisar_todos('email');return account


def _avisar_todos(identifier):_avisar(identifier)


def _icloud(_id,values,_avisar,_parar):
    from core import agendas
    data={'email':values['email'].strip(),'senha':values['senha'].strip()};account=agendas.caldav_testar(data);cofre.write('cx_icloud',data);marcar('icloud',account);return account


def _link(identifier,values,_avisar,_parar):
    data={'url':values['url'].strip(),'nome':str(values.get('nome') or '').strip()}
    if identifier=='calendario':
        from core import agendas
        name=agendas.link_testar(data)
    else:name=_servico('ganchos').testar(data)
    guardar_varias(identifier,data.pop('nome') or name,data);return name


def _hue(_id,_values,avisar,parar):
    from core import descobrir
    from core.servicos import casa
    avisar('esperando','Procurando a ponte na rede…');found=next((item for item in descobrir.procurar() if item['tipo']=='hue'),None)
    if not found:raise ValueError('Não achei uma ponte Hue nesta rede. Ela precisa estar na mesma rede do computador.')
    avisar('esperando','Achei. Aperte agora o botão redondo da ponte.');data=casa.parear_hue(found['endereco'],parar);account=casa.testar_hue(data);cofre.write('cx_hue',data);marcar('hue',account);return account


def _ha(_id,values,_avisar,_parar):
    from core.servicos import casa
    data={'url':values.get('url',''),'token':values['token']};account=casa.testar_ha(data);cofre.write('cx_home_assistant',data);marcar('home_assistant',account);return account


def _aparelho(_id,_values,avisar,_parar):
    from core.servicos import casa
    avisar('esperando','Procurando aparelhos na rede de casa…');found=casa.procurar({})
    if found['liguei']:return ', '.join(found['liguei'])
    if varias('aparelho'):return 'nenhum aparelho novo'
    raise ValueError(found.get('nota') or ('Nenhum WLED, Shelly ou Tasmota respondeu.'+(' Na rede há: '+', '.join(found['tambem_na_rede'])+'.' if found['tambem_na_rede'] else '')))


def _gemini(_id,values,_avisar,_parar):
    from core.servicos import cerebros,pedir
    from memory.config_manager import save_api_keys
    pedir('GET',cerebros.GEMINI+'/models',{'Authorization':'Bearer '+values['token']},timeout=12);save_api_keys(values['token']);_mexer(lambda value:value.pop('gemini',None));_avisar_todos('gemini');return 'chave aceita'


def _whatsapp(_id,_values,avisar,parar):
    from core.whatsapp_web import transport
    from core.whatsapp_web import SemDentro
    avisar('esperando','Buscando o código do WhatsApp…')
    try:
        # O codigo aparece aqui mesmo, sem abrir janela nenhuma, e troca sozinho quando vence.
        if transport.abrir_qr(lambda code:avisar('qr',code),parar):marcar('whatsapp','');return 'celular vinculado'
        raise ValueError('O código não foi lido a tempo. Toque em Ligar para ver outro.')
    except SemDentro as error:print('[WhatsApp] sem codigo por dentro:',str(error)[:120])
    avisar('esperando','Leia o código QR da janela com o celular.');result=transport.call('connect');until=time.monotonic()+240
    while not result.get('connected') and (result.get('ok') or result.get('needs_link')) and time.monotonic()<until and not parar():time.sleep(3);result=transport.call('status')
    if not result.get('connected'):raise ValueError(result.get('error') or 'O código não foi lido a tempo.')
    marcar('whatsapp','');return 'sessão vinculada'


def _plugin(identifier,_values,avisar,_parar):
    """Liga a ferramenta e, se faltar alguma peca, instala."""
    from memory.config_manager import save_plugin_enabled
    name=CATALOGO[identifier]['plugin'];save_plugin_enabled(name,True);_prontos.pop(name,None);ready,text=_pronto(name)
    if not ready:
        from core.extension_suite import CATALOG
        if name not in CATALOG:raise ValueError(text or 'Falta uma peça desta ferramenta.')
        from core.extension_install import install
        avisar('esperando','Instalando o que falta…');result=install(name);_prontos.pop(name,None)
        if not result.get('ok'):raise ValueError(str(result.get('message') or result.get('error') or 'Não consegui instalar.'))
    return 'pronta para usar'


def _obs(_id,_values,avisar,_parar):
    from core.servicos import obs
    found=obs.achar()
    if not found:raise ValueError('O OBS Studio não está neste computador.')
    if not found.get('ligado'):
        from core.pc import processes
        if processes("obs"):raise ValueError('Feche o OBS e toque de novo: eu ligo o controle e você abre outra vez.')
        obs.ligar_servidor();achados(True);_avisar_todos('obs');return 'controle ligado. Abra o OBS quando quiser'
    return obs.testar()


def _auto_ver(identifier,_values,_avisar,_parar):
    found=achados(True);_avisar_todos(identifier)
    if identifier not in found:raise ValueError(f"{CATALOGO[identifier]['nome']} não está aberto ou instalado neste computador.")
    return found[identifier]


def _so_na_tela(identifier,_values,_avisar,_parar):raise ValueError(f"{CATALOGO[identifier]['nome']} liga pela página Conexões: toque no cartão.")


LIGAR={'plugin':_plugin,'painel':_so_na_tela,'atalho':_so_na_tela,'janela':_janela,'chave':_chave,'link':_link,'auto':_auto_ver,'telegram':_telegram,'celular':_celular,'email':_email,'icloud':_icloud,'hue':_hue,'home_assistant':_ha,'aparelho':_aparelho,'gemini':_gemini,'whatsapp':_whatsapp,'obs':_obs}


def falta(identifier,values):
    """Campos que ainda precisam vir da pessoa."""
    return [key for key,*_ in CATALOGO[identifier].get('campos',()) if not str((values or {}).get(key) or '').strip() and key not in ('nome','modelo')]


def captar(identifier,text):
    """A chave copiada, achada no meio do que esta na area de transferencia."""
    sign=CATALOGO[identifier].get('padrao')
    if not sign or len(text)>4000:return ''
    found=re.search(sign,text.strip());return found[0].strip() if found else ''


def ligar(identifier,values=None,avisar=lambda state,text:None,parar=lambda:False):
    """Liga e so devolve depois de o servico responder. Erro vira frase para a pessoa."""
    item=CATALOGO[identifier];values={key:str(value).strip() for key,value in (values or {}).items()};missing=[key for key in falta(identifier,values) if not (identifier=='home_assistant' and key=='url')]
    if missing:raise ValueError('Falta: '+', '.join(next(label for key,label,*_ in item['campos'] if key==name) for name in missing)+'.')
    with _lock:
        if identifier in _agindo:raise ValueError('Essa conexão já está sendo feita.')
        _agindo[identifier]='Conectando…'
    _avisar(identifier)
    def tell(state,text):_agindo[identifier]=text if state!='qr' else 'Leia o QR com o celular';avisar(state,text)
    try:return (LIGAR.get(identifier) or LIGAR[item['jeito']])(identifier,values,tell,parar)
    finally:
        with _lock:_agindo.pop(identifier,None)
        _avisar(identifier)


def testar(identifier):
    """Pergunta ao servico agora. Devolve a conta ou levanta com o motivo."""
    from core.servicos import Falta,Recusou
    item=CATALOGO[identifier];data=dados(identifier)
    if item['jeito']!='auto' and estado(identifier)['estado']=='desligada':raise Falta(item['nome']+' ainda não está ligado.')
    try:
        if item['jeito']=='janela':
            from core.navegador import navegador
            if identifier=='google':
                from core import google_web
                account=google_web.conta()
            elif navegador().conectado(identifier):account=(_ler().get(identifier) or {}).get('conta','')
            else:raise Recusou('A sessão terminou neste computador. Entre de novo.')
            navegador().guardar(identifier)
        elif item.get('varias'):
            rows=varias(identifier)
            if identifier=='calendario':
                from core import agendas
                for row in rows.values():agendas.link_testar(row)
            elif identifier=='aparelho':
                from core.servicos import casa
                away=[name for name,row in rows.items() if not _vivo(casa.testar_solto,row)]
                if away:return 'Fora da rede: '+', '.join(away)
            account=', '.join(rows)
        elif identifier=='email':
            from core import correio
            correio.listar('',1);return correio.status()['email']
        elif identifier=='whatsapp':
            from core.whatsapp_web import transport
            result=transport.call('status')
            if not result.get('connected'):raise (Recusou if result.get('needs_link') else ValueError)(result.get('error') or 'O WhatsApp não respondeu.')
            account=''
        elif identifier=='gemini':
            from core.gemini import api_key
            from core.servicos import cerebros,pedir
            pedir('GET',cerebros.GEMINI+'/models',{'Authorization':'Bearer '+str(api_key())},timeout=12);return 'Chave aceita'
        elif item['jeito'] in _LIGADOS:
            _prontos.pop(item.get('plugin'),None);ready,text=_pronto(item['plugin']) if item['jeito']=='plugin' else (True,'')
            if not ready:raise ValueError(text or 'Falta uma peça desta ferramenta.')
            return 'Funcionando'
        elif item['jeito']=='auto':return _auto_ver(identifier,None,None,None) if identifier!='obs' else _servico('obs').testar()
        elif identifier=='icloud':
            from core import agendas
            account=agendas.caldav_testar(data)
        elif identifier in ('home_assistant','hue'):
            from core.servicos import casa
            account=(casa.testar_ha if identifier=='home_assistant' else casa.testar_hue)(data)
        elif item.get('cerebro'):
            from core.servicos import cerebros
            account=cerebros.testar(data);cofre.write('cx_'+identifier,data)
        else:account=_servico(identifier).testar(data)
    except ValueError as error:
        if isinstance(error,Recusou) or type(error).__name__=='Ligar':expirou(identifier,error)
        raise
    if item.get('varias') or _ler().get(identifier,{}).get('conta')!=account or not _ler().get(identifier,{}).get('ok'):marcar(identifier,account)
    return account


def _vivo(check,row):
    try:check(dict(row));return True
    except ValueError:return False


def desligar(identifier):
    """Apaga a chave ou a sessao daqui e da conta."""
    item=CATALOGO[identifier]
    if item['jeito']=='janela':
        from core.navegador import navegador
        try:navegador().sair(identifier)
        except ValueError as error:print('[Conexoes] sair:',str(error)[:80])
    elif identifier=='email':
        from core import correio
        correio.esquecer()
    elif identifier=='gemini':raise ValueError('A conversa precisa do Gemini. Para trocar, ligue outra chave.')
    elif identifier=='whatsapp':raise ValueError('Para desligar o WhatsApp, abra o celular: Aparelhos conectados, Jarvis, Desconectar.')
    elif item['jeito']=='plugin':
        from memory.config_manager import save_plugin_enabled
        save_plugin_enabled(item['plugin'],False);_avisar(identifier);return
    elif item['jeito'] in _LIGADOS:raise ValueError(item['nome']+' só abre; não há o que desligar.')
    elif item['jeito']=='auto':raise ValueError(f"{item['nome']} é deste computador; não guarda conta nenhuma.")
    else:
        if identifier=='telegram':
            from core.servicos import telegram
            telegram.desligar()
        cofre.remove('cx_'+identifier)
    _esquecer(identifier)


def conferir(limite=1800,parar=lambda:False):
    """Testa em silencio o que esta ligado ha mais tempo sem teste. Erro de rede nao derruba nada."""
    from core.servicos import Recusou
    known=_ler();now=time.time()
    for identifier,kept in list(known.items()):
        if parar() or identifier not in CATALOGO or identifier in ('whatsapp','gancho','celular') or not kept.get('ok'):continue
        if now-max(kept.get('em',0),_conferidas.get(identifier,0))<limite:continue
        _conferidas[identifier]=now
        try:testar(identifier)
        except ValueError:continue
        except Exception as error:print('[Conexoes]',identifier,type(error).__name__)


_conferidas={}
