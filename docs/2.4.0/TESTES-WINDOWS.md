# O que conferir no Windows

Não tive um Windows com placa de vídeo. O palco 3D e o login do site rodaram no Linux, com
desenho por processador, contra uma cópia local do site. O EXE rodou no Windows emulado,
onde o 3D não existe.

## Instalar
1. Deixe `voz-padrao.json` na mesma pasta do `DIEF-JARVIS-Setup.exe` e abra o EXE.
2. O holograma verde deve girar liso o tempo todo, inclusive baixando.

## Entrar
1. A primeira tela é o login do site, em verde. Não há como passar sem conta.
2. Entre. O holograma forma a sua foto e o tema da sua conta entra na hora.
3. Troque o tema no site: o Jarvis acompanha em até 15 segundos, ou assim que você voltar
   para ele. Troque em Configurações > Conta e tema: o site muda na próxima atualização dele.
4. No site, encerre a sessão deste aparelho: o Jarvis tranca e pede para entrar de novo.

## Escuta
- Fale baixo e longe. Se o Windows bloquear o microfone, o Jarvis diz e abre a tela certa.
- Se ele ainda não ouvir, envie `logs/application.log`: as linhas `[JARVIS] Mic` dizem qual
  aparelho abriu.

## Tela
- Deixe um erro aberto atrás do Jarvis e pergunte "o que está errado na minha tela?".
- "Como está o clima?" deve responder com a cidade salva, sem perguntar.

## Piscadas
Observe um minuto parado, um cartão de clima e a troca de tema. Se ainda piscar, anote a
placa de vídeo e o monitor e teste Configurações > Aparência e voz > Qualidade 3D > Leve.
