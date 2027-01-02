"""Quando um icone 3D aparece, e qual.

Dois motivos valem: uma ferramenta visivel esta trabalhando de fato, ou a resposta
fala do assunto que a pessoa acabou de pedir. Palavra solta, lista de opcoes, oferta,
negacao e conversa fiada nao mostram nada. Na duvida, a cena fica limpa.
"""
import re
import time
import unicodedata


def plain(text):
    text=unicodedata.normalize('NFD',str(text or '').lower())
    return ''.join(c for c in text if unicodedata.category(c)!='Mn')


def words(*items):return re.compile(r'(?<![\w])(?:'+'|'.join(items)+r')(?![\w])')


# icone, titulo, palavras (sem acento), cor propria. A primeira que casar vence.
SUBJECTS=(
    ('whatsapp','WhatsApp',words('whats ?app','zap','zapzap'),''),
    ('gmail','Gmail',words('gmail','e-?mails?','caixa de entrada'),''),
    ('spotify','Spotify',words('spotify'),''),
    ('googlecalendar','Agenda',words('agenda','calendario','compromissos?','reuniao','reunioes'),''),
    ('alarm-clock','Lembrete',words('lembretes?','alarmes?','despertador','me lembr[ae]'),'#ffcb5c'),
    ('list-todo','Tarefas',words('tarefas?','pendencias?'),'#7dffb4'),
    ('cloud-lightning','Tempestade',words('tempestades?','temporal','temporais'),'#b18cff'),
    ('cloud-rain','Chuva',words('chuvas?','chover','chovendo','garoa','guarda-chuva'),''),
    ('thermometer','Temperatura',words('temperatura','quantos graus','calor','frio'),'#ff8a4d'),
    ('cloud-sun','Tempo',words('previsao do tempo','clima','como (?:esta|ta) o tempo','tempo (?:em|hoje|amanha|la fora)'),''),
    ('newspaper','Notícias',words('noticias?','manchetes?','jornal'),'#b9c4ff'),
    ('chart-line','Mercado',words('dolar','euro','bitcoin','cotacao','bolsa de valores','acoes da'),'#5df08a'),
    ('banknote','Dinheiro',words('boletos?','faturas?','conta a pagar','contas a pagar','quanto custa','preco'),'#5df08a'),
    ('shopping-cart','Compras',words('lista de compras','mercado livre','carrinho'),''),
    ('cpu','Processador',words('processador','cpu'),''),('memory-stick','Memória RAM',words('memoria ram','ram'),''),
    ('hard-drive','Disco',words('espaco (?:em|no) disco','armazenamento','hd','ssd'),''),
    ('battery-charging','Bateria',words('bateria'),'#4dffa0'),('wifi','Internet',words('wi-?fi','velocidade da internet','minha internet'),''),
    ('volume-2','Volume',words('volume'),''),('camera','Câmera',words('camera','webcam'),''),
    ('music','Música',words('musicas?','playlist','cancao'),'#ff7ad9'),('film','Vídeo',words('filmes?','series?','youtube','netflix'),'#ff6b81'),
    ('gamepad-2','Jogos',words('jogos?','videogame','steam'),'#b18cff'),
    ('file-text','Documento',words('documentos?','pdfs?','planilhas?','relatorio'),''),('folder-open','Arquivos',words('arquivos?','pastas?','downloads'),''),
    ('notebook-pen','Nota',words('anotacao','anotacoes','anot[ae]'),''),('code','Código',words('programacao','programar','codigo fonte','codigo em','python','javascript'),''),
    ('shield-check','Segurança',words('antivirus','virus','firewall','defender'),'#4dffb8'),
    ('house','Casa',words('luz da','luzes','lampadas?','ar condicionado'),'#ffc27a'),('plane','Viagem',words('voos?','viagem','aeroporto','passagens?'),''),
    ('map-pinned','Lugar',words('endereco','no mapa','como chego','distancia'),''),('car','Trânsito',words('transito','uber'),''),
    ('utensils','Receita',words('receitas?','cozinhar','jantar','almoco'),'#ffb36b'),('heart-pulse','Saúde',words('batimentos?','pressao arterial','remedios?','sintomas?'),'#ff4d6d'),
    ('dumbbell','Treino',words('treinos?','academia','exercicios?'),'#ff9a3d'),('graduation-cap','Estudo',words('estudar','estudos?','vestibular','enem'),''),
    ('gift','Aniversário',words('aniversarios?'),'#ff7ad9'),('trophy','Placar',words('placar','campeonato','campeao','quanto (?:foi|esta) o jogo'),'#ffd24a'),
    ('orbit','Espaço',words('planetas?','sistema solar','galaxias?','satelites?'),''),('moon','Lua',words('fase da lua','a lua'),'#c9c4ff'),
    ('clock','Horário',words('que horas','horas sao','quantas horas','fuso horario'),''),('calendar-days','Data',words('que dia','dia (?:e|eh) hoje','data de hoje'),''),
)
# Na resposta o assunto costuma vir com outra palavra ou so com o numero.
ANSWERS={'clock':words(r'\d{1,2}(?:h|:| ?horas?)\d*','meio-dia','meia-noite'),'calendar-days':words('hoje e','segunda','terca','quarta','quinta','sexta','sabado','domingo'),
    'thermometer':words('graus?',r'\d+ ?°c?'),'cloud-sun':words('graus?','ceu','nublado','ensolarado','sol','nuvens','chuva'),'cloud-rain':words('chuva','chover','garoa','guarda-chuva','sem previsao'),
    'chart-line':words('reais','dolar','euro'),'banknote':words('reais',r'r\$'),'battery-charging':words('bateria','por cento'),'trophy':words(r'\d+ a \d+','venceu',r'empat\w+','gols?')}
