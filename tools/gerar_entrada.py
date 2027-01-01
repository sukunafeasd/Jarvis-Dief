"""Empacota os quadros gravados do palco 3D: instalador (Matrix) e modo leve (Prime).

    python tools/gerar_entrada.py <pasta com a/ e b/>          instalador, 30 por segundo
    python tools/gerar_entrada.py <pasta com a/ e b/> prime    modo leve, 15 por segundo

a/ e o esboco e b/ o nucleo vivo, na mesma pose; o quadro 000 traz a cena inteira.
O fim do laco se dissolve no comeco, e a borda direita ja vem dissolvida no fundo.
"""
import io
import json
from pathlib import Path
import struct
import sys
from PIL import Image

OUT=Path(__file__).resolve().parents[1]/'resources/entrada'
SIDE,BLEND=680,18
FILES={'matrix':('matrix.pack','matrix.jpg',30),'prime':('nucleo.pack','fundo.jpg',15)}


def main(folder,theme='matrix',quality=66):
    pack,picture,fps=FILES[theme]
    folder=Path(folder);paths={kind:sorted((folder/kind).glob('*.png')) for kind in 'ab'};count=min(len(value) for value in paths.values())-1-BLEND
    scene=Image.open(paths['a'][0]).convert('RGB')
    # O fundo sem o nucleo: a metade direita espelhada cobre o lugar dele na borda.
    scene.save(OUT/picture,quality=88,optimize=True,progressive=False);under=scene.crop((0,0,SIDE,SIDE))
    edge=Image.linear_gradient('L').transpose(Image.Transpose.ROTATE_90).resize((SIDE,SIDE)).point([255 if v<219 else round(255*(1-(v-219)/36)) for v in range(256)])
    body=io.BytesIO();frames={}
    for kind in 'ab':
        frames[kind]=[];load=lambda index:Image.open(paths[kind][index+1]).convert('RGB')
        for index in range(count):
            image=load(index)
            if index<BLEND:image=Image.blend(load(count+index),image,(index+.5)/BLEND)
            image=Image.composite(image,under,edge);data=io.BytesIO();image.save(data,'WEBP',quality=quality,method=5);frames[kind].append((body.tell(),data.tell()));body.write(data.getvalue())
    head=json.dumps({'lado':SIDE,'fps':fps,'tema':theme,'quadros':frames},separators=(',',':')).encode();(OUT/pack).write_bytes(b'DIEF'+struct.pack('<I',len(head))+head+body.getvalue())
    print(count,'quadros por estado,',round((OUT/pack).stat().st_size/1e6,1),'MB')


if __name__=='__main__':main(*sys.argv[1:3])
