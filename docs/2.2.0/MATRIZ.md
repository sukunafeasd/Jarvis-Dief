# Matriz de verificação da 2.2.0

**Nenhuma linha foi verificada em um Windows real.** O EXE rodou no Wine 10, em Linux, sempre na cena leve.

| Estado | Linhas | Significado |
| --- | --- | --- |
| Reparado e verificado | 16 | O fluxo rodou de ponta a ponta no ambiente indicado |
| Verificado em parte | 25 | Parte do fluxo rodou; a coluna "não exercitado" diz o que falta |
| Não verificado no fluxo real | 10 | Há código e, em geral, teste automático; ninguém viu funcionar de verdade |
| Bloqueado por dependência | 11 | Precisa de conta, aparelho, internet aberta ou Windows |
| Planejado | 1 | Fora desta rodada por decisão do escopo |

`J1` a `J10` são as jornadas de [RESULTADOS.md](RESULTADOS.md). Os números de TESTES-WINDOWS são os passos de [TESTES-WINDOWS.md](TESTES-WINDOWS.md). Gatilhos, permissões e dependências estão em `MATRIZ.csv`, que abre no Excel.

## Entrada, instalação e atualização

| Recurso | Falha encontrada | O que mudou | Ambiente | Exercitado | Não exercitado | Estado | Visual / controle / exceção | Evidência |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Instalar do zero | EXE 2.1.1 publicado parava em FileNotFoundError | Python íntegro na montagem; etapas separadas | EXE no Wine | Instalação completa até o painel, com clique em Instalar | Download oficial do GitHub; cena 3D | **Reparado e verificado** | Sim / Sim / Sim | Clipe instalacao-do-zero; J1 |
| Abrir instalação existente | A consulta de versão vinha antes de tudo | Estado local decide | EXE no Wine | Abertura do EXE instalado, duas vezes | Clique no atalho do Windows | **Reparado e verificado** | Sim / Sim / Sim | J2 |
| Abrir sem rede | Não abria | Nenhuma consulta antes de abrir | EXE no Wine | Abertura com a conexão recusada | Cabo ou Wi-Fi desligado | **Reparado e verificado** | Sim / Sim / Sim | J3 |
| Servidor que não responde | A versão antiga abria sem explicar | Tela "Atualização não aplicada" com saídas | EXE no Wine | Servidor que aceita e nunca responde | Rede lenta que termina o download; botão Tentar novamente | **Reparado e verificado** | Sim / Em parte / Sim | J4 |
| Atualizar | O instalador novo só abria a versão antiga | Oferece a própria versão | EXE no Wine | 2.2.0 para 2.2.1, com dados preservados | Aviso e download feitos de dentro do Jarvis aberto | **Verificado em parte** | Sim / Em parte / Sim | J5 |
| Atualizar da 2.0.0 e da 2.1.1 | — | Lê os dados no formato antigo | EXE no Wine | Instalações montadas com os arquivos publicados: perfil e memória mantidos | Uma instalação real, com contas; botão Liberar acesso | **Verificado em parte** | Sim / Em parte / Não | J6 |
| Atualização interrompida | — | Área separada e diário da troca | EXE no Wine | Processo encerrado durante a preparação; reabriu a 2.2.0 | Queda de energia no instante exato da troca (só teste automático) | **Reparado e verificado** | Sim / Sim / Sim | J7; test_entry_flow.py |
| Retomar download | Recomeçava do zero | Arquivo parcial conferido ao final | Só teste automático | Servidor local que derruba a conexão | Download real | **Não verificado no fluxo real** | Sim / Não / Sim | test_entry_flow.py |
| Recusar pacote inválido | — | Tamanho, SHA-256, assinatura e arquitetura | EXE no Wine | Pacote com um byte alterado | Assinatura falsa e arquitetura errada (só teste automático) | **Reparado e verificado** | Sim / Sim / Sim | J8 |
| Voltar da versão que falha | Qualquer queda trocava de versão | Só uma versão recém-instalada volta sozinha | EXE no Wine | 2.2.2 com defeito: voltou à 2.2.1, que abriu | Botão Voltar para X | **Reparado e verificado** | Sim / Em parte / Sim | J9 |
| Reparar | — | Pacotes conferidos ficam guardados | EXE no Wine | Dois arquivos apagados, sem rede: reparou e abriu | Reparo sem pacotes guardados | **Reparado e verificado** | Sim / Sim / Sim | J10 |
| Segunda abertura enquanto roda | O segundo clique não fazia nada | Tela própria | EXE no Wine | Tela "já está em execução" | Trazer a janela para a frente | **Verificado em parte** | Sim / Não / Sim | Imagem ja-em-execucao |
| Falha ao abrir | A janela sumia | Causa, reparo, registros | EXE no Wine | Falha real durante a rodada, com a tela completa | Oferta do modo leve após falha de vídeo | **Verificado em parte** | Sim / Em parte / Sim | Imagem falha-ao-abrir |
| Primeiro uso | Exigia a chave; em perfil novo, notas e tarefas falhavam | Tela nova; comandos locais liberados | EXE no Wine | Nome, Usar sem IA e primeiros comandos | Testar chave; início com o Windows | **Verificado em parte** | Sim / Em parte / Não | Clipe uso-no-exe-instalado |
| Abrir com o Windows | A tarefa antiga exigia administrador | Entrada do usuário atual | Só teste automático | Lógica de registro | Reiniciar o Windows | **Não verificado no fluxo real** | Sim / Não / Em parte | TESTES-WINDOWS 7 |
| Separação entre contas | Havia dados na pasta do código | Dados por conta do Windows | Só teste automático | Caminhos | Duas contas reais | **Não verificado no fluxo real** | — / Não / Não | TESTES-WINDOWS 30 |

