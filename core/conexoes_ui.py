"""Pagina de Conexoes: uma placa por servico e uma folha que leva pela mao.

Clicar em uma placa ja comeca: abre o login, a pagina da chave ou o QR. A chave copiada e
percebida sozinha, e so a que tem o formato daquele servico.
"""
import threading
from PyQt6.QtCore import QTimer,Qt,pyqtSignal
from PyQt6.QtGui import QImage,QPixmap
from PyQt6.QtWidgets import QApplication,QHBoxLayout,QLabel,QLineEdit,QPushButton,QVBoxLayout,QWidget
from core import conexoes
from core.placas_ui import ComFolha,Folha,Grade,Placa,Segmentos,rolagem
from core.ui_assets import glyph

DIGA={'voz_fish':('muda sua voz',),'forja':('abre a forja',),'p_document_reader':('lê esse PDF pra mim',),'p_file_library':('acha o contrato que fala de multa',),'p_deep_research':('faz uma pesquisa completa sobre energia solar',),'p_local_transcription':('transcreve essa gravação',),'p_personal_routines':('todo dia às 9 me mostra a agenda',),'p_local_resources':('anota o telefone do eletricista',),'p_planet_knowledge':('qual o tamanho de Júpiter perto da Terra?',),'google':('o que eu tenho amanhã?','lê meus e-mails novos','acha o contrato no Drive'),'whatsapp':('vê minhas mensagens','responde a Ana que eu chego às 8'),'email':('tem e-mail novo?','manda um e-mail pro João'),'telegram':('no Telegram: "manda o PDF que tá nos Downloads"','no Telegram: "meu PC ficou ligado?"'),'discord_web':('o que falaram no Discord?',),'telegram_web':('lê as conversas do Telegram',),'outlook_web':('abre meu Outlook e vê o que chegou',),'instagram':('quem me mandou mensagem no Insta?','o que tem de novo nas minhas redes?'),'facebook':('procura uma bicicleta no Marketplace',),'x':('o que estão falando de mim no X?',),'linkedin':('tem vaga nova de designer?',),'tiktok':('procura receitas de bolo no TikTok',),'reddit':('o que tem de bom no meu Reddit?',),'pinterest':('procura ideias de quarto pequeno',),'icloud':('marca dentista sexta às 15h',),'calendario':('quando é a próxima prova?',),'todoist':('anota no Todoist: pagar o aluguel dia 5','o que eu tenho pra hoje?'),'notion':('cria uma página com as ideias de hoje',),'github':('tem algum aviso no GitHub?','como estão as automações do site?'),'trello':('o que está parado no meu quadro?',),'canva':('abre meu último design',),'gancho':('avisa no canal do time que o site voltou',),'spotify_web':('toca Djavan','toca minha playlist de treino'),'netflix':('o que tem de ficção científica na Netflix?',),'twitch':('quem está ao vivo?',),'mercadolivre':('cadê meu pedido do Mercado Livre?','acha o menor preço desse fone'),'amazon':('quando chega meu pedido da Amazon?',),'ifood':('qual foi meu último pedido?',),'home_assistant':('apaga a luz da sala','deixa o ar em 22'),'hue':('deixa o quarto azul',),'aparelho':('liga a fita de LED',),'celular':('me manda a lista de compras no celular',),'gemini':('oi, Jarvis',),'obs':('começa a gravar','troca para a cena do jogo','salva o replay'),'jogos':('abre o Valorant','que jogos eu tenho?'),'pastas':('faz backup da pasta Projetos','procura nas minhas notas')}
FEITO={'janela':'Entrar','chave':'Abrir a página da chave','senha':'Abrir a página da senha','qr':'Mostrar o QR','rede':'Procurar na rede','link':'Ligar','auto':'Conferir agora'}


def qr(text,size=250):
    import qrcode
    code=qrcode.QRCode(border=2,box_size=8);code.add_data(text);code.make(fit=True);picture=code.make_image(fill_color='#06121c',back_color='#ffffff').convert('RGB');data=picture.tobytes();image=QImage(data,picture.width,picture.height,picture.width*3,QImage.Format.Format_RGB888).copy();return QPixmap.fromImage(image).scaled(size,size,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation)


