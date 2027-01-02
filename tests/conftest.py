"""Ajuste de ambiente para os testes de cena com Playwright.

As telas do Jarvis rodam no QtWebEngine do aplicativo, que precisa do DISPLAY do
Xvfb. Ja o navegador que os testes abrem com o Playwright deve renderizar por
software (swiftshader). A partir do Chromium 126+, quando o DISPLAY esta definido
o navegador tenta usar o GL do X e a cena 3D nao inicia. Aqui o subprocesso do
Playwright nasce sem DISPLAY, sem afetar o QtWebEngine nem o resto do processo.
"""
import os


def _sem_display():
    return {chave: valor for chave, valor in os.environ.items() if chave != 'DISPLAY'}


def _embrulhar(classe):
    original = classe.launch

    def launch(self, *args, **opcoes):
        opcoes.setdefault('env', _sem_display())
        return original(self, *args, **opcoes)

    launch.__dief_patched__ = True
    if not getattr(classe.launch, '__dief_patched__', False):
        classe.launch = launch


for _modulo in ('playwright.sync_api', 'playwright.async_api'):
    try:
        modulo = __import__(_modulo, fromlist=['BrowserType'])
        _embrulhar(modulo.BrowserType)
    except Exception:
        pass
