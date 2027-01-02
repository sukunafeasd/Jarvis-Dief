"""Ensaio agendado na entrada real main.py, sem fornecer credenciais."""
import os
from pathlib import Path
from PyQt6.QtCore import QTimer
from core.distribution_health import confirm_window
from core.graphics_mode import light


def schedule(window,app):
    root=Path(os.environ['DIEF_MANAGED_ROOT']);finished=False
    window._ui_sounds.enabled=False
    def finish(ok,reason=''):
        nonlocal finished
        if finished:return
        finished=True
        if ok:
            folder=root/'validation';folder.mkdir(exist_ok=True)
            window.grab().save(str(folder/'application.png'))
            confirm_window(os.environ['DIEF_READY_FILE'])
            QTimer.singleShot(7000,lambda:(window.close(),app.exit(0)))
        else:
            print('[Validação visual] '+reason,flush=True)
            window.close();app.exit(1)

    def verify_stage(value):
        if not isinstance(value,dict):
            QTimer.singleShot(100,inspect)
        elif value.get('error'):
            finish(False,'O palco relatou falha gráfica.')
        elif value.get('rendered'):
            finish(True)
        else:
            QTimer.singleShot(100,inspect)

    def inspect():
        if finished:return
        if not window.isVisible() or not window._environment.started:
            QTimer.singleShot(100,inspect)
            return
        if light():
            finish(not window.grab().isNull(),'A janela leve não produziu uma imagem.')
            return
        stage=window._stage
        if stage and stage._ready:
            stage.page().runJavaScript(
                "({rendered: document.body.dataset.vivo === 'sim' && !!document.querySelector('canvas'),"
                " error: !!document.body.dataset.error})",verify_stage)
            return
        core=window.hud._spatial_core
        if core and core._ready and not getattr(core,'stage',False):
            core.page().runJavaScript('window.hologramDiagnostics()',lambda value:finish(True) if value and value.get('coreVisible') and value.get('framesRendered',0)>5 else QTimer.singleShot(100,inspect))
        elif (core and core.failed) or getattr(window,'_scene_fallback_active',False):
            finish(False,'O renderizador completo está indisponível.')
        else:QTimer.singleShot(100,inspect)
    QTimer.singleShot(100,inspect);QTimer.singleShot(60000,lambda:finish(False,'O palco não confirmou a renderização em 60 segundos.'))
