# Instalação 2.4.0

## O que mudou no tempo
Medido com o mesmo Python do Windows, na mesma máquina e rede, no Windows emulado (Wine).
Serve para comparar os dois caminhos; o número no seu PC depende da internet, do disco
e do antivírus.

| Etapa | 2.3.0 | 2.4.0 |
|---|---|---|
| Preparar o ambiente Python | 13 s | 3 s |
| Componentes antes de abrir | 297 s (todos) | cerca de 10 s (260 MB essenciais) |
| Reconferir cada arquivo recém-instalado | sim | não; só em reparo |
| Do clique em Instalar ao Jarvis aberto, com o EXE | — | 36 s |
| Todas as ferramentas prontas | — | 48 s |

## Como
- `runtime/uv.exe` acompanha o Python privado, com o hash aprovado na trava.
- `requirements-essencial.txt` lista o que é preciso para abrir. O resto da trava chega
  pelo inicializador, com prioridade baixa, e o estado fica em `componentes.json`.
- Oito pacotes que o PyPI só tem em código-fonte já vão montados em `resources/rodas`.
- Todo arquivo continua conferido pelo hash da trava. Se o motor falhar, volta o `pip`.
- `packages/uv` guarda os componentes; a próxima versão baixa só o que mudar.

## Janela
Os quadros vêm do palco 3D no tema Matrix (`tools/gerar_entrada.py`). Uma linha separada
prepara cada quadro antes da hora. Medido: 30,0 quadros por segundo parado e 29,9
extraindo pacotes; antes eram 15.

## Voz padrão
`voz-padrao.json`, na mesma pasta do instalador, traz a chave Fish:

    {"fish_audio": "SUA-CHAVE"}

O instalador guarda a chave no cofre do Windows. Ela não entra no EXE, no código nem no
pacote público. Sem o arquivo, o Jarvis usa a voz nativa da IA.
