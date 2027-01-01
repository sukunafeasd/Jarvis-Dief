# Contratos locais de tarefa

Vale para a 2.2.0. Código: `core/local_tasks.py` (ciclo), `core/local_operations.py`
(operações), `core/local_commands.py` (frases sem IA), `core/confirm.py`
(aprovação na tela) e `core/identity.py` (quem usa). Testes: `tests/test_local_core.py`.

**Nada aqui abre porta, fala com o Painel ou aceita pedido de fora do computador.**

## Peças separadas

| Peça | Responsabilidade | O que ela não pode fazer |
| --- | --- | --- |
| Entrada | Transformar texto, voz ou clique em `TaskRequest` | Aprovar, executar ou informar sucesso |
| `TaskService.submit` | Validar operação, parâmetros, origem e repetição | Aceitar operação não registrada |
| Aprovação | Mostrar o pedido na tela e esperar o clique | Ser respondida por quem pediu |
| Execução | Informar etapas reais e respeitar cancelamento | Declarar sucesso sem dizer como conferiu |
| Ouvintes | Receber cópias do estado para mostrar | Alterar a tarefa |

## Pedido

```python
TaskRequest(operation='pin_note', parameters={'text': 'Comprar café'},
            origin='text', idempotency_key='...')
```

- `origin`: `text`, `voice` ou `interface`. O valor `remote` é conhecido e **recusado**
  com o código `origin_not_enabled`.
- `idempotency_key`: a mesma chave para a mesma operação devolve a tarefa já criada.
  É o que impede executar duas vezes após clique repetido ou reconexão.
- Parâmetros não declarados, de outro tipo ou acima do tamanho são recusados.

## Estados

```
proposed ─► awaiting_approval ─► running ─► succeeded
    │              │                │  ├──► failed
    │              └──► cancelled ◄─┘  ├──► uncertain     terminou, mas ninguém confirmou
    └────────────────► running         └──► interrupted   o Jarvis fechou no meio
```

`succeeded` exige que a execução devolva `verified: true`. Sem isso o estado é
`uncertain`, e a interface não pode dizer que deu certo. Uma tarefa `interrupted`
nunca é repetida sozinha.

## Resultado

```json
{"schema":1,"id":"…","operation":"pin_note","title":"Fixar uma nota","origin":"text",
 "parameters":{"text":"Comprar café"},"state":"succeeded",
 "steps":[{"text":"Preparando a nota","at":"…"},{"text":"Fixando no painel","at":"…"},{"text":"Conferindo na tela","at":"…"}],
 "result":{"verified":true,"message":"Nota fixada no painel."},
 "error":null,"reversible":true,"undone":false}
```

Erros têm `code` estável e `message` legível. Exceções inesperadas gravam só o tipo.

| Código | Quando |
| --- | --- |
| `unknown_operation` | A operação não está registrada |
| `invalid_parameters` | Campo desconhecido, ausente, de outro tipo ou longo demais |
| `unknown_origin` / `origin_not_enabled` | Origem desconhecida / origem remota |
| `approval_unavailable` | Precisa de aprovação e não há tela para mostrar |
| `denied` | A pessoa recusou |
| `cancelled` | Cancelada antes de concluir |
| `unverified` | Terminou sem confirmação do resultado |
| `interrupted` | O programa fechou durante a execução |
| `not_reversible` | Não há como desfazer |

## Operações registradas

| Operação | Escopo | Reversível | Candidata a uso remoto futuro |
| --- | --- | --- | --- |
| `pin_note` | local | Sim: volta a nota anterior ou solta | Sim |
| `create_task` | local | Sim: apaga a tarefa criada | Sim |
| `create_event` | local | Sim: cancela o lembrete | Sim |
| `open_app` | aplicativos | Não | **Não** |

Não existe, por escolha, operação genérica de shell, script, arquivo arbitrário ou
elevação. O PowerShell é uma ferramenta da conversa local: leituras simples rodam
direto e qualquer outro comando aparece inteiro na tela e espera o clique.

## Registrar uma operação nova

```python
tasks.register(Operation('nome_curto','Título para a pessoa',executar,
    {'campo':{'required':True,'label':'o campo','max':200}},
    approval='screen', reversible=True, undo=desfazer))
```

`executar(contexto, **parametros)` chama `contexto.step('texto')` em cada etapa real,
o que também é o ponto de cancelamento, e devolve `{'verified': bool, 'message': str}`.

## Privacidade

- As tarefas ficam em `data/local_tasks.json`, no perfil do Windows, até 200 itens.
- **Configurações > Atividade** mostra, desfaz e limpa o histórico.
- Uma futura exportação deve levar `id`, `operation`, `state`, `error.code` e horários.
  Texto da nota, títulos e nomes de aplicativos ficam locais, salvo escolha explícita.

## Demonstração

Com o Jarvis aberto, sem internet: escreva `fixe uma nota: testar o ciclo`.
A nota aparece, a tarefa surge em Atividade com três etapas e **Desfazer** a remove.
