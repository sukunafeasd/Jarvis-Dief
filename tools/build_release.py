"""Gera EXE e pacotes publicos; a chave de assinatura fica fora do projeto."""
import argparse
import base64
import hashlib
import json
import os
import re
import shutil
from pathlib import Path
import subprocess
import sys
import zipfile

BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE))
from core.distribution import canonical
from core.release_identity import VERSION,REPOSITORY


# O launcher so precisa de Tk, Pillow e cryptography.
EXCLUDED=('PyQt6','numpy','google','googleapiclient','google_auth_oauthlib','sounddevice','win32com','playwright','greenlet',
    'setuptools','pip','pkg_resources','requests','cv2','mss','psutil','PIL.AvifImagePlugin','PIL.ImageQt','unittest','pydoc')


def keypair(path):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from cryptography.hazmat.primitives import serialization
    path=Path(path).resolve()
    if path.is_relative_to(BASE):raise ValueError('A chave privada deve ficar fora do projeto.')
    if path.exists():key=serialization.load_pem_private_key(path.read_bytes(),password=None)
    else:
        key=Ed25519PrivateKey.generate();path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb') as stream:stream.write(key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()))
    if not isinstance(key,Ed25519PrivateKey):raise ValueError('A chave nao e Ed25519.')
    public=base64.b64encode(key.public_key().public_bytes(serialization.Encoding.Raw,serialization.PublicFormat.Raw)).decode()
    return key,public


