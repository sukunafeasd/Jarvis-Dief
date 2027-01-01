"""Ferramenta de lembretes: criar, listar, cancelar e adiar."""
from datetime import datetime
import json
from core import reminders


def reminder(parameters: dict, response=None, player=None, session_memory=None) -> str:
    parameters = parameters or {}
    action = parameters.get('action') or 'create'
    try:
        if action == 'create':
            date, clock = str(parameters.get('date', '')).strip(), str(parameters.get('time', '')).strip()
            if not date or not clock:
                raise ValueError('Preciso de uma data e um horário para criar o lembrete.')
            try:
                moment = datetime.strptime(date + ' ' + clock, '%Y-%m-%d %H:%M')
            except ValueError:
                raise ValueError('Não entendi a data ou o horário. Use AAAA-MM-DD e HH:MM.') from None
            item = reminders.create(parameters.get('message') or 'Lembrete', moment)
            stored = any(entry['id'] == item['id'] for entry in reminders.upcoming())
            result = {'ok': stored, 'verified': stored, 'id': item['id'], 'when': reminders.describe(moment), 'message': item['message'],
                      'already_existed': bool(item.get('duplicate')), 'fires_when_closed': bool(item.get('scheduled')),
                      'note': 'Avisa mesmo com o Jarvis fechado.' if item.get('scheduled') else 'Avisa enquanto o Jarvis estiver aberto, ou na próxima abertura.'}
            if player:
                player.write_log(f"SYS: Lembrete {result['when']}.")
        elif action == 'list':
            result = {'ok': True, 'items': [{'id': item['id'], 'message': item['message'], 'when': reminders.describe(datetime.fromisoformat(item['at'])), 'at': item['at']}
                                            for item in reminders.upcoming()]}
        elif action in ('cancel', 'snooze'):
            identifier = str(parameters.get('id', ''))
            if not identifier:
                pending = reminders.upcoming()
                words = str(parameters.get('message', '')).casefold()
                found = [item for item in pending if words and words in item['message'].casefold()]
                if len(found) != 1:
                    raise ValueError('Informe qual lembrete: ' + '; '.join(item['message'] for item in pending[:5]) if pending else 'Não há lembretes pendentes.')
                identifier = found[0]['id']
            item = reminders.cancel(identifier) if action == 'cancel' else reminders.snooze(identifier, parameters.get('minutes', 10))
            if not item:
                raise ValueError('Esse lembrete não está mais pendente.')
            result = {'ok': True, 'verified': True, 'id': item['id'], 'message': item['message'], 'state': 'cancelled' if action == 'cancel' else 'snoozed',
                      'when': reminders.describe(datetime.fromisoformat(item['at']))}
        else:
            raise ValueError('Ação inválida.')
    except (ValueError, OSError) as error:
        result = {'ok': False, 'error': str(error)}
    return json.dumps(result, ensure_ascii=False)


TOOL = {
    'name': 'reminder',
    'description': 'Lembretes locais com aviso no horário. create exige date (AAAA-MM-DD) e time (HH:MM) locais e devolve id e quando avisa; '
                   'list mostra os pendentes; cancel e snooze usam o id de list ou parte do texto. '
                   'Só confirme ao usuário quando ok for true. fires_when_closed informa se avisa com o Jarvis fechado.',
    'parameters': {'type': 'OBJECT', 'properties': {
        'action': {'type': 'STRING', 'enum': ['create', 'list', 'cancel', 'snooze']},
        'date': {'type': 'STRING', 'description': 'Data local AAAA-MM-DD'}, 'time': {'type': 'STRING', 'description': 'Horário local HH:MM'},
        'message': {'type': 'STRING'}, 'id': {'type': 'STRING'}, 'minutes': {'type': 'INTEGER'}}, 'required': ['action']},
    'handler': reminder,
}
