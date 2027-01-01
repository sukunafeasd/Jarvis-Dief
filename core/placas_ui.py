"""Pecas das paginas novas: placa clicavel, grade, folha lateral e escolha em botoes."""
from PyQt6.QtCore import QEasingCurve,QPropertyAnimation,QRect,QRectF,QSize,Qt,pyqtProperty,pyqtSignal
from PyQt6.QtGui import QColor,QFont,QFontMetrics,QLinearGradient,QPainter,QPen,QTextLayout
from PyQt6.QtWidgets import QAbstractButton,QFrame,QHBoxLayout,QLabel,QLayout,QPushButton,QScrollArea,QSizePolicy,QVBoxLayout,QWidget
from core import themes
from core.ui_assets import _symbol_pixmap,glyph,symbol_pixmap

TONS={'ok':'#3be39b','aviso':'#ffc45c','erro':'#ff8a84','quieto':''}


def cores():return themes.current()['colors']


def _luz(color):c=QColor(color);return (.3*c.red()+.59*c.green()+.11*c.blue())/255


def marca(name,color,size):
    """A marca na cor dela; branca demais ou escura demais para o fundo vira a cor do texto."""
    c=cores();return _symbol_pixmap(name,color if abs(_luz(color)-_luz(c['surface']))>.28 else c['text'],size)


