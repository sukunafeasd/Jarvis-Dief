"""Primeira execucao sem contas; nunca substitui configuracoes existentes."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def initialize_profile():
    """Preferencias de fabrica no perfil local, sem escrever na pasta do codigo."""
    from memory.config_manager import CONFIG_FILE,prepare_storage
    prepare_storage()
    if CONFIG_FILE.exists():return False
    from core.local_data import atomic_write,LOCK
    template=json.loads((ROOT/'config/defaults.json').read_text(encoding='utf-8'))
    with LOCK:
        if CONFIG_FILE.exists():return False
        atomic_write(CONFIG_FILE,json.dumps(template,ensure_ascii=False,indent=2).encode('utf-8'))
    return True


def initialize(root=ROOT):
    folder=Path(root)/'config';folder.mkdir(parents=True,exist_ok=True)
    destination=folder/'api_keys.json'
    if destination.exists():return False
    template=json.loads((folder/'defaults.json').read_text(encoding='utf-8'))
    try:
        with destination.open('x',encoding='utf-8') as file:
            json.dump(template,file,ensure_ascii=False,indent=2)
    except FileExistsError:return False
    return True
