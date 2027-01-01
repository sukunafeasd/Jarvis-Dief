"""Pre-import bootstrap: declared packages only, then observable readiness checks."""
import importlib.metadata
import json
import queue
import subprocess
import sys
import threading
import time
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]


def visual_motion_reduced(managed_root=None):
    """Preferencia salva no perfil local; nunca atrasa nem impede a entrada."""
    if managed_root is not None:
        candidates=[Path(managed_root)/'data/api_keys.json',Path(managed_root)/'data/config/api_keys.json']
    else:
        from memory.config_manager import CONFIG_FILE,prepare_storage
        try:prepare_storage()
        except OSError:pass
        candidates=[CONFIG_FILE]
    for path in candidates:
        try:config=json.loads(path.read_text(encoding='utf-8'))
        except (OSError,ValueError):continue
        return isinstance(config,dict) and bool(config.get('reduce_motion',False))
    return False


def missing_dependencies():
    from pip._vendor.packaging.requirements import Requirement
    from core import componentes
    from core.motor_pacotes import essential, name_of
    # Enquanto as ferramentas terminam de chegar, so o essencial e exigido.
    only = None if componentes.complete() else essential(BASE) or None
    missing = []
    for line in (BASE / 'requirements.txt').read_text(encoding='utf-8').splitlines():
        text = line.split('#', 1)[0].strip()
        if not text:
            continue
        requirement = Requirement(text)
        if requirement.url:
            raise ValueError('Dependencia externa por URL nao autorizada no bootstrap.')
        if requirement.marker and not requirement.marker.evaluate():
            continue
        if only is not None and name_of(requirement.name) not in only:
            continue
        try:
            installed=importlib.metadata.version(requirement.name)
            if requirement.specifier and installed not in requirement.specifier:
                missing.append(str(requirement))
        except importlib.metadata.PackageNotFoundError:
            missing.append(str(requirement))
    return missing


def check_startup(progress, stop, install=True, verify_connections=True):
    progress('Dependências', 'Verificando ambiente Python', 'working')
    missing = missing_dependencies()
    if missing:
        if not install or getattr(sys, 'frozen', False) or sys.prefix == sys.base_prefix:
            progress('Dependências', 'Ambiente incompleto; reparação necessária', 'error')
            return False
        progress('Dependências', f'Instalando {len(missing)} pacotes ausentes', 'working')
        process = subprocess.Popen(
            [sys.executable, '-m', 'pip', '--isolated', 'install', '--no-input',
             '--disable-pip-version-check', '--index-url', 'https://pypi.org/simple', *missing],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
        )
        for _ in range(1800):
            if process.poll() is not None:
                break
            if stop.wait(.5):
                process.terminate(); process.wait(timeout=10)
                return False
        else:
            process.terminate(); process.wait(timeout=10)
            progress('Dependências', 'Tempo de instalação esgotado', 'error')
            return False
        importlib.invalidate_caches()
        if process.returncode or missing_dependencies():
            progress('Dependências', 'Instalação não concluída; verifique a internet', 'error')
            return False
    progress('Dependências', 'Pacotes declarados disponíveis', 'ok')
    assets = ('core/face_model.obj', 'core/prompt.txt', 'core/spatial/viewer.mjs',
              'core/spatial/presentation.html',
              'core/spatial/vendor/package/build/three.module.js',
              'core/spatial/vendor/package/build/three.core.js')
    absent = [path for path in assets if not (BASE / path).is_file()]
    progress('Arquivos', 'Arquivos essenciais disponíveis' if not absent else 'Arquivos essenciais ausentes', 'ok' if not absent else 'error')
    if absent or stop.is_set():
        return False
    from core.factory_defaults import initialize_profile
    initialize_profile()
    try:
        import sounddevice
        devices = sounddevice.query_devices()
        mic = any(d['max_input_channels'] for d in devices)
        output = any(d['max_output_channels'] for d in devices)
        progress('Áudio', 'Entrada e saída detectadas' if mic and output else 'Dispositivo de áudio indisponível', 'ok' if mic and output else 'warning')
    except Exception:
        progress('Áudio', 'Não foi possível verificar os dispositivos', 'warning')
    try:
        from memory.config_manager import CONFIG_FILE,prepare_storage
        prepare_storage()
        config = json.loads(CONFIG_FILE.read_text(encoding='utf-8'))
        configured = bool(config.get('gemini_api_key'))
    except (OSError, ValueError):
        configured = False
    progress('IA', 'Credencial salva; conexão será validada no painel' if configured else 'Configuração da IA pendente', 'pending')
    return check_connections(progress,stop,verify_connections)