def create_zip(destination,root,files):
    with zipfile.ZipFile(destination,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as archive:
        for relative in sorted(files):
            path=root/relative
            if path.is_symlink():raise ValueError('Links nao sao distribuidos.')
            archive.write(path,relative.as_posix())


def descriptor(path):
    digest=hashlib.sha256()
    with path.open('rb') as stream:
        while chunk:=stream.read(1024*1024):digest.update(chunk)
    return {'name':path.name,'size':path.stat().st_size,'sha256':digest.hexdigest()}


def application_files(source):
    """Keep development evidence in source exports, not in the installed app."""
    from tools.prepare_public_release import candidates
    development_directories = {'tests', 'docs', 'validation', '.github'}
    # Os quadros do instalador viajam dentro do EXE; o aplicativo nao os usa.
    development_files = {'.gitignore', '.gitattributes', 'resources/entrada/matrix.pack', 'PUBLIC-RELEASE.json',
                         # A cena antiga de planetas, que o palco substituiu.
                         'core/spatial/space.html', 'core/spatial/space.mjs', 'core/spatial/solar-system.mjs'}
    # Das ferramentas de desenvolvimento, o aplicativo so chama estas duas.
    used_tools = {'tools/research_worker.py', 'tools/provision_browser_runtime.py'}
    def needed(path):
        name = path.as_posix()
        if path.parts[0] in development_directories or name in development_files: return False
        if path.parts[0] == 'tools': return name in used_tools
        return not (name.startswith('core/spatial/assets/') and name.endswith('-sss.json'))
    return [path for path in candidates(source) if needed(path)]


def runtime_files(root):
    files=[]
    for name in ('python.exe','pythonw.exe','python3.dll','python312.dll','vcruntime140.dll','vcruntime140_1.dll','LICENSE.txt'):
        if not (root/name).is_file():raise ValueError('Runtime Python 3.12 incompleto: '+name)
        files.append(Path(name))
    for folder in ('Lib','DLLs','tcl'):
        for path in (root/folder).rglob('*'):
            if not path.is_file() or any(p in {'site-packages','__pycache__','test','tests','idlelib'} for p in path.relative_to(root).parts):continue
            if path.suffix in {'.pyc','.pyo'}:continue
            files.append(path.relative_to(root))
    if Path('Lib/ensurepip/__init__.py') not in files:raise ValueError('Runtime sem reparador de pip.')
    return files


# Bibliotecas C++ da Microsoft que um Windows limpo nao tem. Ficam ao lado do
# Python, de onde a fala, a transcricao e a busca local as carregam.
VISUAL_CPP=('msvc-runtime','14.51.36231','89f70d1a37bb64164cdb09d02dd82d6b1400e1310be2995b4ed5a9f23efe2222')
VISUAL_CPP_FILES=('msvcp140.dll','msvcp140_1.dll','msvcp140_2.dll','msvcp140_atomic_wait.dll','msvcp140_codecvt_ids.dll','concrt140.dll','vcomp140.dll')


def package_visual_cpp(work):
    import urllib.request
    name,number,digest=VISUAL_CPP;folder=work/'motor';folder.mkdir(exist_ok=True)
    with urllib.request.urlopen(f'https://pypi.org/pypi/{name}/{number}/json',timeout=60) as answer:item=next(x for x in json.load(answer)['urls'] if x['digests']['sha256']==digest)
    with urllib.request.urlopen(item['url'],timeout=300) as answer:data=answer.read()
    if hashlib.sha256(data).hexdigest()!=digest:raise ValueError('Bibliotecas C++ nao conferem com o hash aprovado.')
    import io
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        for file in VISUAL_CPP_FILES:
            body=archive.read(next(n for n in archive.namelist() if n.endswith('/Scripts/'+file)))
            if b'Microsoft Corporation' not in body[-20000:]:raise ValueError('Biblioteca sem assinatura da Microsoft: '+file)
            (folder/file).write_bytes(body)
    return folder


def package_engine(source,work):
    """uv.exe da mesma versao e hash aprovados na trava, para instalar em paralelo."""
    from core.motor_pacotes import entries
    import urllib.request
    text=entries(source/'requirements-win.lock')['uv'];number=re.match(r'uv==(\S+)',text)[1];folder=work/'motor';folder.mkdir(exist_ok=True)
    with urllib.request.urlopen(f'https://pypi.org/pypi/uv/{number}/json',timeout=60) as answer:item=next(x for x in json.load(answer)['urls'] if x['filename'].endswith('win_amd64.whl'))
    if item['digests']['sha256'] not in text:raise ValueError('O motor de pacotes nao confere com a trava.')
    wheel=folder/item['filename']
    if not wheel.is_file():
        with urllib.request.urlopen(item['url'],timeout=300) as answer:wheel.write_bytes(answer.read())
    if descriptor(wheel)['sha256']!=item['digests']['sha256']:raise ValueError('Download do motor de pacotes corrompido.')
    with zipfile.ZipFile(wheel) as archive:
        (folder/'uv.exe').write_bytes(archive.read(next(name for name in archive.namelist() if name.endswith('/scripts/uv.exe'))))
        (folder/'uv-LICENSE.txt').write_bytes(archive.read(next(name for name in archive.namelist() if name.upper().endswith('LICENSE-MIT'))))
    return folder


FOREIGN_MARKERS=re.compile(rb'(?i)codex|rejected-cas')


def audit_python(root):
    """Recusa um Python alterado por outra ferramenta.

    As versoes 2.1.0 e 2.1.1 foram montadas com o Python embutido do Codex. O
    ssl.py dele le um arquivo que o EXE nao leva, e toda conexao falhava.
    """
    root=Path(root);altered=[]
    for path in (root/'Lib').rglob('*'):
        if 'site-packages' in path.parts or not path.is_file():continue
        if FOREIGN_MARKERS.search(path.name.encode()) or path.suffix=='.py' and FOREIGN_MARKERS.search(path.read_bytes()):
            altered.append(path.relative_to(root).as_posix())
    if altered:raise ValueError('Python alterado; use o instalador oficial de python.org. Arquivos: '+', '.join(altered[:5]))


def verify_runtime(package,work):
    """Abre o runtime extraido em outra pasta e exige TLS, Tk e venv."""
    folder=work/'runtime-check'
    if folder.exists():shutil.rmtree(folder)
    with zipfile.ZipFile(package) as archive:archive.extractall(folder)
    subprocess.run([str(folder/'python.exe'),'-I','-c','import ssl,tkinter,venv,sqlite3,zlib;ssl.create_default_context()'],check=True,timeout=120,stdin=subprocess.DEVNULL)
    shutil.rmtree(folder,ignore_errors=True)


def verify_executable(executable,work):
    """O EXE pronto, copiado para uma pasta vazia, testa os proprios componentes."""
    folder=work/'exe-check'
    if folder.exists():shutil.rmtree(folder)
    folder.mkdir(parents=True);copy=folder/'check.exe';shutil.copyfile(executable,copy)
    report=folder/'report.json'
    subprocess.run([str(copy),'--root',str(folder/'root'),'--self-test',str(report)],timeout=180,stdin=subprocess.DEVNULL)
    result=json.loads(report.read_text(encoding='utf-8')) if report.is_file() else {'ok':False,'error':'sem relatorio'}
    if not result.get('ok'):raise RuntimeError('O EXE nao passou no proprio teste: '+json.dumps(result,ensure_ascii=False))
    nonce='0'*32
    subprocess.run([str(copy),'--root',str(folder/'root'),'--launcher-probe',nonce],timeout=180,stdin=subprocess.DEVNULL)
    ready=folder/'root/sessions'/('launcher-'+nonce+'.ready')
    if not ready.is_file() or ready.read_text().strip()!=descriptor(copy)['sha256']:raise RuntimeError('O EXE nao abriu a propria tela.')
    shutil.rmtree(folder,ignore_errors=True)
    return result


def test_key(path):
    """Chave descartavel: so em memoria, ou num arquivo para pacotes de teste em sequencia."""
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from cryptography.hazmat.primitives import serialization
    if path and path.is_file():key=Ed25519PrivateKey.from_private_bytes(base64.b64decode(path.read_text()))
    else:
        key=Ed25519PrivateKey.generate()
        if path:
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_text(base64.b64encode(key.private_bytes(serialization.Encoding.Raw,serialization.PrivateFormat.Raw,serialization.NoEncryption())).decode())
    return key,base64.b64encode(key.public_key().public_bytes(serialization.Encoding.Raw,serialization.PublicFormat.Raw)).decode()


def test_channel_source(source,work,public,number=VERSION,broken=False):
    """Copia com chave descartavel, pasta e nome proprios para o EXE de teste."""
    from tools.prepare_public_release import candidates
    copy=work/'test-source'
    if copy.exists():shutil.rmtree(copy)
    for relative in candidates(source):
        target=copy/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source/relative,target)
    path=copy/'core/release_identity.py';text=path.read_text(encoding='utf-8')
    for field,value in (('VERSION',number),('PUBLIC_KEY',public),('CHANNEL','Teste local'),('INSTALL_FOLDER','DIEF JARVIS Teste')):
        text,count=re.subn(rf"(?m)^{field} = '.*'$",f"{field} = {value!r}",text)
        if count!=1:raise ValueError('Identidade de versao inesperada: '+field)
    text=text.replace('TEST_CHANNEL = False','TEST_CHANNEL = True')
    path.write_text(text,encoding='utf-8',newline='\n')
    identity=copy/'VERSION.json'
    identity.write_text(identity.read_text(encoding='utf-8').replace(VERSION,number),encoding='utf-8',newline='\n')
    if broken:(copy/'main.py').write_text("raise RuntimeError('versao de teste com defeito proposital')\n",encoding='utf-8')
    return copy


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--public',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True);parser.add_argument('--signing-key',type=Path)
    parser.add_argument('--test-channel',action='store_true',help='EXE de teste, isolado da instalacao oficial, com chave descartavel')
    parser.add_argument('--test-key',type=Path,help='arquivo da chave descartavel, para assinar mais de um pacote de teste')
    parser.add_argument('--test-version',default=VERSION,help='numero do pacote de teste')
    parser.add_argument('--test-broken',action='store_true',help='pacote de teste que falha ao abrir, para conferir o retorno de versao')
    parser.add_argument('--runtime-base',type=Path,default=Path(sys.base_prefix));parser.add_argument('--skip-exe',action='store_true')
    parser.add_argument('--certificate-thumbprint',default='B77C85CDABB34F3C30A9432413A6A6A83D1329C6')
    args=parser.parse_args();source=args.public.resolve();output=args.output.resolve();output.mkdir(parents=True,exist_ok=True)
    if args.test_channel:
        key,public=test_key(args.test_key);number=args.test_version
        args.certificate_thumbprint=''
    elif args.test_key or args.test_broken or args.test_version!=VERSION:parser.error('As opcoes de teste exigem --test-channel')
    elif not args.signing_key:parser.error('--signing-key e obrigatorio fora do canal de teste')
    else:number=VERSION
    if any(path and path.resolve().is_relative_to(source) for path in (args.signing_key,args.test_key)):raise ValueError('A chave privada nao pode ficar na copia publica.')
    if output.is_relative_to(source):raise ValueError('Artefatos devem ficar fora da copia publica.')
    audit_python(args.runtime_base);audit_python(sys.base_prefix)
    work=output/'pyinstaller-work';work.mkdir(exist_ok=True)
    if args.test_channel:source=test_channel_source(source,work,public,number,args.test_broken)
    else:
        key,public=keypair(args.signing_key)
        from core.release_identity import PUBLIC_KEY
        if PUBLIC_KEY!=public:raise ValueError('Configure PUBLIC_KEY com a chave publica antes de exportar. Publica: '+public)
    from tools.prepare_public_release import audit
    files=application_files(source);audit(source,files)
    application=output/f'DIEF-JARVIS-{number}-application.zip'
    runtime=output/'DIEF-JARVIS-python-3.12-win-x64.zip'
    create_zip(application,source,files)
    create_zip(runtime,args.runtime_base.resolve(),runtime_files(args.runtime_base.resolve()))
    motor=package_engine(source,work);package_visual_cpp(work)
    with zipfile.ZipFile(runtime,'a',zipfile.ZIP_DEFLATED,compresslevel=6) as archive:
        for name in ('uv.exe','uv-LICENSE.txt',*VISUAL_CPP_FILES):archive.write(motor/name,name)
    if os.name=='nt':verify_runtime(runtime,work)
    if not args.skip_exe:
        command=[sys.executable,'-m','PyInstaller','--noconfirm','--clean','--onefile','--windowed','--noupx',
            '--name','DIEF-JARVIS-Setup','--icon',str(source/'config/dief-jarvis.ico'),
            '--version-file',str(source/'tools/windows_version.txt'),
            '--distpath',str(output),'--workpath',str(work),'--specpath',str(work),
            '--paths',str(source),'--add-data',str(source/'config/dief-jarvis.ico')+os.pathsep+'config',
            '--add-data',str(source/'core/spatial/assets/deep-space.png')+os.pathsep+'core/spatial/assets',
            *(value for name in ('matrix.pack','matrix.jpg','nucleo.pack','fundo.jpg','logo.png','ChakraPetch.ttf','Exo2.ttf','ShareTechMono.ttf') for value in ('--add-data',str(source/'resources/entrada'/name)+os.pathsep+'resources/entrada')),
            '--add-data',str(source/'core/spatial/palco/temas.json')+os.pathsep+'core/spatial/palco',
            *(value for name in EXCLUDED for value in ('--exclude-module',name)),str(source/'desktop_launcher.py')]
        subprocess.run(command,check=True,cwd=source)
    if args.certificate_thumbprint:
        subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-File',str(source/'tools/sign_installer.ps1'),
            '-Path',str(output/'DIEF-JARVIS-Setup.exe'),'-CertificateThumbprint',args.certificate_thumbprint],check=True)
    if not (output/'DIEF-JARVIS-Setup.exe').is_file():raise ValueError('EXE ausente; nao ha release completo.')
    if os.name=='nt':print('Teste do EXE:',json.dumps(verify_executable(output/'DIEF-JARVIS-Setup.exe',work)))
    body={'schema':1,'repository':REPOSITORY,'version':number,'platform':'windows-x64','application':descriptor(application),'runtime':descriptor(runtime),
        'launcher':descriptor(output/'DIEF-JARVIS-Setup.exe')}
    signature=base64.b64encode(key.sign(canonical(body))).decode()
    (output/'release.json').write_text(json.dumps({'release':body,'signature':signature},indent=2),encoding='utf-8')
    artifacts=[application,runtime,output/'release.json']
    if (output/'DIEF-JARVIS-Setup.exe').is_file():artifacts.append(output/'DIEF-JARVIS-Setup.exe')
    (output/'SHA256SUMS.txt').write_text(''.join(descriptor(p)['sha256']+'  '+p.name+'\n' for p in artifacts),encoding='utf-8')
    print(json.dumps({'version':number,'artifacts':[p.name for p in artifacts]}))


if __name__=='__main__':main()