OFFER=re.compile(r'\b(?:posso|consigo|poderia|quer que|se quiser|se precisar|por exemplo|tambem sei|sou capaz|nao (?:tenho|consigo|consegui|posso|encontrei|achei|ha|sei)|sem acesso|qual (?:e|seria)|me diga|precisa (?:conectar|configurar))\b')


def subject(text):
    """Assunto principal de um pedido, ou None."""
    text=plain(text);found=[(m.start(),item) for item in SUBJECTS if (m:=item[2].search(text))]
    if not found or len(found)>3:return None
    # Entre tempo e chuva vence o mais especifico, que vem antes na lista.
    return min((item for _,item in found),key=SUBJECTS.index)


UNITS=((r'(?:%|por cento)','%'),(r'(?:°c?|graus?)','°'),(r'km/h',' km/h'),(r'(?:km|quilometros?)\b',' km'),(r'(?:minutos?|min)\b',' min'),(r'(?:bpm|batimentos?)\b',' bpm'),(r'(?:gigabytes?|gigas?|gb)\b',' GB'),(r'reais\b','R$'),(r'e-?mails?\b',' e-mails'),(r'mensage(?:m|ns)\b',' mensagens'),(r'tarefas?\b',' tarefas'),(r'compromissos?\b',' compromissos'))


def measure(text):
    """Numero dito na frase, com a unidade. Nada e calculado nem completado."""
    low=plain(text)
    if m:=re.search(r'\b(\d{1,2})(?: ?horas?| ?h|:)(?: ?e ?)?(\d{1,2})?(?: ?min(?:utos?)?)?\b',low):
        if int(m[1])<24 and int(m[2] or 0)<60 and (m[2] or 'hora' in m[0] or m[0].strip().endswith('h')):return f'{int(m[1])}:{int(m[2] or 0):02d}'
    if m:=re.search(r'r\$ ?(\d[\d.]*(?:,\d{1,2})?)',low):return 'R$ '+m[1]
    for m in re.finditer(r'(?<![\d.,])(\d+(?:[.,]\d+)?)\s*',low):
        for pattern,unit in UNITS:
            if re.match(pattern,low[m.end():]):return 'R$ '+m[1] if unit=='R$' else m[1].replace('.',',')+unit
    return ''


