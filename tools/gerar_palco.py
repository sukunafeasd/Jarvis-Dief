"""Gera core/spatial/palco/dados.mjs a partir dos temas e dos icones.

O palco abre por file://, onde o Chromium nao aceita fetch. Rode depois de mudar
core/spatial/palco/temas.json ou resources/ui-icons.
"""
import json
from pathlib import Path
import re
ROOT=Path(__file__).resolve().parents[1]
MARCAS={'gmail','googlecalendar','googledrive','googlegemini','github','homeassistant','notion','spotify','whatsapp'}

PLANETAS={'mercury':'mercury','venus':'venus_atmosphere','earth':'earth_daymap','moon':'moon','mars':'mars','jupiter':'jupiter','saturn':'saturn','uranus':'uranus','neptune':'neptune','sun':'sun'}


def main():
    themes=json.loads((ROOT/'core/spatial/palco/temas.json').read_text(encoding='utf-8'))
    icons={}
    for path in sorted((ROOT/'resources/ui-icons').glob('*.svg')):
        text=re.sub(r'<!--.*?-->|<title>.*?</title>','',path.read_text(encoding='utf-8'),flags=re.S)
        body=re.sub(r'\s+',' ',re.search(r'<svg[^>]*>(.*)</svg>',text,re.S)[1]).strip()
        icons[path.stem]={'marca':path.stem in MARCAS,'corpo':body}
    out='// Gerado por tools/gerar_palco.py. Nao edite.\nexport const TEMAS='+json.dumps(themes,ensure_ascii=False,separators=(',',':'))+';\nexport const ICONES='+json.dumps(icons,ensure_ascii=False,separators=(',',':'))+';\n'
    (ROOT/'core/spatial/palco/dados.mjs').write_text(out,encoding='utf-8',newline='\n')
    target=ROOT/'core/spatial/palco/planetas';target.mkdir(exist_ok=True)
    for name,source in PLANETAS.items():
        image=json.loads((ROOT/f'core/spatial/assets/{source}-sss.json').read_text(encoding='utf-8'))['image']
        (target/f'{name}.mjs').write_text('// Solar System Scope, CC BY 4.0. Gerado por tools/gerar_palco.py.\nexport default '+json.dumps(image)+';\n',encoding='utf-8',newline='\n')
    print(len(themes),'temas;',len(icons),'icones;',len(out)//1024,'KB')


if __name__=='__main__':main()
