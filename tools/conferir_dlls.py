"""Procura DLLs que um Windows limpo nao teria, em um ambiente ja instalado.

    python tools/conferir_dlls.py <env/id> <runtime>

Precisa de pefile. Lista so as bibliotecas C++ da Microsoft usadas por algum
componente e ausentes tanto da pasta dele quanto da pasta do Python.
"""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys

FAMILIES=('msvcp','mfc','vcomp','concrt','vcruntime','vccorlib')


def imports(path):
    import pefile
    try:
        image=pefile.PE(str(path),fast_load=True);image.parse_data_directories([1]);return path,[item.dll.decode().lower() for item in getattr(image,'DIRECTORY_ENTRY_IMPORT',[])]
    except Exception:return path,[]


def main(environment,runtime):
    environment,beside=Path(environment),{path.name.lower() for path in Path(runtime).glob('*.dll')};missing=defaultdict(set)
    files=[path for path in environment.rglob('*') if path.suffix.lower() in ('.pyd','.dll') and path.is_file()];bundled={path.name.lower() for path in files if path.parent.name.endswith('.libs')}
    with ThreadPoolExecutor(8) as pool:
        for path,names in pool.map(imports,files):
            near={item.name.lower() for item in path.parent.iterdir()}
            for name in names:
                if name.startswith(FAMILIES) and name not in near|beside|bundled:missing[name].add(path.relative_to(environment).as_posix())
    for name,users in sorted(missing.items()):print(name,sorted(users)[:6])
    print('Nenhuma DLL ausente.' if not missing else f'{len(missing)} DLL(s) ausente(s).');return bool(missing)


if __name__=='__main__':raise SystemExit(main(*sys.argv[1:3]))
