"""O login oficial do Painel Dief, dentro do Jarvis.

A pessoa digita a senha na propria pagina do site. O Jarvis so veste o fundo da
pagina para o cartao flutuar ao lado do holograma e recebe a sessao que o site
abriu. O perfil deste navegador vive so na memoria e some ao fechar.
"""
import json
from urllib.parse import urlencode
from PyQt6.QtCore import QTimer,QUrl,Qt,pyqtSignal
from PyQt6.QtGui import QColor
from PyQt6.QtWebEngineCore import QWebEnginePage,QWebEngineProfile,QWebEngineScript,QWebEngineSettings
from PyQt6.QtWebEngineWidgets import QWebEngineView
from core import painel_api
from core.release_identity import VERSION

# Regras vao por adoptedStyleSheets: respeitam a politica de conteudo do site.
DRESS='''(()=>{
 const css=__CSS__;const sheet=new CSSStyleSheet();sheet.replaceSync(css);
 document.adoptedStyleSheets=[...document.adoptedStyleSheets,sheet];
 let seen=false;const look=()=>{const card=document.querySelector('.dief-login-panel');
  if(card){if(!seen)document.documentElement.classList.add('jarvis-pronto');seen=true;}else if(seen)document.documentElement.classList.add('jarvis-entrou');};
 new MutationObserver(look).observe(document,{childList:true,subtree:true});
})();'''
CSS='''html,body,#root,.dief-bg-grad,.dief-login-page{background:transparent!important}
:root.jarvis-entrou body,:root:not(.jarvis-pronto) body{visibility:hidden!important}
.dief-login-page{padding:24px!important;scrollbar-width:none}
.dief-login-page:before,.dief-login-page>:not(.dief-login-panel),.dief-login-remember,.dief-login-desktop{display:none!important}
.dief-login-panel [data-testid=login-submit]{margin-top:18px!important}
.dief-login-panel{width:min(100%,452px)!important;background-color:color-mix(in srgb,var(--dief-surface,var(--dief-bg-2)) 84%,transparent)!important}
:root{__CORES__}'''


class PanelPage(QWebEnginePage):
    def acceptNavigationRequest(self,url,kind,main):
        return url.toString()=='about:blank' or painel_api.allowed(url.toString())
    def createWindow(self,kind):return None
    def javaScriptConsoleMessage(self,*values):pass


class PanelLogin(QWebEngineView):
    """`signed` entrega o token da sessao; `opened` avisa que o cartao esta pronto; `broken`, que o site nao abriu."""
    signed=pyqtSignal(str)
    opened=pyqtSignal()
    broken=pyqtSignal()

    def __init__(self,parent,theme,identifier=''):
        super().__init__(parent);self._done=False;self.shown=False;self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground);self.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)
        self.profile_=QWebEngineProfile(self);self.profile_.setHttpUserAgent(self.profile_.httpUserAgent()+' DIEF-Jarvis/'+VERSION);self.profile_.setHttpAcceptLanguage('pt-BR,pt;q=0.9')
        self.profile_.downloadRequested.connect(lambda item:item.cancel())
        self.page_=PanelPage(self.profile_,self);self.setPage(self.page_);self.page_.setBackgroundColor(QColor('transparent'))
        for name,value in (('JavascriptCanOpenWindows',False),('PluginsEnabled',False),('LocalContentCanAccessRemoteUrls',False),('ScreenCaptureEnabled',False),('FullScreenSupportEnabled',False),('ShowScrollBars',False)):
            self.settings().setAttribute(getattr(QWebEngineSettings.WebAttribute,name),value)
        if hasattr(self.page_,'permissionRequested'):self.page_.permissionRequested.connect(lambda request:request.deny())
        c=theme['colors'];colors={'--dief-accent':c['accent'],'--dief-accent-2':c['accent2'],'--dief-electric':c['accent2'],'--dief-warm':c['warm'],'--dief-text':c['text'],'--dief-text-dim':c['dim'],'--dief-button-ink':c['ink'],'--dief-bg':c['bg'],'--dief-bg-2':c['bg2'],'--dief-surface':c['surface'],'--dief-surface-raised':c['raised']}
        script=QWebEngineScript();script.setName('jarvis');script.setInjectionPoint(QWebEngineScript.InjectionPoint.DocumentCreation);script.setWorldId(QWebEngineScript.ScriptWorldId.ApplicationWorld)
        script.setSourceCode(DRESS.replace('__CSS__',json.dumps(CSS.replace('__CORES__',';'.join(f'{key}:{value}!important' for key,value in colors.items())))));self.page_.scripts().insert(script)
        self.profile_.cookieStore().cookieAdded.connect(self._cookie);self.page_.renderProcessTerminated.connect(lambda *_:self._fail());self.loadFinished.connect(lambda ok:None if ok else self._fail())
        self._watch=QTimer(self);self._watch.timeout.connect(self._look);self._watch.start(140);self._limit=QTimer(self);self._limit.setSingleShot(True);self._limit.timeout.connect(self._fail);self._limit.start(25000)
        self.load(QUrl(painel_api.site()+'/?'+urlencode({'exe':'1',**({'email':identifier} if identifier else {})})))

    def _look(self):
        self.page_.runJavaScript('!!document.querySelector(".dief-login-panel")',QWebEngineScript.ScriptWorldId.ApplicationWorld,self._ready)

    def _ready(self,present):
        if not present or self.shown or self._done:return
        self.shown=True;self._watch.stop();self._limit.stop();self.opened.emit()

    def focus_form(self):
        self.setFocus();self.page_.runJavaScript('{const f=[...document.querySelectorAll("#login-identifier,#login-password")];(f.find(x=>!x.value)||f[0])?.focus()}',QWebEngineScript.ScriptWorldId.ApplicationWorld)

    def _cookie(self,cookie):
        if self._done or bytes(cookie.name()).decode('ascii','ignore')!=painel_api.COOKIE:return
        host=cookie.domain().lstrip('.');token=bytes(cookie.value()).decode('ascii','ignore').strip('"')
        if not painel_api.allowed(('http://' if host in ('127.0.0.1','localhost') else 'https://')+(QUrl(painel_api.site()).authority() if host==QUrl(painel_api.site()).host() else host)) or painel_api.token_expiry(token)<=0:return
        self._done=True;self.hide();self.signed.emit(token)

    def _fail(self):
        if self._done or self.shown:return
        self._done=True;self.broken.emit()

    def finish(self):
        """Apaga a sessao desta pagina; a do Jarvis segue no cofre dele."""
        self._done=True;self._watch.stop();self._limit.stop();self.hide()
        try:self.profile_.cookieStore().cookieAdded.disconnect(self._cookie)
        except TypeError:pass
        self.profile_.cookieStore().deleteAllCookies();self.page_.deleteLater();self.deleteLater()
