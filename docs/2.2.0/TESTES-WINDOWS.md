# Testes que dependem de um Windows real

Esta rodada foi feita em Linux, com o EXE rodando no Wine 10. O Wine executa o
programa de verdade, mas não substitui o Windows nos pontos abaixo. Faça na ordem;
os três primeiros decidem se a versão serve.

Use o EXE de teste e contas de teste. Anote versão do Windows, escala da tela e tempo.

## Prioridade 1 · Abrir de forma confiável

| # | Passos | Esperado |
| --- | --- | --- |
| 1 | Abra `2.2.0\DIEF-JARVIS-Setup.exe` com dois cliques e escolha Instalar | Sem pedido de administrador. Cena 3D completa ao final |
| 2 | Feche e abra pelo atalho, duas vezes. Veja `logs\last-start.json` | Abre em segundos; `total_seconds` registrado |
| 3 | Desligue a rede e abra pelo atalho | Abre igual e mostra "Modo local" |
| 4 | Com antivírus que inspeciona HTTPS (Avast ou AVG), instale em outra conta | Instala; se recusar, a tela explica o certificado |
| 5 | **Em uma cópia da pasta** de uma 2.1.1 real, abra o instalador novo com `--root <cópia>` | Oferece atualizar e mantém contas e memória |
| 6 | Abra `2.2.1\DIEF-JARVIS-Setup.exe` e atualize; depois `2.2.2-com-defeito` | 2.2.1 abre; na 2.2.2 a 2.2.1 volta sozinha |
| 7 | Reinicie o Windows com "Abrir com o Windows" ligado | Abre uma vez, sem administrador |

O passo 5 precisa da versão oficial para conferir com a chave real. Com o EXE de
teste, ele valida a leitura da instalação antiga, não o download oficial.

## Prioridade 2 · Voz e áudio

O ambiente não tinha microfone nem saída de som. **Nada de áudio foi validado.**

| # | Passos | Esperado |
| --- | --- | --- |
| 8 | Conecte a IA e fale "Jarvis, que horas são" | Transcreve, responde e fala em português |
| 9 | Durante a fala, diga "para"; repita com o botão e com Esc | Interrompe nos três casos |
| 10 | Deixe o alto-falante alto e fique em silêncio | Não responde à própria voz |
| 11 | Troque de fone com a sessão aberta | Continua no dispositivo escolhido ou avisa |
| 12 | Ajuste "Fim da fala" e fale com pausas longas | Não corta a frase no meio |

## Prioridade 3 · Contas reais, com contas de teste

| # | Serviço | Passos | Esperado |
| --- | --- | --- | --- |
| 13 | Gmail | Conectar, listar, ler, criar rascunho, enviar para você mesmo | Destinatário e texto na tela antes do envio; id de mensagem depois |
| 14 | WhatsApp | Ler o QR, listar não lidas, responder a um contato de teste | Só diz "enviada" depois de ver a mensagem na conversa |
| 15 | Codex | Conectar em Conexões, entrar na Forja, pedir uma página simples | Etapas, prévia real e projeto recuperável |
| 16 | Agenda, Drive, Outlook, Notion, Spotify | Conectar, listar um item, desconectar | Conta certa exibida; falha explicada |
| 17 | Qualquer um | Revogue o acesso no site do provedor e use de novo | Pede para reconectar, sem repetir a ação |

## Prioridade 4 · Astral e aplicativos

A leitura de janelas por acessibilidade não existe no Wine.

| # | Passos | Esperado |
| --- | --- | --- |
| 18 | Astral com o Bloco de Notas; peça "marque Arquivo" | O destaque cai no menu certo |
| 19 | Mova a janela; troque de janela; feche a janela | Acompanha; some ao trocar ou fechar |
| 20 | Repita com escala de 150% e em um segundo monitor | Posição correta |
| 21 | Abra uma janela com "senha" no título | A observação é suspensa |
| 22 | Com o Astral aberto, use `Ctrl+Alt+Shift+F12` e o botão de voltar | O painel volta nos dois |
| 23 | Peça "abra a Calculadora" e "abra o programa Xyz" | Confirma a janela; no segundo, diz que não encontrou |
| 24 | Peça um comando de PowerShell que altere algo inofensivo | O comando aparece inteiro e só roda após o clique |

## Prioridade 5 · Segurança, lembretes e tela

| # | Passos | Esperado |
| --- | --- | --- |
| 25 | Modo Segurança | Defender, firewall e serviços com dados reais |
| 26 | Crie um lembrete para daqui a 3 minutos e feche o Jarvis | O aviso aparece na hora, com Adiar |
| 27 | Dois monitores, escalas de 100%, 125% e 150%, F11 | Nada cortado ou fora da tela |
| 28 | Movimento reduzido ligado; navegue só pelo teclado | Foco visível em tudo |
| 29 | Deixe parado por 5 minutos e veja o Gerenciador de Tarefas | Anote CPU, GPU e memória |
| 30 | Entre com outra conta do Windows | Perfil vazio, sem dados da primeira |

## Se algo falhar

Em Configurações > Sistema, use **Copiar diagnóstico** e guarde também a pasta
`logs`. Se o painel não abrir, a própria tela de entrada mostra a causa e o botão
**Ver registros**; o modo leve abre sem a cena 3D.
