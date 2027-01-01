"""Pagina de Habilidades: ver, usar, desligar e criar."""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QHBoxLayout,QLabel,QLineEdit,QPushButton,QTextEdit,QVBoxLayout,QWidget
from core import habilidades
from core.placas_ui import ComFolha,Folha,Grade,Placa,rolagem
from core.settings_components import LightSwitch
from core.ui_assets import glyph

CORES={'Suas':'#ffd24a','Dia a dia':'#7ee0ff','Modos':'#b9a2ff','Computador':'#7df0c4','Internet':'#8fb8ff','Escrever e aprender':'#ffb58a','Casa e mídia':'#ff9ecb'}


class FolhaHabilidade(Folha):
    def __init__(self,page):
        super().__init__(page);self.page=page;self.row=None;self.exemplo=self.linha('','folhaEstado');self.usar=self.botao('Usar agora','play',self._usar,True);line=QHBoxLayout();text=QLabel('Ligada');text.setObjectName('fieldTitle');line.addWidget(text,1);self.chave=LightSwitch();self.chave.setAccessibleName('Habilidade ligada');self.chave.toggled.connect(self._ligar);line.addWidget(self.chave);self.box.addLayout(line)
        self.nome_campo=QLineEdit();self.nome_campo.setPlaceholderText('Nome, como você vai chamar');self.nome_campo.setAccessibleName('Nome da habilidade');self.nome_campo.setMaxLength(60);self.box.addWidget(self.nome_campo);self.passos=QTextEdit();self.passos.setPlaceholderText('O que ele deve fazer, na ordem. Exemplo:\nvê o preço do dólar, lê as notícias de economia e mostra um resumo na tela.');self.passos.setAccessibleName('Passos da habilidade');self.passos.setMinimumHeight(150);self.box.addWidget(self.passos)
        self.salvar=self.botao('Salvar habilidade','save',self._salvar,True);self.apagar=self.botao('Apagar','trash-2',self._apagar);self.aviso=self.linha('','folhaDica');self.box.addStretch()

    def _modo(self,editar,nova=False):
        for widget in (self.nome_campo,self.passos,self.salvar):widget.setVisible(editar)
        self.apagar.setVisible(editar and not nova);self.usar.setVisible(not nova);self.exemplo.setVisible(not nova)

    def mostrar(self,row):
        self.row=row;self.cabeca(row['nome'],row['para'],row['icone'],CORES[row['grupo']]);self.exemplo.setText('Diga: '+row['exemplo']);self.chave.blockSignals(True);self.chave.setChecked(row['ativa']);self.chave.blockSignals(False);self.chave.show();self.usar.setEnabled(row['ativa']);self._modo(row['minha']);self.aviso.setText(f"Usada {row['usos']} {'vez' if row['usos']==1 else 'vezes'}." if row['usos'] else '')
        if row['minha']:self.nome_campo.setText(row['nome']);self.passos.setPlainText(row['passos'])
        self.show()

    def nova(self):
        self.row=None;self.cabeca('Nova habilidade','Escreva uma vez. Depois é só chamar pelo nome. Você também pode criar falando: “cria uma habilidade chamada…”.','wand-sparkles',CORES['Suas']);self.nome_campo.clear();self.passos.clear();self.aviso.setText('');self._modo(True,True);self.chave.hide();self.show();self.nome_campo.setFocus()

    def _usar(self):
        send=getattr(self.page.hub.window,'on_text_command',None)
        if not callable(send):self.aviso.setText('O Jarvis ainda está acordando.');return
        import threading
        said=self.row['exemplo'].split('", "')[0].strip('"') if not self.row['minha'] else 'usa a habilidade '+self.row['nome'];threading.Thread(target=send,args=(said,),daemon=True).start();self.page.hub.close()

    def _ligar(self,on):
        if self.row:habilidades.ativar(self.row['id'],on);self.usar.setEnabled(on);self.page.montar(self.row['id'])

    def _salvar(self):
        try:item=habilidades.criar(self.nome_campo.text(),self.passos.toPlainText())
        except ValueError as error:self.aviso.setText(str(error));return
        if self.row and self.row['minha'] and self.row['id']!=item['id']:habilidades.apagar(self.row['id'])
        self.page.montar(item['id']);self.mostrar(next(row for row in habilidades.todas() if row['id']==item['id']));self.aviso.setText('Salva. Já pode chamar pelo nome.')

    def _apagar(self):
        if self.row and self.row['minha']:habilidades.apagar(self.row['id']);self.fechar();self.page.montar()