class FolhaConexao(Folha):
    andou=pyqtSignal(str,str,str);terminou=pyqtSignal(str,bool,str);numeros=pyqtSignal(str,object)
    def __init__(self,page):
        super().__init__(page);self.page=page;self.item=None;self.fields={};self.stop=threading.Event();self._last='';self.area=QWidget();self.miolo=QVBoxLayout(self.area);self.miolo.setContentsMargins(0,0,0,0);self.miolo.setSpacing(10);self.box.addWidget(self.area);self.box.addStretch();self.andou.connect(self._andou);self.terminou.connect(self._terminou);self.numeros.connect(self._numeros)
        self.ouvido=QTimer(self);self.ouvido.setInterval(600);self.ouvido.timeout.connect(self._ouvir)

    # -- montar ---------------------------------------------------------------------------
    def _limpar(self):
        self.ouvido.stop();self.fields={}
        while self.miolo.count():
            row=self.miolo.takeAt(0);widget=row.widget()
            if widget:widget.hide();widget.deleteLater()

    def _label(self,text,name):label=QLabel(text);label.setObjectName(name);label.setWordWrap(True);label.setTextFormat(Qt.TextFormat.PlainText);self.miolo.addWidget(label);return label
    def _button(self,text,icon,work,main=False):
        button=QPushButton(text);button.setIcon(glyph(icon));button.setCursor(Qt.CursorShape.PointingHandCursor);button.clicked.connect(lambda _=False:work())
        if main:button.setObjectName('folhaPrincipal')
        self.miolo.addWidget(button);return button

    def mostrar(self,identifier,comecar=False):
        """Ligada mostra a conta; desligada ja comeca a ligar."""
        item=self.item=conexoes.CATALOGO[identifier];now=conexoes.estado(identifier);self.cabeca(item['nome'],item['para'],item['icone'],item['cor']);self._limpar();self.show();busy=now['estado']=='ligando'
        self.aviso=self._label('','folhaEstado');self.aviso.hide();self.figura=QLabel();self.figura.setAlignment(Qt.AlignmentFlag.AlignCenter);self.figura.hide();self.miolo.addWidget(self.figura)
        if busy:self.diz(now['conta']);self._button('Cancelar','x',self.cancelar);return
        if item['jeito'] in conexoes._LIGADOS:self._propria(item,now);return
        on=now['estado']=='ligada';many=item.get('varias') and on;self.partes={}
        if on and item['jeito']=='janela':self._certeza(item,now)
        elif on:self.diz(('Ligada: '+now['conta']) if now['conta'] else 'Ligada')
        elif now['estado']=='expirou':self.diz(now.get('erro') or 'Precisa entrar de novo.')
        elif now['estado']=='falta':self.diz(now['conta'])
        if many:self._lista(identifier)
        if not on or many:self._ligar_form(item,now)
        if on and not many:
            self._button('Testar agora','activity',lambda:self.testar(identifier),main=True)
            if identifier=='celular':self._button('Mostrar o QR de novo','qr-code',lambda:self.ligar(identifier))
            elif item['jeito']!='auto':self._button('Trocar de conta' if item['jeito']=='janela' else 'Ligar de novo','refresh-cw',lambda:self._refazer(item,True))
            if item.get('cerebro'):self._cerebro(identifier)
            if identifier not in ('gemini','whatsapp') and item['jeito']!='auto':self._button('Desligar','unlink',lambda:self.desligar(identifier))
        said=DIGA.get(identifier)
        if said:self._label('Experimente dizer','fieldTitle');[self._label('“'+text+'”','folhaDica') for text in said]
        if comecar and not on and not falta_algo(item):self.ligar(identifier)
        elif comecar and not on and item.get('link') and now['estado']!='ligando':self._abrir(item)

    def _propria(self,item,now):
        """Ferramentas do proprio Jarvis: ligar, desligar, configurar e testar, sem sair daqui."""
        hub=self.page.hub;identifier=item['id'];said=DIGA.get(identifier)
        if item['jeito']=='atalho':self._button('Abrir','external-link',lambda:(getattr(hub,item['abre'],None) or (lambda:hub.open_overlay(getattr(hub.window,item['abre']))))(),main=True)
        elif item['jeito']=='painel':
            from core.forge_settings import ForgeConnection
            panel=ForgeConnection(hub);panel.editor.show();self.miolo.addWidget(panel)
        else:
            on=now['estado']!='desligada';self.diz({'ligada':'Ligada e pronta.','falta':'Falta instalar uma peça. Eu instalo para você.','desligada':'Desligada. O Jarvis não usa esta ferramenta.'}[now['estado']])
            if now['estado']=='ligada':self._button('Testar agora','activity',lambda:self.testar(identifier),main=not item.get('configura'))
            else:self._button('Instalar e ligar' if now['estado']=='falta' else 'Ligar','plug-zap',lambda:self.ligar(identifier),main=True)
            if item.get('configura') and on:self._button('Configurar','sliders-horizontal',lambda:hub.open_plugin_settings(item['plugin']),main=True)
            if on:self._button('Desligar','unlink',lambda:self.desligar(identifier))
        if said:self._label('Experimente dizer','fieldTitle');[self._label('“'+text+'”','folhaDica') for text in said]

    def _certeza(self,item,now):
        """Selo grande de que ligou: a conta e cada parte, com um numero real de cada uma."""
        card=QWidget();card.setObjectName('certeza');card.setAttribute(Qt.WidgetAttribute.WA_StyledBackground);box=QVBoxLayout(card);box.setContentsMargins(16,14,16,14);box.setSpacing(9);top=QHBoxLayout();top.setSpacing(11);mark=QLabel();mark.setPixmap(glyph('circle-check','#4ff0a0').pixmap(30,30));top.addWidget(mark);words=QVBoxLayout();words.setSpacing(1);title=QLabel(item['nome'].split(' e ')[0]+' ligado');title.setObjectName('certezaTitulo');words.addWidget(title)
        account=QLabel(now['conta'] or 'Sessão aberta neste computador');account.setObjectName('certezaConta');account.setWordWrap(True);account.setTextFormat(Qt.TextFormat.PlainText);words.addWidget(account);top.addLayout(words,1);box.addLayout(top)
        for name,good in (now.get('partes') or {}).items():
            row=QHBoxLayout();row.setSpacing(10);dot=QLabel();dot.setPixmap(glyph('check' if good else 'x','#4ff0a0' if good else '#ffb27a').pixmap(16,16));row.addSpacing(7);row.addWidget(dot);label=QLabel(name);label.setObjectName('certezaParte');row.addWidget(label);row.addStretch();value=QLabel('ligado' if good else 'não abriu');value.setObjectName('certezaValor');row.addWidget(value);box.addLayout(row);self.partes[name]=value
        self.miolo.addWidget(card)
        if item['id']=='google':
            def work():
                from core import google_web
                try:rows=google_web.provas()
                except Exception:return
                self._sinal(self.numeros,'google',rows)
            threading.Thread(target=work,daemon=True,name='ProvasDoGoogle').start()

    def _numeros(self,identifier,rows):
        if not self.item or self.item['id']!=identifier:return
        for name,text in rows.items():
            try:
                if name in self.partes:self.partes[name].setText(text)
            except RuntimeError:return

    def _refazer(self,item,trocar=False):
        if falta_algo(item):
            self._limpar();self.aviso=self._label('','folhaEstado');self.aviso.hide();self.figura=QLabel();self.miolo.addWidget(self.figura);self.figura.hide();self._ligar_form(item,{'estado':'desligada'});self._abrir(item)
        else:self.ligar(item['id'],trocar=trocar and item['jeito']=='janela')

    def _lista(self,identifier):
        for name in conexoes.varias(identifier):
            row=QWidget();line=QHBoxLayout(row);line.setContentsMargins(0,0,0,0);label=QLabel(name);label.setObjectName('fieldTitle');label.setWordWrap(True);line.addWidget(label,1);off=QPushButton();off.setIcon(glyph('trash-2'));off.setFixedSize(30,30);off.setAccessibleName('Tirar '+name);off.setToolTip('Tirar');off.clicked.connect(lambda _=False,n=name:(conexoes.tirar_uma(identifier,n),self.mostrar(identifier)));line.addWidget(off);self.miolo.addWidget(row)
        self._button('Testar','activity',lambda:self.testar(identifier));self._label('Ligar mais um','fieldTitle')

    def _ligar_form(self,item,now):
        for number,step in enumerate(item.get('passos',()),1):self._label(f'{number}. {step}' if len(item['passos'])>1 else step,'folhaPasso')
        if item.get('link'):self._button('Abrir a página','external-link',lambda:self._abrir(item),main=True)
        for key,label,hint,secret in item.get('campos',()):
            field=QLineEdit();field.setPlaceholderText(hint);field.setAccessibleName(label);field.setMaxLength(2000)
            if secret:field.setEchoMode(QLineEdit.EchoMode.Password)
            field.returnPressed.connect(lambda:self.ligar(item['id']));self._label(label,'fieldTitle');self.miolo.addWidget(field);self.fields[key]=field
        if item['id']=='email':
            from core import correio
            self.fields['email'].setText(correio.status()['email'] or next((row for row in (conexoes.estado('google').get('conta',''),) if '@' in row),''))
        self.botao_ligar=self._button({'janela':'Entrar com '+item['nome'].split(' e ')[0],'qr':FEITO['qr'],'rede':FEITO['rede'] if not item.get('campos') else 'Ligar','auto':FEITO['auto']}.get(item['jeito'],'Ligar'),{'janela':'log-in','qr':'qr-code','rede':'wifi','auto':'refresh-cw'}.get(item['jeito'],'plug-zap'),lambda:self.ligar(item['id']),main=not item.get('link'))
        if item['jeito']=='janela':self._label('Abre uma janela só do Jarvis. Você digita a senha no próprio site; eu não vejo. Depois ela abre sua conta, mostra o que ligou e fecha sozinha.','folhaDica')
        if item.get('padrao') and item.get('campos'):self._last=QApplication.clipboard().text()[:4000];self.ouvido.start()

    def _cerebro(self,identifier):
        from core import ajustes
        using=ajustes.valor('cerebro')==identifier;self._button('Em uso nas tarefas longas' if using else 'Usar nas tarefas longas','brain',lambda:(ajustes.mudar(cerebro='gemini' if using else identifier),self.mostrar(identifier)))

    def diz(self,text):self.aviso.setText(text);self.aviso.setVisible(bool(text))

    # -- agir -----------------------------------------------------------------------------
    def _abrir(self,item):
        from PyQt6.QtCore import QUrl
        from PyQt6.QtGui import QDesktopServices
        QDesktopServices.openUrl(QUrl(item['link']));self.diz('Copie a chave na página: eu pego sozinho.' if item.get('padrao') else '')

    def _ouvir(self):
        """So olha o que foi copiado enquanto esta folha espera uma chave, e so aceita o formato dela."""
        if not self.item or not self.isVisible():self.ouvido.stop();return
        text=QApplication.clipboard().text()[:4000]
        if text==self._last:return
        self._last=text;found=conexoes.captar(self.item['id'],text);key={'email':'senha','icloud':'senha','calendario':'url','gancho':'url'}.get(self.item['id'],'token')
        if not found or key not in self.fields:return
        self.fields[key].setText(found);missing=conexoes.falta(self.item['id'],self._valores())
        if [name for name in missing if name!='url' or self.item['id']!='home_assistant']:self.diz('Peguei a chave. Falta só: '+', '.join(label.lower() for name,label,*_ in self.item['campos'] if name in missing)+'.');return
        self.diz('Peguei. Conferindo…');self.ligar(self.item['id'])

    def _valores(self):return {key:field.text().strip() for key,field in self.fields.items()}

    def ligar(self,identifier,trocar=False):
        values={**self._valores(),**({'trocar':'sim'} if trocar else {})};self.stop=stop=threading.Event();self.ouvido.stop()
        def work():
            try:account=conexoes.ligar(identifier,values,lambda state,text:self._sinal(self.andou,identifier,state,text),stop.is_set);self._sinal(self.terminou,identifier,True,str(account or ''))
            except ValueError as error:self._sinal(self.terminou,identifier,False,str(error))
            except Exception as error:self._sinal(self.terminou,identifier,False,'Não consegui agora ('+type(error).__name__+'). Tente de novo.')
        self.diz('Abrindo…' if conexoes.CATALOGO[identifier]['jeito']=='janela' else 'Conferindo com o serviço…');threading.Thread(target=work,daemon=True,name='Conexao-'+identifier).start()

    def testar(self,identifier):
        self.diz('Testando…')
        def work():
            try:self._sinal(self.terminou,identifier,True,'teste:'+str(conexoes.testar(identifier) or ''))
            except ValueError as error:self._sinal(self.terminou,identifier,False,str(error))
            except Exception as error:self._sinal(self.terminou,identifier,False,'Não respondeu ('+type(error).__name__+').')
        threading.Thread(target=work,daemon=True,name='Teste-'+identifier).start()

    def desligar(self,identifier):
        self.diz('Desligando…')
        def work():
            try:conexoes.desligar(identifier);self._sinal(self.terminou,identifier,True,'fora')
            except ValueError as error:self._sinal(self.terminou,identifier,False,str(error))
        threading.Thread(target=work,daemon=True,name='Desligar').start()

    def cancelar(self):
        self.stop.set()
        if self.item and self.item['jeito']=='janela':
            from core.navegador import navegador
            navegador().cancelar()

    def _diagnostico(self):
        """Passos do ultimo login, sem senha, cookie nem endereco de e-mail."""
        import re
        from core.navegador import _versao,executavel,navegador
        from core.release_identity import VERSION
        try:browser=executavel();name=f"{browser.replace(chr(92),'/').rsplit('/',1)[-1]} {_versao(browser)}"
        except ValueError as error:name=str(error)
        text=re.sub(r'[\w.+-]+@[\w.-]+','[conta]','\n'.join([f'Jarvis {VERSION}',f'Navegador: {name}',f"Conexão: {self.item['nome']}",self.aviso.text(),*navegador().passos]));QApplication.clipboard().setText(text);self.diz('Diagnóstico copiado. Pode colar na conversa de suporte.')

    def _sinal(self,signal,*values):
        try:signal.emit(*values)
        except RuntimeError:pass

    def _andou(self,identifier,state,text):
        self.page.atualizar()
        if not self.item or self.item['id']!=identifier:return
        if state=='qr':self.figura.setPixmap(qr(text));self.figura.show();self.diz('Leia com a câmera do celular e toque em Iniciar.' if identifier=='telegram' else 'No celular: WhatsApp, Aparelhos conectados, Conectar aparelho. Aponte para este código.' if identifier=='whatsapp' else 'Leia com a câmera do celular.')
        else:self.diz(text)

    def _terminou(self,identifier,good,text):
        self.page.atualizar();title=conexoes.CATALOGO[identifier]['nome'];tool=conexoes.CATALOGO[identifier]['jeito']=='plugin'
        if tool and good and not text.startswith('teste:') and self.page.hub.window.on_voice_change:self.page.hub.window.on_voice_change()
        if good and not tool and not text.startswith(('teste:','fora')):self.page.ligou(identifier,text)
        if not self.item or self.item['id']!=identifier or not self.isVisible():return
        if good and identifier=='celular' and not text.startswith(('teste:','fora')):self.diz('Depois de inscrever, toque em Testar agora.');self._button('Mandar um teste','send',lambda:self.testar(identifier),main=True);return
        if good:self.mostrar(identifier);self.diz('Respondeu agora'+(': '+text[6:] if text[6:] else '.') if text.startswith('teste:') else ('Desligada.' if self.item['jeito']=='plugin' else 'Desligada. O acesso foi apagado.') if text=='fora' else '' if self.item['jeito']=='janela' else title+' ligado'+(': '+text if text and text!=title else '.'))
        else:
            self.mostrar(identifier);self.diz(text)
            if self.item['jeito']=='janela':self._button('Copiar diagnóstico','clipboard-paste',self._diagnostico)


