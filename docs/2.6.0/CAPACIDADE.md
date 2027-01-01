# Capacidade: como funciona

## Ferramentas que o modelo enxerga

| Ferramenta | Faz | Onde |
|---|---|---|
| tela | poe, muda, move, tira e guarda conteudo | core/tela.py, core/biblioteca.py, palco/quadro.mjs |
| eu | o proprio Jarvis | core/eu.py |
| olhar | ve a tela, a janela, a si mesmo ou a camera | core/olhos.py |
| agir | mouse e teclado | core/maos.py |
| marcar | desenha sobre o Windows | core/marcas.py |
| programas, arquivos, comando | o computador | core/pc.py |
| fazer | tarefa de varios passos | core/ajudante.py |
| atalho | atalhos de voz | core/atalhos_voz.py |

As antigas equivalentes (`INTERNAL` em core/ferramentas_ia.py) seguem no aplicativo e nas
rotas locais, mas nao sao oferecidas ao modelo: duas ferramentas para o mesmo pedido
faziam ele errar a escolha.

## Medicao com o modelo real

66 pedidos do dia a dia, primeira ferramenta escolhida:

| Versao | Modelo | Acertos |
|---|---|---|
| 2.5.0 | gemini-3.5-flash-lite | 20 de 36 |
| 2.6.0 | gemini-3.5-flash-lite | 35 de 36 |
| 2.6.0 | gemini-3.1-flash-lite | 26 de 30 (2 sem resposta por cota) |
| 2.6.0 | gemini-3.1-flash-lite, pedidos compostos | 15 de 15 |

Sete conversas de varios passos terminaram com o resultado certo e uma fala, em 0,9 a 1,6 s
(uma levou 5,5 s). O ajudante resolveu quatro tarefas simuladas em 2 a 7 s.
Os modelos medidos sao os de texto: o de voz nao pode ser medido fora do aplicativo.

## Permissoes (core/poder.py)

- Pedido da pessoa, por voz ou texto, neste computador: direto.
- Sempre pergunta: formatar ou limpar disco, apagar o Windows, a raiz ou a pasta do usuario.
- Pergunta quando o turno leu conteudo de fora e a pessoa nao pediu aquele tipo de acao:
  um site ou e-mail nao pode mandar apagar, instalar ou executar.
- Celular: continua com confirmacao.
- Configuracoes > Sistema > Controle total desliga tudo isso e volta a perguntar.

O ajudante de administrador (core/administrador.py) e aberto pela janela do proprio
Windows, fala so com o Jarvis que o chamou, por um canal com chave de uso unico, e termina
junto com ele.

## Voz

core/voz_ao_vivo.py guarda o que muda entre modelos. Ordem: gemini-live-1, gemini-4-live,
gemini-3.1-flash-live-preview e 2.5. Recusa de configuracao em um modelo novo desce a
escada na hora, sem pedir a chave de novo.
