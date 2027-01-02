"""Musica: tocar pelo nome e controlar o que estiver tocando."""
import json


def musica(parameters,player=None,**_):
    from core.central import musica as run
    return json.dumps(run(parameters,player),ensure_ascii=False,default=str)


TOOL={'name':'musica','description':'Música no aplicativo da pessoa: toca pelo nome no Spotify, abrindo em segundo plano se estiver fechado ("toca Djavan", "toca minha playlist de treino", "toca minhas curtidas") e controla qualquer player: pausa, continua, pula, volta e diz o que está tocando. O volume é em computer_settings.',
    'parameters':{'type':'OBJECT','properties':{
        'acao':{'type':'STRING','enum':['tocar','pausar','proxima','anterior','tocando']},
        'nome':{'type':'STRING','description':'tocar: música, artista, álbum ou playlist. Vazio continua o que estava.'}},'required':['acao']},'handler':musica}
