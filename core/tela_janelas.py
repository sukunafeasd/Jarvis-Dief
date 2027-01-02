"""As duas superficies da tela livre: o palco do painel e a camada sobre o Windows."""
import json
import threading
import time
from PyQt6.QtCore import QPoint,QRect,QTimer,Qt
from PyQt6.QtGui import QColor,QGuiApplication,QPainter,QPen,QRegion
from PyQt6.QtWidgets import QToolButton,QVBoxLayout,QWidget


def _vidro():
    from memory.config_manager import load_api_keys
    value=load_api_keys().get('astral_vidro');return value if value in ('ok','mascara') else ''


def _guardar_vidro(value):
    from memory.config_manager import mutate_config
    try:mutate_config(lambda data:data.update(astral_vidro=value))
    except (OSError,ValueError):pass


def tapou(antes,depois,boxes):
    """Compara pontos fora dos itens: True se o que era claro virou preto; None se nao da para saber."""
    if antes.size!=depois.size:return None
    w,h=antes.size;clear=dark=0
    for i in range(1,16):
        for j in range(1,10):
            x,y=i/16,j/10
            if any(a<=x<=c and b<=y<=d for a,b,c,d in boxes):continue
            old,new=antes.getpixel((round(x*(w-1)),round(y*(h-1)))),depois.getpixel((round(x*(w-1)),round(y*(h-1))))
            if sum(old[:3])<150:continue
            clear+=1;dark+=sum(new[:3])<70
    return None if clear<12 else dark>clear*.7


class Camada(QWidget):
    """Cobre o monitor inteiro sem atrapalhar: transparente e sem receber cliques."""
    def __init__(self,screen,moved):
        super().__init__(None,Qt.WindowType.Tool|Qt.WindowType.FramelessWindowHint|Qt.WindowType.WindowStaysOnTopHint|Qt.WindowType.WindowTransparentForInput|Qt.WindowType.WindowDoesNotAcceptFocus)
        for flag in (Qt.WidgetAttribute.WA_TranslucentBackground,Qt.WidgetAttribute.WA_TransparentForMouseEvents,Qt.WidgetAttribute.WA_ShowWithoutActivating):self.setAttribute(flag)
        self.setWindowTitle('DIEF JARVIS - Tela');self.setGeometry(screen.availableGeometry())
        from core.stage_view import StageView
        self.view=StageView(self,solo='tela');self.view.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents);self.view.action.connect(moved)
        layout=QVBoxLayout(self);layout.setContentsMargins(0,0,0,0);layout.addWidget(self.view);self._avoid=None
        # Um fio de transparencia na janela inteira: sem ele, alguns drivers tratam a camada como opaca.
        self.setWindowOpacity(.996);self._places={};self._antes=None;self._vidro=_vidro();self._mascara=self._vidro=='mascara'

    def _surgir(self):
        """Uma janela transparente do tamanho da tela nasce preta: ela so aparece depois de pintada."""
        from core.video import sem_piscar
        if not self.isVisible():sem_piscar(self,self.show,420)

    def avoid(self,rect):
        """Lugar do holograma, para nada ficar embaixo dele."""
        value=[rect.x()-self.x(),rect.y()-self.y(),rect.width(),rect.height()] if rect is not None and self.geometry().intersects(rect) else None
        if value!=self._avoid:self._avoid=value;self.view.run(f'palco.quadro.evitar={json.dumps(value)};palco.quadro.arrumar()')

    def put(self,rows):
        self.view.run('palco.quadro.set('+json.dumps(rows,ensure_ascii=False)+')')
        if not self.isVisible():
            if not self._vidro and rows:self._fotografar();QTimer.singleShot(1900,self._conferir);return
            self._surgir()

    def fixar(self,rows):
        """Pecas 3D que acompanham no Astral, por cima do Windows."""
        self._fixas={f"fixo {row['id']}":tuple(row['caixa']) for row in rows};self.view.run('palco.fixos?.set('+json.dumps(rows,ensure_ascii=False)+')')
        if rows and not self.isVisible():
            if not self._vidro:self._fotografar();QTimer.singleShot(1900,self._conferir);return
            self._surgir()
        if self._mascara:self._recortar()

    def lugares(self,places):
        """Onde cada item ficou, de 0 a 1. Com mascara, so esses pedacos existem na tela."""
        self._places=dict(places or {})
        if self._mascara:self._recortar()

    def _caixas(self,folga=26):
        w,h=self.width(),self.height();return [QRect(round(x*w),round(y*h),round(a*w),round(b*h)).adjusted(-folga,-folga,folga,folga) for x,y,a,b in (*self._places.values(),*getattr(self,'_fixas',{}).values())]

    def _recortar(self):
        region=QRegion()
        for box in self._caixas():region=region.united(QRegion(box))
        if region.isEmpty():self.clearMask()
        else:self.setMask(region)

    def _foto(self):
        from core import visao
        return visao.grab(None if len(QGuiApplication.screens())==1 else self._fisico())[0]

    def _fisico(self):
        """Um ponto deste monitor em pixels reais."""
        from core.marcas import _monitor
        return _monitor(self.geometry().center())

    def _fotografar(self):
        """A tela como estava, tirada em outra linha; a camada aparece assim que a foto existir."""
        self._em_outra_linha(lambda image:(setattr(self,'_antes',image),self._surgir()))

    def _em_outra_linha(self,depois):
        point=None if len(QGuiApplication.screens())==1 else self._fisico();box=[]
        def work():
            from core import visao
            try:box.append(visao.grab(point)[0])
            except Exception:box.append(None)
        def look():
            if not box:return
            timer.stop();timer.deleteLater();depois(box[0])
        timer=QTimer(self);timer.setInterval(15);timer.timeout.connect(look);timer.start();threading.Thread(target=work,daemon=True,name='FotoDoAstral').start()

    def _conferir(self):
        """A camada ficou mesmo transparente neste Windows? Se virou um pano preto, recorta na hora."""
        if self._antes is None or not self.isVisible():return
        antes,self._antes=self._antes,None;self._em_outra_linha(lambda depois:self._comparar(antes,depois) if depois is not None and self.isVisible() else None)

    def _comparar(self,antes,depois):
        w,h=self.width(),self.height();boxes=[(box.x()/w,box.y()/h,(box.x()+box.width())/w,(box.y()+box.height())/h) for box in self._caixas(40)];bad=tapou(antes,depois,boxes)
        if bad is None:return
        self._vidro='mascara' if bad else 'ok';_guardar_vidro(self._vidro)
        if bad:
            from core import erros
            erros.anotar('Astral','A camada ficou opaca neste vídeo; passei a desenhar só os itens.');self._mascara=True;self._recortar()

    def finish(self):self.view.stop();self.close();self.deleteLater()


