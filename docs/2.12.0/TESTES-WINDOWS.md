# O que foi conferido e o que depende do Windows real

Conferido aqui:
- Listra verde e preta: reproduzida igual a da foto, com a suavizacao das placas boas ligada, e sumida
  depois da correcao. `tests/test_blindagem.py` marca qualquer conta invalida em todas as cenas, inclusive
  abertura e Forja, e falha sem a correcao.
- Preludio, abertura, Forja, exploracao e zelador: no aplicativo verdadeiro em Linux, filmados. Clique,
  setas e Esc na exploracao; motor de ensaio na Forja, com uma pagina de verdade no fim.
- Resolver sozinho: cada motivo contra copias (programa fechado, internet, pagina, arquivo, navegador) e o
  caminho inteiro ate o modelo receber o resultado. Envio, compra e exclusao nunca se repetem.
- Inicializador em tela cheia: cerca de 30 quadros por segundo em 1080p, em Linux.
- Windows simulado (Wine), sempre no modo grafico leve, porque a cena 3D nao roda nele: atualizacao da
  2.11.0 em 37 s, instalacao do zero em 30 s, e nenhuma janela por cima do login. De 201 chamadas de
  ferramentas, 200 passaram; a que falhou (ler janelas pela acessibilidade) depende de um servico que o
  simulador nao tem, e ja falhava antes. Nele o processo ja nasce administrador: a tela de permissao foi
  vista so em Linux.

So no Windows real:
- Piscadas pretas. A causa foi tratada por leitura e por medida em Linux, mas depende de placa, driver e
  monitor. Se aparecer alguma: Configuracoes > Aparencia > Video > "Procurar piscadas por 45 segundos".
- A tela de administrador, o pedido do Windows ao abrir pelo atalho, programas abrindo sem esse poder e
  arrastar arquivos para a janela.
- Spotify fechado: abrir escondido, ficar pronto e tocar.
- A Forja com a conta Codex da pessoa.
- Como as trilhas soam: elas foram conferidas por medida, nao por ouvido.
