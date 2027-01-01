"""Programas, janelas e processos."""
import json


def programas(parameters,player=None,**_):
    from core.pc import programas as run
    return json.dumps(run(parameters,player),ensure_ascii=False)


TOOL={'name':'programas','description':'Programas, janelas, processos e sites: abrir e fechar qualquer coisa, encerrar processo, instalar, desinstalar, atualizar, e arrumar janelas. abrir aceita programa, site, pasta, arquivo ou página de ajustes do Windows ("bluetooth", "wi-fi").',
    'parameters':{'type':'OBJECT','properties':{
        'acao':{'type':'STRING','enum':['abrir','fechar','encerrar','listar','instalar','desinstalar','atualizar','maximizar','minimizar','restaurar','trazer_para_frente','mover_janela'],'description':'fechar pede para o programa fechar; encerrar mata o processo na hora. listar mostra janelas abertas e os processos que mais usam memória e processador.'},
        'nome':{'type':'STRING','description':'Nome do programa, processo, site ou janela.'},
        'onde':{'type':'STRING','description':'abrir site: o navegador, se a pessoa disser. mover_janela: esquerda, direita, tela cheia ou outro monitor. listar: memoria, processador ou janelas.'}},'required':['acao']},'handler':programas}
