"""O Jarvis controla a si mesmo: tamanho, lugar, modo, telas proprias, tema e erros."""
import json


def eu(parameters,player=None,**_):
    from core.eu import comando
    return json.dumps(comando(parameters,player),ensure_ascii=False)


TOOL={'name':'eu','description':'Controla VOCÊ MESMO: seu tamanho, lugar, modo, transparência, tema, e as suas telas (configurações, conversa, atividade). Vale no painel e no Astral. "Fica menor", "abre as configurações", "muda o tema", "fala menos", "some um pouco", "encerra a sessão", "o que você sabe fazer?" (abrir guia). Também conta seus erros e seu estado. Devolve o estado LIDO depois da ação: fale só o que está em agora. Só entre no Astral quando a pessoa pedir para você sair da janela, ou quando precisar mostrar ou mexer em algo atrás de você.',
    'parameters':{'type':'OBJECT','properties':{
        'acao':{'type':'STRING','enum':['normal','tamanho','mover','modo','abrir','fechar','tema','transparencia','esconder','voltar','tela_cheia','minimizar','legendas','microfone','ajustar','estado','erros','encerrar'],'description':'normal: desfaz TUDO (Astral, exploração, descanso, tamanho, lugar, telas abertas) e confere. Use em "volta ao normal".'},
        'valor':{'type':'STRING','description':'tamanho: menor, maior, muito menor, normal ou "60%". mover: esquerda, direita, centro, cima, baixo, um canto, "outro monitor", "beirada" (fica espiando na lateral), "em cima do Chrome" (senta na janela e vai com ela) ou "livre". modo: painel, astral, descanso, acordar, exploracao. abrir: configuracoes, perfil, conta, aparencia, conexoes, habilidades, ajuste fino, ia, atividade, conversa, sistema, memoria, guia (o que dá para pedir). fechar: configuracoes, conversa ou tudo. tema: nome do tema. transparencia: mais, menos ou "50%". legendas e microfone: ligar ou desligar. ajustar: seu jeito, do modo como a pessoa pediu ("respostas curtas", "fala mais devagar", "não perturbe das 22 às 7", "espera eu terminar", "modo turbo", "abre sites no Chrome"); vazio lista os ajustes.'},
    },'required':['acao']},'handler':eu}
