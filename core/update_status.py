"""Release comparison shared by startup and in-session update checks."""
from core.distribution import version


def release_status(state, release):
    current = state.get('current')
    latest = release['version']
    if not current:
        return 'first_install', 'Preparando a primeira instalação'
    if version(latest) <= version(current):
        return 'current', 'Versão mais recente já instalada' if version(latest) == version(current) else 'Versão local mais recente que a publicada'
    if state.get('rejected') == latest:
        return 'rejected', 'Atualização com falha anterior. Versão estável preservada'
    return 'available', 'Versão mais recente disponível: ' + latest
