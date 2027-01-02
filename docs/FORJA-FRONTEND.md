# A Forja na cena 3D

Desde a 2.12.0 a Forja mora no proprio palco (`core/spatial/palco/forja.mjs` e `forja.css`).
Nao ha outra janela web por cima da cena: so a previa do resultado, em perfil isolado.

## Sequencia

1. `enterForgeTransition({reduced})`: o holograma sobrecarrega (2,55 s), ha um instante de
   silencio e ele explode. `window.forgeTransitionPhase` vira `blackout` quando o espaco esta pronto.
2. `palco.forja.estado(snapshot)`: recebe `project_snapshot` de `core/forge_status.py`. Parado e sem
   projeto, mostra o convite para falar; trabalhando, ergue a obra. Cada arquivo escrito de verdade
   (`arquivos`, so o nome) adianta a construcao. O painel pequeno mostra etapa, tempo e arquivos.
3. `palco.forja.revelar({x,y,w,h}, retrato)`: a obra encaixa na moldura (pixels da janela), se abre e
   mostra o retrato da pagina; no fim avisa `forja/aberta` e so entao a previa de verdade entra.
4. Um ajuste devolve `state:'running'`: os blocos voltam, a obra se solta e o canteiro reabre.
5. `exitForgeTransition({reduced})`: tudo corre para o centro e o holograma se refaz. Fase `normal`.

## Limites

`core/forge_controller.py` coordena fases, motor, validacao e previa. A previa usa `PreviewPage` e
`ForgeRequests`: so abre o endereco publicado em 127.0.0.1, sem ponte com o aplicativo, sem links
externos. O palco recebe da pagina gerada apenas uma imagem. O botao "Sair da Forja" passa pelo mesmo
caminho do pedido por voz, que cancela o trabalho em andamento e salva o projeto.

Conferencia: `tests/test_forja_palco.py` (cena e controlador) e os `tests/test_forge_*.py` (motor).