def check_connections(progress, stop, verify_remote=True):
    if stop.is_set():return False
    if not verify_remote:
        progress('Conexões','Verificação online disponível no painel; não bloqueia a abertura','pending')
        return True
    from core import gmail_connection as gmail
    if gmail.status()['connected']:
        progress('Gmail', 'Testando autorização com o Google', 'working')
        try:
            verified, _ = gmail.verify()
            progress('Gmail', 'Autorização confirmada · somente leitura' if verified else 'Conta requer verificação', 'ok' if verified else 'warning')
        except Exception:
            progress('Gmail', 'Serviço indisponível; autorização preservada', 'warning')
    else:
        progress('Gmail', 'Conta não conectada', 'pending')
    if stop.is_set():
        return False
    from core.whatsapp_web import PROFILE, transport
    if PROFILE.exists():
        progress('WhatsApp', 'Restaurando sessão em segundo plano', 'working')
        result = transport.call('status')
        connected = result.get('connected', False)
        progress('WhatsApp', 'Sessão confirmada' if connected else 'Sessão requer verificação', 'ok' if connected else 'warning')
    else:
        progress('WhatsApp', 'Conta não conectada', 'pending')
    return not stop.is_set()


def bootstrap():
    """Entrada de quem executa pelo codigo-fonte; o EXE usa desktop_launcher."""
    import tkinter as tk
    from core.app_identity import brand_tk_window
    from core.entry_surface import EntrySurface
    root=tk.Tk();root.title('DIEF JARVIS');brand_tk_window(root)
    root.overrideredirect(True);root.configure(bg='#020912')
    from core.release_identity import VERSION
    surface=EntrySurface(root,reduced=visual_motion_reduced(),version=VERSION)
    root.geometry(f'{surface.width}x{surface.height}+{max(0,(root.winfo_screenwidth()-surface.width)//2)}+{max(0,(root.winfo_screenheight()-surface.height)//2)}')
    surface.set_versions(current=VERSION,channel='Código-fonte');surface.set_step('version','ok')
    events=queue.Queue();stop=threading.Event();result={'ready':False};started=time.monotonic();closed=False
    def worker():
        try:ok=check_startup(lambda *entry:events.put(entry),stop)
        except Exception as error:
            events.put(('Dependências',f'Inicialização interrompida ({type(error).__name__})','error'));ok=False
        events.put(('_done',ok,''))
    def close():
        nonlocal closed
        if closed:return
        closed=True;stop.set();root.destroy()
    def start():
        surface.set_actions([]);surface.set_progress(None)
        threading.Thread(target=worker,daemon=True,name='JarvisPreflight').start()
    surface.on_close=close;root.bind('<Escape>',lambda _:close());root.protocol('WM_DELETE_WINDOW',close)
    def tick():
        if closed:return
        surface.animate(time.monotonic()-started)
        while not events.empty():
            name,text,state=events.get_nowait()
            if name!='_done':
                surface.report('Conexões' if name in {'Gmail','WhatsApp'} else name,text,state);continue
            surface.clear_progress()
            if text:
                result['ready']=True;surface.set_step('open','ok')
                surface.set_stage('Ambiente verificado','Abrindo o núcleo.','ok');root.after(500,close)
            else:surface.set_actions([('Tentar novamente',start,'primary'),('Fechar',close,'secondary')])
        root.after(33,tick)
    start();tick();root.mainloop()
    return result['ready']
