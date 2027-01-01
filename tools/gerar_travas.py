"""Atualiza requirements-win.lock: troca versoes, acrescenta pacotes e as rodas locais.

    python tools/gerar_travas.py [nome==versao ...]

Cada pacote entra com todos os hashes que o PyPI publica para a versao. Pacotes
que o PyPI so oferece em codigo-fonte ja vao montados em resources/rodas, para a
instalacao nao precisar compilar nada. Tambem grava os tamanhos usados na barra
de andamento, em requirements-win.json.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import re
import sys
import urllib.request

ROOT=Path(__file__).resolve().parents[1];LOCK=ROOT/'requirements-win.lock';WHEELS=ROOT/'resources/rodas';SIZES=ROOT/'requirements-win.json'
norm=lambda name:re.sub('[-_.]+','-',name).lower()


def entries(text):
    head=[];found={};current=[]
    for line in text.splitlines():
        if not current and (not line.strip() or line.lstrip().startswith('#')):head.append(line);continue
        if line.lstrip().startswith('#'):continue
        current.append(line)
        if not line.rstrip().endswith('\\'):found[norm(re.match(r'[A-Za-z0-9_.-]+',current[0])[0])]='\n'.join(current);current=[]
    return head,found


def published(name,number):
    with urllib.request.urlopen(f'https://pypi.org/pypi/{name}/{number}/json',timeout=60) as answer:return json.load(answer)


def fits(filename):return filename.endswith('.whl') and ('win_amd64' in filename or filename.endswith('any.whl')) and bool(re.search(r'-(?:py2\.)?py3-|cp312-|abi3-',filename))


def main(changes):
    head,found=entries(LOCK.read_text(encoding='utf-8'))
    for change in changes:
        name,number=change.split('==');data=published(name,number);assert not data['info']['yanked'],change
        hashes=sorted(item['digests']['sha256'] for item in data['urls']);found[norm(name)]=f'{norm(name)}=={number} \\\n'+' \\\n'.join('    --hash=sha256:'+value for value in hashes)
    for path in sorted(WHEELS.glob('*.whl')):
        name,number=path.name.split('-')[:2];digest=hashlib.sha256(path.read_bytes()).hexdigest();text=found[norm(name)];assert '=='+number in text.split()[0],path.name
        if digest not in text:found[norm(name)]=text+' \\\n    --hash=sha256:'+digest
    LOCK.write_text('\n'.join([line for line in head if line.strip()]+[found[name] for name in sorted(found)])+'\n',encoding='utf-8',newline='\n')
    local={norm(path.name.split('-')[0]) for path in WHEELS.glob('*.whl')}
    def size(name):
        number=re.match(r'\S+==(\S+)',found[name])[1]
        if name in local:return name,0
        usable=[item for item in published(name,number)['urls'] if fits(item['filename']) and item['digests']['sha256'] in found[name]]
        if not usable:raise SystemExit('Sem pacote pronto para Windows: '+name+'. Monte a roda em resources/rodas.')
        exact=[item for item in usable if 'cp312' in item['filename']] or usable;return name,exact[0]['size']
    with ThreadPoolExecutor(16) as pool:sizes=dict(pool.map(size,sorted(found)))
    SIZES.write_text(json.dumps(sizes,indent=0,sort_keys=True)+'\n',encoding='utf-8',newline='\n');print(len(found),'pacotes,',round(sum(sizes.values())/1e6),'MB')


if __name__=='__main__':main(sys.argv[1:])
