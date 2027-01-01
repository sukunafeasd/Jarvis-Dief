# Conta do Painel no Jarvis 2.4.0

## Como funciona
1. O Jarvis abre a página de login do site (`https://paineldief.vercel.app/?exe=1`) dentro
   da própria janela. A senha é digitada na página do site.
2. O site abre uma sessão própria para este aparelho, como já faz com navegador e EXE.
   Entrar pelo Jarvis não desconecta os outros.
3. O Jarvis guarda só o token, no cofre do usuário do Windows (DPAPI). A página de login
   usa um navegador que vive na memória e some depois.
4. Sem conta conectada, `core/acesso.py` mantém tudo trancado: conversa, ferramentas,
   comandos digitados, configurações, atalhos, celular e lembretes na tela.

No modo gráfico leve, ou se o componente de navegador não abrir, aparece um formulário
próprio que envia direto para o login oficial. A senha não é guardada nem registrada.

## O que o Jarvis pede ao site
| Pedido | Para quê | Quando |
|---|---|---|
| `POST /auth/login` | entrar (feito pela página do site) | no login |
| `GET /auth/me` | confirmar de quem é a sessão | uma vez por login |
| `GET /users/{id}` | perfil e tema, sem marcar presença | a cada 15 s em uso, 60 s parado, e ao voltar para a janela |
| `POST /auth/refresh` | renovar a sessão | ao abrir e a cada hora |
| `PATCH /users/me/prefs` | equipar o tema escolhido no Jarvis | na troca |
| `POST /auth/logout` | encerrar só esta sessão | ao sair |

Nenhum arquivo do site foi alterado. O token nunca sai para outro endereço e não há
redirecionamentos.

## Limites que vêm do site
- A sessão vale 24 horas (`ACCESS_TTL_MIN=1440`). O Jarvis renova enquanto está aberto.
  Depois de mais de um dia fechado, ele pede a senha de novo.
- No site, este aparelho aparece como "navegador", porque o rótulo é decidido lá.
- Dizer para o site "me avise quando o tema mudar" ainda não existe; por isso o Jarvis pergunta.

## Dados por pessoa
A primeira conta fica com os dados que já existiam. Cada outra ganha `data/contas/<id>`.
Entrar com outra conta reabre o Jarvis já com os dados dela.