## Conversa, voz e tarefas

| Recurso | Falha encontrada | O que mudou | Ambiente | Exercitado | Não exercitado | Estado | Visual / controle / exceção | Evidência |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Comandos por texto sem IA | O texto era ignorado sem IA | Frases locais com resposta visível | EXE no Wine | Nota, tarefa, lembrete, trocar de modo | Todas as frases aceitas (teste automático) | **Reparado e verificado** | Sim / Sim / Sim | Clipe uso-no-exe-instalado |
| Ciclo de tarefa | Sucesso anunciado no envio | Estados, chave de repetição, desfazer | EXE no Wine | Etapas e conclusão no EXE | Cancelar, recusar, desfazer e repetir: só teste automático | **Verificado em parte** | Sim / Em parte / Em parte | local_tasks.json; test_local_core.py |
| Conversa com a IA | O registro dizia "conectado" sem estar | Motivo real e botão que resolve | Painel no Linux | Estado sem chave | Qualquer conversa | **Bloqueado por dependência** | Sim / Não / Sim | TESTES-WINDOWS 8 |
| Voz: escuta, fala, interrupção, eco, aparelhos | Não reproduzida | Volume, fim da fala e estado na barra | — | Nada com som | Tudo | **Bloqueado por dependência** | Em parte / Não / Não | TESTES-WINDOWS 8 a 12 |
| Memória: ver, corrigir, apagar, pausar | Não havia pausa nem correção na tela | Central de memória | Painel no Linux | Lista na tela; pausar e limpar por teste | Corrigir e apagar pelos botões nesta versão final | **Verificado em parte** | Sim / Em parte / Em parte | Imagem ia-e-memoria |
| Personalidade | — | Estado visível no Perfil | Só teste automático | Regras | Efeito em conversa; duas contas | **Não verificado no fluxo real** | Sim / Não / Em parte | test_adaptive_personality.py |
| Lembretes | Dois no mesmo minuto se apagavam | Registro próprio e aviso fora do app | EXE no Wine | Criação no EXE | O aviso tocar, com o Jarvis aberto e fechado | **Verificado em parte** | Sim / Em parte / Em parte | TESTES-WINDOWS 26 |

