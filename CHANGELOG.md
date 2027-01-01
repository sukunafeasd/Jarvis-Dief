# Historico

## 1.0.3

- Salva as conexões junto com as configurações e restaura pela sessão da conta, sem criar PIN.
- Mantém a importação opcional de cópias antigas protegidas pelo PIN anterior.
- Corrige a leitura de bancos SQLite em cópias antigas e mostra o resultado real do salvamento.

## 1.0.2

- Uma sessão do Jarvis por conta. O novo login encerra a sessão anterior.
- Os ajustes da conta são consultados ao entrar e a abertura remota de conexões mostra a configuração neste computador.

## 1.0.1

- Exibe no Painel os estados das conexões e abre o cartão de configuração no computador vinculado.
- Registra separadamente os backups automáticos e os solicitados manualmente pela conta.

## 1.0.0 — novo canal estável

- Nova base do Jarvis com as melhorias da revisão 2.10.0, presença no Painel e chat remoto opcional.
- O primeiro instalador do novo canal usa um perfil separado e consulta as próximas versões assinadas no GitHub.
- As instalações anteriores mantêm seus próprios arquivos. Instale a 1.0.0 uma vez para entrar no novo canal.

## 2.10.0 - Noticias simbionte, WhatsApp por dentro e Astral que enxerga

### Astral e visao
- Corrigido o defeito que existia desde a 2.6: todo "olha a tela" caia na camera, e o ramo da tela
  quebrava logo depois. Agora a camera so abre quando a pessoa fala dela.
- Entrar no Astral podia prender o aplicativo ao carregar um componente antigo do Windows na hora
  errada. Ele e carregado na abertura.
- Tres jeitos de capturar a tela; se um falhar, o proximo assume.
- Icone, jogo ou programa que nao informa os botoes: ele acha pelo que ve na imagem e clica ou marca.
- Um erro antigo nao prende mais a mesma ferramenta pelo resto da sessao.

### WhatsApp e redes
- O WhatsApp e lido por dados, nao pelo desenho da pagina: todas as conversas, arquivadas tambem,
  todas as mensagens novas de cada uma, ate 500 de uma vez, e "mais pra tras" quantas vezes quiser.
- Procura uma palavra em todas as conversas, inclusive antigas. Audio vira texto sozinho.
- Resposta so e "enviada" quando o servidor do WhatsApp recebe. Nome que serve para duas pessoas
  vira pergunta. Arquivos tambem vao.
- Envio que ficou sem confirmacao nao trava mais a conversa: "nao chegou, manda de novo" ou "ja conferi,
  faz um novo envio" libera na hora. Sem esse pedido, ele continua sem mandar em dobro.
- O QR aparece na propria pagina de Conexoes, sem janela.
- Instagram, Messenger, Telegram, Discord, X, LinkedIn e TikTok na mesma fila: lista, conversa
  inteira, busca e resposta conferida.

### Conexoes
- A aba Plugins acabou. O que fazia a mesma coisa saiu; o que era unico virou cartao em Conexoes,
  com ligar, desligar, testar e configurar.

### Fixados
- Um terco da area de antes, por padrao. Cabem oito. Os que ja estavam la encolhem uma vez.
- "Diminui o clima", "as pecas estao muito grandes", "mais um pouco": muda, mede e diz a verdade.
- Da para fixar qualquer coisa. Vinte e quatro pecas novas: lembretes, lista de marcar, metas,
  contador de agua, foco, contagem para um dia, hora no mundo, lua de hoje, sol, ano em pontos,
  musica tocando, internet, bateria, disco, Painel, frase, QR, dado, planta que cresce, lareira,
  aquario, galaxia, qualquer figura em 3D e qualquer foto.

### Dia e noticias
- A abertura do dia acontece na primeira entrada, e so nela. As fontes se ligam ao holograma por
  filamentos, cada assunto ganha a propria peca e a fala sai sem espera entre um e outro.
