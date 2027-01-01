# Cena 3D: o que travava, o que piscava e como ficou

## Causas encontradas na 2.4.0

| Sintoma | Causa | Medida antes | Agora |
| --- | --- | --- | --- |
| Preso em "Acordando o Jarvis" | O céu dos 23 mundos era um programa gráfico só. O compilador do DirectX levava quase um minuto e o Windows podia reiniciar a placa no meio. | 48,6 s e 23.773 instruções | 1,1 s para todos os programas; o maior tem 490 instruções |
| Núcleo piscando sem parar | O aviso do núcleo e o do ambiente usavam o mesmo campo. Depois de uma ação, os dois se alternavam e cada troca virava um pulso. | 172 pulsos em 6 s, parado | 0 |
| Outra cena por 1 s depois do login | O holograma gravado do modo leve era pintado enquanto o palco entrava. | 1 s | não aparece |
| Engasgos na interface | A configuração era relida do disco 12 vezes por segundo. | 12 leituras/s | só quando o arquivo muda |
| Peso extra com cartões | Uma segunda página 3D continuava desenhando, escondida. | sempre | parada quando o palco desenha |
| Tela perdida se a placa reinicia | A página era recarregada ou desligada. | cena perdida | volta sozinha, um degrau mais leve |

Tempos de compilação medidos com o `d3dcompiler_47.dll` do próprio pacote, sobre os
mesmos programas que a página cria. O tempo no computador de cada pessoa varia.

## Como a cena se regula

`core/spatial/palco/ritmo.mjs` mede os quadros reais e, onde a placa permite, o tempo
dela. São sete degraus que mudam resolução interna, partículas e antisserrilhado; o
tamanho da tela nunca muda. O degrau que funcionou é lembrado em `video.json`.

`video.log` guarda placa, quadros por segundo e tempos da abertura. Em Configurações >
Aparência e voz há **Copiar diagnóstico de vídeo** e **Compatibilidade de vídeo**.

## O holograma

- `olho.mjs`: lente com íris de lâminas; olha para o mouse, para o que aparece na cena
  e para a pessoa quando ela fala.
- `casca.mjs`: 204 placas com circuito gravado que abrem, viram em espiral e se separam.
- `vida.mjs`: comportamento próprio e as sondas que montam os ícones.
- `projetor.mjs`: a base no chão e o cone de luz.
- `ruido.mjs`: ruído pré-calculado em textura, usado por todos os materiais.

Quando criar um material novo, use `comum` (ruído) e mantenha o programa abaixo de 600
instruções. Nada de laço com ruído dentro nem de um programa que sirva a vários temas.
