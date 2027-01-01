"""Ferramentas que a propria conversa executa: a visao manda imagem, e a tarefa longa corre ao lado."""
OLHAR={'name':'olhar','description':'Seus olhos. Captura o que está na tela do computador (mesmo com você na frente), a sua própria tela ou a câmera, e devolve a imagem com os botões, ícones e textos NUMERADOS. Use antes de clicar, marcar ou responder sobre algo que está na tela, e sempre que disserem "olha isso", "o que é isso", "tem erro aí?".',
    'parameters':{'type':'OBJECT','properties':{
        'onde':{'type':'STRING','enum':['tela','janela','jarvis','camera'],'description':'tela: o monitor (padrão). janela: só a janela da frente, com mais detalhe. jarvis: você mesmo.'},
        'procurar':{'type':'STRING','description':'O que a pessoa quer saber ou o que você procura.'}},'required':[]}}

FAZER={'name':'fazer','description':'Entregue aqui tarefas de VÁRIOS passos no computador ou na internet: "entra no site X, faz login e baixa Y", "organiza meus downloads por tipo", "configura isso pra mim", "monta um resumo e põe na tela". Um ajudante seu olha a tela, clica, digita, roda comandos e confere até terminar, enquanto você continua conversando. Descreva o objetivo completo com tudo o que a pessoa disse. Para um passo só, use a ferramenta direta.',
    'parameters':{'type':'OBJECT','properties':{
        'objetivo':{'type':'STRING','description':'O que precisa estar pronto no fim, com todos os detalhes.'},
        'acao':{'type':'STRING','enum':['comecar','andamento','parar'],'description':'Padrão: comecar.'}},'required':['objetivo']}}

HABILIDADE={'name':'habilidade','description':'Suas habilidades: coisas que você já sabe fazer do começo ao fim, e as que a pessoa criou. Use quando o pedido combinar com uma da lista, mesmo sem ela dizer o nome: "gastei 30 no almoço", "modo foco", "como está meu dia", "me avisa quando esse produto baixar". Para "cria uma habilidade que...", use criar.',
    'parameters':{'type':'OBJECT','properties':{
        'acao':{'type':'STRING','enum':['usar','listar','criar','ver','ligar','desligar','apagar']},
        'nome':{'type':'STRING','description':'O nome da habilidade.'},
        'pedido':{'type':'STRING','description':'usar: a frase da pessoa, com todos os detalhes (valores, nomes, links, tempo).'},
        'passos':{'type':'STRING','description':'criar: o que fazer, na ordem, com os detalhes que ela deu.'},
        'falas':{'type':'STRING','description':'criar: outras formas de chamar, separadas por ;'}},'required':['acao','nome']}}

TODAS=(OLHAR,FAZER,HABILIDADE)
