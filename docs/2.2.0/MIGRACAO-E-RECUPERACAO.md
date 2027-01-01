# Migração de dados e recuperação

## Onde fica cada coisa

Pasta padrão: `%LOCALAPPDATA%\DIEF JARVIS` (no canal de teste, `DIEF JARVIS Teste`).

| Pasta ou arquivo | Conteúdo | Apagar perde dados? |
| --- | --- | --- |
| `data` | Contas, memória, tarefas, lembretes, preferências | **Sim. Nunca apague.** |
| `versions` | Aplicativo atual e anterior | Não; o reparo refaz |
| `runtime`, `env` | Python privado e componentes | Não; o reparo refaz |
| `packages` | Pacotes conferidos, para reparar offline | Não; será baixado de novo |
| `logs` | Registros sem conteúdo pessoal | Não |
| `installation.json` | Qual versão está em uso | Não; é reconstruído |

Cada conta do Windows tem a própria pasta. Autorizações são cifradas pelo Windows
para aquela conta e não abrem em outra.

## O que muda ao chegar na 2.2.0

A atualização não apaga nem move o formato antigo; copia uma vez e passa a usar o novo.

| Antes | Agora |
| --- | --- |
| `environment` único | `env\<conjunto>`; o antigo é reaproveitado se for igual |
| `versions\X\config` e `memory` ligados por junção | Leitura direta em `data` |
| Tarefas, rotinas e anexos na pasta do código | `data\memory` |
| Início com o Windows por tarefa com administrador | Entrada normal desta conta |
| Lembretes em uma tarefa do Windows por minuto | `data\reminders.json` e uma tarefa por lembrete |

Se a tarefa antiga de início tiver sido criada como administrador, o Windows pode
negar a remoção. O Jarvis avisa e mostra o nome dela: `DIEF-JARVIS-Logon`, no
Agendador de Tarefas.

Se arquivos antigos pertencerem ao administrador, a entrada mostra **Liberar acesso**.
O Windows pede a confirmação uma única vez.

## Voltar atrás

- **A versão nova não abriu:** a anterior volta sozinha e a tela explica.
- **A nova abriu, mas você quer a anterior:** quando a tela de entrada mostrar uma
  falha, use **Voltar para X**. Só existe uma versão anterior guardada.
- A 2.2.0 não altera a estrutura dos bancos antigos. Lembretes criados nela não
  aparecem na 2.1.1.

## Recuperar por conta própria

1. Abra o Jarvis pelo atalho. Se algo faltar, escolha **Reparar**.
2. Se o atalho sumiu, abra `DIEF JARVIS.exe` na pasta da instalação.
3. Se o EXE também sumiu, execute o instalador de novo, na mesma conta do Windows.
   Ele encontra a pasta `data` e a mantém.
4. Se `installation.json` estiver danificado, ele é refeito a partir de `versions`.

## Cópia de segurança

Peça "faça um backup" ou use a ferramenta de cópias. O arquivo vai para
`Documentos\Copias do Jarvis` e inclui memória, personalidade, conversas, tarefas,
contatos, rotinas, lembretes e preferências. **Não inclui** senhas, chaves nem
autorizações: depois de trocar de computador, conecte as contas de novo.

Para recuperar uma cópia:

1. Peça para restaurar a cópia em uma pasta nova. Os dados em uso não são tocados.
2. Feche o Jarvis.
3. Renomeie `data\memory` para `memory-antiga`.
4. Copie a pasta `memory` e o `reminders.json` recuperados para dentro de `data`.
5. Abra o Jarvis e confira. Se algo estiver errado, desfaça a troca do passo 3.

`preferences.json` serve para consulta; copiar as preferências é manual.

## Registros úteis para suporte

`logs\last-start.json` (tempos), `logs\last-update-error.json` (última falha),
`logs\application.log` e `logs\falhas.log`. Em Configurações > Sistema, **Copiar
diagnóstico** reúne o essencial sem dados pessoais.
