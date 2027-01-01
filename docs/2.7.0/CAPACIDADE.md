# 2.7.0: como as novidades funcionam

## Verdade (`core/estado_real.py`, `core/verdade.py`)
- `estado_real.ler` fotografa janela, modo, tema, cartao, telas abertas e pede a cena 3D a
  posicao e o tamanho do holograma. `esperar` le ate o efeito aparecer ou o tempo acabar.
- `eu normal` passa pelos dez itens de `NORMAL`; a resposta so e ok quando a lista fica vazia.
- `Trava` funciona por turno. Ordem reconhecida por verbo; frase que afirma algo feito; e o
  resultado das ferramentas daquele turno. Audio nativo e texto para a voz esperam juntos.

## Mensagens (`core/mensagens.py`, `core/correio.py`, `core/vigia.py`)
- Uma fila em memoria; cada fonte sabe listar, abrir e mandar. Nada e gravado em disco.
- Envio direto exige, na fala da pessoa, verbo de envio, o destinatario e parte do conteudo.
  Fora disso vira rascunho e `poder.ask` espera o sim. Pedido do celular sempre confirma.
- `correio` usa IMAP e SMTP com TLS e PEEK. Abrir uma mensagem marca como lida, como em
  qualquer programa de e-mail; verificar nao marca.
- `vigia` olha a cada 75 s o que ja esta ligado. Propaganda nao avisa.

## Computador (`core/exame.py`, `core/limpeza.py`)
- Limpeza por lista fechada de pastas de cache; atalhos e juncoes nao sao seguidos; arquivo
  temporario com menos de seis horas fica. O numero dito e a diferenca medida.
- O que nao pode ser lido aparece como nao medido.

## Painel (`core/painel_vivo.py`, `core/painel_info.py`, `core/painel_saber.json`)
- Leituras do Painel sao sempre GET. Escrita so em mensagem que a pessoa mandou enviar e em
  marcar como lida a conversa que ela pediu para ouvir.
- O cofre do site nao e lido.
- `core/spatial/palco/mascote` e a arte 3D do proprio Painel, sem o quarto.

## Astral (`core/astral_vida.py`, `core/marcas.py`)
- Um relogio de 130 ms cuida de olhar, beirada, janela seguida, tela cheia e texto digitado.
  Sem novidade, nao mexe na cena.
