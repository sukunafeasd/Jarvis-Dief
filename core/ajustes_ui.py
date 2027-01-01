"""Pagina de Ajuste fino: perfis prontos em cima, cada opcao embaixo. Tudo vale na hora."""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QComboBox,QHBoxLayout,QLabel,QVBoxLayout,QWidget
from core import ajustes
from core.placas_ui import Grade,Placa,Segmentos,rolagem
from core.settings_components import SettingsSection,field_label

CORES={'equilibrado':'#7ee0ff','turbo':'#ffd24a','parceiro':'#ff9ecb','trabalho':'#9ab8ff','gamer':'#b18cff','silencioso':'#8fa8c8','economico':'#7df0a8'}
ICONES={'Conversa':'message-circle','Cérebro':'brain','Autonomia':'shield-check','Avisos':'bell','Holograma e Astral':'orbit','Ferramentas':'wrench'}
SOBRE={'Conversa':'Como ele fala e escuta.','Cérebro':'Quem pensa nas tarefas de vários passos.','Autonomia':'O que ele faz sem perguntar. Compra e pagamento sempre perguntam.','Avisos':'Quando ele chama você.','Holograma e Astral':'O jeito dele na tela.','Ferramentas':'O que ele abre quando você não diz onde.'}


class PaginaAjustes(QWidget):
    def __init__(self,hub):
        super().__init__();self.hub=hub;self.campos={};outer=QVBoxLayout(self);outer.setContentsMargins(0,0,0,0);outer.setSpacing(8);self.aviso=QLabel();self.aviso.setObjectName('settingsMeta');self.aviso.setWordWrap(True);outer.addWidget(self.aviso);body=QWidget();page=QVBoxLayout(body);page.setContentsMargins(2,0,8,16);page.setSpacing(14)
        holder=QWidget();grid=Grade(holder,largura=218,altura=98);self.perfis={}
        for key,(name,icon,text,_) in ajustes.PERFIS.items():tile=Placa(name,text,icon,CORES[key]);tile.clicked.connect(lambda _=False,k=key:self._perfil(k));grid.addWidget(tile);self.perfis[key]=tile
        page.addWidget(holder)
        for group in ajustes.GRUPOS:
            section=SettingsSection(group.upper(),SOBRE[group],ICONES[group]);page.addWidget(section)
            for key,item in ajustes.AJUSTES.items():
                if item['grupo']!=group:continue
                options=ajustes.opcoes(key);wide=sum(len(label) for _,label in options)>58 or len(options)>5
                if wide:
                    field=QComboBox();field.setMaximumWidth(360);field.setAccessibleName(item['titulo']);[field.addItem(label,value) for value,label in options];field.activated.connect(lambda _=0,k=key,f=field:self._mudar(k,f.currentData()))
                else:field=Segmentos(options,item['titulo']);field.escolhido.connect(lambda value,k=key:self._mudar(k,value))
                section.form.addRow(field_label(item['titulo'],item['para'],item['icone']),field);self.campos[key]=field
        page.addStretch();outer.addWidget(rolagem(body),1);self.load()

    def load(self):
        for key,field in self.campos.items():
            value=ajustes.valor(key)
            if isinstance(field,QComboBox):
                field.blockSignals(True);fresh=ajustes.opcoes(key)
                if [field.itemData(n) for n in range(field.count())]!=[name for name,_ in fresh]:field.clear();[field.addItem(label,name) for name,label in fresh]
                if field.findData(value)<0:field.addItem(ajustes.rotulo(key,value),value)
                field.setCurrentIndex(field.findData(value));field.blockSignals(False)
            else:field.marcar(value)
        now=ajustes.perfil_atual()
        for key,tile in self.perfis.items():tile.setChecked(key==now);tile.por_estado('Em uso' if key==now else '','ok' if key==now else 'quieto')
        if not self.aviso.text():self.aviso.setText('Vale na hora e segue a sua conta. Falando também funciona: “fala mais devagar”, “não perturbe das 22 às 7”, “modo turbo”.')

    def _mudar(self,key,value):
        try:ajustes.mudar(**{key:value});self.aviso.setText(ajustes.AJUSTES[key]['titulo']+': '+ajustes.rotulo(key)+'.')
        except (ValueError,OSError) as error:self.aviso.setText(str(error))
        self.load()

    def _perfil(self,key):
        try:ajustes.perfil(key);self.aviso.setText('Perfil '+ajustes.PERFIS[key][0]+' em uso. '+ajustes.PERFIS[key][2])
        except (ValueError,OSError) as error:self.aviso.setText(str(error))
        self.load()

    def refresh(self):
        now={key:ajustes.valor(key) for key in ajustes.AJUSTES}
        if now!=getattr(self,'_now',None):self._now=now;self.load()
