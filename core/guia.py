"""O guia visual: o que da para pedir, com exemplos prontos para falar."""
CARTOES=('Ligar contas | "Conecta meu Google" | corrente','Minha agenda | "O que eu tenho amanhã?" | calendário','Mensagens | "Lê minhas mensagens" | envelope','Sites por dentro | "Cadê meu pedido do Mercado Livre?" | caixa','Meu dia | "Como está meu dia?" | sol','Meus gastos | "Gastei 42 no mercado" | moeda',
    'Modos | "Modo foco por 50 minutos" | relógio','Música e casa | "Toca Djavan e apaga a luz" | lâmpada','Cotação e futebol | "Quanto tá o dólar?" | gráfico','Limpar e examinar | "Meu PC está lento" | vassoura','Ver e clicar | "Que erro é esse?" | olho','Minha tela | "Põe os planetas em 3D na tela" | planeta',
    'Painel Dief | "Chama meu mascote" | robô','Meu jeito | "Fala mais devagar" | raio','Criar habilidade | "Cria uma habilidade chamada…" | estrela')


def mostrar(player):
    from core import tela
    return tela.comando({'acao':'mostrar','tipo':'cartoes','id':'guia','titulo':'O que você pode me pedir','itens':list(CARTOES)},player)