# -- ferramentas -------------------------------------------------------------
# icone, nome, o que esta fazendo, o que diz quando o resultado foi conferido.
TOOLS={
    'agenda':('googlecalendar','Agenda','Olhando a agenda','Agenda pronta'),'navegar':('globe','Navegador','Vendo o site','Página lida'),'servicos':('layers','Serviços','Falando com o serviço','Pronto'),'casa':('house','Casa','Falando com a casa','Casa atualizada'),'musica':('music','Música','Ajustando a música','Música ajustada'),
    'consulta':('chart-line','Consulta','Buscando o dado','Dado recebido'),'conexao':('link','Conexões','Conectando','Conexão verificada'),'habilidade':('sparkles','Habilidade','Trabalhando','Pronto'),
    'mensagens':('message-circle','Mensagens','Vendo suas mensagens','Mensagens prontas'),'painel':('user-round','Painel Dief','Consultando o Painel','Painel consultado'),'exame':('cpu','Computador','Examinando','Exame pronto'),
    'whatsapp_web':('whatsapp','WhatsApp','Lendo conversas','Conversas lidas'),'send_message':('whatsapp','WhatsApp','Enviando mensagem','Envio conferido'),
    'gmail_control':('gmail','Gmail','Consultando e-mails','E-mails consultados'),'gmail_compose':('gmail','Gmail','Preparando e-mail','E-mail pronto'),
    'google_calendar':('googlecalendar','Agenda','Consultando a agenda','Agenda consultada'),'google_drive':('googledrive','Google Drive','Procurando arquivos','Arquivos encontrados'),
    'outlook_service':('mail','Outlook','Consultando e-mails','Consulta concluída'),'notion_service':('notion','Notion','Abrindo páginas','Páginas consultadas'),
    'spotify_control':('spotify','Spotify','Controlando a música','Música ajustada'),'home_automation':('homeassistant','Casa','Falando com a casa','Casa atualizada'),
    'weather_report':('cloud-sun','Clima','Consultando a previsão','Previsão recebida'),'news_briefing':('newspaper','Notícias','Reunindo manchetes','Manchetes prontas'),
    'web_search':('globe','Pesquisa','Pesquisando na web','Pesquisa concluída'),'deep_research':('telescope','Pesquisa profunda','Cruzando fontes','Fontes reunidas'),
    'flight_finder':('plane','Voos','Procurando voos','Voos consultados'),'youtube_video':('film','YouTube','Procurando o vídeo','Vídeo encontrado'),'video_player':('film','Vídeo','Preparando o vídeo','Vídeo pronto'),
    'programas':('monitor','Programa','Abrindo','Pronto'),'arquivos':('folder-open','Arquivos','Organizando','Arquivos prontos'),'comando':('terminal','Windows','Executando comando','Comando encerrado'),
    'open_app':('monitor','Aplicativo','Abrindo','Aberto'),'app_control':('mouse-pointer-2','Aplicativo','Operando a janela','Ação concluída'),'desktop_accessibility':('mouse-pointer-2','Janela','Lendo a janela','Janela lida'),
    'computer_control':('mouse-pointer-2','Computador','Operando','Ação concluída'),'computer_settings':('settings-2','Windows','Ajustando','Ajuste feito'),'powershell_control':('terminal','Windows','Executando comando','Comando encerrado'),
    'browser_control':('globe','Navegador','Navegando','Página pronta'),'structured_browser':('globe','Navegador','Lendo a página','Página lida'),
    'system_status':('cpu','Computador','Medindo','Medição pronta'),'screen_process':('eye','Visão','Olhando a tela','Tela analisada'),
    'file_controller':('folder-open','Arquivos','Organizando','Arquivos prontos'),'file_processor':('file-text','Arquivo','Lendo o arquivo','Arquivo lido'),'document_reader':('file-text','Documento','Lendo','Documento lido'),
    'office_resources':('file-text','Office','Montando o documento','Documento pronto'),'file_library':('search','Biblioteca','Procurando','Busca concluída'),
    'organizer':('list-todo','Organização','Atualizando','Atualizado'),'reminder':('alarm-clock','Lembrete','Registrando','Lembrete marcado'),'personal_routines':('calendar-check','Rotina','Preparando','Rotina pronta'),
    'code_helper':('code','Código','Escrevendo','Código pronto'),'dev_agent':('code','Projeto','Construindo','Projeto pronto'),'game_updater':('gamepad-2','Jogos','Verificando jogos','Jogos verificados'),
    'visual_composer':('wand-sparkles','Criação','Desenhando','Cena pronta'),'resource_backups':('save','Cópia','Guardando seus dados','Cópia conferida'),
}
# Acoes que a pessoa pediu para acontecer: mesmo instantaneas, merecem a confirmacao.
ACTS=frozenset(('casa','musica','agenda','servicos','open_app','programas','mensagens','exame','send_message','reminder','computer_settings','spotify_control','home_automation','gmail_compose','organizer'))
APPS=((words('whats ?app','zap'),'whatsapp'),(words('spotify'),'spotify'),(words('gmail'),'gmail'),(words('chrome','edge','firefox','opera','brave','navegador'),'globe'),(words('steam','epic','riot','valorant','league','minecraft','roblox','xbox','gta'),'gamepad-2'),
    (words('discord','telegram','teams','slack','messenger'),'message-circle'),(words('word','excel','powerpoint','bloco de notas','notepad','acrobat'),'file-text'),(words('explorer','explorador','arquivos'),'folder-open'),(words('code','vscode','visual studio','pycharm'),'code'),
    (words('calculadora','calculator'),'calculator'),(words('terminal','powershell','cmd','prompt'),'terminal'),(words('configuracoes','settings'),'settings-2'),(words('camera'),'camera'),(words('netflix','youtube','vlc'),'film'))
