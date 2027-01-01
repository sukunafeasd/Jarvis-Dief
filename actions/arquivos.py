"""Arquivos e pastas do computador inteiro."""
import json


def arquivos(parameters,player=None,**_):
    from core.pc import arquivos as run
    result=run(parameters,player)
    try:
        from core import cena_pc
        cena_pc.arquivos(parameters or {},result,player)
    except Exception as error:print('[Arquivos] cena:',type(error).__name__)
    return json.dumps(result,ensure_ascii=False)


TOOL={'name':'arquivos','description':'Arquivos e pastas em qualquer lugar do computador: criar, escrever, ler, procurar, listar, mover, copiar, renomear, apagar, compactar e extrair. Os caminhos aceitam nomes comuns: "área de trabalho", "downloads", "documentos/Projetos".',
    'parameters':{'type':'OBJECT','properties':{
        'acao':{'type':'STRING','enum':['listar','procurar','criar_pasta','criar_arquivo','escrever','ler','mover','copiar','renomear','apagar','apagar_de_vez','compactar','extrair','tamanho'],'description':'apagar manda para a Lixeira; apagar_de_vez não tem volta. criar_arquivo e escrever usam conteudo.'},
        'caminho':{'type':'STRING','description':'Arquivo ou pasta. Em procurar, onde procurar (vazio: suas pastas pessoais).'},
        'destino':{'type':'STRING','description':'mover e copiar: para onde. renomear: o nome novo.'},
        'conteudo':{'type':'STRING','description':'Texto completo a gravar, escrito por você.'},
        'nome':{'type':'STRING','description':'procurar: nome, parte do nome ou "*.pdf". Para criar várias pastas ou agir em vários, separe por ;'}},'required':['acao']},'handler':arquivos}