- As noticias saem de dentro dele, presas a tentaculos de um simbionte robotico. Cada uma com um
  resumo curto feito da materia; as palavras acendem no tempo da fala. No fim ele puxa todas de volta.

### Entender
- "Encerrar sessao", dito certo ou torto, fecha o Jarvis na hora.
- Palavras erradas ou parecidas viram a acao, a pagina, a conexao ou a peca mais perto.

## 2.9.0 - Fixados vivos, Astral de vidro e conexoes com prova

### Fixados refeitos
- Cada assunto fixado virou um objeto 3D proprio, no mesmo espaco do holograma: clima em um mundo de
  vidro com cidade e tempo de verdade, reator do computador, cristais de tarefas, relogio orbital da
  agenda, envelope que abre, balao de conversa, planeta de noticias, folha de nota, moldura de foto.
- Novos para fixar: dolar e cripto, placar de um time, luzes da casa, relogio e timer em ampulheta.
- Numeros solidos que flutuam e giram so no algarismo que mudou.
- "Fixa o dolar e a minha agenda" funciona na hora, sem consultar antes. Cabem seis.
- Arrastar, roda do mouse para o tamanho, dois cliques para abrir, botao direito para o menu.
- A peca responde quando perguntam sobre ela; a chuva la fora passa de leve pelo painel.
- Ajuste novo: levar os fixados junto no modo Astral.

### Astral
- O fundo ficou transparente de verdade; estava pintado e cobria o monitor inteiro.
- Ele confere sozinho se a camada ficou transparente neste computador e, se nao, recorta os itens.
- Olhar: uma fonte que falha nao derruba as outras, e a imagem chega ao modelo de voz atual pelo
  caminho que ele aceita. Marcar: nao exige mais que o holograma saia da frente.

### Conexoes
- Google: a janela abre Gmail, Agenda e Drive, marca um por um, diz a conta e so entao fecha. A
  placa mostra numeros reais. Ha "Trocar de conta" e "Copiar diagnostico".
- WhatsApp: responder nao depende mais de um unico desenho da pagina; reaproveita a conversa ja
  aberta, guarda o rascunho da pessoa e so repete quando tem certeza de que nao saiu.

### Abrir telas
- Configuracoes ficam prontas de fundo e entram com movimento. Antes, montar travava a tela.
- O programa inteiro ficou mais leve: um filtro examinava em Python todo evento de toda tela.

## 2.8.0 - Tudo conectado, tudo na sua conta

### Conexoes
- Pagina nova: uma placa por servico. Um clique ja comeca; a folha ao lado guia o resto.
- Navegador do Jarvis: a pessoa entra uma vez em uma janela comum, que se fecha sozinha, e ele
  usa aquela conta em segundo plano, sem mexer no mouse nem na tela. Google, Instagram,
  Facebook, X, LinkedIn, TikTok, Reddit, Pinterest, Discord, Telegram, Outlook, Trello, Canva,
  Spotify, Netflix, Twitch, Mercado Livre, Amazon e iFood, mais qualquer site pelo endereco.
- Google com um clique, sem projeto nem credencial: Gmail, Agenda e Drive.
- Chave copiada e percebida sozinha, so no formato daquele servico e so com a folha aberta.
- Telegram: fala com o Jarvis de longe, com QR. Sem comando de sistema, sem administrador, e com
  um "sim" escrito para o que e perigoso.
- iCloud, calendarios por link, Todoist, Notion, GitHub, ganchos, avisos no celular, OBS, Home
  Assistant, Philips Hue, WLED, Shelly, Tasmota, e cerebros extras (OpenAI, Claude, Groq,
  OpenRouter, DeepSeek, Mistral, Grok, Ollama e LM Studio) para as tarefas longas.
- Nada fica "ligado" sem o servico ter respondido; quem recusa fica amarelo e pede um clique.

### Tudo salvo na conta
- Configuracoes, memoria, conversas, habilidades, rotinas e ajustes seguem a conta do Painel
  para outro computador, em um unico arquivo privado da propria pessoa.
- Chaves e sessoes so saem do computador cifradas com um PIN que so a pessoa sabe.

