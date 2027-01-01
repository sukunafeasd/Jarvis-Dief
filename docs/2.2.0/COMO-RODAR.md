# Como rodar e testar localmente

Nada aqui publica, envia ou altera a instalação em uso.

## 1. Testar o EXE no Windows

A pasta `instalador-de-teste` traz três pacotes assinados com uma chave descartável.
Eles usam a pasta **DIEF JARVIS Teste** e o atalho com o mesmo nome, e recusam
pacotes oficiais. O Jarvis em uso não é tocado.

| Pasta | O que é |
| --- | --- |
| `2.2.0` | Instalação normal |
| `2.2.1` | A mesma versão com número maior, para testar atualização |
| `2.2.2-com-defeito` | Falha ao abrir de propósito, para testar o retorno |

Abra `2.2.0\DIEF-JARVIS-Setup.exe` e escolha **Instalar**. Os componentes do Python
são baixados do PyPI: reserve cerca de 3 GB e alguns minutos. O Windows pode avisar
sobre editor desconhecido, porque o EXE de teste não tem certificado.

Para remover: feche o Jarvis, apague `%LOCALAPPDATA%\DIEF JARVIS Teste` e o atalho.

## 2. Rodar pelo código

Com o Python 3.12 de [python.org](https://www.python.org/downloads/windows/):

```powershell
py -3.12 -m venv .venv
```
```powershell
.venv\Scripts\python.exe -m pip install --require-hashes -r requirements-win.lock
```
```powershell
$env:DIEF_JARVIS_DATA_DIR="$env:TEMP\jarvis-teste"; .venv\Scripts\python.exe main.py
```

`DIEF_JARVIS_DATA_DIR` isola os dados. Sem ela, o código usa o seu perfil real.

## 3. Dados fictícios

```powershell
$env:DIEF_JARVIS_DATA_DIR="$env:TEMP\jarvis-teste"; .venv\Scripts\python.exe tools\dados_ficticios.py
```

Cria tarefas, compromissos, lembretes, contatos, memória e uma nota inventados.

## 4. Bateria das ferramentas

```powershell
.venv\Scripts\python.exe tools\jornada_ferramentas.py ferramentas.json
```

Chama cada ferramenta local de verdade em uma pasta temporária e confere que as que
dependem de conta explicam o que falta, sem fingir sucesso.

## 5. Testes automatizados

```powershell
.venv\Scripts\python.exe -m pytest tests -q
```

## 6. Montar os pacotes de teste

```powershell
python tools\build_release.py --public . --output ..\saida --test-channel --test-key ..\chave-teste.txt
```

Acrescente `--test-version 2.2.1` ou `--test-version 2.2.2 --test-broken` para os
outros dois. Use o Python de python.org: a montagem recusa um Python alterado por
outra ferramenta, que foi a causa da falha da 2.1.x.

## 7. Versão oficial

Fora desta rodada. Exige a chave privada do dono do projeto, o certificado e a mesma
verificação: `--signing-key` no lugar de `--test-channel`. O número é o de
`core/release_identity.py`, `VERSION.json` e `tools/windows_version.txt`.
