# Dief JARVIS

Assistente desktop em portugues para Windows 10/11 x64, com interface espacial,
nucleo holografico, voz, memoria local e integracoes configuradas pelo usuario.

A ramificação `main` é o ponto de partida para desenvolver sobre a linha oficial
2.0. A versão publicada e suas notas ficam no
[canal estável](https://github.com/sukunafeasd/Jarvis-Dief/releases/latest).

Quem ainda usa o instalador antigo 2.1.0 ou 2.1.1 pode baixar o instalador do
canal estável e abri-lo na mesma conta do Windows para migrar.

Veja o [historico de alteracoes](CHANGELOG.md) e a
[matriz de verificacao](docs/2.2.0/MATRIZ.md).

## Recursos existentes

- Modo Astral (antes Espectro): holograma no desktop, observacao da janela ativa, notas,
  marca-texto, setas, cores e desenhos temporarios. Diga "pare de observar"
  para pausar a observacao; "volte a observar" retoma.
- Modo Forja: criacao de projetos com Codex, conta propria, previa e biblioteca.
  Requer Codex instalado e autenticacao individual em Configuracoes > Conexoes.
- Seguranca (Protocolo Ultron): diagnostico, monitoramento e recuperacao controlada.
- Forma Neural: consulta de memorias com fontes e transicao holografica.
- Personalidade adaptativa, contexto de tarefas e acompanhamento de etapas.
- Novos temas, icones, planetas, configuracoes e informacoes fixadas atualizaveis.
- Correcoes de voz, interrupcao, transicoes, conexoes e resumo diario.

A observacao usa controles acessiveis da janela em primeiro plano, nao video
continuo. Janelas sensiveis sao suspensas. Marcacoes nao executam cliques.
Servicos opcionais precisam da conta/chave do proprio usuario; nenhuma chave
Fish Audio ou conta ChatGPT acompanha o instalador.

## Instalar

Baixe **DIEF-JARVIS-Setup.exe** em
[Releases](https://github.com/sukunafeasd/Jarvis-Dief/releases/latest).
Abra o EXE e escolha Instalar. Nao e preciso ser administrador: tudo fica na sua
conta do Windows. O instalador prepara um Python privado, baixa os componentes
declarados e confere arquivos, audio e conexoes antes de abrir o painel.
A primeira preparacao precisa de internet, cerca de 3 GB livres e alguns minutos.
Nao e necessario instalar Python manualmente.

O programa cria um atalho DIEF JARVIS e organiza a instalacao em
`%LOCALAPPDATA%\DIEF JARVIS Estável`:

| Pasta | Conteudo |
| --- | --- |
| `versions` | Versoes do aplicativo |
| `runtime` | Python privado |
| `env` | Dependencias isoladas, uma pasta por conjunto |
| `packages` | Pacotes conferidos, para reparar sem internet |
| `data` | Configuracoes, autorizacoes, memoria e fixados pessoais |
| `logs` | Registros para diagnostico |

O instalador usa por padrao o certificado local autoassinado **Equipe Dief**.
Outros computadores podem mostrar aviso de editor desconhecido; a assinatura
nao e um certificado publico nem uma garantia de reputacao no Windows.
Manifestos de atualizacao usam Ed25519 e os pacotes sao conferidos por SHA-256.

## Atualizar e reparar

O Jarvis abre a versao instalada sem esperar a rede. Com ele aberto, procura e
baixa atualizacoes em segundo plano e avisa quando estao prontas; nada e trocado
sem voce reiniciar. Se a versao nova nao abrir, a anterior volta sozinha.

Se faltar algum arquivo, a entrada mostra o que falta e oferece Reparar. O reparo
usa os pacotes guardados e nao altera contas, memoria ou preferencias.
Detalhes em [migracao e recuperacao](docs/2.2.0/MIGRACAO-E-RECUPERACAO.md).

## Conectar

Configure sua propria IA na primeira entrada. Gmail, Agenda, Drive, WhatsApp,
Spotify e outros servicos exigem suas autorizacoes e, quando aplicavel,
credenciais do provedor. Nenhuma conta ja conectada acompanha a distribuicao.
Microfone, alto-falantes e acesso aos servicos externos dependem do computador
e da disponibilidade desses servicos.

## Desenvolver

Com Python 3.12, execute `python launch.py` para preparar o ambiente local.
Para trabalhar na integração de conta, presença e backup com o Painel Dief,
use também o repositório [Painel-Dief](https://github.com/sukunafeasd/Painel-Dief)
na ramificação `main`. O front-end e a API de integração ficam em `site/`.
O fluxo de codigo-fonte nao faz instalacao do runtime oficial nem atualiza o
clone automaticamente. Consulte `docs/DISTRIBUICAO-1.0.md` para empacotar e
publicar versoes assinadas.

## Licencas

O DIEF JARVIS e desenvolvido e mantido pela Equipe Dief. Os avisos de licenca
de bibliotecas e recursos de terceiros incorporados ao projeto permanecem nos
respectivos arquivos legais. Uso comercial depende das licencas aplicaveis.