### Ferramentas novas
- `agenda`, `navegar`, `servicos`, `casa`, `consulta` (dolar, cripto, futebol, feriados, CEP,
  CNPJ, FIPE, juros, loteria), `musica`, `conexao` e `habilidade`.
- Compra, pagamento e fechamento de pedido sempre pedem um "sim".
- "Abre o Valorant": jogos da Steam, da Epic e da Riot abrem pelo nome.
- Cenas novas: agenda, casa, placar, tabela, cotacao e loteria.

### Habilidades
- 31 prontas e ligadas: meu dia, gastos, habitos, compras, modos foco, jogo e reuniao, faxina,
  comparar e vigiar preco, pesquisa completa, estudar, simulado, interprete e outras.
- A pessoa cria as dela falando ou na pagina Habilidades.
- As antigas, feitas para quem programa, sairam da tela e do modelo.

### Ajuste fino
- 23 opcoes com efeito real e 7 perfis prontos, na pagina ou por voz ("fala mais devagar",
  "nao perturbe das 22 as 7", "modo turbo").

### Consertos
- Trava da verdade cobre agenda, cotacao, gastos, redes, pedidos, jogo e musica.
- Um "sim" dito na sala nao libera pedido feito de longe.
- Alerta de processador so depois de dois minutos no talo; GPU em jogo nao e problema.
- Plugins que exigem conta ou pacote ausente nao sao mais oferecidos ao modelo.

## 2.7.0 - Verdade, mensagens, o computador por dentro e o Painel na ponta da lingua

### Verdade
- "Volta ao normal" agora desfaz tudo: Astral, exploracao, descanso, Ultron, Forja, tamanho,
  lugar, transparencia e telas abertas. Antes so mexia no descanso e respondia "ok".
- Toda acao sobre ele mesmo termina lendo o estado real da janela e da cena. Se algo nao
  voltou, ele diz exatamente o que faltou.
- Trava da verdade: depois de uma ordem, a primeira frase espera. Se ele ia dizer "pronto"
  sem nenhuma ferramenta ter dado certo, a frase nao sai, e ele precisa fazer ou contar a
  verdade. Duas vezes seguidas, o proprio aplicativo fala por ele.

### Mensagens
- `mensagens`: WhatsApp, e-mail e conversas do Painel em uma fila numerada. Le uma por uma,
  inteira, com autor e hora; responde, escreve, procura, arquiva, apaga e marca como lida.
- O que a pessoa ditou sai na hora. O que ele escreveu, ou para varias pessoas, aparece na
  tela e sai com um unico "sim". So diz enviado quando a conversa confirmou.
- E-mail sem projeto no Google: senha de app em Conexoes, guardada no cofre do Windows.
  Gmail, Yahoo, iCloud, UOL, BOL, Terra, Zoho e outros com IMAP.
- WhatsApp: ate 80 mensagens por leitura, autor em grupo, tipo e duracao de midia, e envio
  para numero que nao esta nos contatos.
- Mensagem nova aparece em um cartao que sai sozinho e em um numero no holograma do Astral.

### O computador por dentro
- `exame`: saude geral com problemas e solucoes, pecas, programas, inicializacao (liga e
  desliga), rede, seguranca, verificacao do Defender, processos, mapa do espaco, maiores
  arquivos, parados ha mais de um ano, copias identicas e um arquivo por dentro.
- `exame limpar`: temporarios e caches, medindo antes e depois. Documentos, downloads,
  senhas, cookies e historico nunca entram. A Lixeira so com a palavra da pessoa.

### Painel Dief
- `painel`: conta, moedas, nivel, avisos, quem esta online, jogos, versao do EXE e o mascote
  (nome, forma, humor, roupa, onde esta), lidos ao vivo pela sessao da pessoa.
- Conhecimento de todas as paginas, cargos, loja (190 itens), 70 pecas e 7 formas de mascote,
  jogos e EXE, gerado do codigo do proprio site por `tools/gerar_painel.py`.