## Modos

| Recurso | Falha encontrada | O que mudou | Ambiente | Exercitado | Não exercitado | Estado | Visual / controle / exceção | Evidência |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Astral: entrar, controles, sair | Só saía por voz ou atalho oculto | Barra: escrever, nota, pausar, limpar, desfazer, voltar | EXE no Wine e Python do Windows no Wine | Entrada no EXE; todos os botões da barra no painel | Atalho de teclado; monitores | **Reparado e verificado** | Sim / Sim / Em parte | Clipe uso-no-exe-instalado; roteiro s13 |
| Astral: ler janela, destacar, acompanhar | O emulador não tem o serviço | Nota não some ao trocar de janela | Só teste automático | Regras de alvo e privacidade | Qualquer janela real | **Bloqueado por dependência** | Em parte / Não / Em parte | TESTES-WINDOWS 18 a 21 |
| Forja: abrir, prévia, editar, desfazer, sair | Não carregava no Qt 6.11 | Carregamento e prévia isolada | Painel no Linux | Projeto de exemplo aberto, editado, verificado e desfeito | No EXE; exportar; pasta inválida | **Reparado e verificado** | Sim / Em parte / Em parte | Clipe forja |
| Forja: criar com o Codex | Erro bruto em inglês | Causa em português | Painel no Linux | Tela sem conta | Qualquer criação | **Bloqueado por dependência** | Sim / Não / Sim | TESTES-WINDOWS 15 |
| Segurança: diagnóstico e monitor | Sem voz nada aparecia; CPU saía 0% ou 100% | Painel com fontes; CPU medida em janela real | EXE no Wine e Painel no Linux | CPU, memória e disco reais; fontes ausentes sinalizadas; monitor no Linux | Dados do Defender e do firewall | **Verificado em parte** | Sim / Em parte / Sim | TESTES-WINDOWS 25 |
| Segurança: limpeza e cofre | — | Perguntas no painel | Painel no Linux | A pergunta aparece | Limpar ou recuperar de fato | **Verificado em parte** | Sim / Em parte / Não | TESTES-WINDOWS 25 |
| Neural: buscar lembranças | "Projetos" devolvia outra pergunta | Lista por assunto; texto maior | Painel no Linux | Busca por assunto com resultado; busca vazia | Corrigir e fixar a partir da cena | **Verificado em parte** | Sim / Em parte / Sim | Imagem neural |
| Trocar de modo durante uma tarefa | A barra ficava presa após recusa | Confere a cena, não o clique | Python do Windows no Wine | Recusa da Forja no modo leve e troca seguinte | Troca com tarefa em andamento | **Verificado em parte** | Sim / Em parte / Em parte | Roteiro s4 |
| Skills e planetas | "Marte" não era reconhecido | Nomes em português | Python do Windows no Wine | Consultar lista, busca e fichas | Ligar, desligar, permissão revogada | **Verificado em parte** | Sim / Não / Não | ferramentas-wine.json |

## Ferramentas e integrações

