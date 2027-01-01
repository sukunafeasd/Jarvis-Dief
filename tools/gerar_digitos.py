"""Contornos dos algarismos que flutuam no palco, tirados da fonte que ja acompanha o Jarvis."""
import json
import sys
from pathlib import Path
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

ROOT=Path(__file__).resolve().parents[1];LETRAS='0123456789°%:,.-+/ABCDEFGHIJKLMNOPQRSTUVWXYZ$kmhs×↑↓'


def main():
    font=TTFont(ROOT/'resources/entrada/ChakraPetch.ttf');glyphs=font.getGlyphSet();names=font.getBestCmap();unit=font['head'].unitsPerEm;out={}
    for letter in LETRAS:
        name=names.get(ord(letter))
        if not name:print('sem',letter);continue
        pen=SVGPathPen(glyphs,ntos=lambda value:str(round(value)));glyphs[name].draw(pen);out[letter]=[round(glyphs[name].width/unit,3),pen.getCommands()]
    cap=font['OS/2'].sCapHeight or 700
    (ROOT/'core/spatial/palco/digitos.mjs').write_text('// Gerado por tools/gerar_digitos.py a partir da Chakra Petch (OFL).\nexport const UNIDADE='+str(unit)+',ALTURA='+str(cap)+';\nexport const LETRAS='+json.dumps(out,ensure_ascii=False,separators=(',',':'))+';\n',encoding='utf-8');print(len(out),'letras')


if __name__=='__main__':sys.exit(main())