- "Chama meu mascote": ele aparece em 3D ao lado do Jarvis, com a roupa que usa no site.

### Cenas e Astral
- Cenas novas que andam com o trabalho de verdade: mensagens, limpeza, saude do computador,
  mapa do espaco e arquivos que nascem, andam ou caem na lixeira.
- Astral: voa em arco com rastro e se inclina, olha para o mouse, manda um feixe de luz ate o
  que marca ou clica, encosta na beirada e fica espiando, senta em uma janela e vai com ela,
  sai de cima do que a pessoa digita e se recolhe em jogo ou video em tela cheia.

## 2.6.0 - Capacidade: tela livre, olhos, maos e o computador inteiro

### Tela livre
- Poe qualquer coisa ao lado do holograma, dentro do painel e tambem no Astral: textos,
  listas, cartoes com foto, tabelas, graficos, fluxogramas, linhas do tempo, icones e
  formas 3D, desenhos, imagens, contagens, codigo e medidores ao vivo.
- Biblioteca propria com 3.500 figuras em 3D e busca em portugues. O que nao existe em 3D
  vira foto.
- Os itens se acomodam sozinhos e o holograma abre espaco. Arrastam com o mouse, saem no
  x, podem ser guardados com um nome e trazidos de volta. Desfazer vale para a tela.

### Olhos e maos
- `olhar` numera botoes, icones, campos e textos de qualquer janela. `agir` clica, digita,
  aperta teclas, rola e arrasta pelo numero ou pelo texto, e conta o que mudou.
- `marcar` desenha contorno, circulo, seta, foco, sublinhado e numero sobre o Windows.
- Se estiver na frente do alvo, ele sai sozinho para o Astral.
- Senhas: o nome e o conteudo desses campos nunca sao lidos.

### O computador inteiro
- Arquivos, programas, janelas, processos, instalacao pelo catalogo do Windows e comandos
  do PowerShell, direto, sem clique de confirmacao. Administrador: o Windows pergunta uma
  vez e vale ate fechar o Jarvis; nada fica instalado.
- Continuam com pergunta falada: formatar disco, apagar o Windows ou a pasta inteira do
  usuario, e acao perigosa logo depois de ler site, e-mail ou mensagem quando a pessoa
  nao pediu aquilo. Pedido pelo celular continua com confirmacao.
- Tarefas de varios passos rodam ao lado da conversa, com os passos na tela.

### Conversa que nao trava
- Ferramenta demorada nao cala mais o Jarvis: ele avisa que esta fazendo, continua
  ouvindo e conta o resultado quando termina.
- Se a resposta para no meio, reconecta em 13 s (eram 30) e retoma o pedido. Um modelo que
  fica mudo duas vezes da lugar ao proximo.
- Modelo de conversa novo (Gemini Live 1), com os anteriores de reserva e escolha em
  Configuracoes > IA e memoria.
- Configuracoes abrem sem o limite de 5 s que fazia ele tentar de novo sem parar.

### Ele mesmo
- Tamanho, lugar, modo, transparencia, tema e telas, igual no painel e no Astral.
- Sabe dos proprios erros e do proprio estado.
- Astral: cada frase deixou de injetar um relatorio da janela na conversa, e pedidos de
  ver e marcar deixaram de cair na rotina antiga.

### Holograma
- Sairam os aneis grandes, a faixa de letras e as orbitas. No lugar, uma mira colada na
  silhueta que se fecha quando ele escuta e o espectro da voz, que so existe quando fala.

### Pensado no uso
- Atalhos de voz ("quando eu falar modo jogo, abre a Steam"), alguns prontos.
- Ctrl+Alt+J chama o Jarvis de qualquer programa.
- "O que voce sabe fazer?" abre um guia com exemplos.

Detalhes em `docs/2.6.0/`.

## 2.5.0 - Holograma autonomo, abertura rapida e cerebro enxuto

### Abertura e fluidez
- A cena abre em etapas: janela e login aparecem primeiro, o 3D entra quando a placa
  termina de prepara-lo. A tela "Acordando o Jarvis" deixou de existir.
