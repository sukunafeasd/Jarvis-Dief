"""Conta do Painel e galeria de temas: o que muda aqui muda no site, e o contrario."""
from PyQt6.QtCore import QEasingCurve,QPropertyAnimation,QRectF,QSize,Qt,pyqtProperty,pyqtSignal
from PyQt6.QtGui import QColor,QFont,QLinearGradient,QPainter,QPainterPath,QPen,QPixmap
from PyQt6.QtWidgets import QAbstractButton,QHBoxLayout,QLabel,QLayout,QPushButton,QScrollArea,QSizePolicy,QVBoxLayout,QWidget
from core import themes
from core.settings_components import SettingsSection
from core.ui_assets import glyph

PREVIEWS=themes.ROOT/'resources/temas/previas'


class FlowGrid(QLayout):
    """Colunas iguais que se ajustam a largura."""
    def __init__(self,parent=None,width=210,ratio=.64):
        super().__init__(parent);self.items=[];self.cell=width;self.ratio=ratio;self.setContentsMargins(0,4,0,0);self.setSpacing(12)
    def addItem(self,item):self.items.append(item)
    def count(self):return len(self.items)
    def itemAt(self,index):return self.items[index] if 0<=index<len(self.items) else None
    def takeAt(self,index):return self.items.pop(index) if 0<=index<len(self.items) else None
    def expandingDirections(self):return Qt.Orientation(0)
    def hasHeightForWidth(self):return True
    def heightForWidth(self,width):return self._place(QRectF(0,0,width,0),False)
    def sizeHint(self):return QSize(self.cell*4,self.heightForWidth(self.cell*4))
    def minimumSize(self):return QSize(self.cell,round(self.cell*self.ratio))
    def setGeometry(self,rect):super().setGeometry(rect);self._place(QRectF(rect),True)
    def _place(self,rect,apply):
        gap=self.spacing();top=self.contentsMargins().top();columns=max(1,int((rect.width()+gap)//(self.cell+gap)));w=(rect.width()-gap*(columns-1))/columns;h=round(w*self.ratio)
        if apply:
            for i,item in enumerate(self.items):item.setGeometry(QRectF(rect.x()+(i%columns)*(w+gap),rect.y()+top+(i//columns)*(h+gap),w,h).toRect())
        rows=-(-len(self.items)//columns) if self.items else 0;return round(top+rows*(h+gap)-gap) if rows else 0


class ThemeTile(QAbstractButton):
    """Previa real do mundo de um tema, com o recorte e a cor dele."""
    def __init__(self,theme,parent=None):
        super().__init__(parent);self.theme=theme;self.locked=False;self._lift=0.;self._image=None;self.setCheckable(True);self.setCursor(Qt.CursorShape.PointingHandCursor);self.setAccessibleName('Tema '+theme['name']);self.setToolTip(theme['name'])
        self.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Expanding);self._motion=QPropertyAnimation(self,b'lift',self);self._motion.setDuration(220);self._motion.setEasingCurve(QEasingCurve.Type.OutCubic)

    @pyqtProperty(float)
    def lift(self):return self._lift
    @lift.setter
    def lift(self,value):self._lift=value;self.update()

    def _go(self,value):self._motion.stop();self._motion.setStartValue(self._lift);self._motion.setEndValue(value);self._motion.start()
    def enterEvent(self,event):self._go(1.);super().enterEvent(event)
    def leaveEvent(self,event):self._go(0.);super().leaveEvent(event)

    def paintEvent(self,event):
        from core.observatory_theme import form_path
        c=self.theme['colors'];p=QPainter(self);p.setRenderHints(QPainter.RenderHint.Antialiasing|QPainter.RenderHint.SmoothPixmapTransform);k=self._lift
        area=QRectF(self.rect()).adjusted(4-2*k,4-2*k,-4+2*k,-4+2*k);path=form_path(area,self.theme['form'],{'terminal':2,'plate':6,'retro':4,'soft':18}.get(self.theme['form'],12))
        if self._image is None:self._image=QPixmap(str(PREVIEWS/(self.theme['id']+'.jpg')))
        p.save();p.setClipPath(path);p.fillRect(area,QColor(c['bg']))
        if not self._image.isNull():
            w=area.width()*(1+.07*k);h=w*self._image.height()/self._image.width();h,w=(h,w) if h>=area.height() else (area.height(),area.height()*self._image.width()/self._image.height())
            p.drawPixmap(QRectF(area.center().x()-w/2,area.center().y()-h/2,w,h),self._image,QRectF(self._image.rect()))
        shade=QLinearGradient(0,area.bottom()-area.height()*.5,0,area.bottom());dark=QColor(c['bg']);dark.setAlpha(0);shade.setColorAt(0,dark);dark=QColor(c['bg']);dark.setAlpha(235);shade.setColorAt(1,dark);p.fillRect(area,shade);p.restore()
        family=themes.FONTS[self.theme['font']][1];font=QFont(family);font.setPixelSize(15);p.setFont(font);p.setPen(QColor(c['text']))
        p.drawText(area.adjusted(14,0,-14,-10),Qt.AlignmentFlag.AlignBottom|Qt.AlignmentFlag.AlignLeft|Qt.TextFlag.TextSingleLine,self.theme['name'])
        active=self.isChecked();edge=QColor(c['accent']);edge.setAlpha(round(110+145*max(k,active)));glow=QColor(c['accent']);glow.setAlpha(round(46*max(k,active)))
        p.setPen(QPen(glow,7));p.drawPath(path);p.setPen(QPen(edge,2.4 if active else 1.2));p.drawPath(path)
        if active:
            p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor(c['accent']));spot=QRectF(area.right()-32,area.top()+10,22,22);p.drawEllipse(spot);p.setPen(QPen(QColor(c['ink']),2.4,cap=Qt.PenCapStyle.RoundCap,join=Qt.PenJoinStyle.RoundJoin))
            x,y=spot.x(),spot.y();p.drawLine(round(x+6),round(y+11),round(x+10),round(y+15));p.drawLine(round(x+10),round(y+15),round(x+16),round(y+7))
        if self.locked:
            # Previa apagada e cadeado: o tema existe, mas ainda esta na loja do Painel.
            p.save();p.setClipPath(path);veil=QColor(c['bg']);veil.setAlpha(round(150-60*k));p.fillRect(area,veil);p.restore();x,y=area.right()-31,area.top()+13
            p.setPen(QPen(QColor(c['text']),2));p.setBrush(Qt.BrushStyle.NoBrush);p.drawArc(QRectF(x+3,y,10,12),0,180*16);p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor(c['text']));p.drawRoundedRect(QRectF(x,y+6,16,12),3,3)
        if self.hasFocus():p.setBrush(Qt.BrushStyle.NoBrush);p.setPen(QPen(QColor(c['text']),1.4,Qt.PenStyle.DotLine));p.drawPath(path)
        p.end()


class Avatar(QWidget):
    def __init__(self,parent=None):super().__init__(parent);self.setFixedSize(64,64);self.name='';self.photo=None
    def show_account(self,account):
        self.name=account.name if account else '';photo=QPixmap(str(account.photo)) if account and account.photo.is_file() else QPixmap();self.photo=None if photo.isNull() else photo;self.update()
    def paintEvent(self,event):
        c=themes.current()['colors'];p=QPainter(self);p.setRenderHints(QPainter.RenderHint.Antialiasing|QPainter.RenderHint.SmoothPixmapTransform);disc=QRectF(4,4,56,56)
        if self.photo:
            path=QPainterPath();path.addEllipse(disc);p.save();p.setClipPath(path);p.drawPixmap(disc,self.photo,QRectF(self.photo.rect()));p.restore()
        else:
            fill=QLinearGradient(0,0,64,64);fill.setColorAt(0,QColor(c['accent']));fill.setColorAt(1,QColor(c['accent2']));p.setPen(Qt.PenStyle.NoPen);p.setBrush(fill);p.drawEllipse(disc);font=QFont(themes.display_family() or 'Segoe UI');font.setPixelSize(26);p.setFont(font);p.setPen(QColor(c['ink']));p.drawText(self.rect(),Qt.AlignmentFlag.AlignCenter,self.name[:1].upper() or '•')
        p.setBrush(Qt.BrushStyle.NoBrush);p.setPen(QPen(QColor(c['accent']),2));p.drawEllipse(disc);p.end()


class ThemePage(QScrollArea):
    changed=pyqtSignal()
    def __init__(self,hub):
        super().__init__();self.hub=hub;self.window_=hub.window;self.setWidgetResizable(True);page=QWidget();self.setWidget(page);outer=QVBoxLayout(page);outer.setContentsMargins(0,0,8,12);outer.setSpacing(14)
        box=SettingsSection('CONTA DO PAINEL DIEF','A mesma conta do site. Perfil, foto e tema vêm de lá.','user-round');outer.addWidget(box)
        row=QHBoxLayout();row.setSpacing(16);self.avatar=Avatar();row.addWidget(self.avatar);words=QVBoxLayout();words.setSpacing(3);self.name=QLabel();self.name.setObjectName('sectionHeading');self.state=QLabel();self.state.setObjectName('settingsMeta');self.state.setWordWrap(True);self.state.setTextFormat(Qt.TextFormat.PlainText);self.name.setTextFormat(Qt.TextFormat.PlainText);words.addWidget(self.name);words.addWidget(self.state);row.addLayout(words,1)
        site=QPushButton('Abrir o Painel');site.setIcon(glyph('globe'));site.clicked.connect(self._site);row.addWidget(site)
        self.leave=QPushButton('Sair da conta');self.leave.setIcon(glyph('power'));self.leave.setToolTip('Volta para o login. Seus dados neste computador ficam guardados.');self.leave.clicked.connect(self._leave);row.addWidget(self.leave);box.outer.addLayout(row)
        gallery=SettingsSection('TEMAS','','palette');self.hint=QLabel('O tema escolhido aqui é equipado no site, e o equipado no site aparece aqui. Os temas com cadeado estão na loja do Painel.');self.hint.setObjectName('settingsMeta');self.hint.setWordWrap(True);gallery.outer.addWidget(self.hint);outer.addWidget(gallery);self.tiles=[]
        for title,classic in (('',False),('Clássicos',True)):
            if title:label=QLabel(title);label.setObjectName('settingsGroup');gallery.outer.addWidget(label)
            holder=QWidget();grid=FlowGrid(holder,width=210 if not classic else 160)
            policy=QSizePolicy(QSizePolicy.Policy.Preferred,QSizePolicy.Policy.Preferred);policy.setHeightForWidth(True);holder.setSizePolicy(policy)
            for theme in themes.shared():
                if bool(theme.get('classico'))!=classic:continue
                tile=ThemeTile(theme);tile.clicked.connect(lambda _=False,t=theme:self._choose(t));grid.addWidget(tile);self.tiles.append(tile)
            gallery.outer.addWidget(holder)
        outer.addStretch();self.refresh()

    def _account(self):
        owner=getattr(self.window_,'_panel_account',None);return owner() if callable(owner) else None

    def refresh(self):
        account=self._account();person=(account.person if account else None) or {};online=getattr(getattr(self.window_,'_account_sync',None),'online',None)
        self.avatar.show_account(account);self.name.setText(account.name if person else 'Nenhuma conta conectada')
        facts=['@'+person['username'] if person.get('username') else '',account.role if person else '','nível '+str(person['level']) if person.get('level') else '']
        self.state.setText(' · '.join(item for item in facts if item)+('\nSem contato com o site agora. O último tema continua carregado.' if online is False else '\nConectada ao site.' if person else ''));self.leave.setVisible(bool(person))
        current=themes.current()['id'].partition('-')[0]
        for tile in self.tiles:
            tile.locked=bool(account) and not account.owns(tile.theme['id']);tile.setChecked(tile.theme['id']==current);tile.setToolTip(tile.theme['name']+(' — disponível na loja do Painel' if tile.locked else ''));tile.setAccessibleDescription('Bloqueado; disponível na loja do Painel' if tile.locked else '');tile.update()

    def _choose(self,theme):
        equip=getattr(self.window_,'_equip_theme',None)
        if equip and equip(theme['id']):self.changed.emit()
        self.refresh()

    def _site(self):
        from PyQt6.QtCore import QUrl
        from PyQt6.QtGui import QDesktopServices
        from core.painel_api import site
        QDesktopServices.openUrl(QUrl(site()))

    def _leave(self):
        self.hub.close();self.window_._account_leave()
