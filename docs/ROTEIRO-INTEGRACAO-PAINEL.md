# Roteiro futuro: Jarvis e Painel Dief

**Nada deste documento está implementado.** A 2.2.0 não contém token do Painel,
vínculo, endpoint, presença nem chat remoto. O repositório do Painel não foi
consultado nesta rodada; onde o texto fala dele, trata-se de requisito a confirmar.

## O que já ficou preparado no Jarvis

| Ponto de extensão | Onde | Estado |
| --- | --- | --- |
| Provedor de identidade | `core/identity.py`, `IdentityProvider` | Só `LocalIdentityProvider` |
| Origem de tarefa | `core/local_tasks.py`, `KNOWN_ORIGINS` | `remote` recusado |
| Lista autorizável | `Operation.remote_candidate` | `pin_note`, `create_task`, `create_event` |
| Aprovação local | `core/confirm.py` | Ativa para uso local |
| Eventos de estado | `TaskService.subscribe` | Só a interface escuta |

## Etapas sugeridas

Cada etapa pode ser desligada sem afetar o Jarvis local.

1. **Login do Painel.** O navegador do Windows abre a página do Painel; o Jarvis recebe
   um código de uso único com PKCE e retorno em `127.0.0.1`. O Jarvis nunca vê a senha.
   A sessão fica cifrada pelo Windows (DPAPI), separada das autorizações de Gmail e afins.
2. **Vínculo do computador.** O Jarvis gera um par de chaves local e registra só a pública.
   A pessoa confirma o nome do computador nos dois lados.
3. **Revogação.** Pelo site e pelo Jarvis. O servidor passa a recusar a chave; o Jarvis
   apaga a sessão e volta ao perfil local, com dados locais intactos.
4. **Presença.** Conexão de saída, com intervalo longo e estados `online`, `ocupado` e
   `offline`. Desligada por padrão. Não envia janela ativa, aplicativo ou localização.
5. **Trilha de tarefas.** O Painel mostra estados vindos do contrato local. O conteúdo
   só sai do computador com escolha explícita.
6. **Chat remoto.** A mensagem vira proposta de `TaskRequest` com origem `remote`.
   O texto nunca vira comando; só operações da lista, com os parâmetros declarados.

## Riscos e respostas

| Risco | Resposta exigida |
| --- | --- |
| Conta do Painel invadida controla o PC | Aprovação na tela do PC; lista curta; sem shell nem elevação |
| Pedido repetido por reconexão | `idempotency_key` vinda do servidor, com validade |
| Pedido antigo executado depois | Prazo de validade; expirado vira `cancelled` |
| Troca de conta no mesmo Windows | Sessão, fila e histórico por `Identity.subject` |
| Computador vendido ou perdido | Revogação no servidor, com efeito sem contato com o PC |
| Texto de terceiros dando ordens | Conteúdo é dado; só a pessoa autenticada propõe |
| Painel fora do ar | O Jarvis local continua igual; a presença mostra desconectado |

## O que o site e a API precisariam oferecer

- Autorização com PKCE, códigos de uso único, sessões curtas e renovação revogável.
- Cadastro de dispositivos: criar, listar, renomear, revogar e última atividade.
- Canal de saída autenticado pela chave do dispositivo, sem porta aberta no PC.
- Fila de propostas por conta **e** dispositivo, com validade e chave de repetição.
- Autorização conferida no servidor em cada leitura: a conta dona do dispositivo.
- Limite de pedidos, registro de auditoria e exclusão de dados a pedido.

## Testes de isolamento planejados

1. Conta A não lista, não vê presença e não propõe tarefa ao dispositivo da conta B.
2. Trocar o identificador do dispositivo ou da tarefa na requisição devolve recusa igual
   à de item inexistente.
3. Dispositivo revogado não recebe nem conclui nada, mesmo com a conexão ainda aberta.
4. Duas contas do Windows no mesmo PC não compartilham sessão, fila ou histórico.
5. O mesmo pedido entregue três vezes executa uma vez.
6. Pedido remoto de operação fora da lista, com parâmetro extra ou texto de comando é
   recusado antes de aparecer na tela.
7. Recusar na tela, fechar o Jarvis no meio e ficar sem rede produzem estados distintos.
8. Sair do Painel apaga a sessão e mantém notas, memória e conexões locais.

## Dependências e ordem

1. Definir a API de login e dispositivos no Painel, com ambiente de teste próprio.
2. Implementar o provedor em `core/identity.py`, sem alterar o perfil local.
3. Vínculo e revogação, com os testes 1 a 4.
4. Presença, depois trilha, depois chat, cada uma atrás de uma opção desligada.
