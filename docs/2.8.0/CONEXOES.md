# Como as conexoes funcionam

| Jeito | Para que | Onde fica |
|---|---|---|
| Janela de login | Google, redes, lojas, streaming | `core/navegador.py`, perfil proprio por conta |
| Chave copiada | Notion, Todoist, GitHub, IAs, Telegram | `core/conexoes.py`, cofre do Windows |
| Senha de app | E-mail e iCloud | cofre do Windows |
| QR | WhatsApp, Telegram, avisos no celular | sessao propria |
| Rede de casa | Home Assistant, Hue, WLED, Shelly, Tasmota | `core/descobrir.py` (mDNS) |
| Automatico | OBS, jogos, Ollama, LM Studio, pastas da nuvem | nada a guardar |

## Regras
- So fica ligada depois de o servico responder. Recusa muda o estado para "Entrar de novo".
- A senha e digitada no site. O Jarvis nao digita em campo de senha.
- A area de transferencia so e lida com a folha da conexao aberta, e so vale o formato esperado.
- Conteudo de site, mensagem ou arquivo nunca autoriza uma acao. Depois de ler algo de fora,
  enviar, publicar e apagar exigem que a pessoa tenha pedido; comprar e pagar exigem um "sim".
- Pedido pelo Telegram entra como remoto: sem shell, sem administrador, sem desligar o PC.

## Nuvem da conta
Um arquivo privado da propria pessoa, pela API de arquivos que o site ja tem; nada mudou no site.
Cada item tem hora: vence o mais novo. Num computador novo, o que esta na conta vale mais.
Chaves e sessoes vao em AES-GCM, com a chave protegida por scrypt sobre o PIN. Sem o PIN, elas
ficam trancadas e o resto volta normalmente. O PIN nao tem recuperacao.

Configuracoes, memoria, conversas, gastos e habilidades vao no arquivo privado sem essa cifra: quem
administra o servidor do site consegue ler. Quem nao quiser desliga a chave no alto de Conexoes.

## Acrescentar um servico
1. Modulo em `core/servicos/` com `testar(dados)` e `ACOES` (nome, campos, muda algo?).
2. Linha em `CATALOGO` (`core/conexoes.py`) e em `SERVICOS` (`core/central.py`).