- Os programas graficos compilam em cerca de 1 s no DirectX; antes, um deles levava 48 s.
- Fim do nucleo piscando: dois avisos dividiam o mesmo campo e geravam pulsos sem parar.
- A qualidade se ajusta por quadros reais, sem mexer no tamanho da tela, e e lembrada.
- Se a placa de video reiniciar, a cena volta sozinha.
- A abertura completa acontece uma vez por dia; nas outras o nucleo surge direto.
- Diagnostico de video para copiar e modo de compatibilidade em Aparencia.

### Holograma
- Olho com iris de laminas, casca de placas com circuito, espectro de voz em barras,
  sondas autonomas, base projetora e cone de luz. Ele olha, se reorganiza e inspeciona
  sozinho, e as sondas montam os icones das ferramentas.
- Troca de tema em malha hexagonal, cenarios com textura nova e mais contraste.
- Instalador e modo leve com o holograma novo.

### Icones na hora certa
- So aparecem com uma ferramenta visivel em uso ou quando a resposta trata do que foi
  pedido. Programas usam o proprio icone; "Envio conferido" so com conferencia.

### Inteligencia
- De 40 mil para 9 mil tokens antes da primeira palavra.
- Sabe quem e: versao, corpo, voz, tema, conta, modos, contas ligadas, configuracoes.
- Regras de cada ferramenta chegam com o primeiro resultado dela.
- A voz comeca na primeira oracao.

Detalhes em `docs/2.5.0/`.

## 2.4.0 - Login do Painel, instalacao rapida e escuta corrigida

### Conta do Painel Dief
- O login e o do site, dentro do Jarvis e no tema Matrix. Sem conta conectada nada
  funciona: conversa, ferramentas, paineis, atalhos e celular. Nao ha modo sem conta.
- Perfil, foto, cargo e nivel vem do site. O holograma forma o retrato de quem entrou.
- Tema nos dois sentidos: mudou no site, muda no Jarvis; mudou no Jarvis, muda no site.
  Os temas que a conta ainda nao tem aparecem com cadeado.
- Sessao encerrada no site tranca o Jarvis e pede para entrar de novo.
- Cada conta tem os proprios dados neste computador. O token fica no cofre do Windows;
  a senha e digitada na pagina do site e nunca e guardada.

### Instalacao
- Componentes baixados em paralelo e so o essencial antes de abrir. As ferramentas
  terminam de chegar com o Jarvis aberto; fechar no meio continua de onde parou.
- Nada e compilado no computador da pessoa, e o que acabou de ser instalado nao e
  conferido de novo arquivo por arquivo.
- Janela no Matrix, com 30 quadros por segundo preparados fora da linha da tela.

### Correcoes
- Piscadas: a janela inteira era redesenhada por uma camada vazia, a economia de
  quadros era lida como lentidao e cada pulso clareava a tela toda.
- Escuta: volume baixo e corrigido; microfone mudo, bloqueado pelo Windows ou
  trocado durante o uso e percebido, explicado e reaberto.
- Ver a tela: funciona com o Jarvis em tela cheia e com texto pequeno legivel.
- Clima: usa a cidade salva sem perguntar e entende "Cidade - UF".
- Raciocinio ajustavel: Rapido, Equilibrado ou Profundo.
- Voz Fish pronta na primeira abertura e com resposta mais rapida.
- Audio e video com ffmpeg incluido; texto em imagens com o leitor do Windows.
- `av` 19.0.1, com corrupcao de memoria, trocado pela 19.0.2.
- Controle de janelas, fala e transcricao nao dependem mais de um Visual C++ ja
  instalado: as bibliotecas da Microsoft que faltam num Windows limpo vao junto.

Detalhes em `docs/2.4.0/`.

## 2.3.0 - Design novo do Jarvis inteiro

- Palco 3D unico: holograma vivo, mundo por tema, ondas, feixes e luz.
- Tela limpa: so o holograma. Controles aparecem ao mexer o mouse; digitar abre a
  caixa de texto; sem voz, a resposta vira legenda.
