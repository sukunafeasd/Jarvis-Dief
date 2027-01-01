"""Google Drive pela sessao ligada: procurar, baixar e ler."""
from core import google_web


def procurar(p):return google_web.drive(p['busca'])


def baixar(p):
    from core.pc import folder
    rows=google_web.drive(p['busca']);wanted=str(p['busca']).lower();found=next((row for row in rows if wanted in row['nome'].lower()),rows[0] if rows else None)
    if not found:raise ValueError('Não achei esse arquivo no Drive.')
    path=google_web.baixar(found['id'],found['nome'],folder('downloads')/'Jarvis');return {'arquivo':str(path),'tamanho_kb':round(path.stat().st_size/1000),'nota':'Para ler o conteúdo, use document_reader nesse caminho.'}


ACOES={'procurar':(procurar,'busca',False),'baixar':(baixar,'busca · traz para Downloads/Jarvis',False)}