def falta_algo(item):return bool([key for key,*_ in item.get('campos',()) if key not in ('nome','modelo')])


class PaginaConexoes(ComFolha):
    mudou=pyqtSignal(str)
    def __init__(self,hub):
        super().__init__();self.hub=hub;self.placas={};left=QVBoxLayout();left.setContentsMargins(0,0,0,0);left.setSpacing(10);self.folha=FolhaConexao(self);self.montar_par(left,self.folha)
        from core.nuvem_ui import FaixaNuvem
        self.faixa=FaixaNuvem(hub);left.addWidget(self.faixa);top=QHBoxLayout();top.setSpacing(10);self.filtro=Segmentos((('todas','Todas'),('ligadas','Ligadas'),('Conversas','Conversas'),('Redes sociais','Redes'),('Trabalho','Trabalho'),('Casa','Casa'),('Inteligência','IA'),('Ferramentas do Jarvis','Ferramentas')),'Mostrar');self.filtro.marcar('todas');self.filtro.escolhido.connect(lambda _:self.filtrar());top.addWidget(self.filtro,1)
        self.busca=QLineEdit();self.busca.setPlaceholderText('Procurar');self.busca.setAccessibleName('Procurar conexão');self.busca.setMaximumWidth(210);self.busca.addAction(glyph('search'),QLineEdit.ActionPosition.LeadingPosition);self.busca.textChanged.connect(self.filtrar);top.addWidget(self.busca);left.addLayout(top)
        self.recado=QLabel();self.recado.setObjectName('folhaEstado');self.recado.setWordWrap(True);self.recado.setTextFormat(Qt.TextFormat.PlainText);self.recado.hide();left.addWidget(self.recado)
        try:conexoes.acrescentar(hub.window.get_plugins() if hub.window.get_plugins else [])
        except Exception as error:print('[Conexoes] plugins:',type(error).__name__)
        body=QWidget();self.corpo=QVBoxLayout(body);self.corpo.setContentsMargins(2,0,8,16);self.corpo.setSpacing(8);self.grupos={}
        for category in conexoes.CATEGORIAS:
            rows=[item for item in conexoes.CATALOGO.values() if item['categoria']==category]
            if not rows:continue
            title=QLabel(category);title.setObjectName('grupoPlacas');self.corpo.addWidget(title);holder=QWidget();grid=Grade(holder,altura=98);self.corpo.addWidget(holder);self.grupos[category]=(title,holder,[item['id'] for item in rows])
            for item in rows:
                tile=Placa(item['nome'],item['para'],item['icone'],item['cor']);tile.clicked.connect(lambda _=False,key=item['id']:self.escolher(key));grid.addWidget(tile);self.placas[item['id']]=tile
        self.corpo.addStretch();self.rolo=rolagem(body);left.addWidget(self.rolo,1);self.folha.fechada.connect(lambda:self._marcar(None));self.mudou.connect(lambda _:self.atualizar());conexoes.ao_mudar(self._avisar);self.atualizar()

    def _avisar(self,identifier):
        try:self.mudou.emit(identifier)
        except RuntimeError:
            if self._avisar in conexoes._ouvintes:conexoes._ouvintes.remove(self._avisar)

    def mostrar_so(self,category):
        """Chega ja no grupo pedido: 'Ferramentas do Jarvis', 'ligadas', 'todas'..."""
        if category in self.filtro.botoes:self.filtro.marcar(category);self.filtrar()

    def solta(self):
        """A janela fechou: para de ouvir, sem cancelar um login em andamento."""
        if self._avisar in conexoes._ouvintes:conexoes._ouvintes.remove(self._avisar)
        self.folha.ouvido.stop()

    def volta(self):
        """A mesma pagina reaberta: volta a ouvir e mostra o estado de agora."""
        if self._avisar not in conexoes._ouvintes:conexoes.ao_mudar(self._avisar)
        self._rows=None
        if self.folha.isVisibleTo(self) and not conexoes.estado(self.folha.item['id'])['estado']=='ligando' if self.folha.item else False:self.folha.hide();self._marcar(None)
        self.atualizar()

    def _marcar(self,identifier):
        for key,tile in self.placas.items():tile.setChecked(key==identifier)

    def escolher(self,identifier,comecar=None):
        self._marcar(identifier);state=conexoes.estado(identifier)['estado'];self.folha.mostrar(identifier,comecar if comecar is not None else conexoes.CATALOGO[identifier]['jeito'] in ('janela','auto') and state in ('desligada','expirou','ausente'));self.rolo.ensureWidgetVisible(self.placas[identifier])

    def atualizar(self):
        names={'ligada':('Ligada','ok'),'expirou':('Entrar de novo','aviso'),'ligando':('Conectando…','aviso'),'falta':('Falta um passo','aviso'),'desligada':('Ligar','quieto'),'ausente':('Não está neste computador','quieto')}
        rows=conexoes.lista(True);self.recado.setVisible(bool(self.recado.text()))
        if rows==getattr(self,'_rows',None):return
        self._rows=rows
        for row in rows:
            text,tone=names[row['estado']];account=row['conta'];self.placas[row['id']].por_estado((account or text) if row['estado']=='ligada' else 'Digite o PIN' if account.startswith('Digite o PIN') else 'Grátis · ligar' if row['estado']=='desligada' and conexoes.CATALOGO[row['id']].get('gratis') else text,tone,row['estado']=='ausente')
        self.filtrar()

    def filtrar(self):
        from core.poder import plain
        wanted=plain(self.busca.text());chosen=next((key for key,button in self.filtro.botoes.items() if button.isChecked()),'todas');state={row['id']:row['estado'] for row in conexoes.lista(True)}
        self._estoque(chosen=='Inteligência' or 'ia' in wanted.split())
        for category,(title,holder,ids) in self.grupos.items():
            some=False
            for key in ids:
                item=conexoes.CATALOGO[key];show=(chosen=='todas' or chosen=='ligadas' and state[key] in ('ligada','expirou','ligando','falta') or chosen==category) and (not wanted or wanted in plain(item['nome']+' '+item['para']+' '+' '.join(item.get('falas',()))));self.placas[key].setVisible(show);some|=show
            title.setVisible(some);holder.setVisible(some);holder.layout().invalidate();holder.updateGeometry()

    def _estoque(self,show):
        """Em IA: quantas somam e quais gratuitas ainda faltam. Nas outras, o recado some."""
        if not show:
            if getattr(self,'_dizendo',False):self._dizendo=False;self.recado.setText('');self.recado.hide()
            return
        from core.servicos import cerebros
        now=cerebros.resumo();count=len(now['ligadas']);self._dizendo=True
        self.recado.setText((f"{count} {'IAs somam' if count>1 else 'IA soma'} com o Gemini. Quando uma fica sem cota, a próxima assume sozinha." if count else 'Só o Gemini por enquanto. Cada IA grátis que você ligar aumenta o estoque; quando uma cansa, a próxima assume sozinha.')+(' Grátis que ainda dá para ligar: '+', '.join(now['faltam'])+'.' if now['faltam'] else ''));self.recado.show()

    def ligou(self,identifier,account):
        """Avisa a conversa e, na primeira chave, oferece levar tudo na conta."""
        item=conexoes.CATALOGO[identifier];speak=getattr(getattr(self.hub.window,'_jarvis_ui',None),'on_connection_ready',None)
        if callable(speak):speak(f"[CONEXÃO PRONTA] {item['nome']} acabou de ser ligado{' ('+account+')' if account else ''}. {item['para']} Diga em uma frase curta que está pronto e dê um exemplo do que a pessoa já pode pedir.")
        from core.nuvem import desligada,nuvem
        try:now=nuvem().estado()
        except Exception:return
        if item['jeito']!='auto' and not desligada() and not now['pin'] and not now.get('trancados') and not getattr(PaginaConexoes,'_ofereceu',False):
            PaginaConexoes._ofereceu=True;QTimer.singleShot(1500,self._oferecer_pin)

    def _oferecer_pin(self):
        if not self.isVisible():return
        from core.nuvem_ui import PinCard
        PinCard(self.window()).exec();self.faixa.refresh()

    def refresh(self):
        """A janela chama a cada segundo; quatro bastam para o que muda sozinho."""
        import time
        if time.monotonic()-getattr(self,'_at',-9)<4:return
        self._at=time.monotonic();self.faixa.refresh();self.atualizar()