- Icones 3D enquanto ele trabalha e quando fala de um assunto, com a cor do assunto
  e o numero que ele acabou de dizer.
- Num resumo longo, o que ja foi dito fica numa prateleira embaixo.
- Clima, computador, tarefas, agenda, Gmail, WhatsApp e pesquisas viraram cartoes
  em perspectiva no proprio palco.
- Transformacoes para Forja, Seguranca, Neural, Astral e planetas.
- 21 temas do Painel, 35 classicos e o tema proprio do Jarvis, em todas as janelas.
- Entrada com a identidade do login do Painel. **A conta ainda e de demonstracao:**
  nao abre o site nem troca credenciais.
- Instalador, atualizacao e reparo com o mesmo holograma, que nasce com o progresso.

Detalhes em `docs/2.3.0/DESIGN.md`.

## 2.2.0 - Reforma da entrada, dos modos e das ferramentas locais

**Quem esta na 2.1.0 ou 2.1.1 precisa baixar este instalador uma vez.** Aqueles
dois EXEs foram montados com um Python que procura um arquivo ausente do pacote;
toda conexao segura falhava com `FileNotFoundError` antes de consultar versoes, e
por isso eles nao conseguem se atualizar sozinhos.

### Instalar, abrir, atualizar e reparar
- Uma instalacao valida abre sem internet e sem consultar versoes antes.
- O mesmo EXE oferece Instalar, Atualizar ou Reparar, conforme o que encontra.
- Downloads continuam de onde pararam; tamanho, SHA-256, assinatura e arquitetura
  sao conferidos antes de qualquer troca.
- A versao anterior fica guardada ate a nova abrir. Se a nova falhar, ela volta.
- O Jarvis nao pede mais administrador para abrir. Existe um botao para isso em
  Configuracoes > Sistema, para os poucos casos em que faz diferenca.
- A montagem do pacote recusa um Python alterado e testa o EXE pronto.

### Uso
- Barra de comando com modos, ferramentas do modo, estado do microfone e respostas.
- Texto, modos, notas, tarefas e lembretes funcionam sem IA conectada.
- Astral com controles sobre a area de trabalho: escrever, pausar a observacao,
  anotar, limpar, desfazer e voltar.
- Seguranca mostra leituras reais e diz quando uma fonte nao respondeu.
- Forja voltou a carregar no Qt 6.11 e isola a previa do projeto.
- Forma Neural lista o que esta salvo por assunto.
- Memoria pode ser vista, corrigida, apagada e pausada.
- Configuracoes avisa sobre alteracoes nao salvas e ganhou Sistema e Atividade.

### Seguranca
- Comandos do PowerShell que nao sejam leitura simples aparecem inteiros na tela e
  so rodam com o clique da pessoa.
- O acesso pelo celular so liga quando pedido, em porta limitada a rede privada, e
  nunca mais altera a categoria da rede do Windows.
- Uma falha em um botao nao fecha mais o programa inteiro.

### Dados
- Dois lembretes no mesmo minuto nao se sobrescrevem e continuam apos atualizar.
- A copia de seguranca passou a incluir tarefas, contatos, rotinas e lembretes, que
  antes ficavam de fora sem aviso.
- Planilhas brasileiras (`;` e Windows-1252) sao lidas; ordenar uma planilha do
  Excel nao gera mais um arquivo invalido.

Contratos e testes: `docs/CONTRATOS-TAREFAS.md` e `docs/2.2.0/`.

## 2.1.1 - Recuperacao do atualizador

- Consulta alternativa ao manifesto assinado no GitHub quando a API esta
  temporariamente indisponivel ou limitada; verificacoes sem cache HTTP.
- Novas tentativas em segundo plano com intervalo progressivo e aviso agil.
- Downloads temporariamente interrompidos podem tentar novamente ate tres
  vezes. Hash incorreto, certificado invalido e falhas permanentes nao sao ignorados.