SETTINGS=((words(r'\w*vol\w*','mute','unmute','som'),'volume-2','Volume'),(words(r'\w*bright\w*','brilho'),'sun','Brilho'),(words(r'\w*wifi\w*',r'\w*wi-fi\w*'),'wifi','Wi-Fi'),(words(r'\w*bluetooth\w*'),'bluetooth','Bluetooth'),(words(r'\w*dark\w*',r'\w*tema\w*'),'moon','Modo escuro'),
    (words(r'\w*lock\w*'),'lock','Bloqueio'),(words(r'\w*screenshot\w*','print'),'image','Captura'),(words(r'\w*shutdown\w*',r'\w*restart\w*',r'\w*sleep\w*'),'power','Energia'))


def tool(name,args=None):
    """Icone de uma ferramenta visivel; None para o que e trabalho interno."""
    key=str(name or '').partition(':')[0];spec=TOOLS.get(key)
    if spec is None:return None
    icon,title,running,done=spec;args=args if isinstance(args,dict) else {}
    if key in ('open_app','app_control','programas'):
        app=re.sub(r'\s+',' ',str(args.get('app_name') or args.get('app') or args.get('nome') or '')).strip()[:28]
        running={'fechar':'Fechando','encerrar':'Encerrando','instalar':'Instalando','desinstalar':'Desinstalando','atualizar':'Atualizando','listar':'Consultando'}.get(str(args.get('acao') or ''),running)
        if app:
            low=plain(app);icon=next((mark for pattern,mark in APPS if pattern.search(low)),icon);title=app[:1].upper()+app[1:]
    elif key=='computer_settings':
        low=plain(str(args.get('action') or '')+' '+str(args.get('description') or '')).replace('_',' ');match=next(((mark,label) for pattern,mark,label in SETTINGS if pattern.search(low)),None)
        if match:icon,title=match
    elif key=='organizer':
        low=plain(' '.join(str(args.get(k) or '') for k in ('kind','type','collection','action')))
        if re.search(r'event|calend|agenda|compromiss',low):icon,title='calendar-check','Agenda'
        elif re.search(r'note|nota',low):icon,title='notebook-pen','Nota'
    return {'icon':icon,'title':title,'running':running,'done':done}


