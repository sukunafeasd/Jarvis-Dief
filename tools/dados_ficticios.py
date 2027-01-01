"""Preenche um perfil ISOLADO com dados inventados para demonstracao."""
from datetime import datetime,timedelta
import json
import os
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))


def main():
    if not os.environ.get('DIEF_JARVIS_DATA_DIR'):raise SystemExit('Defina DIEF_JARVIS_DATA_DIR antes. Este roteiro nunca escreve no perfil real.')
    from actions.organizer import organizer_action
    from core import local_resources,reminders
    from memory.memory_manager import update_memory
    day=lambda n,hour:(datetime.now()+timedelta(days=n)).replace(hour=hour,minute=0,second=0,microsecond=0)
    for title,priority in (('Revisar proposta da Loja Exemplo','high'),('Comprar café',None),('Pagar a conta de luz','high')):
        organizer_action({'domain':'tasks','action':'create','title':title,**({'priority':priority} if priority else {})})
    for title,moment in (('Reunião com a Ana',day(1,10)),('Dentista',day(3,15))):organizer_action({'domain':'calendar','action':'create','title':title,'date':moment.strftime('%Y-%m-%d %H:%M')})
    reminders.create('Ligar para o Pedro',day(1,9));reminders.create('Tomar o remédio',day(1,9))
    for title,email,alias in (('Ana Exemplo','ana@exemplo.com','aninha'),('Pedro Exemplo','pedro@exemplo.com','irmão')):local_resources.run({'action':'create','kind':'contact','title':title,'email':email,'aliases':[alias]})
    local_resources.run({'action':'create','kind':'note','title':'Ideias da vitrine','text':'Luz quente, três prateleiras e o letreiro azul.'})
    update_memory({'preferences':{'cafe':{'value':'Prefere café sem açúcar'}},'projects':{'site':{'value':'Está montando o site da Loja Exemplo'}},'relationships':{'pedro':{'value':'Pedro é o irmão mais novo'}}})
    print(json.dumps({'ok':True,'pasta':os.environ['DIEF_JARVIS_DATA_DIR']},ensure_ascii=False))


if __name__=='__main__':main()