class Grade(QLayout):
    """Colunas iguais que se ajustam a largura, com altura fixa."""
    def __init__(self,parent=None,largura=236,altura=112):super().__init__(parent);self.items=[];self.largura=largura;self.altura=altura;self.setContentsMargins(0,0,0,0);self.setSpacing(10)
    def addItem(self,item):self.items.append(item)
    def count(self):return len(self.items)
    def itemAt(self,index):return self.items[index] if 0<=index<len(self.items) else None
    def takeAt(self,index):return self.items.pop(index) if 0<=index<len(self.items) else None
    def expandingDirections(self):return Qt.Orientation(0)
    def hasHeightForWidth(self):return True
    def heightForWidth(self,width):return self._place(QRect(0,0,width,0),False)
    def sizeHint(self):return QSize(self.largura*3,self.heightForWidth(self.largura*3))
    def minimumSize(self):return QSize(self.largura,self.altura)
    def setGeometry(self,rect):super().setGeometry(rect);self._place(rect,True)
    def _place(self,rect,apply):
        gap=self.spacing();shown=[item for item in self.items if not (item.widget() and item.widget().isHidden())];columns=max(1,(rect.width()+gap)//(self.largura+gap));w=(rect.width()-gap*(columns-1))/columns
        if apply:
            for i,item in enumerate(shown):item.setGeometry(QRect(round(rect.x()+(i%columns)*(w+gap)),rect.y()+(i//columns)*(self.altura+gap),round(w),self.altura))
        rows=-(-len(shown)//columns);return rows*(self.altura+gap)-gap if rows else 0


class Fluxo(QLayout):
    """Pecas de larguras diferentes que quebram a linha quando falta espaco."""
    def __init__(self,parent=None):super().__init__(parent);self.items=[];self.setContentsMargins(0,0,0,0);self.setSpacing(6)
    addItem=Grade.addItem;count=Grade.count;itemAt=Grade.itemAt;takeAt=Grade.takeAt;expandingDirections=Grade.expandingDirections
    def hasHeightForWidth(self):return True
    def heightForWidth(self,width):return self._place(QRect(0,0,width,0),False)
    def sizeHint(self):return QSize(sum(item.sizeHint().width()+self.spacing() for item in self.items),max((item.sizeHint().height() for item in self.items),default=0))
    def minimumSize(self):return QSize(max((item.minimumSize().width() for item in self.items),default=0),max((item.sizeHint().height() for item in self.items),default=0))
    def setGeometry(self,rect):super().setGeometry(rect);self._place(rect,True)
    def _place(self,rect,apply):
        x,y,line,gap=rect.x(),rect.y(),0,self.spacing()
        for item in self.items:
            size=item.sizeHint()
            if x>rect.x() and x+size.width()>rect.right()+1:x=rect.x();y+=line+gap;line=0
            if apply:item.setGeometry(QRect(x,y,size.width(),size.height()))
            x+=size.width()+gap;line=max(line,size.height())
        return y+line-rect.y()


class Placa(QAbstractButton):
    """Marca, nome, para que serve e o estado, tudo em um botao so."""
    def __init__(self,titulo,texto,icone,cor='#5ed6ff',parent=None):
        super().__init__(parent);self.titulo=titulo;self.texto=texto;self.icone=icone;self.cor=cor;self.estado='';self.tom='quieto';self.apagada=False;self._lift=0.;self.setCursor(Qt.CursorShape.PointingHandCursor);self.setCheckable(True);self.setAccessibleName(titulo);self.setToolTip('')
        self.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed);self._motion=QPropertyAnimation(self,b'lift',self);self._motion.setDuration(170);self._motion.setEasingCurve(QEasingCurve.Type.OutCubic)

    @pyqtProperty(float)
    def lift(self):return self._lift
    @lift.setter
    def lift(self,value):self._lift=value;self.update()

    def _go(self,value):self._motion.stop();self._motion.setStartValue(self._lift);self._motion.setEndValue(value);self._motion.start()
    def enterEvent(self,event):self._go(1.);super().enterEvent(event)
    def leaveEvent(self,event):self._go(0.);super().leaveEvent(event)
    def focusInEvent(self,event):self._go(1.);super().focusInEvent(event)
    def focusOutEvent(self,event):self._go(0.);super().focusOutEvent(event)

    def por_estado(self,text,tone='quieto',apagada=False):
        if (text,tone,apagada)==(self.estado,self.tom,self.apagada):return
        self.estado=text;self.tom=tone;self.apagada=apagada;self.setAccessibleDescription(text);self.update()

    def paintEvent(self,_):
        from core.observatory_theme import form_path
        c=cores();theme=themes.current();p=QPainter(self);p.setRenderHints(QPainter.RenderHint.Antialiasing|QPainter.RenderHint.SmoothPixmapTransform);k=self._lift;on=self.isChecked();brand=QColor(self.cor)
        area=QRectF(self.rect()).adjusted(1.5,1.5,-1.5,-1.5);path=form_path(area,theme['form'],{'terminal':2,'plate':5,'retro':4,'soft':16}.get(theme['form'],11))
        base=QLinearGradient(area.topLeft(),area.bottomLeft());top=QColor(c['raised']);top.setAlpha(round(215+40*k));low=QColor(c['surface']);low.setAlpha(225);base.setColorAt(0,top);base.setColorAt(1,low);p.fillPath(path,base)
        glow=QColor(brand);glow.setAlpha(round((26 if self.tom=='ok' else 8)+30*k));wash=QLinearGradient(area.topLeft(),area.topRight());wash.setColorAt(0,glow);glow=QColor(brand);glow.setAlpha(0);wash.setColorAt(.62,glow);p.fillPath(path,wash)
        edge=QColor(c['accent']) if on or k>.02 else QColor(c['dim']);edge.setAlpha(255 if on else round(58+150*k));p.setPen(QPen(edge,1.6 if on else 1.1));p.drawPath(path)
        p.setOpacity(.5 if self.apagada else 1.);size=30;pad=16;p.drawPixmap(round(area.x()+pad),round(area.y()+15),marca(self.icone,self.cor,size))
        x=area.x()+pad+size+13;width=area.right()-x-12;font=QFont(self.font());font.setPixelSize(14);font.setWeight(QFont.Weight.DemiBold);p.setFont(font);p.setPen(QColor(c['text']));p.drawText(QRectF(x,area.y()+13,width,20),Qt.AlignmentFlag.AlignVCenter|Qt.AlignmentFlag.AlignLeft,QFontMetrics(font).elidedText(self.titulo,Qt.TextElideMode.ElideRight,round(width)))
        font.setPixelSize(12);font.setWeight(QFont.Weight.Normal);p.setFont(font);p.setPen(QColor(c['dim']));self._linhas(p,font,QRectF(x,area.y()+35,width,34),self.texto);p.setOpacity(1.)
        tone=QColor(TONS[self.tom] or c['dim']);tone=QColor(c['text']) if _luz(c['surface'])>.6 and self.tom!='quieto' else tone;y=area.bottom()-20
        if self.estado:
            if self.tom!='quieto':p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor(TONS[self.tom]));p.drawEllipse(QRectF(x,y+.5,7,7));p.setBrush(Qt.BrushStyle.NoBrush);x+=14
            font.setPixelSize(12);font.setWeight(QFont.Weight.Medium);p.setFont(font);p.setPen(tone);p.drawText(QRectF(x,y-7,area.right()-x-12,20),Qt.AlignmentFlag.AlignVCenter|Qt.AlignmentFlag.AlignLeft,QFontMetrics(font).elidedText(self.estado,Qt.TextElideMode.ElideRight,round(area.right()-x-12)))
        p.end()

    @staticmethod
    def _linhas(p,font,rect,text):
        """Duas linhas no maximo, a segunda com reticencias."""
        layout=QTextLayout(text,font);layout.beginLayout();y=rect.y();n=0
        while n<2:
            line=layout.createLine()
            if not line.isValid():break
            line.setLineWidth(rect.width());piece=text[line.textStart():line.textStart()+line.textLength()]
            if n==1:piece=QFontMetrics(font).elidedText(text[line.textStart():],Qt.TextElideMode.ElideRight,round(rect.width()))
            p.drawText(QRectF(rect.x(),y,rect.width(),17),Qt.AlignmentFlag.AlignVCenter|Qt.AlignmentFlag.AlignLeft,piece.strip());y+=16;n+=1
        layout.endLayout()

    def sizeHint(self):return QSize(236,112)


class Segmentos(QWidget):
    """Poucas opcoes lado a lado; a escolhida fica acesa."""
    escolhido=pyqtSignal(str)
    def __init__(self,opcoes,nome='',parent=None):
        super().__init__(parent);self.botoes={};row=Fluxo(self);policy=QSizePolicy(QSizePolicy.Policy.Preferred,QSizePolicy.Policy.Preferred);policy.setHeightForWidth(True);self.setSizePolicy(policy)
        for value,label in opcoes:
            button=QPushButton(label);button.setCheckable(True);button.setObjectName('segmento');button.setCursor(Qt.CursorShape.PointingHandCursor);button.setAccessibleName(nome+': '+label);button.clicked.connect(lambda _=False,v=value:self._pick(v));row.addWidget(button);self.botoes[value]=button
    def _pick(self,value):self.marcar(value);self.escolhido.emit(value)
    def marcar(self,value):
        for key,button in self.botoes.items():button.setChecked(key==value)


def rolagem(body):
    area=QScrollArea();area.setWidgetResizable(True);area.setFrameShape(QFrame.Shape.NoFrame);area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff);area.setWidget(body);return area


class ComFolha(QWidget):
    """Pagina com a folha ao lado; em janela estreita, uma de cada vez."""
    def montar_par(self,left,folha):
        outer=QHBoxLayout(self);outer.setContentsMargins(0,0,0,0);outer.setSpacing(14);self.lado=QWidget();self.lado.setLayout(left);outer.addWidget(self.lado,1);outer.addWidget(folha);self._folha=folha;folha.mudou.connect(self.acertar)
    def acertar(self):
        tight=self.width()<760;shown=not self._folha.isHidden();self._folha.setMaximumWidth(16777215 if tight else 352);self._folha.setMinimumWidth(280 if tight else 352);self.lado.setVisible(not (tight and shown))
    def resizeEvent(self,event):super().resizeEvent(event);self.acertar()


class Folha(QFrame):
    """Painel da direita: marca, explicacao e acoes do que foi escolhido."""
    fechada=pyqtSignal();mudou=pyqtSignal()
    def showEvent(self,event):super().showEvent(event);self.mudou.emit()
    def hideEvent(self,event):super().hideEvent(event);self.mudou.emit()
    def __init__(self,parent=None):
        super().__init__(parent);self.setObjectName('folha');self.setMinimumWidth(352);self.setMaximumWidth(352);outer=QVBoxLayout(self);outer.setContentsMargins(0,0,0,0);body=QWidget();self.box=QVBoxLayout(body);self.box.setContentsMargins(20,16,20,18);self.box.setSpacing(12);outer.addWidget(rolagem(body))
        top=QHBoxLayout();top.setSpacing(12);self.marca=QLabel();self.marca.setFixedSize(40,40);top.addWidget(self.marca);self.nome=QLabel();self.nome.setObjectName('folhaTitulo');self.nome.setWordWrap(True);top.addWidget(self.nome,1)
        close=QPushButton();close.setObjectName('settingsClose');close.setIcon(glyph('x'));close.setFixedSize(30,30);close.setAccessibleName('Fechar');close.clicked.connect(self.fechar);top.addWidget(close,0,Qt.AlignmentFlag.AlignTop);self.box.addLayout(top)
        self.texto=self.linha('','folhaTexto');self.hide()
    def linha(self,text,name='settingsMeta'):
        label=QLabel(text);label.setObjectName(name);label.setWordWrap(True);label.setTextFormat(Qt.TextFormat.PlainText);self.box.addWidget(label);return label
    def botao(self,text,icon,action,principal=False):
        button=QPushButton(text);button.setIcon(glyph(icon));button.setCursor(Qt.CursorShape.PointingHandCursor);button.clicked.connect(lambda _=False:action())
        if principal:button.setObjectName('folhaPrincipal')
        self.box.addWidget(button);return button
    def cabeca(self,titulo,texto,icone,cor):self.marca.setPixmap(marca(icone,cor,38));self.nome.setText(titulo);self.texto.setText(texto)
    def fechar(self):self.hide();self.fechada.emit()

