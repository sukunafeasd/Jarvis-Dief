"""Painel do modo Seguranca: leituras reais, fonte, horario e proximos passos.

Os fatos antes so apareciam enquanto a voz os narrava. Aqui ficam legiveis sem
som e sem cena 3D. Os botoes enviam os mesmos pedidos que a pessoa faria por
texto; a confirmacao continua sendo exigida pelo servico.
"""
from datetime import datetime
from PyQt6.QtCore import Qt,pyqtSignal,QRectF
from PyQt6.QtGui import QColor,QPainter,QLinearGradient
from PyQt6.QtWidgets import QGridLayout,QHBoxLayout,QLabel,QPushButton,QScrollArea,QVBoxLayout,QWidget

from core.accentuation import accent
from core.hud_glass import PinnedPreviewFrame
from core.settings_components import StatusLabel
from core.settings_style import SETTINGS_STYLE
from core.ui_assets import symbol_pixmap

NAMES={'defender':('Microsoft Defender','shield-check'),'threats':('Ameaças detectadas','shield-alert'),'firewall':('Firewall','layers'),
    'services':('Serviços','cpu'),'startup':('Inicialização','power'),'events':('Eventos críticos','triangle-alert')}
STAGES={'telemetry':'recursos','defender':'Defender','threats':'ameaças','firewall':'firewall','services':'serviços','startup':'inicialização','events':'eventos','complete':'conclusão'}
ACTIONS=(('Analisar de novo','atualize o diagnóstico'),('Verificação rápida','varredura rápida'),('Limpeza segura','limpeza segura'),('Cofre de cópias','mostrar cofre'))


def explain(identifier,detail):
    """Leitura em frase; dado ausente e dito como ausente, nunca como normal."""
    if not isinstance(detail,dict):return accent(str(detail)) if detail else 'Sem dados desta fonte.'
    if identifier=='defender':
        if detail.get('enabled') and detail.get('realtime'):return 'Ativo, com proteção em tempo real.'
        return 'Instalado, mas a proteção em tempo real está desligada.' if detail.get('enabled') else 'Desligado ou substituído por outro antivírus.'
    if identifier=='threats':
        count=detail.get('active',0);return 'Nenhuma ameaça ativa registrada.' if not count else f'{count} '+('ameaça ativa' if count==1 else 'ameaças ativas')+'. Abra a Segurança do Windows.'
    if identifier=='firewall':return f"{detail.get('enabled',0)} de {detail.get('count',0)} perfis de rede protegidos."
    if 'value' in detail:return f"{detail.get('resource','Recurso')} em {detail['value']}%, acima do limite de {detail.get('threshold')}%."
    if 'count' in detail:
        count=detail['count'];extra=detail.get('stopped')
        if identifier=='events':return 'Nenhum evento crítico recente.' if not count else f'{count} eventos críticos recentes no registro do Windows.'
        return f'{count} itens'+(f', {extra} parados' if extra else '')+'.'
    return ' · '.join(f'{key}: {value}' for key,value in detail.items())


class Gauge(QWidget):
    """Medida real em barra; sem leitura mostra traco, nao zero."""
    def __init__(self,label):
        super().__init__();self.label=label;self.value=None;self.setMinimumHeight(46);self.setAccessibleName(label)
    def set_value(self,value):
        value=float(value) if isinstance(value,(int,float)) else None
        if value!=self.value:self.value=value;self.setAccessibleDescription('sem leitura' if value is None else f'{value:.0f}%');self.update()
    def paintEvent(self,event):
        p=QPainter(self);p.setRenderHint(QPainter.RenderHint.Antialiasing);w=self.width()
        p.setPen(QColor('#87b1cb'));p.drawText(QRectF(0,0,w,18),Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter,self.label)
        p.setPen(QColor('#e1f2ff'));p.drawText(QRectF(0,0,w,18),Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignVCenter,'sem leitura' if self.value is None else f'{self.value:.0f}%')
        track=QRectF(.5,26.5,w-1,9);p.setPen(QColor('#285f80'));p.setBrush(QColor('#031321'));p.drawRoundedRect(track,4,4)
        if self.value is not None:
            fill=QRectF(track.x()+1,track.y()+1,max(4,(track.width()-2)*min(100,self.value)/100),7);tone=QLinearGradient(fill.topLeft(),fill.topRight())
            colors=('#0877bd','#29c7ff','#b8f4ff') if self.value<75 else ('#a8641f','#ffb35c','#ffe3b8') if self.value<90 else ('#9b2230','#ff5865','#ffc2c7')
            for at,color in zip((0,.7,1),colors):tone.setColorAt(at,QColor(color))
            p.setPen(Qt.PenStyle.NoPen);p.setBrush(tone);p.drawRoundedRect(fill,3,3)
        p.end()


