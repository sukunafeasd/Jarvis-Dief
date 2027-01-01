"""Examinar e limpar o computador."""
import json


def exame(parameters,player=None,**_):
    from core.exame import comando
    return json.dumps(comando(parameters,player),ensure_ascii=False)


TOOL={'name':'exame','description':'Examina e limpa o computador, medindo de verdade e mostrando na tela. "Limpa o PC", "meu PC está lento", "examina o computador", "o que está ocupando espaço", "tem vírus?", "quais peças eu tenho", "arquivos repetidos", "esse arquivo é seguro?", "para de abrir o Spotify quando ligo".',
    'parameters':{'type':'OBJECT','properties':{
        'acao':{'type':'STRING','enum':['saude','pecas','analisar_limpeza','limpar','espaco','grandes','antigos','duplicados','arquivo','programas','inicializacao','desligar_inicio','ligar_inicio','processos','rede','seguranca','verificar_virus','parar'],'description':'saude: exame geral com problemas e soluções. limpar: temporários e caches, e diz quanto liberou. espaco: mapa do que ocupa um disco ou pasta. grandes, antigos, duplicados: procura arquivos. arquivo: tudo sobre um arquivo ou pasta, origem, assinatura e perigo. parar: interrompe.'},
        'alvo':{'type':'STRING','description':'Pasta, disco, arquivo ou programa. Em limpar: vazio (o seguro), "tudo", ou grupos como "navegadores, lixeira". Em verificar_virus: "completa".'},
    },'required':['acao']},'handler':exame}