class PaginaHabilidades(ComFolha):
    def __init__(self,hub):
        super().__init__();self.hub=hub;self.placas={};left=QVBoxLayout();left.setContentsMargins(0,0,0,0);left.setSpacing(10);self.folha=FolhaHabilidade(self);self.montar_par(left,self.folha);top=QHBoxLayout();self.conta=QLabel();self.conta.setObjectName('settingsMeta');top.addWidget(self.conta,1)
        self.busca=QLineEdit();self.busca.setPlaceholderText('Procurar');self.busca.setAccessibleName('Procurar habilidade');self.busca.setMaximumWidth(210);self.busca.addAction(glyph('search'),QLineEdit.ActionPosition.LeadingPosition);self.busca.textChanged.connect(self.filtrar);top.addWidget(self.busca);new=QPushButton('Criar habilidade');new.setIcon(glyph('circle-plus'));new.setObjectName('folhaPrincipal');new.clicked.connect(self._nova);top.addWidget(new);left.addLayout(top)
        body=QWidget();self.corpo=QVBoxLayout(body);self.corpo.setContentsMargins(2,0,8,16);self.corpo.setSpacing(8);left.addWidget(rolagem(body),1);self.folha.fechada.connect(lambda:self._marcar(None));self.montar()

    def montar(self,chosen=None):
        """Refaz a grade: habilidade nova aparece na hora."""
        while self.corpo.count():
            row=self.corpo.takeAt(0)
            if row.widget():row.widget().hide();row.widget().deleteLater()
        rows=habilidades.todas();self.placas={};self.grupos={};self.conta.setText(f"{sum(row['ativa'] for row in rows)} habilidades ligadas. Ele escolhe sozinho pela sua fala.")
        for group in CORES:
            inside=[row for row in rows if row['grupo']==group]
            if not inside:continue
            title=QLabel(group);title.setObjectName('grupoPlacas');self.corpo.addWidget(title);holder=QWidget();grid=Grade(holder,altura=98);self.corpo.addWidget(holder);self.grupos[group]=(title,holder,inside)
            for row in inside:
                tile=Placa(row['nome'],row['para'],row['icone'],CORES[group]);tile.por_estado(row['exemplo'].split('", "')[0].strip('"') if row['ativa'] else 'Desligada','quieto',not row['ativa']);tile.clicked.connect(lambda _=False,key=row['id']:self.escolher(key));grid.addWidget(tile);self.placas[row['id']]=tile
        self.corpo.addStretch();self._marcar(chosen);self.filtrar()

    def _marcar(self,identifier):
        for key,tile in self.placas.items():tile.setChecked(key==identifier)

    def escolher(self,identifier):self._marcar(identifier);self.folha.mostrar(next(row for row in habilidades.todas() if row['id']==identifier))
    def _nova(self):self._marcar(None);self.folha.nova()

    def filtrar(self):
        from core.poder import plain
        wanted=plain(self.busca.text())
        for title,holder,rows in self.grupos.values():
            some=False
            for row in rows:show=not wanted or wanted in plain(row['nome']+' '+row['para']+' '+row['exemplo']);self.placas[row['id']].setVisible(show);some|=show
            title.setVisible(some);holder.setVisible(some);holder.layout().invalidate();holder.updateGeometry()

    def refresh(self):pass