class Alca(QWidget):
    """Uma por item do painel: arrasta com o mouse, e o X tira da tela."""
    def __init__(self,host,key,shell):
        super().__init__(host);self.key=key;self.shell=shell;self._from=None;self.setCursor(Qt.CursorShape.OpenHandCursor);self.setToolTip('Arraste para mover. Dois cliques ou × para tirar.')
        self.close_button=QToolButton(self);self.close_button.setText('×');self.close_button.setCursor(Qt.CursorShape.PointingHandCursor);self.close_button.setAccessibleName('Tirar da tela');self.close_button.setFixedSize(26,26);self.close_button.hide()
        self.close_button.setStyleSheet('QToolButton{border:0;border-radius:13px;background:rgba(10,14,20,215);color:white;font-size:17px;padding-bottom:2px;} QToolButton:hover{background:#c23a45;}');self.close_button.clicked.connect(self.remove)

    def resizeEvent(self,event):self.close_button.move(self.width()-28,2)
    def enterEvent(self,event):self.close_button.show();self.update()
    def leaveEvent(self,event):self.close_button.hide();self.update()

    def paintEvent(self,event):
        # Um fundo quase invisivel: sem ele o Windows deixa o clique passar.
        painter=QPainter(self);painter.fillRect(self.rect(),QColor(0,0,0,1))
        if self.underMouse():
            from core import themes
            line=QColor(themes.current()['colors']['accent']);line.setAlpha(120);painter.setRenderHint(QPainter.RenderHint.Antialiasing);painter.setPen(QPen(line,1));painter.drawRoundedRect(self.rect().adjusted(1,1,-2,-2),8,8)

    def mousePressEvent(self,event):
        if event.button()==Qt.MouseButton.LeftButton:self._from=(event.globalPosition().toPoint(),self.pos());self._at=0;self.setCursor(Qt.CursorShape.ClosedHandCursor);event.accept()

    def mouseMoveEvent(self,event):
        if self._from is None:return
        host=self.parentWidget();place=self._from[1]+event.globalPosition().toPoint()-self._from[0];place=QPoint(max(0,min(host.width()-self.width(),place.x())),max(0,min(host.height()-self.height(),place.y())));self.move(place);now=time.monotonic()
        if now-self._at>.016:self._at=now;self.shell._stage_run(f'palco.quadro.puxar({json.dumps(self.key)},{place.x()/max(1,host.width()):.4f},{place.y()/max(1,host.height()):.4f})')
        event.accept()

    def mouseReleaseEvent(self,event):
        start,self._from=self._from,None;self.setCursor(Qt.CursorShape.OpenHandCursor)
        if start is None or (self.pos()-start[1]).manhattanLength()<5:return
        from core import tela
        host=self.parentWidget();center=self.geometry().center();tela.colocar(self.key,center.x()/max(1,host.width()),center.y()/max(1,host.height()));self.shell._stage_run(f'palco.quadro.soltar({json.dumps(self.key)})');self.shell._tela_refresh();event.accept()

    def mouseDoubleClickEvent(self,event):self.remove();event.accept()

    def remove(self):
        from core import tela
        tela.retirar([self.key]);QTimer.singleShot(0,self.shell._tela_refresh)


