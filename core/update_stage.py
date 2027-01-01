"""Baixa e confere uma atualizacao enquanto o Jarvis esta aberto.

Nada da versao em uso e alterado. Quando tudo esta conferido, staged.json diz ao
inicializador que ele pode aplicar a troca na proxima abertura, mesmo sem rede.
"""
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
import zipfile
from core.distribution import Installation,atomic_json,file_digest,pip_reporter,run,version

STAGED='staged.json'


def lock_digest(lock):return hashlib.sha256(lock).hexdigest()


def prepare_wheels(python,lock,folder,progress,stop,legacy_certs=False):
    """Componentes da nova versao como wheels locais, com hashes proprios.

    O lock oficial e exigido no download. Pacotes distribuidos so como fonte sao
    compilados aqui, por isso a instalacao posterior usa a lista gerada.
    """
    folder=Path(folder)
    if (folder/'complete.json').is_file():return folder
    partial=folder.with_name(folder.name+'.partial');partial.mkdir(parents=True,exist_ok=True)
    source=partial/'official.lock';source.write_bytes(lock)
    command=[str(python),'-I','-u','-m','pip','--isolated','wheel','--no-input','--disable-pip-version-check','--retries','4','--timeout','30',
        *(['--use-deprecated=legacy-certs'] if legacy_certs else []),
        '--index-url','https://pypi.org/simple','--require-hashes','--no-deps','--wheel-dir',str(partial),'-r',str(source)]
    run(command,stop,timeout=7200,on_line=pip_reporter(source,progress))
    lines=[]
    for path in sorted(partial.glob('*.whl')):
        name,number=path.name.split('-')[:2]
        lines.append(f'{name.replace("_","-")}=={number.replace("_","+",1) if "_" in number else number} --hash=sha256:{file_digest(path,stop)}')
    expected=len(re.findall(rb'(?m)^[A-Za-z0-9][A-Za-z0-9._-]*==',lock))
    if len(lines)<expected*.9:raise ValueError('Componentes da atualização incompletos.')
    (partial/'local.lock').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    atomic_json(partial/'complete.json',{'lock':lock_digest(lock),'count':len(lines)})
    if folder.exists():shutil.rmtree(folder)
    partial.replace(folder)
    return folder


def stage(root,release,progress,stop,python=None,frozen=True):
    """Pacotes, inicializador e componentes; devolve quando pode ser aplicado."""
    installation=Installation(root,recover=False)
    state=installation.state();current=state.get('current')
    if not current or version(release['version'])<=version(current):raise ValueError('Não há atualização para preparar.')
    if not release.get('signed'):raise ValueError('Atualização sem manifesto assinado.')
    keys=['application','launcher']
    if state.get('runtime_sha256')!=release['runtime']['sha256']:keys.append('runtime')
    for key in keys:
        progress('Atualizações',{'application':'Baixando o aplicativo','launcher':'Baixando o inicializador','runtime':'Baixando o Python privado'}[key],'working')
        installation.package(release[key],progress,stop)
    with zipfile.ZipFile(installation.packages/(release['application']['sha256']+'.zip')) as package:
        names=package.namelist()
        lock=package.read('requirements-win.lock' if 'requirements-win.lock' in names else 'requirements.txt')
    try:same=lock_digest(lock)==lock_digest(_lock_of(installation,current))
    except OSError:same=False
    if not same:
        progress('Dependências','Preparando os componentes da nova versão','working')
        prepare_wheels(python or sys.executable,lock,installation.packages/('wheels-'+lock_digest(lock)[:12]),progress,stop)
    installation.remember_manifest(release)
    atomic_json(installation.packages/STAGED,{'version':release['version']})
    progress('Atualizações','Versão '+release['version']+' pronta para aplicar','ok')
    return release['version']


def _lock_of(installation,number):
    from core.distribution import requirements_file
    return requirements_file(installation.application(number)).read_bytes()


def discard(root):
    """Desiste da atualizacao preparada; os pacotes conferidos sao reaproveitaveis."""
    (Path(root)/'packages'/STAGED).unlink(missing_ok=True)
