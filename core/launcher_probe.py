"""Teste do proprio EXE: interface, TLS, assinatura e modulos do instalador.

As versoes 2.1.0 e 2.1.1 foram publicadas com um modulo ssl alterado pela
maquina de compilacao: a tela abria, mas nenhuma conexao funcionava. O teste
antigo so desenhava a tela e aprovou o pacote. Este exige um contexto TLS real.
"""
import hashlib
from pathlib import Path
import re
import sys


def check_components():
    """Lanca excecao no primeiro componente que nao funcionar; sem rede."""
    import ssl
    context=ssl.create_default_context()
    if context.verify_mode!=ssl.CERT_REQUIRED or not context.check_hostname:raise RuntimeError('TLS sem verificacao de certificado.')
    import urllib.request
    urllib.request.build_opener()
    import base64
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    from core.release_identity import PUBLIC_KEY
    Ed25519PublicKey.from_public_bytes(base64.b64decode(PUBLIC_KEY,validate=True))
    import zipfile,zlib  # noqa: F401 - usados na extracao
    return {'openssl':ssl.OPENSSL_VERSION,'python':sys.version.split()[0]}


def run(root, nonce):
    if not re.fullmatch(r'[a-f0-9]{32}',nonce):raise ValueError('Identificador de teste invalido.')
    from core.clean_env import sanitize
    sanitize()
    import tkinter
    from core.entry_surface import EntrySurface
    window=tkinter.Tk()
    try:
        window.withdraw()
        EntrySurface(window,reduced=True)
        window.update_idletasks()
    finally:
        window.destroy()
    check_components()
    sessions=Path(root)/'sessions'
    sessions.mkdir(parents=True,exist_ok=True)
    (sessions/('launcher-'+nonce+'.ready')).write_text(
        hashlib.sha256(Path(sys.executable).read_bytes()).hexdigest(),encoding='ascii')
    return 0