class SecurityPanel(PinnedPreviewFrame):
    requested=pyqtSignal(str)

    def __init__(self,parent=None):
        super().__init__(parent);self.set_accent('#ff6572');self.setStyleSheet(SETTINGS_STYLE);self.setAccessibleName('Diagnóstico de segurança');self._signature=None
        outer=QVBoxLayout(self);outer.setContentsMargins(26,22,26,22);outer.setSpacing(12)
        head=QHBoxLayout();mark=QLabel();mark.setPixmap(symbol_pixmap('shield-check','#ff8791',24));head.addWidget(mark)
        title=QLabel('SEGURANÇA');title.setObjectName('sectionHeading');head.addWidget(title);head.addStretch()
        self.when=QLabel();self.when.setObjectName('settingsMeta');head.addWidget(self.when);outer.addLayout(head)
        self.summary=QLabel();self.summary.setWordWrap(True);self.summary.setStyleSheet('font-size:17px;color:#edfaff;');outer.addWidget(self.summary)
        gauges=QHBoxLayout();gauges.setSpacing(18);self.gauges={}
        for key,label in (('cpu_percent','Processador'),('memory_percent','Memória'),('disk_percent','Disco do sistema')):
            self.gauges[key]=Gauge(label);gauges.addWidget(self.gauges[key],1)
        outer.addLayout(gauges)
        area=QScrollArea();area.setWidgetResizable(True);holder=QWidget();self.list=QVBoxLayout(holder);self.list.setContentsMargins(0,4,8,4);self.list.setSpacing(10);area.setWidget(holder);outer.addWidget(area,1)
        self.question=QLabel();self.question.setWordWrap(True);self.question.setStyleSheet('color:#ffcb6d;font-size:13px;');outer.addWidget(self.question)
        answer=QHBoxLayout();answer.addStretch();self.no=QPushButton('Cancelar');self.yes=QPushButton('Confirmar');self.yes.setObjectName('primaryAction')
        self.no.clicked.connect(lambda:self.requested.emit('cancelar'));self.yes.clicked.connect(lambda:self.requested.emit('sim'));answer.addWidget(self.no);answer.addWidget(self.yes);outer.addLayout(answer)
        grid=QGridLayout();grid.setSpacing(8);self.buttons=[]
        for index,(label,command) in enumerate(ACTIONS):
            button=QPushButton(label);button.clicked.connect(lambda _=False,c=command:self.requested.emit(c));grid.addWidget(button,index//4,index%4);self.buttons.append(button)
        self.monitor=QPushButton('Monitorar');self.monitor.clicked.connect(lambda:self.requested.emit('desativar monitoramento' if self._monitoring else 'monitorar'));self._monitoring=False
        grid.addWidget(self.monitor,1,0);outer.addLayout(grid)
        for button in self.findChildren(QPushButton):button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._ask(None)

    def _ask(self,text):
        for widget in (self.question,self.yes,self.no):widget.setVisible(bool(text))
        self.question.setText(accent(text or ''))
        for button in (*self.buttons,self.monitor):button.setVisible(not text)

    def update_state(self,payload):
        state=payload.get('state') or {};result=payload.get('result') or {};scan=state.get('scan') or {};telemetry=state.get('telemetry') or {}
        for key,gauge in self.gauges.items():gauge.set_value(telemetry.get(key))
        if result.get('mode')=='question':self._ask(result.get('speech'))
        elif not state.get('confirmation_pending') and result or not state.get('confirmation_pending'):self._ask(None)
        self._monitoring=bool((state.get('monitor') or {}).get('enabled'));self.monitor.setText('Parar monitoramento' if self._monitoring else 'Monitorar')
        findings=state.get('findings') or []
        if scan.get('running'):
            self.summary.setText(f"Analisando {STAGES.get(scan.get('stage'),'o computador')}… {scan.get('completed',0)} de {scan.get('total',0)} etapas.")
        else:
            missing=sum(1 for item in findings if not isinstance(item.get('detail'),dict));critical=sum(1 for item in findings if item.get('severity')=='critical')
            attention=sum(1 for item in findings if item.get('severity')=='warning' and isinstance(item.get('detail'),dict))
            text='Há ameaças que precisam de você.' if critical else f'{attention} '+('ponto pede' if attention==1 else 'pontos pedem')+' atenção.' if attention else 'Nenhum problema nas fontes consultadas.' if findings and missing<len(findings) else 'Nenhuma fonte de segurança respondeu.' if findings else 'Aguardando a primeira análise.'
            if missing and missing<len(findings):text+=f' {missing} '+('fonte não respondeu.' if missing==1 else 'fontes não responderam.')
            if result.get('mode') not in (None,'question','activation','diagnostic','scan_wait') and result.get('speech'):text=accent(result['speech'])
            self.summary.setText(text)
        finished=scan.get('finished_at')
        try:self.when.setText('Consulta de '+datetime.fromisoformat(finished).astimezone().strftime('%H:%M:%S') if finished else '')
        except (TypeError,ValueError):self.when.setText('')
        operations=state.get('operations') or []
        signature=repr((findings,operations,state.get('monitor')))
        if signature==self._signature:return
        self._signature=signature
        while self.list.count():
            item=self.list.takeAt(0)
            if item.widget():item.widget().deleteLater()
        for item in findings:
            identifier=str(item.get('id',''));name,icon=NAMES.get(identifier,(accent(str(item.get('title') or 'Observação')),'activity'));known=isinstance(item.get('detail'),dict)
            tone={'critical':'error','warning':'notice'}.get(item.get('severity'),'ok') if known else 'muted'
            self._row(name,explain(identifier,item.get('detail')),icon,tone)
        for operation in operations[-3:]:
            state_name={'running':'em andamento','pending':'aguardando','completed':'comando concluído','failed':'falhou','partial':'parcial'}.get(operation.get('state'),str(operation.get('state','')))
            self._row('Operação do Windows',state_name.capitalize()+(f" · código {operation['exit_code']}" if operation.get('exit_code') not in (None,0) else ''),'cpu','error' if operation.get('state')=='failed' else 'notice')
        self.list.addStretch()

    def _row(self,name,text,icon,tone):
        row=QWidget();line=QHBoxLayout(row);line.setContentsMargins(0,0,0,0);line.setSpacing(12)
        mark=QLabel();mark.setPixmap(symbol_pixmap(icon,size=20));mark.setFixedWidth(26);line.addWidget(mark,0,Qt.AlignmentFlag.AlignTop)
        texts=QVBoxLayout();texts.setSpacing(2);title=QLabel(name);title.setObjectName('fieldTitle');texts.addWidget(title)
        detail=StatusLabel();detail.setObjectName('connectionState');detail.setProperty('tone',tone);detail.setWordWrap(True);detail.setText(text);texts.addWidget(detail);line.addLayout(texts,1);self.list.addWidget(row)

    def place(self,width,height,reserved):
        w=min(720,int(width*.46));h=min(620,height-reserved-110);self.setGeometry(width-w-int(width*.04),max(84,(height-reserved-h)//2+20),w,max(300,h))