class SceneIcons:
    """Decide e devolve comandos para o palco: listas de (funcao, dados)."""
    WAIT=.35

    def __init__(self,clock=time.monotonic):
        self.clock=clock;self.turn=None;self.measured=False;self.sentence='';self.shown=[];self.tools={};self.drawn=set();self.card=False;self.current=None

    def ask(self,text):
        """A pessoa falou: o assunto do turno e o que ela pediu."""
        self.turn=subject(text);self.sentence='';self.shown=[];self.drawn=set();self.current=None

    def begin(self,name,args=None):
        spec=tool(name,args)
        if spec is None:return False
        key=str(name).partition(':')[0];same=self.tools.get(key)
        # A mesma ferramenta de novo, ou duas ao mesmo tempo: e o mesmo icone, que so sai com a ultima.
        self.tools[key]={**spec,'at':same['at'],'on':same['on'],'vezes':same['vezes']+1} if same else {**spec,'at':self.clock(),'on':False,'vezes':1};return True

    def cancelar(self):
        """A pessoa interrompeu: some tudo o que era desta acao e desta fala."""
        out=[('hide',{'id':'acao-'+key}) for key in self.tools]+[('hide',{'id':'fala'})];self.tools={};self.current=None;self.turn=None;self.sentence='';return out

    def vencidos(self,pendente=90,trabalhando=420):
        """Uma ferramenta que nunca avisou que terminou nao prende o icone."""
        now=self.clock();old=[key for key,item in self.tools.items() if now-item['at']>(pendente if item.get('pendente') else trabalhando)]
        for key in old:del self.tools[key]
        return [('hide',{'id':'acao-'+key}) for key in old]

    def due(self):
        """Ferramentas que ja passaram do tempo minimo para merecer um icone."""
        out=[]
        for key,item in self.tools.items():
            if not item['on'] and self.clock()-item['at']>=self.WAIT-.01:
                item['on']=True;self.drawn.add(item['icon']);out.append(('show',{'id':'acao-'+key,'icon':item['icon'],'title':item['title'],'detail':item['running'],'state':'working'}))
        return out

    def end(self,name,state):
        key=str(name or '').partition(':')[0];item=self.tools.get(key)
        if item is None:return []
        if state=='pending':
            item.update(on=True,pendente=True,at=self.clock());self.drawn.add(item['icon']);return [('show',{'id':'acao-'+key,'icon':item['icon'],'title':item['title'],'detail':'Aguardando você','state':'working'})]
        if state=='running':return []
        item['vezes']-=1
        if item['vezes']>0 and state not in ('failed','uncertain'):return []
        del self.tools[key];proven=state in ('completed','success','done','verified')
        if state in ('failed','uncertain') and (item['on'] or key in ACTS):
            text='Não deu certo' if state=='failed' else 'Resultado não confirmado';show=[] if item['on'] else [('show',{'id':'acao-'+key,'icon':item['icon'],'title':item['title'],'detail':text,'state':'working'})]
            self.drawn.add(item['icon']);return show+[('resolve',{'id':'acao-'+key,'state':'failed','detail':text})]
        if item['on']:return [('resolve',{'id':'acao-'+key,'state':'done','detail':item['done'] if proven else ''})] if proven or state=='finished' else [('hide',{'id':'acao-'+key})]
        if key in ACTS and (proven or state=='finished'):
            self.drawn.add(item['icon']);return [('show',{'id':'acao-'+key,'icon':item['icon'],'title':item['title'],'detail':item['done'] if proven else '','state':'info','life':2.6})]
        return []

    def say(self,text):
        """Um trecho da resposta esta soando agora."""
        fresh=str(text or '')
        if not fresh.strip():return []
        if re.search(r'[.!?]\s*$',self.sentence):self.sentence=''
        self.sentence=(self.sentence+' '+fresh)[-400:]
        if self.turn is None or self.card or self.tools:return []
        icon,title,pattern,tone=self.turn;value=measure(fresh);low=plain(fresh)
        if self.current==icon:
            # O numero pode chegar em pedacos: "28" e depois "graus".
            value=value or measure(self.sentence[-48:])
            if not value or self.measured:return []
            self.measured=True;return [('measure',{'id':'fala','value':value})]
        if icon in self.drawn or len(self.shown)>=1:return []
        whole=plain(self.sentence)
        if OFFER.search(whole) or sum(1 for item in SUBJECTS if item[2].search(whole))>2:return []
        hit=pattern.search(low) or (ANSWERS[icon].search(low) if icon in ANSWERS else None)
        if not hit:return []
        self.shown.append(icon);self.current=icon;self.measured=bool(value);out=[('show',{'id':'fala','icon':icon,'title':title,'life':5.2,**({'tone':tone} if tone else {})})]
        return out+([('measure',{'id':'fala','value':value})] if value else [])
