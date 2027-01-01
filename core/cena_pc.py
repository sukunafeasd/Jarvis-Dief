"""O que aconteceu com os arquivos, visto na tela: a pasta nasce, o arquivo anda, o apagado some.

So aparece depois de o resultado ser real, e sai sozinho.
"""
from pathlib import Path
from core import tela

TIPOS={'imagem':'jpg jpeg png gif webp bmp heic svg ico psd','video':'mp4 mkv avi mov webm wmv','musica':'mp3 wav flac ogg m4a aac','documento':'doc docx odt rtf txt md','tabela':'xls xlsx csv ods','apresentacao':'ppt pptx','pdf':'pdf','pacote':'zip rar 7z tar gz iso','programa':'exe msi bat cmd ps1 appx','codigo':'py js ts html css json java c cpp cs xml yml yaml'}
EXT={ext:kind for kind,words in TIPOS.items() for ext in words.split()}


def ficha(name,state='',folder=None,detail=''):
    """Um cartao de arquivo: tipo, nome e onde."""
    path=Path(str(name).rstrip('\\/'));kind='pasta' if folder else EXT.get(path.suffix.lower().lstrip('.'),'arquivo');return {'id':str(name),'nome':path.name or str(name),'tipo':kind,'ext':'' if folder else path.suffix.lower().lstrip('.')[:5],'detalhe':detail,'estado':state}


def _pasta(path):
    try:return Path(path).is_dir()
    except OSError:return False


def arquivos(p,result,player):
    """Monta a cena do que foi feito; nada quando deu errado ou nao ha o que ver."""
    if player is None or not result.get('ok'):return False
    action=p.get('acao','listar');rows=[];title='';seconds=6
    where=lambda path:Path(path).parent.name or str(Path(path).parent)
    if action=='criar_pasta':rows=[ficha(path,'novo',True,'em '+where(path)) for path in result.get('criadas',[])[:8]];title='Pasta criada' if len(rows)==1 else 'Pastas criadas'
    elif action in ('criar_arquivo','escrever','compactar'):rows=[ficha(result['caminho'],'novo',False,'em '+where(result['caminho']))];title='Arquivo criado' if action!='escrever' else 'Arquivo gravado'
    elif action=='renomear':rows=[ficha(result['para'],'novo',_pasta(result['para']),'antes '+result['de'])];title='Renomeado'
    elif action in ('mover','copiar'):done=result.get('movidos') or result.get('copiados') or [];rows=[ficha(path,'chegou',_pasta(path),'em '+where(path)) for path in done[:8]];title='Movido' if action=='mover' else 'Copiado'
    elif action in ('apagar','apagar_de_vez'):rows=[ficha(name,'apagado',not Path(name).suffix,result.get('onde','')) for name in result.get('apagados',[])[:8]];title='Na Lixeira' if action=='apagar' else 'Apagado de vez';seconds=4
    elif action=='procurar':
        found=result.get('achados') or result.get('itens') or result.get('resultados') or [];rows=[ficha(item.get('caminho') or item.get('nome') if isinstance(item,dict) else item,'',isinstance(item,dict) and item.get('tipo')=='pasta',where(item.get('caminho') if isinstance(item,dict) and item.get('caminho') else item)) for item in found[:12] if item];title='Encontrei';seconds=20
    elif action=='listar' and result.get('itens'):rows=[ficha(item.get('nome','') if isinstance(item,dict) else item,'',isinstance(item,dict) and item.get('tipo')=='pasta',item.get('tamanho','') if isinstance(item,dict) else '') for item in result['itens'][:12]];title=Path(result['caminho']).name or result['caminho'];seconds=20
    if not rows:return False
    total=result.get('total') or len(rows);tela.passageira('arquivos',{'itens':rows,'mais':max(0,total-len(rows))},player,title,seconds);return True
