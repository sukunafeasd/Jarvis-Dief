# Design 2.3.0

Reforma visual completa. Nenhuma ferramenta mudou de comportamento; mudou como o
Jarvis aparece, reage e conversa com a tela.

## Um palco só

`core/spatial/palco.html` substitui as duas páginas anteriores (fundo e núcleo).
A mesma cena desenha mundo, holograma, ícones, placas, login e modos.

| Arquivo | O que faz |
| --- | --- |
| `palco/main.mjs` | Laço, câmera, qualidade automática e tema |
| `palco/nucleo.mjs`, `formas.mjs`, `obras.mjs` | Núcleo, partículas e corpos sólidos dos modos |
| `palco/mundo.mjs`, `cenarios.mjs` | O mundo de cada tema |
| `palco/luz.mjs` | Brilho, distorção de onda e acabamento |
| `palco/icones.mjs`, `assuntos.mjs` | Ícones 3D por ferramenta e por assunto falado |
| `palco/placas.mjs`, `cartoes.mjs` | Texto e cartões em perspectiva |
| `palco/planetas.mjs` | Sistema solar e planetas |
| `palco/entrada.mjs` | Conta, login e despertar |
| `palco/ponte.mjs` | Comandos do aplicativo (mesmos nomes de antes) |

Do lado nativo: `core/stage_view.py` (página), `core/stage_shell.py` (tela limpa,
conta, fala e cartões) e `core/themes.py` (paleta, recorte e letra em toda janela).

As páginas antigas (`index.html`, `space.html`) continuam no pacote para os testes
e para uma volta rápida, mas o aplicativo não as abre mais.

## Temas

`palco/temas.json` traz o tema padrão do Jarvis, as 21 identidades do Painel e os
35 clássicos, exportados do código do site. Depois de editar temas ou ícones:

    python tools/gerar_palco.py

Cores antigas escritas nas telas são traduzidas para a paleta ativa no momento em
que o estilo é aplicado (`themes.tint`). Avisos em verde, amarelo e vermelho são
preservados; em tema claro, escurecem para continuar legíveis.

## Conta do Painel: demonstração

`core/conta_painel.py` tem três contas fictícias e guarda só estado, conta e tema.
**Não abre o site, não troca token e não pede senha.** Para ligar o login real basta
trocar `accounts()` e `confirm()`; os estados `sair`, `aguardando`, `conectada`,
`expirada` e `local` já têm tela.

## Tela limpa

Só o holograma. Mexer o mouse mostra Configurações, conversa, minimizar e fechar
por instantes. Digitar abre a caixa de texto. Com a voz desconectada, a resposta
aparece como legenda. Em Configurações > Aparência dá para manter a barra fixa ou
ligar legendas sempre.

## Instalador

`resources/entrada/nucleo.pack` guarda 72 quadros do próprio palco em dois estados.
A janela mistura os dois conforme o progresso. Não usa placa de vídeo nem internet.

## Desempenho

A cena mede os quadros e reduz partículas e resolução se ficar abaixo de 40 por
segundo. O modo gráfico leve e "Reduzir movimento" continuam disponíveis.

## Licenças

Letras: SIL Open Font License, textos em `resources/temas/fontes/licencas`.
Ícones: Lucide (ISC) e marcas dos serviços. Planetas: Solar System Scope (CC BY 4.0).
Three.js: MIT, em `core/spatial/vendor/package/LICENSE`.