class TelaShell:
    """Parte da janela principal que cuida da tela livre."""
    def _tela_refresh(self):
        from core import tela
        self._tela_sync([{'id':key,**tela.publico(item)} for key,item in tela.itens().items()])

    def _tela_sync(self,rows):
        self._tela_rows=rows;self._tela_live(rows)
        if rows and hasattr(self,'_stage_icons'):self._zelador.acordar()
        control=getattr(self,'_spectro_controller',None);outside=bool(control and control.active and control.window)
        if outside:
            from core import ajustes
            pins=ajustes.valor('astral_fixos')=='sim' and bool(getattr(self,'_pin_previews',None));layer=getattr(self,'_tela_camada',None)
            if rows or pins:
                layer=self._tela_layer(control);layer.avoid(control.window.destination_rect())
                if rows or layer._places:layer.put(rows)
                if pins and hasattr(self,'_fixos_astral'):self._fixos_astral()
                control.window.raise_()
            elif layer is not None:self._tela_drop()
        else:
            self._tela_drop()
            if self._stage is None:return self._tela_plain(rows)
            self._stage_run('palco.quadro.set('+json.dumps(rows,ensure_ascii=False)+')')
        if not rows:self._tela_handles({})

    def _tela_layer(self,control):
        """A camada transparente do monitor onde o holograma esta."""
        screen=QGuiApplication.screenAt(control.window.destination_rect().center()) or control.window.screen();layer=getattr(self,'_tela_camada',None)
        if layer is not None and layer.geometry()!=screen.availableGeometry():layer.finish();layer=None
        if layer is None:layer=Camada(screen,self._tela_action)
        self._tela_camada=layer;return layer

    def _tela_live(self,rows):
        """Liga a leitura do computador so enquanto houver medidor exposto."""
        self._tela_meters={row['id']:row['medidores'] for row in rows if row.get('medidores') and row['medidores']!=['relogio']};timer=getattr(self,'_tela_timer',None)
        if self._tela_meters and timer is None:
            timer=self._tela_timer=QTimer(self);timer.setInterval(1500);timer.timeout.connect(self._tela_measure)
        if timer is not None:
            if self._tela_meters:timer.start();QTimer.singleShot(500,self._tela_measure)
            else:timer.stop()

    def _tela_measure(self):
        if not self._tela_meters:return
        from core import medidores
        layer=getattr(self,'_tela_camada',None);run=layer.view.run if layer is not None else self._stage_run;values=medidores.ler(dict.fromkeys(key for keys in self._tela_meters.values() for key in keys))
        for key,keys in self._tela_meters.items():run(f'palco.quadro.valores({json.dumps(key)},{json.dumps({name:values[name] for name in keys},ensure_ascii=False)})')

    def _call_jarvis(self):
        """Ctrl+Alt+J: traz para a frente; na frente, sai para o Astral; no Astral, volta."""
        from core import acesso
        control=getattr(self,'_spectro_controller',None)
        if control and control.active:control.apply('exit',{});return
        if self.isMinimized() or not self.isVisible() or not self.isActiveWindow():
            self.showFullScreen();self.raise_();self.activateWindow()
            from core.maos import WINDOWS,front
            if WINDOWS:front(int(self.winId()))
            return
        if acesso.liberado() and self._scene_header_visible:
            request={'action':'spectro','value':'enter','setting':'{}','done':threading.Event()};self._apply_interface_request(request)

    def _tela_drop(self):
        layer=getattr(self,'_tela_camada',None);self._tela_camada=None
        if layer is not None:layer.put([]);QTimer.singleShot(700,layer.finish)

    def _tela_follow(self):
        """O holograma andou no Astral: os itens abrem espaco."""
        layer=getattr(self,'_tela_camada',None);control=getattr(self,'_spectro_controller',None)
        if layer is not None and control and control.window:
            screen=QGuiApplication.screenAt(control.window.destination_rect().center())
            if screen and layer.geometry()!=screen.availableGeometry():self._tela_refresh()
            else:layer.avoid(control.window.destination_rect())

    def _tela_plain(self,rows):
        """Sem a cena 3D, o conteudo vai para o painel de texto comum."""
        if not rows:
            self._content_panel.hide();return
        lines=[]
        for row in rows:
            if row.get('titulo'):lines.append(row['titulo'].upper())
            lines+=[' · '.join(part for part in line if part) for line in row.get('linhas',[])]+[card['titulo']+(' · '+card['detalhe'] if card.get('detalhe') else '') for card in row.get('cartoes',[])]+['   '.join(line) for line in row.get('tabela',[])]+[f'{point[0]}: {point[2]}' for point in (row.get('grafico') or {}).get('pontos',[])]+[' → '.join(link[:2]) for link in (row.get('fluxo') or {}).get('ligacoes',[])]
            if row.get('texto'):lines.append(row['texto'])
            lines.append('')
        self._show_content('TELA','\n'.join(lines).strip())

    def _tela_action(self,name,value):
        from core import tela
        if name=='quadro':
            try:places=json.loads(value)
            except ValueError:return True
            tela.lugares(places);layer=getattr(self,'_tela_camada',None)
            if layer is None:self._tela_handles(places)
            else:layer.lugares(places)
            return True
        if name=='fixo_fim':return self._fixo_acabou(value)
        if name=='contagem':
            item=tela.itens().get(value,{});title=item.get('titulo') or '';self._ui_sounds.play('reminder');event=getattr(self,'on_tela_event',None)
            if callable(event):event('contagem',title)
            return True
        return False

    def _tela_handles(self,places):
        old=getattr(self,'_tela_alcas',{});host=self._scene_stage;self._tela_alcas={}
        for key,(x,y,w,h) in places.items():
            handle=old.pop(key,None) or Alca(host,key,self)
            if handle._from is None:handle.setGeometry(QRect(round(x*host.width()),round(y*host.height()),max(30,round(w*host.width())),max(30,round(h*host.height()))))
            self._tela_alcas[key]=handle
        for handle in old.values():handle.hide();handle.deleteLater()
        self._tela_handles_show()

    def _tela_handles_show(self):
        """As alcas ficam logo acima do palco e abaixo de paineis, menus e da caixa de texto."""
        busy=self._content_panel.isVisible() or getattr(self,'_stage_open',False) or getattr(getattr(self,'_forge_controller',None),'active',False)
        if hasattr(self,'_fixos_show'):self._fixos_show(busy)
        for handle in getattr(self,'_tela_alcas',{}).values():
            handle.setVisible(not busy)
            if not busy:
                handle.raise_()
        if not busy:
            for name in ('_dock','_floating_controls','_terminal','_execution','_confirm_overlay','_quiz_panel'):
                widget=getattr(self,name,None)
                if widget is not None and widget.isVisible():widget.raise_()
            for item in self._pin_previews.values():item['widget'].raise_()
