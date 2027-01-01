# Comandos e resultados

Base: `main` em `c5696f0f0c42cd8336c209876d688851f61c272b` (v2.1.1).
Resultado: 2.2.0, canal de teste, sem publicação.

## Ambientes

| Nome usado na matriz | O que é | O que não cobre |
| --- | --- | --- |
| EXE no Wine | O EXE de teste, montado por PyInstaller com Python 3.12.14 de Windows, rodando no Wine 10 em Linux | Cena 3D (o WebEngine não roda no Wine), áudio, Defender, acessibilidade, permissões reais |
| Painel no Python do Windows | O mesmo código, no Python de Windows instalado pelo EXE, no Wine | O mesmo |
| Painel completo no Linux | Qt 6.11 com a cena 3D por software | Tudo que é próprio do Windows |
| Teste automático | `pytest` no Linux, com Python 3.13 | Testes que exigem Windows ou Edge |

Não houve Windows real, microfone, som, placa de vídeo, contas de teste nem chave de
IA nesta rodada. O que depende disso está em `TESTES-WINDOWS.md`.

## A falha de abertura

1. O EXE 2.1.1 publicado foi baixado do GitHub e aberto em perfil isolado: parou em
   "Não foi possível obter a versão oficial", com `FileNotFoundError` na etapa
   `lookup` e sem versões registradas, igual ao registro relatado.
2. O `ssl.py` dentro dele procura `codex-rejected-cas.pem`, que não está no EXE. O
   mesmo vale para a 2.1.0. A 1.0.0 e a 2.0.0 não têm essa alteração.
3. Uma segunda causa possível foi lida no código, não observada no computador do
   relato: a variável `SSLKEYLOGFILE`, definida por alguns antivírus, apontando para
   um arquivo que o programa não consegue abrir. O EXE novo ignora essa variável.
4. A montagem agora recusa esse Python. Conferido: runtime 2.0.0 aceito; 2.1.0 e 2.1.1
   recusados, com o nome dos arquivos.

## Jornadas no EXE (Wine)

Todas em perfis isolados, na cena leve, com o EXE de teste. O registro bruto está em
`evidencias/jornadas-exe.txt`.

| Jornada | Resultado | Tempo total | Até o painel aparecer |
| --- | --- | --- | --- |
| J1 Instalar do zero, componentes já baixados | Instalou e abriu a 2.2.0 | 334 s | 6,7 s |
| J2 Abrir de novo pelo EXE instalado | Abriu; perfil, tarefas e lembrete mantidos | 8,4 s | 6,9 s |
| J3 Abrir com a conexão recusada | Abriu em modo local | cerca de 8 s | cerca de 7 s |
| J4 Instalador 2.2.1 com servidor que não responde | Explicou e abriu a 2.2.0 | 21 s | 6,7 s |
| J5 Atualizar da 2.2.0 para a 2.2.1 | Atualizou e guardou a anterior | 80 s | 7,9 s |
| J6 Da 2.0.0 e da 2.1.1 para a 2.2.0 | Atualizou; perfil e memória mantidos | 148 s | 7 s |
| J7 Processo encerrado durante a preparação | Reabriu a 2.2.0 e limpou a sobra | 7,8 s | 6,2 s |
| J8 Pacote com um byte alterado | Recusou, explicou e abriu a 2.2.0 | 14,5 s | 6,5 s |
| J9 Atualizar para a 2.2.2 com defeito | Voltou à 2.2.1, que abriu em seguida | 78 s | 7 s |
| J10 Dois arquivos apagados, sem rede | Mostrou quais, reparou e abriu | 81 s | 6,7 s |

Três ressalvas:

- **J1** foi medida em uma compilação anterior à final, com o mesmo instalador. A final
  repetiu a instalação reaproveitando os componentes já instalados.
- **J6** usou instalações montadas a partir dos arquivos publicados de cada versão,
  com perfil e memória fictícios. Não foi uma instalação real em uso.
- No registro bruto, a primeira passagem de J7 e J8 partiu da 2.2.1 e por isso não
  testou nada. As linhas que valem são as últimas de cada uma, partindo da 2.2.0.

A primeira tentativa de instalação desta rodada falhou por um erro introduzido por
mim (`NameError` em `main.py`). O EXE mostrou a tela de falha com a causa; o erro foi
corrigido e ganhou um teste que executa a função de abertura.

Os tempos servem para comparar etapas entre si. Em um Windows real serão outros.

## Ferramentas

`python tools/jornada_ferramentas.py` chama 114 ações com dados fictícios.

| Ambiente | Passaram | Falharam |
| --- | --- | --- |
| Linux | 114 | 0 |
| Python do Windows no Wine | 113 | 1: listar janelas por acessibilidade, serviço ausente no Wine |

Nas ferramentas com conta, passar significa explicar o que falta. **Não** significa
que a integração funcionou com uma conta.

## Testes automatizados

Mesmos comandos, mesmo computador Linux, para a base e para o código novo.

| | Passaram | Falharam |
| --- | --- | --- |
| v2.1.1 | 1493 | 89 |
| 2.2.0 | 1584 | 61 |

Sessenta das 61 falhas também ocorrem na base. A outra,
`test_cancel_before_start_does_not_consume_daily_attempt`, falhou uma vez na suíte
completa e não se repetiu em 15 execuções isoladas; não sei a causa

As demais dependem, na maior parte, de bibliotecas do Windows ou do Edge, ausentes
aqui; **não** foram analisadas uma a uma. Rode a suíte no Windows antes de publicar.
Testes que mudaram de contrato foram reescritos: entrada, distribuição, consentimento,
PowerShell, número de páginas e textos acentuados.

## Medidas

| Medida | Antes | Depois |
| --- | --- | --- |
| Tamanho do EXE | 89 MB | 22 MB |
| CPU da animação de entrada, neste ambiente | 102% de um núcleo | cerca de 26% |
| CPU parado, modo leve, neste ambiente | 80 a 99% | cerca de 30% |

Consumo da cena 3D, tempo de resposta da IA e reconexão não foram medidos: dependem
de placa de vídeo e de conta.