| Recurso | Falha encontrada | O que mudou | Ambiente | Exercitado | Não exercitado | Estado | Visual / controle / exceção | Evidência |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Tarefas e agenda local | Banco na pasta do código | Banco no perfil | Python do Windows no Wine | Todas essas ações, e apagar item inexistente | — | **Reparado e verificado** | Em parte / Sim / Sim | ferramentas-wine.json |
| Contatos e notas locais | — | — | Python do Windows no Wine | Criar, buscar, resolver apelido | Editar, apagar, dois contatos iguais | **Verificado em parte** | — / Em parte / Não | ferramentas-wine.json |
| Horários livres e conflitos | Quebrava com evento informado na conversa | Aceita o formato simples | Python do Windows no Wine | Dois eventos em conflito | Agenda Google | **Reparado e verificado** | — / Sim / Não | ferramentas-wine.json |
| Rotinas e resumo do dia | — | — | Python do Windows no Wine | Criar, listar, montar resumo | A rotina disparar | **Verificado em parte** | — / Em parte / Não | ferramentas-wine.json |
| Arquivos da pessoa | — | — | Python do Windows no Wine | Essas ações e arquivo inexistente | Mover, apagar, arquivo protegido | **Verificado em parte** | — / Em parte / Sim | ferramentas-wine.json |
| Planilhas | CSV não abria; ordenar Excel gravava arquivo inválido | Separador e codificação detectados | Python do Windows no Wine | CSV com ponto e vírgula: resumo, filtro, ordem, conversão | Ordenar um XLSX | **Reparado e verificado** | — / Sim / Sim | ferramentas-wine.json |
| Documentos e Office | — | — | Python do Windows no Wine | Criar e reler DOCX; criar XLSX | PDF digitalizado; editar planilha | **Verificado em parte** | — / Em parte / Sim | ferramentas-wine.json |
| Cópia de segurança | Tarefas, contatos e rotinas ficavam de fora | Lista completa e conferência | Python do Windows no Wine e Painel no Linux | Criar, conferir e recuperar em pasta nova | Trocar os dados em uso pela cópia | **Reparado e verificado** | Sim / Sim / Em parte | ferramentas-wine.json |
| PowerShell | Rodava qualquer comando sem perguntar | Confirmação com o texto inteiro | Só teste automático | Classificação, recusa e confirmação com execução simulada | Um comando real | **Não verificado no fluxo real** | Sim / Não / Sim | TESTES-WINDOWS 24 |
| Volume, brilho, teclas | Dizia "concluído" sem conferir | Lê de volta ou avisa | — | Nada | Tudo | **Não verificado no fluxo real** | — / Não / Não | TESTES-WINDOWS |
| Abrir aplicativo | Resposta em inglês | Diz quando não confirmou | Python do Windows no Wine | Aplicativo inexistente | Aplicativo real | **Verificado em parte** | — / Não / Sim | TESTES-WINDOWS 23 |
| Controlar outro aplicativo | Pedia administrador sem precisar | Exigência removida | Só teste automático | Regras | Qualquer aplicativo | **Bloqueado por dependência** | — / Não / Em parte | TESTES-WINDOWS 18 a 23 |
| Gmail | — | — | Python do Windows no Wine | Recusa clara sem conta | Todo o uso com conta | **Bloqueado por dependência** | Sim / Não / Em parte | TESTES-WINDOWS 13 |
| WhatsApp | — | — | Python do Windows no Wine | Recusa clara sem sessão | Todo o uso com conta | **Bloqueado por dependência** | Sim / Não / Em parte | TESTES-WINDOWS 14 |
| Agenda Google, Drive, Outlook, Notion, Spotify | — | — | Python do Windows no Wine | Estado e recusa sem conta | Todo o uso com conta | **Bloqueado por dependência** | Sim / Não / Em parte | TESTES-WINDOWS 16 e 17 |
| MCP, GitHub, Context7, pesquisa, casa, Fish Audio, transcrição | — | — | Python do Windows no Wine | Consulta de estado | Todo o uso | **Bloqueado por dependência** | Sim / Não / Em parte | ferramentas-wine.json |
| Clima, notícias, busca, vídeo | Rede desta sessão bloqueia as fontes | — | Só teste automático | Entrada vazia ou inválida | Consultas reais e links | **Bloqueado por dependência** | Em parte / Não / Em parte | Repetir com internet |
| Acesso pelo celular | Subia sozinho, abria o firewall e mudava o tipo da rede | Sob demanda e em porta limitada | Só teste automático | Regras | Celular e firewall reais | **Não verificado no fluxo real** | Sim / Não / Em parte | Repetir no Windows |

## Telas

