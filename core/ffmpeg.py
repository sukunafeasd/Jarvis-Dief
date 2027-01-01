"""O ffmpeg que acompanha o Jarvis: converter, cortar e ler audio e video."""
import os
from pathlib import Path
import re
import shutil
import subprocess


def executable():
    """Caminho do ffmpeg; o do computador vale primeiro, depois o do pacote."""
    found=shutil.which('ffmpeg')
    if found:return found
    from core.depois import load
    return load('imageio_ffmpeg').get_ffmpeg_exe()


def run(*arguments,timeout=600):
    """Executa e so aceita sucesso real; o erro vem em uma linha legivel."""
    result=subprocess.run([executable(),'-hide_banner','-loglevel','error','-nostdin','-y',*map(str,arguments)],capture_output=True,timeout=timeout,
        creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if result.returncode:
        lines=[line for line in result.stderr.decode('utf-8',errors='replace').splitlines() if line.strip()];raise ValueError('O arquivo não pôde ser processado: '+(lines[-1][:200] if lines else 'formato não reconhecido')+'.')
    return result


def info(path):
    """Duracao, tamanho da imagem e formatos, lidos do proprio arquivo."""
    text=subprocess.run([executable(),'-hide_banner','-nostdin','-i',str(path)],capture_output=True,timeout=20,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)).stderr.decode('utf-8',errors='replace')
    value={}
    if match:=re.search(r'Duration: (\d+):(\d+):(\d+(?:\.\d+)?)',text):value['seconds']=int(match[1])*3600+int(match[2])*60+float(match[3])
    if match:=re.search(r'Stream .*Video: (\w+).*?, (\d{2,5})x(\d{2,5}).*?([\d.]+) fps',text):value.update(video=match[1],width=int(match[2]),height=int(match[3]),fps=float(match[4]))
    if match:=re.search(r'Stream .*Audio: (\w+).*?, (\d+) Hz, ([\w.]+)',text):value.update(audio=match[1],rate=int(match[2]),channels=match[3])
    if not value:raise ValueError('Não reconheci áudio nem vídeo neste arquivo.')
    return value


def clock(seconds):minutes,rest=divmod(round(seconds),60);return f'{minutes}min {rest}s'


def output_ready(path):
    if not Path(path).is_file() or not os.path.getsize(path):raise ValueError('O arquivo de saída não foi criado.')
