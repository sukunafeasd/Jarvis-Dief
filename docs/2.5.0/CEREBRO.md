# O que o modelo recebe

| | 2.4.0 | 2.5.0 |
| --- | --- | --- |
| Instruções | 65.897 caracteres | cerca de 8.300 |
| Ferramentas declaradas | 72, com 95.455 caracteres | 40, com cerca de 27.600 |
| Total aproximado | 40 mil tokens | 9 mil tokens |

- `core/prompt.txt`: quem ele é, como fala, como pensa, qual ferramenta escolher, limites.
- `core/sobre_mim.py`: fatos sobre ele mesmo, lidos do estado real (versão, tema, voz,
  placa, contas ligadas, modos, configurações).
- `core/ferramentas_ia.py`: descrições curtas. As ferramentas raras ficam atrás de
  `mais_ferramentas` e passam pelas mesmas travas e confirmações.
- `core/manual_ia.py`: regras de cada ferramenta, entregues com o primeiro resultado dela.
- `core/icones_cena.py`: quando um ícone 3D aparece. Só com ferramenta visível em uso ou
  quando a resposta fala do que a pessoa pediu.

`tests/test_cerebro.py` falha se as instruções ou as ferramentas crescerem de novo.

A voz começa pela primeira oração, sem esperar a frase inteira.
