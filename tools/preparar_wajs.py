"""Traz o WA-JS (Apache-2.0) para dentro do Jarvis, sem o que ele faria pelas costas da pessoa.

Uso: python tools/preparar_wajs.py wppconnect-wa-js-X.Y.Z.tgz
Sai a medicao de uso do Google e saem os servidores de terceiros que montariam previa de link:
o endereco que a pessoa manda para um amigo nao passa por ninguem.
"""
import hashlib
import re
import sys
import tarfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
FORA=('https://analytics.google.com/g/collect','https://wppc-linkpreview.cloudtrix.com.br','https://wajsapi.titanchat.com.br','https://cobrancas.uppermesh.com.br','G-MTQ4KY110F')


def main(source):
    with tarfile.open(source) as pack:
        text=pack.extractfile('package/dist/wppconnect-wa.js').read().decode('utf-8');version=re.search(r'"version":\s*"([^"]+)"',pack.extractfile('package/package.json').read().decode())[1]
    for item in FORA:
        if item not in text:raise SystemExit('Nao achei o que tirar, confira a versao nova: '+item)
        text=text.replace(item,'about:blank' if item.startswith('http') else 'G-0')
    text=text.replace('disableGoogleAnalytics:!1','disableGoogleAnalytics:!0').replace('linkPreviewApiServers:null','linkPreviewApiServers:[]')
    left=[url for url in set(re.findall(r'https?://[a-zA-Z0-9.-]+',text)) if not re.search(r'whatsapp\.(com|net)$|//wa\.me$|w3\.org$|apache\.org$|wppconnect\.io$|github\.com$',url)]
    if left:raise SystemExit('Sobrou endereco de fora: '+', '.join(left))
    head=f'/*! WA-JS {version}, Copyright WPPConnect Team, Apache License 2.0 (ver core/web/LICENCA-wa-js.txt).\n   Modificado para o Jarvis: sem medicao de uso e sem servidores externos de previa de link. */\n'
    target=ROOT/'core/web/wa.js';target.write_text(head+text,encoding='utf-8');print(version,len(text),hashlib.sha256(target.read_bytes()).hexdigest())


if __name__=='__main__':main(sys.argv[1])
