"""Um import dentro de um galho apaga, na funcao toda, o nome que ja existia no arquivo.

Foi assim que olhar a tela quebrou sem nenhum teste ver: o nome so falha quando a funcao passa
por outro galho.
"""
import ast
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def sombras(path):
    tree=ast.parse(path.read_text(encoding='utf-8'));known={alias.asname or alias.name.split('.')[0] for node in tree.body if isinstance(node,(ast.Import,ast.ImportFrom)) for alias in node.names};found=[]
    for function in ast.walk(tree):
        if not isinstance(function,(ast.FunctionDef,ast.AsyncFunctionDef)):continue
        own=[];stack=list(function.body)
        while stack:
            node=stack.pop()
            if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef,ast.Lambda,ast.ClassDef)):continue
            own.append(node);stack.extend(ast.iter_child_nodes(node))
        for node in own:
            if isinstance(node,(ast.Import,ast.ImportFrom)) and node.col_offset>function.body[0].col_offset:found+=[f'{path.relative_to(ROOT)}:{node.lineno} {alias.asname or alias.name}' for alias in node.names if (alias.asname or alias.name.split('.')[0]) in known]
    return found


class Sombras(unittest.TestCase):
    def test_no_branch_hides_a_name_of_the_file(self):
        files=[ROOT/'main.py',ROOT/'ui.py',*(ROOT/'core').rglob('*.py'),*(ROOT/'actions').glob('*.py'),*(ROOT/'plugins').glob('*.py')];self.assertEqual([item for path in files for item in sombras(path)],[])


if __name__=='__main__':unittest.main()