- Arquivos preexistentes no destino nao sao apagados durante falhas de download.
- Versoes rejeitadas podem ser tentadas novamente mediante confirmacao.
- Reparacao do inicializador mesmo quando a aplicacao ja esta atualizada.
- Instaladores externos nao sobrescrevem diretamente um EXE instalado.
- Troca atomica do inicializador, copia anterior recuperavel, teste de abertura
  sem contas e restauracao se esse teste falhar.
- Registros locais de falhas e mensagens que distinguem recuperacao efetiva
  de recuperacao indisponivel. Dados pessoais permanecem separados.

O teste do inicializador verifica seu bootstrap, nao todas as funcoes do app.
Rede, armazenamento, permissoes e protecoes do Windows ainda podem impedir
uma atualizacao; nesses casos nao se deve anunciar sucesso.

## 2.1.0 - Reparos e estabilidade

- Reune as correcoes locais posteriores a 2.0: voz, noticias, contexto,
  comandos, conexoes, interface e distribuicao Windows.
- Recuperacao de sessoes de voz, tratamento de renovacao da conexao e
  normalizacao de texto para reduzir leitura literal de marcacao e simbolos.
- Noticias apresentadas por etapas confirmadas pela interface, com
  cancelamento da sequencia quando a conversa e interrompida.
- Marcacoes no Espectro por nomes de controles acessiveis, com tratamento
  de alvos ambiguos e sem inventar coordenadas ou confirmar sucesso falso.
- Protecao contra repetir envios pendentes ou de resultado incerto.
- Monitor de resposta nao considera pacotes vazios ou pensamento interno
  como progresso entregue ao usuario.
- Instalador com verificacao, consentimento de atualizacao, aviso durante
  o uso e preservacao de dados e da versao anterior para recuperacao.
- Pacote instalado sem testes e relatorios de desenvolvimento; o codigo
  completo, testes e documentacao continuam no repositorio.

Atualizacao de manutencao, sem novo modo principal. Servicos externos ainda
dependem de rede, disponibilidade, limites e credenciais de cada pessoa.
A assinatura Equipe Dief e local e autoassinada; nao garante reputacao publica.

## 2.0.0

- Modo Espectro com presenca transparente no desktop, observacao automatica da
  janela ativa, pausa persistente, notas e marcacoes coloridas.
- Modo Forja integrado ao Codex com conexao individual, projetos e biblioteca.
- Protocolo Ultron de diagnostico, monitoramento e recuperacao controlada.
- Forma Neural para consultar memorias reais com fontes.
- Personalidade adaptativa e acompanhamento de tarefas por etapas verificaveis.
- Tema espacial renovado, icones de servicos, planetas e configuracoes reorganizadas.
- Fixados atualizaveis, correcoes de voz Fish Audio e interrupcao com pausas naturais.
- Melhorias de comandos, contexto visual, conexoes e atualizacao diaria.
- Instalador e atualizacao da 1.0 pelo mesmo canal assinado, preservando dados locais.

Requer Windows x64 e internet na preparacao. Cada pessoa conecta suas contas.
Forja requer instalacao do Codex. Integracoes opcionais podem instalar componentes
adicionais. O certificado Equipe Dief e local e autoassinado.

## 1.0.0

Primeira distribuicao oficial DIEF JARVIS para Windows x64.

- Instalador EXE independente de uma instalacao previa de Python.
- Inicializacao como administrador e ambiente Python privado.
- Verificacao inicial de atualizacoes, dependencias, arquivos, audio e contas.
- Atualizacoes por GitHub Releases com assinatura Ed25519 e SHA-256.
- Dados e contas locais separados das versoes do aplicativo.
- Recuperacao da versao anterior quando uma atualizacao nao inicia.
- Interface espacial, noticias no nucleo e previas animadas por assunto.
- Configuracoes em portugues, conexoes e memoria local.

O uso de servicos externos exige as credenciais do proprio usuario.
Nenhuma conta, chave, historico ou sessao de navegador e distribuida.