| Recurso | Falha encontrada | O que mudou | Ambiente | Exercitado | Não exercitado | Estado | Visual / controle / exceção | Evidência |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Painel e barra de comando | Tecla com foco em botão abria o seletor de arquivos | Teclado vai para o campo | EXE no Wine e Painel no Linux | Digitar, enviar, trocar de modo, respostas | Anexar; microfone; navegação só por Tab | **Verificado em parte** | Sim / Em parte / Sim | Clipes |
| Configurações: sete páginas | Fechar perdia alterações | Aviso de pendências; Sistema e Atividade | Painel no Linux | As sete páginas abertas; descartar e continuar editando | Cada controle operado e conferido após reabrir | **Verificado em parte** | Sim / Em parte / Em parte | Clipe painel-e-configuracoes |
| Conexões | Mensagem técnica em inglês | Causa em português | Painel no Linux | Lista de contas sem conexão | Fluxo de conectar, trocar e desconectar | **Verificado em parte** | Sim / Não / Em parte | Imagem conexoes |
| Confirmações | Aceitava texto formatado | Texto puro, conteúdo inteiro, prazo | Painel no Linux | Confirmar uma cópia de segurança; cancelar por teste | No EXE | **Reparado e verificado** | Sim / Sim / Em parte | Imagem confirmacao |
| Notas e fixados | Nota com ícone de gráfico e aviso falso ao reabrir | Só o texto | EXE no Wine | Nota fixada e mantida ao reabrir | Mover, redimensionar, demais tipos | **Verificado em parte** | Sim / Em parte / Não | Clipe uso-no-exe-instalado |
| Atividade | — | Página nova | Painel no Linux | Lista de lembretes e tarefas | Botões Cancelar e Desfazer nesta versão final | **Verificado em parte** | Sim / Não / Não | Imagem atividade |
| Modo gráfico leve | — | Cena própria, sem WebEngine | EXE no Wine | Usado em todas as jornadas do EXE | Ligar pela tela Sistema; oferta após falha de vídeo | **Verificado em parte** | Sim / Em parte / Não | J1 a J10 |
| Cena 3D | Não roda no Wine | — | Painel no Linux | Por software, com clipes | Placa de vídeo real; fluidez; no EXE | **Bloqueado por dependência** | Sim / Sim / Não | TESTES-WINDOWS 1 |
| Movimento reduzido, teclado e contraste | — | Aplicado às telas novas | Só teste automático | Movimento reduzido em algumas telas | Leitura de contraste medida; percurso completo por teclado | **Não verificado no fluxo real** | Em parte / Não / Não | TESTES-WINDOWS 28 |
| Escalas e vários monitores | — | — | — | 1920×1080 e 1600×1000 a 100% | Outras escalas; segundo monitor | **Não verificado no fluxo real** | Não / Não / Não | TESTES-WINDOWS 27 |
| Falha em um botão | Encerrava o programa inteiro, visto no Astral | Proteção global com registro | Só teste automático | Registro da falha | Provocar uma falha no EXE com a proteção ativa | **Não verificado no fluxo real** | — / Não / Em parte | test_local_core.py |

## Integração futura com o Painel

| Recurso | Falha encontrada | O que mudou | Ambiente | Exercitado | Não exercitado | Estado | Visual / controle / exceção | Evidência |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Contratos de tarefa e identidade | — | Origem remota conhecida e recusada | EXE no Wine | Nota reversível com etapas reais | Desfazer no EXE | **Verificado em parte** | — / Em parte / Sim | CONTRATOS-TAREFAS.md |
| Login, vínculo, presença, chat remoto | — | Só o roteiro | — | — | — | **Planejado** | — / — / — | ROTEIRO-INTEGRACAO-PAINEL.md |

## O que a missão pedia e não foi completado

- **Segunda passada em todos os controles.** Não foi feita por completo. Foram operados a entrada, a barra de comando, os modos e as ações listadas acima; os demais botões de Configurações e Conexões foram vistos, não operados.
- **Bateria em Windows 10 ou 11, voz e integrações com contas de teste.** O ambiente não tinha nenhum dos três.
- **Consumo com a cena 3D, tempo de resposta da IA e reconexão.** Não medidos.
