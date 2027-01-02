"""Liga as pecas 3D fixadas a janela: onde cada uma fica, o mouse em cima dela e o envio ao palco.

Quem desenha e o palco, no mesmo espaco do holograma. Aqui fica so uma area invisivel por
peca, para arrastar, mudar de tamanho com a roda, abrir e tirar.
"""
import base64
import json
import re
import time
from datetime import datetime
from PyQt6.QtCore import QBuffer,QIODevice,QPoint,QTimer,Qt
from PyQt6.QtGui import QColor,QPainter,QPen
from PyQt6.QtWidgets import QLabel,QMenu,QToolButton,QWidget


class Mudo(QLabel):
    """Guarda o texto para leitores de tela e para os testes; nunca aparece."""
    def setVisible(self,_):super().setVisible(False)
    def show(self):pass


class AlcaFixo(QWidget):
    def __init__(self,host,key,shell):
        super().__init__(host);self.key=key;self.shell=shell;self._from=None;self._at=0.;self._wheel=QTimer(self);self._wheel.setSingleShot(True);self._wheel.setInterval(350);self._wheel.timeout.connect(shell._save_pins);self._perto=False
        self.setCursor(Qt.CursorShape.OpenHandCursor);self.close_button=QToolButton(self);self.close_button.setText('×');self.close_button.setCursor(Qt.CursorShape.PointingHandCursor);self.close_button.setAccessibleName('Desafixar');self.close_button.setToolTip('Desafixar');self.close_button.setFixedSize(28,28)
        self.close_button.setStyleSheet('QToolButton{border:0;border-radius:14px;background:rgba(10,14,20,205);color:white;font-size:18px;padding-bottom:2px;} QToolButton:hover{background:#c23a45;}');self.close_button.clicked.connect(self.tirar);self.close_button.hide()

    def setToolTip(self,_):pass          # a peca ja mostra tudo; dica por cima so atrapalha
    def set_motion_reduced(self,_):pass
    def resizeEvent(self,_):self.close_button.move(self.width()-32,4)

    def enterEvent(self,_):self._perto=True;self.close_button.show();self.update();self.shell._stage_run(f'palco.fixos?.sobre({json.dumps(self.key)})')
    def leaveEvent(self,_):
        self._perto=False;self.close_button.hide();self.update()
        if self._from is None:self.shell._stage_run('palco.fixos?.sobre(null)')

    def paintEvent(self,_):
        # Um fundo quase invisivel: sem ele o Windows deixa o clique passar. Com o mouse, so as quinas.
        painter=QPainter(self);painter.fillRect(self.rect(),QColor(0,0,0,1))
        if self._perto or self._from is not None:
            from core import themes
            line=QColor(themes.current()['colors']['accent']);line.setAlpha(150);painter.setPen(QPen(line,1.6));w,h,c=self.width()-2,self.height()-2,18
            for x,y,dx,dy in ((1,1,1,1),(w,1,-1,1),(1,h,1,-1),(w,h,-1,-1)):painter.drawLine(x,y,x+dx*c,y);painter.drawLine(x,y,x,y+dy*c)
        painter.end()

    def mousePressEvent(self,event):
        if event.button()==Qt.MouseButton.LeftButton:self._from=(event.globalPosition().toPoint(),self.pos());self.setCursor(Qt.CursorShape.ClosedHandCursor);self.raise_();event.accept()

    def mouseMoveEvent(self,event):
        if self._from is None:return
        host=self.parentWidget();place=self._from[1]+event.globalPosition().toPoint()-self._from[0];place=QPoint(max(0,min(host.width()-self.width(),place.x())),max(0,min(host.height()-self.height(),place.y())));self.move(place);now=time.monotonic()
        if now-self._at>.014:self._at=now;self.shell._stage_run(f'palco.fixos?.puxar({json.dumps(self.key)},{place.x()/max(1,host.width()):.4f},{place.y()/max(1,host.height()):.4f})')
        event.accept()

    def mouseReleaseEvent(self,_):
        start,self._from=self._from,None;self.setCursor(Qt.CursorShape.OpenHandCursor)
        if start is None or (self.pos()-start[1]).manhattanLength()<5:return
        self.shell._stage_run(f'palco.fixos?.soltar({json.dumps(self.key)})');self.shell._pin_dropped(self.key,self.geometry())

    def mouseDoubleClickEvent(self,event):self._from=None;self.shell._expand_pin(self.key);event.accept()
    def wheelEvent(self,event):
        self.shell._pin_zoom(self.key,1.08 if event.angleDelta().y()>0 else 1/1.08);self._wheel.start();event.accept()

    def contextMenuEvent(self,event):
        from core.settings_style import MENU_STYLE
        menu=QMenu(self);menu.setStyleSheet(MENU_STYLE);menu.addAction('Abrir',lambda:self.shell._expand_pin(self.key));menu.addAction('Maior',lambda:self._escala(1.2));menu.addAction('Menor',lambda:self._escala(1/1.2));menu.addSeparator();menu.addAction('Desafixar',self.tirar);menu.popup(event.globalPos())

    def _escala(self,factor):self.shell._pin_zoom(self.key,factor);self.shell._save_pins()
    def tirar(self):
        try:self.shell._remove_pin(self.key)
        except ValueError as error:self.shell._log.append_log('SYS: '+str(error))


