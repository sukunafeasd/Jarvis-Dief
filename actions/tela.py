"""Pôr, mudar e tirar qualquer coisa na tela do Jarvis, dentro do painel ou sobre o Windows."""
import json


def tela(parameters,player=None,**_):
    from core.tela import comando
    return json.dumps(comando(parameters,player),ensure_ascii=False)


TOOL={'name':'tela','description':'Sua tela: põe, fixa, muda e tira QUALQUER coisa ao lado do seu holograma: nomes, listas, cartões com foto, tabelas, gráficos, fluxos, ícones e formas 3D, desenhos, imagens, contagens e peças fixadas. O que não souber, pesquise antes.',
    'parameters':{'type':'OBJECT','properties':{
        'acao':{'type':'STRING','enum':['mostrar','fixar','desafixar','mudar','mover','tirar','limpar','ver','guardar','abrir','desfazer','biblioteca'],'description':'fixar: peça 3D viva que fica e se atualiza sozinha; diga QUALQUER coisa em nome (vários em itens): clima do Rio, agenda, lembretes, WhatsApp, dólar, placar do Grêmio, timer de 10 min, nota: texto, lista: leite, pão, meta viagem 1200 de 5000, contador de água, foco, quanto falta pro Natal, hora em Tóquio, lua, música, QR do site, planta, dragão, foto de... biblioteca: tudo o que dá para fixar. mudar: tamanho de um fixado (nome e tamanho; sem nome, todos) ou o conteúdo (texto "mais um copo", "guardei 200", "comprei o pão", "joga"). tirar remove um item; limpar, tudo; guardar salva a tela; abrir traz de volta.'},
        'tipo':{'type':'STRING','enum':['texto','lista','cartoes','tabela','grafico','fluxo','linha_do_tempo','icone3d','forma3d','desenho','imagem','contagem','codigo','aovivo'],'description':'aovivo: medidores que se atualizam sozinhos; em nome diga computador, relogio, rede ou bateria.'},
        'titulo':{'type':'STRING'},
        'itens':{'type':'ARRAY','items':{'type':'STRING'},'description':'Um texto por item; use | para separar partes. lista: "Lula | desde 2023". cartoes: "nome | detalhe | foto de quem ou ícone". tabela: a primeira linha é o cabeçalho, "Animal | Peso". grafico: "Janeiro | 10". fluxo: "Carrinho -> Pagamento". linha_do_tempo: "1985 | Sarney". desenho, num quadro 100x100, cor no fim: "circulo 50 50 20", "linha 10 10 90 90", "seta 10 50 80 50", "poligono 50 10 90 90 10 90", "retangulo 10 10 40 30", "texto 50 50 Olá".'},
        'texto':{'type':'STRING','description':'Conteúdo; em contagem, o tempo ("10 minutos").'},
        'nome':{'type':'STRING','description':'icone3d, forma3d e imagem: o que mostrar ("carro", "cubo", "torre Eiffel"); o que não existir em 3D vira foto. imagem aceita caminho de arquivo ou "minha tela".'},
        'cor':{'type':'STRING','description':'Nome ou #RRGGBB.'},
        'tamanho':{'type':'STRING','enum':['menor','maior','pequeno','medio','grande','gigante']},
        'posicao':{'type':'STRING','description':'auto, centro, esquerda, direita, cima, baixo, "cima direita" ou "x,y" de 0 a 1.'},
        'estilo':{'type':'STRING','description':'grafico: barras, linhas ou pizza. forma3d: girando, parado ou aramado.'},
        'id':{'type':'STRING','description':'Nome curto do item, para mudar ou tirar depois. Em tirar vale o título ou o tipo.'},
    },'required':['acao']},'handler':tela}
