"""Remove do processo variaveis de TLS que impedem qualquer conexao.

Antivirus e ferramentas de depuracao definem SSLKEYLOGFILE com caminhos que o
Python nao consegue abrir (o Avast usa \\\\.\\aswMonFltProxy\\...). Nesse caso
ssl.create_default_context() lanca FileNotFoundError antes de haver rede. Um
pacote de certificados apontado para um arquivo removido causa o mesmo efeito.
Nada e gravado no Windows: a limpeza vale so para este processo e seus filhos.
"""
import os
from pathlib import Path

CERTIFICATE_FILES=('SSL_CERT_FILE','REQUESTS_CA_BUNDLE','CURL_CA_BUNDLE','PIP_CERT','GRPC_DEFAULT_SSL_ROOTS_FILE_PATH')


def sanitize(env=None):
    """Devolve os nomes retirados; os valores nunca entram em registros."""
    env=os.environ if env is None else env
    removed=[]
    # O Jarvis nunca precisa exportar segredos de TLS, com caminho valido ou nao.
    if env.pop('SSLKEYLOGFILE',None) is not None:removed.append('SSLKEYLOGFILE')
    for name in CERTIFICATE_FILES:
        value=env.get(name)
        if value is None:continue
        try:usable=Path(value).is_file() if name=='SSL_CERT_FILE' else Path(value).exists()
        except (OSError,ValueError):usable=False
        if not usable:
            env.pop(name,None);removed.append(name)
    folder=env.get('SSL_CERT_DIR')
    if folder is not None and not all(os.path.isdir(part) for part in folder.split(os.pathsep) if part):
        env.pop('SSL_CERT_DIR',None);removed.append('SSL_CERT_DIR')
    return removed
