"""Ligar, testar e desligar contas e servicos falando."""
import json


def conexao(parameters,player=None,**_):
    from core.central import conexao as run
    return json.dumps(run(parameters,player),ensure_ascii=False,default=str)


TOOL={'name':'conexao','description':'Liga contas e serviços da pessoa no caminho mais curto: abre a janela de login, a página da chave ou o QR, e percebe sozinho quando terminou. Use para "conecta meu Google", "liga meu Instagram", "liga meu e-mail", "quero falar com você pelo Telegram", "o que você tem conectado", "desliga o Notion", "testa o Google", "entra no site da escola". Conexões: Google, WhatsApp, e-mail, Telegram, Discord, Instagram, Facebook, X, LinkedIn, TikTok, Outlook, iCloud, calendários, Todoist, Notion, GitHub, Trello, Canva, Spotify, Netflix, Twitch, Mercado Livre, Amazon, iFood, casa inteligente, avisos no celular e outras IAs.',
    'parameters':{'type':'OBJECT','properties':{
        'acao':{'type':'STRING','enum':['listar','ligar','testar','desligar','entrar'],'description':'entrar: qualquer outro site, pelo endereço.'},
        'nome':{'type':'STRING','description':'A conta ou serviço, como a pessoa falou, ou o endereço do site.'},
        'de_novo':{'type':'BOOLEAN','description':'Entrar outra vez ou trocar de conta.'}},'required':['acao']},'handler':conexao}
