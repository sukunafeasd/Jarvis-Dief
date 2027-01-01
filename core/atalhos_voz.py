"""Atalhos de voz: a pessoa da um nome a uma sequencia e passa a pedir so pelo nome.

"Quando eu falar modo trabalho, abre o Chrome, o Spotify e poe minhas tarefas na tela."
Alguns ja vem prontos. Ficam neste computador e podem ser trocados ou apagados.
"""
import json
from pathlib import Path
from core.poder import plain

PRONTOS={'raio x do computador':'tela com o medidor ao vivo do computador; depois programas listar para ver quem mais usa memória; conte em duas frases o que está pesando.',
    'faxina':'comando para somar o espaço da Lixeira, dos temporários do usuário e do Windows; mostre os números na tela; limpe só os temporários do usuário e diga quanto liberou. Pergunte antes de esvaziar a Lixeira.',
    'meu dia':'clima, tarefas e agenda; ponha na tela uma lista com o que importa hoje e comente em duas frases.',
    'modo discreto':'vá para o modo Astral, no canto inferior direito, menor e mais transparente.',
    'me ensina':'olhe a tela, descubra o que a pessoa está tentando fazer e marque na tela, um de cada vez, onde ela deve clicar.'}


def _path():
    from memory.config_manager import CONFIG_FILE
    return Path(CONFIG_FILE).with_name('atalhos_de_voz.json')


def todos():
    try:saved=json.loads(_path().read_text(encoding='utf-8'))
    except (OSError,ValueError):saved={}
    rows={**PRONTOS,**{key:value for key,value in saved.items() if isinstance(value,str)}};return {key:value for key,value in rows.items() if value}


def _save(change):
    path=_path()
    try:saved=json.loads(path.read_text(encoding='utf-8'))
    except (OSError,ValueError):saved={}
    change(saved);path.parent.mkdir(parents=True,exist_ok=True);draft=path.with_suffix('.novo');draft.write_text(json.dumps(saved,ensure_ascii=False,indent=1),encoding='utf-8');draft.replace(path)


def achar(phrase):
    wanted=plain(phrase);rows=todos();exact=next((key for key in rows if plain(key)==wanted),None)
    return exact or next((key for key in rows if wanted and (plain(key) in wanted or wanted in plain(key))),None)


def texto():
    """O que vai para o modelo ao conectar."""
    return '[ATALHOS DE VOZ DA PESSOA]\nQuando ela disser um destes nomes, cumpra os passos na hora, sem perguntar:\n'+'\n'.join(f'- "{key}": {value[:260]}' for key,value in list(todos().items())[-24:])


def comando(p):
    p=p or {};action=str(p.get('acao') or 'listar');phrase=' '.join(str(p.get('frase') or '').split())[:60];steps=' '.join(str(p.get('passos') or '').split())[:900]
    try:
        if action=='criar':
            if not phrase or not steps:raise ValueError('Preciso do nome do atalho e do que fazer.')
            if len(todos())>=60:raise ValueError('Já há muitos atalhos. Apague algum antes.')
            key=achar(phrase) if achar(phrase) and plain(achar(phrase))==plain(phrase) else phrase;_save(lambda saved:saved.update({key:steps}));return {'ok':True,'criado':key,'passos':steps,'nota':'Já vale a partir de agora. Confirme em uma frase.'}
        if action=='listar':return {'ok':True,'atalhos':todos()}
        key=achar(phrase)
        if key is None:raise ValueError('Não há atalho com esse nome. Existem: '+', '.join(todos()))
        if action=='apagar':_save(lambda saved:saved.update({key:''}) if key in PRONTOS else saved.pop(key,None));return {'ok':True,'apagado':key}
        if action=='executar':return {'ok':True,'atalho':key,'passos':todos()[key],'nota':'Cumpra os passos agora, na ordem.'}
        raise ValueError('Ação desconhecida.')
    except (ValueError,OSError) as error:return {'ok':False,'error':str(error)}