class FixosShell:
    """Parte da janela principal que cuida das pecas fixadas."""
    ACABOU_MS=40000
    def _pins_3d(self):return self._stage is not None

    def _pin_handle(self,key,data):
        """Area de uma peca nova, com os mesmos campos que as previas antigas tinham."""
        frame=AlcaFixo(self._scene_stage,key,self);label=Mudo(frame);title=Mudo(frame);label.hide();title.hide();return {'widget':frame,'view':None,'label':label,'restore':title,'accent':'#8dcaff','data':{},'peca':True}

    # -- sem 3D: modo leve, ou a placa de video desistiu no meio ---------------------------------
    def _pin_plain(self,data):
        """O mesmo conteudo da peca, em texto."""
        from core import fixos
        row=fixos.linha('x',data,(0,0,1,1))
        return '\n'.join(part for part in (' · '.join(part for part in (row['numero'],row['forte']) if part),row['fraco'],*[' '.join(part for part in line if part) for line in row['linhas'][:3]]) if part)

    def _pins_plain_tick(self):
        for key,item in self._pin_previews.items():
            if not item.get('peca') and item['data'].get('kind') in ('clock','timer'):
                item['label'].setText(self._pin_plain(item['data']))
                if item['data']['kind']=='timer' and float(item['data'].get('ends') or 0)<=time.time():self._fixo_acabou(key)

    def _pins_sem_3d(self):
        """O palco caiu: as pecas voltam como cartoes simples, no mesmo lugar e com os mesmos dados."""
        old={key:item for key,item in self._pin_previews.items() if item.get('peca')}
        if not old or getattr(self,'_closed_for_shutdown',False):return
        before,self._restoring_pins=self._restoring_pins,True
        try:
            for key,item in old.items():
                self._pin_previews.pop(key);item['widget'].hide();item['widget'].deleteLater()
                try:
                    if 'pixmap' in item:self._pin_image(key.partition(':')[2])
                    else:self._pin_data(item['data'])
                    for name in ('slot','placement'):
                        if item.get(name) is not None:self._pin_previews[key][name]=item[name]
                except (ValueError,OSError,KeyError) as error:self._log.append_log('SYS: Um fixado nao voltou sem o 3D ('+type(error).__name__+').')
        finally:self._restoring_pins=before
        self._position_pin()

    def _pin_direct(self,said):
        """'fixa o dolar', 'fixa minha agenda': a peca nasce na hora e busca os dados sozinha.

        Devolve False quando o pedido e sobre o que esta aberto na tela, que segue o caminho antigo.
        """
        from core import fixos
        from core.poder import plain
        if re.match(r'(?i)(?:uma?\s+)?(?:fotos?|imagem|retrato|quadro)\b',str(said).strip()):return False      # vem da internet: nunca na linha da interface
        wanted=fixos.pedido(said)
        if not wanted:return False
        kind=wanted['kind'];shown=(self._presentation or {}).get('model',{}).get('kind')
        if shown==kind and kind not in ('market','score','timer','clock'):return False
        params=(wanted.get('refresh') or {}).get('parameters') or {};mark=plain(params.get('busca') or params.get('city') or '')[:40]
        if kind in ('market','score','weather') and mark:wanted['pin_key']=f'{kind}:{mark}'
        key=wanted.get('pin_key') or kind
        if key in self._pin_previews and kind!='timer':self._stage_run(f'palco.fixos?.chamar({json.dumps(key)})');return True
        wanted.setdefault('title',fixos.NOMES.get(kind,kind));self._pin_data({'source':'Consulta automática','narrationDriven':False,**wanted});QTimer.singleShot(60,self._tick_live_pins);return True

    def _pin_key_of(self,said):
        """Qual peca a pessoa quer tirar, pelo nome que ela usou."""
        from core import fixos
        from core.pin_targets import pin_target
        from core.poder import plain
        text=plain(said);kind=pin_target(said)
        try:wanted=fixos.pedido(said) if text and not re.match(r'(?:uma? )?(?:fotos?|imagem|retrato|quadro)\b',text) else None
        except ValueError:wanted=None
        if text in self._pin_previews:return text
        if wanted:
            params=(wanted.get('refresh') or {}).get('parameters') or {};mark=plain(params.get('busca') or params.get('city') or '')[:40]
            if wanted.get('pin_key') in self._pin_previews:return wanted['pin_key']
            if wanted['kind']=='peca' and (same:=next((key for key in self._pin_previews if key.partition('-')[0]=='peca:'+wanted['peca']),'')):return same
            if f"{wanted['kind']}:{mark}" in self._pin_previews:return f"{wanted['kind']}:{mark}"
            kind=wanted['kind']
        if kind in self._pin_previews:return kind
        # Pecas do acervo respondem pelo titulo que a pessoa le: 'viagem', 'lista', 'agua'.
        bare=re.sub(r'^(?:(?:o|a|os|as|meu|minha|do|da)\s+)+','',text);named=next((key for key,item in self._pin_previews.items() if bare and (bare in plain(item['data'].get('title')) or key.startswith('peca:'+bare) or plain(item['data'].get('title')) and plain(item['data'].get('title')) in bare)),'')
        if named:return named
        return next((key for key,item in self._pin_previews.items() if item['data'].get('kind')==kind),'') if kind else ''

    def _pin_boxes(self,width,height,strict=False):
        from core.pin_layout import arrange
        return arrange(self._pin_previews,width,height,strict=strict,grande=self._pins_3d())

    def _pin_dropped(self,key,rect):
        preview=self._pin_previews.get(key)
        if not preview:return
        w,h=max(1,self._scene_stage.width()),max(1,self._scene_stage.height());self._freeze_pins()
        preview['placement']={'x':max(0,min(1,rect.x()/w)),'y':max(0,min(1,rect.y()/h)),'width':max(.02,min(1,rect.width()/w)),'height':max(.02,min(1,rect.height()/h))};self._position_pin();self._save_pins()

    def _freeze_pins(self):
        """As outras ficam onde estao: mexer em uma nao pode empurrar o resto."""
        w,h=max(1,self._scene_stage.width()),max(1,self._scene_stage.height())
        for item in self._pin_previews.values():
            if not item.get('placement') or item['placement'].get('layout'):rect=item['widget'].geometry();item['placement']={'x':max(0,min(1,rect.x()/w)),'y':max(0,min(1,rect.y()/h)),'width':max(.02,min(1,rect.width()/w)),'height':max(.02,min(1,rect.height()/h))}

    def _pin_zoom(self,key,factor):
        preview=self._pin_previews.get(key)
        if not preview:return
        w,h=max(1,self._scene_stage.width()),max(1,self._scene_stage.height());self._freeze_pins();old=dict(preview['placement']);wide,tall=old['width']*factor,old['height']*factor
        from core.pin_layout import LIMITES
        if not (LIMITES[0]<=wide<=LIMITES[1] and LIMITES[2]<=tall<=LIMITES[3]):return
        preview['placement']={'x':max(0,min(1-wide,old['x']-(wide-old['width'])/2)),'y':max(0,min(1-tall,old['y']-(tall-old['height'])/2)),'width':wide,'height':tall};self._position_pin()

    def _encolher_antigos(self):
        """Pecas guardadas quando o padrao era grande voltam no tamanho novo, no mesmo canto. So uma vez."""
        from memory.config_manager import mutate_config
        done=[]
        def once(config):
            if config.get('fixos_medida')!=2:config['fixos_medida']=2;done.append(1)
        try:mutate_config(once)
        except Exception as error:print('[Fixados] medida:',type(error).__name__);return
        # O tamanho e a posicao que a pessoa escolheu e salvou sao respeitados sempre, mesmo
        # depois de reabrir o Jarvis. A migracao antiga, que reencolhia pecas guardadas, foi
        # removida: ela apagava a escolha da pessoa. Pecas nunca redimensionadas ja nascem no
        # padrao atual em arrange(); nao ha o que corrigir aqui.
        return bool(done)

    def _pin_size(self,said,wanted):
        """'menor', 'maior', 'pequeno', 'grande'... em uma peca ou em todas. Mede antes e depois."""
        from core import fixos
        from core.pin_layout import LIMITES,TAMANHOS,medida
        from core.poder import plain
        every=plain(said) in ('','tudo','todos','todas','tudo fixado','fixados','os fixados','pecas','as pecas','coisas','tudo que esta fixado');keys=list(self._pin_previews) if every else [key] if (key:=self._pin_key_of(said)) else []
        if not keys:raise ValueError('Não há nada fixado.' if every else f'"{said}" não está fixado.')
        w,h=max(1,self._scene_stage.width()),max(1,self._scene_stage.height());how=plain(wanted) or 'menor';before={key:self._pin_previews[key]['widget'].geometry() for key in keys};kept={key:(dict(self._pin_previews[key].get('placement') or {}),self._pin_previews[key].get('escala')) for key in keys}
        for key in keys:
            item=self._pin_previews[key];base=medida(item['data'].get('kind',key),w,h);now=before[key].width()/base[0]
            try:factor=float(how.replace(',','.'))
            except ValueError:factor=None
            target=now*factor if factor else now/1.35 if how.startswith(('menor','diminui','reduz','encolh')) else now*1.35 if how.startswith(('maior','aument','cresc')) else TAMANHOS.get(how) or 1.
            # Dentro do que cabe e do que ainda se le.
            target=max(LIMITES[0]*w/base[0],LIMITES[2]*h/base[1],min(LIMITES[1]*w/base[0],LIMITES[3]*h/base[1],target));place=item.get('placement')
            if place and not place.get('layout') and 'width' in place:
                wide,tall=base[0]*target/w,base[1]*target/h;place.update(x=max(0,min(1-wide,place['x']+(place['width']-wide)/2)),y=max(0,min(1-tall,place['y']+(place.get('height',tall)-tall)/2)),width=wide,height=tall)
            item['escala']=target
        self._position_pin();after={key:self._pin_previews[key]['widget'].geometry() for key in keys};names=[fixos.NOMES.get(self._pin_previews[key]['data'].get('kind'),key) if self._pin_previews[key]['data'].get('kind')!='peca' else self._pin_previews[key]['data'].get('title') for key in keys]
        changed=[key for key in keys if abs(after[key].width()-before[key].width())>3 or abs(after[key].height()-before[key].height())>3]
        if not changed:
            for key,(place,scale) in kept.items():
                if scale is None:self._pin_previews[key].pop('escala',None)
                else:self._pin_previews[key]['escala']=scale
            raise ValueError('Já está no '+('menor tamanho que ainda dá para ler.' if max(after[key].width() for key in keys)<w*.16 else 'tamanho pedido.' if how in TAMANHOS else 'maior tamanho que cabe.'))
        self._save_pins();return {'ok':True,'mudou':names,'antes':[[before[key].width(),before[key].height()] for key in changed],'agora':[[after[key].width(),after[key].height()] for key in changed]}

    def _pin_picture(self,preview):
        """A foto em tamanho de tela, uma vez so."""
        if 'imagem' not in preview and 'pixmap' in preview:
            picture=preview['pixmap'];picture=picture if picture.width()<=900 and picture.height()<=900 else picture.scaled(900,900,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation)
            buffer=QBuffer();buffer.open(QIODevice.OpenModeFlag.WriteOnly);picture.save(buffer,'JPEG',86);preview['imagem']='data:image/jpeg;base64,'+base64.b64encode(bytes(buffer.data())).decode()
        return preview.get('imagem','')

    def _fixos_rows(self):
        from core import fixos
        w,h=max(1,self._scene_stage.width()),max(1,self._scene_stage.height());now=datetime.now().astimezone();rows=[]
        for key,preview in self._pin_previews.items():
            if not preview.get('peca'):continue
            rect=preview['widget'].geometry();box=(rect.x()/w,rect.y()/h,rect.width()/w,rect.height()/h)
            if 'pixmap' in preview:rows.append({'id':key,'tipo':'photo','caixa':[round(value,4) for value in box],'titulo':'','imagem':self._pin_picture(preview),'linhas':[],'dados':{}})
            else:rows.append(fixos.linha(key,preview['data'],box,now))
        return rows

    def _fixos_sync(self,force=False):
        """Manda ao palco so quando algo mudou de verdade."""
        stage=self._stage
        if stage is None or not hasattr(self,'_pin_previews'):return
        from core import acesso
        rows=self._fixos_rows() if acesso.liberado() else [];text=json.dumps(rows,ensure_ascii=False)
        if text==getattr(self,'_fixos_last',None) and not force:return
        self._fixos_last=text;self._stage_run(f'palco.fixos?.set({text})');self._fixos_astral(rows)

    def _fixos_astral(self,rows=None):
        """No Astral, as pecas podem acompanhar por cima do Windows, se a pessoa pediu isso."""
        layer=getattr(self,'_tela_camada',None);control=getattr(self,'_spectro_controller',None)
        if not (control and control.active and control.window):return
        from core import ajustes
        rows=(rows if rows is not None else self._fixos_rows()) if ajustes.valor('astral_fixos')=='sim' else []
        if layer is None:
            if not rows:return
            self._tela_layer(control)
            layer=self._tela_camada
        layer.fixar(rows)

    def _fixos_show(self,busy):
        """Cartao aberto, login ou Forja por cima: a area do mouse sai junto com a peca."""
        for item in self._pin_previews.values():
            if item.get('peca') and item['widget'].isVisible()==busy:item['widget'].setVisible(not busy)

    def _pin_answer(self,data):
        """A pergunta e sobre algo que ja esta fixado: a peca vem a frente e responde, sem abrir outra tela."""
        kind=data.get('kind');params=(data.get('refresh') or {}).get('parameters') or {}
        if kind not in ('weather','system','tasks','calendar') or data.get('error') or data.get('refreshTransaction') or any(params.get(name) for name in ('query','date_from','date_to','offset')) or params.get('action') not in (None,'list') or params.get('time') not in (None,'today'):return False
        found=next(((key,item) for key,item in self._pin_previews.items() if item.get('peca') and item['widget'].isVisible() and item['data'].get('kind')==kind and (kind!='weather' or item['data'].get('city')==data.get('city'))),None)
        if not found:return False
        self._live_pins.due.pop(found[0],None);self._stage_run(f'palco.fixos?.chamar({json.dumps(found[0])})');return True

    def _fixo_acabou(self,key):
        """A ampulheta esvaziou: avisa uma vez e guarda que ja avisou."""
        preview=self._pin_previews.get(key)
        if not preview or preview['data'].get('done'):return True
        preview['data']['done']=True;self._ui_sounds.play('reminder');event=getattr(self,'on_tela_event',None)
        if callable(event):event('contagem',preview['data'].get('title') or 'Contagem')
        def leave():
            if self._pin_previews.get(key) is preview:
                try:self._remove_pin(key)
                except ValueError:pass
        # Preso a propria peca: se a janela fechar antes, o relogio vai junto.
        timer=QTimer(preview['widget']);timer.setSingleShot(True);timer.timeout.connect(leave);timer.start(self.ACABOU_MS);self._save_pins();return True
