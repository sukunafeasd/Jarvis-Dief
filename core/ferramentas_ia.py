"""Ferramentas do jeito que o modelo as recebe: poucas, curtas e bem separadas.

As do dia a dia vao declaradas, com uma frase cada. As raras ficam atras de
`mais_ferramentas`, que mostra o formato completo e executa pelo mesmo caminho das
outras, com as mesmas travas e confirmacoes.
"""
import copy
import json
import re

GATEWAY='mais_ferramentas'
# nome: (o que faz, quando usar na tabela de escolha ou '')
DAILY={
    'tela':('','pôr, escrever, desenhar, listar, mostrar algo NA TELA (nomes, ícones 3D, tabela, gráfico, foto) e FIXAR: "fixa o clima", "deixa o dólar na tela" é tela fixar direto, sem consultar'),
    'eu':('','mudar VOCÊ: tamanho, lugar, tema, modo Astral, abrir suas configurações, seus erros'),
    'olhar':('','ver a tela do computador, a sua ou a câmera; "olha isso"'),
    'agir':('','clicar, digitar, rolar, apertar tecla em qualquer janela ou site'),
    'marcar':('','apontar, circular ou destacar algo que está na tela do computador'),
    'programas':('','abrir, fechar, instalar, encerrar processo, arrumar janelas, abrir site'),
    'arquivos':('','criar, achar, ler, mover, apagar arquivos e pastas'),
    'comando':('','qualquer outra coisa do Windows, com ou sem administrador'),
    'atalho':('','"quando eu falar X, faça Y"; criar ou apagar atalhos de voz'),
    'fazer':('','tarefa de vários passos no computador ou em um site'),
    'mensagens':('','ler, responder e mandar WhatsApp, e-mail e mensagem do Painel; "vê minhas mensagens", "próxima", "responde ela"'),
    'painel':('','site e EXE Painel Dief, conta, moedas, MASCOTE da pessoa, loja, avisos do site'),
    'agenda':('','compromissos: o que tem hoje, marcar, horário livre (Google, iCloud e outros)'),
    'navegar':('','ver ou fazer algo DENTRO de um site com a conta da pessoa: Instagram, Mercado Livre, LinkedIn'),
    'conexao':('','conectar, entrar, testar ou desligar uma conta ou serviço'),
    'servicos':('','Notion, Todoist, GitHub, Drive, OBS, avisos no celular e ganchos já ligados'),
    'casa':('','luzes, ar e aparelhos da casa'),
    'consulta':('','dólar, cripto, futebol, feriado, CEP, CNPJ, FIPE, loteria'),
    'musica':('','tocar, pausar e trocar música'),
    'habilidade':('','meu dia, gastos, hábitos, lista de compras, modo foco/jogo/reunião, comparar preço, faxina, estudar; criar habilidade'),
    'exame':('','examinar e limpar o PC: o que ocupa espaço, peças, saúde, segurança, um arquivo por dentro'),
    'web_search':('Pesquisa na internet. Use para fatos atuais, preços, pessoas, eventos e o que você não sabe com certeza.','fato atual, preço, dúvida que pede fonte'),
    'weather_report':('Clima real agora e na semana, mostrado na tela. Sem city usa a cidade salva; informe city só se a pessoa citar outra.','tempo, chuva, temperatura'),
    'news_briefing':('Manchetes reais com fotos, projetadas na tela. Sem assunto, usa os interesses do perfil.','notícias'),
    'computer_settings':('Ajustes rápidos do computador: volume, brilho, Wi-Fi, modo escuro, captura, bloquear, reiniciar, desligar.','volume, brilho, bloquear, desligar o computador'),
    'youtube_video':('YouTube: toca, resume e dá informações de vídeos.','vídeo do YouTube'),
    'video_player':('Toca um arquivo de vídeo na sua própria tela; stop fecha.',''),
    'organizer':('Tarefas locais: listar, criar, mudar, concluir. Compromisso com hora é agenda.','tarefas e pendências'),
    'reminder':('Lembrete com aviso na hora: create, list, cancel, snooze.','"me lembra de..." com horário'),
    'document_reader':('Lê o conteúdo de PDF, Word, Excel, PowerPoint, texto e imagem. O arquivo que a pessoa anexou aqui é file_processor, em mais_ferramentas.','ler um documento'),
    'save_memory':('Guarda em silêncio um fato duradouro sobre a pessoa: nome, gostos, pessoas próximas, projetos. Valor em português.','a pessoa contou algo que vale lembrar'),
    'recall_memory':('Procura um fato guardado que não está no perfil acima.',''),
    'memory_control':('Lista lembranças e procura conversas antigas (history).','"lembra quando...", "o que você sabe de mim"'),
    'ultron_protocol':('Protocolo Ultron de diagnóstico e proteção. Passe a frase literal da pessoa.','Ultron'),
    'forge_protocol':('Forja, onde projetos são construídos. Passe a frase literal da pessoa.','Forja, construir um projeto'),
    'system_knowledge':('Hora e data certas (agora), seus fatos atuais (sobre), a cena e as operações recentes (runtime), manual de uma ferramenta (tool, guide).','que horas são, por que algo falhou'),
    'undo':('Desfaz a última mudança que você fez no computador.','"desfaz", "volta" uma mudança'),
}
RARE={
    'system_status':'só temperatura do processador e uso da placa de vídeo agora; PC lento é a habilidade Meu PC está lento',
    'file_processor':'mexer em um arquivo, inclusive o anexado: converter, cortar, comprimir, tirar áudio, OCR, transcrever, filtrar planilha',
    'personal_routines':'rotinas por horário',
    'spotify_control':'Spotify pela credencial oficial: aparelhos e fila','google_calendar':'mudar ou excluir compromisso do Google com credencial própria','google_drive':'Drive com credencial própria','home_automation':'Home Assistant com credencial antiga',
    'deep_research':'pesquisa longa com várias fontes','flight_finder':'voos e preços','planet_knowledge':'fatos de planetas','code_helper':'escrever e rodar código','dev_agent':'criar um projeto de programação',
    'office_resources':'criar documento, planilha ou editar imagem','file_library':'indexar pasta e achar duplicados','local_resources':'contatos, notas e projetos','desktop_resources':'área de transferência, downloads, Git, dispositivos',
    'interface_control':'prévias fixadas, foto anexada e observatório da cena','desktop_control':'papel de parede e área de trabalho','game_updater':'atualizar jogos','calendar_planning':'achar horário livre e conflitos',
    'resource_monitor':'vigiar uma mudança e avisar','resource_backups':'cópia dos dados do Jarvis','resource_diagnostics':'conferir componentes e conexões','resource_updates':'ver versões novas','task_execution':'acompanhar um plano com várias etapas e resultados por job_id',
    'manage_monitor':'assuntos acompanhados uma vez por dia','local_transcription':'transcrever áudio','markitdown':'converter documento em texto','personality_control':'ajustar aos poucos o jeito de falar',
    'outlook_service':'e-mail do Outlook','fish_audio':'estado da voz','qdrant_memory':'busca por semelhança na memória','context7':'documentação de bibliotecas','playwright_mcp':'navegador por MCP','windows_mcp':'Windows por MCP','mcp_bridge':'servidor MCP aprovado',
}
# Continuam no aplicativo e nos atalhos locais, mas o modelo usa as de cima: duas
# ferramentas para o mesmo pedido faziam ele errar a escolha.
INTERNAL=frozenset(('browser_control','structured_browser','skill_library','notion_service','github_mcp','open_app','app_control','computer_control','file_controller','powershell_control','spectro_control','screen_process','close_camera','visual_composer','desktop_accessibility','shutdown_jarvis','whatsapp_web','send_message','gmail_control','gmail_compose'))
# As que foram escritas para o modelo ja estao no tamanho certo.
OWN=frozenset(('tela','eu','olhar','agir','marcar','programas','arquivos','comando','fazer','atalho','mensagens','painel','exame','agenda','navegar','conexao','servicos','casa','consulta','musica','habilidade'))
GENERIC=('Acao do enum desta ferramenta','Termo solicitado pelo usuario','Continuacao da pagina','Quantidade maxima por pagina')


def _field(name,item,own=False):
    """Mantem o vocabulario exato; corta explicacao que ja vem no manual da ferramenta."""
    if own:return copy.deepcopy(item)
    item=copy.deepcopy(item);text=' '.join(str(item.get('description') or '').split())
    if not text or text.startswith(GENERIC) or item.get('enum') and name in ('action','operation'):item.pop('description',None);return item
    limit=900 if text.count('|')>3 else 96
    if len(text)>limit:
        cut=text[:limit];stop=max(cut.rfind('. '),cut.rfind('; '),cut.rfind(', '));text=cut[:stop if stop>40 else cut.rfind(' ')].rstrip(' ,;.')
    item['description']=text;return item


def compact(item):
    """Declaracao enxuta, com os mesmos nomes, tipos, enums e obrigatorios."""
    name=item['name'];out={'name':name,'description':DAILY[name][0] if DAILY.get(name,('',))[0] else ' '.join(str(item.get('description') or '').split())[:760 if name in DAILY else 300]}
    if name=='servicos':
        from core import central
        out['description']=central.descricao()[:2200]
    if name=='habilidade':
        from core import habilidades
        out['description']+=' Ligadas: '+habilidades.descricao()[:1900]+'.'
    parameters=item.get('parameters')
    if parameters:
        parameters={key:value for key,value in parameters.items() if key!='properties'} | {'properties':{key:_field(key,value,name in OWN) for key,value in (parameters.get('properties') or {}).items()}}
        if not parameters.get('required'):parameters.pop('required',None)
        if parameters['properties']:out['parameters']=parameters
    return out


def split(declarations):
    """(declaradas ao modelo, guardadas atras do atalho). Ferramenta nova e desconhecida entra direto."""
    items=[item for item in declarations if isinstance(item,dict) and item.get('name') and item['name'] not in INTERNAL]
    from core.resource_policy import usavel
    direct=[compact(item) for item in items if item['name'] not in RARE];rare={item['name']:item for item in items if item['name'] in RARE and usavel(item['name'])}
    if rare:direct.append({'name':GATEWAY,'description':'Ferramentas usadas de vez em quando. ver mostra os argumentos de uma delas; usar executa. Disponíveis: '+'; '.join(f'{name} ({RARE[name]})' for name in rare)+'.',
        'parameters':{'type':'OBJECT','properties':{'acao':{'type':'STRING','enum':['ver','usar']},'nome':{'type':'STRING','enum':list(rare)},'argumentos':{'type':'STRING','description':'Objeto JSON com os argumentos, no formato mostrado por ver.'}},'required':['acao','nome']}})
    return direct,rare


def capabilities(declarations):
    names={item['name'] for item in declarations if isinstance(item,dict) and item.get('name')}
    rows=[f'{when}: {name}' for name,(_,when) in DAILY.items() if when and name in names]
    return '\n'.join(rows)+('\nO que não está aqui pode estar em '+GATEWAY+'.' if names&set(RARE) else '')


def unwrap(args,rare):
    """(nome, argumentos) para executar; (nome, None) para mostrar o formato; ValueError com o que falta."""
    name=str((args or {}).get('nome') or '').strip()
    if name not in rare:raise ValueError('Ferramenta desconhecida. Disponíveis: '+', '.join(rare)+'.')
    if (args or {}).get('acao')!='usar':return name,None
    raw=args.get('argumentos') or '{}'
    if isinstance(raw,str):
        try:raw=json.loads(raw)
        except ValueError:raise ValueError('argumentos precisa ser um objeto JSON. Consulte acao=ver.') from None
    if not isinstance(raw,dict):raise ValueError('argumentos precisa ser um objeto JSON.')
    schema=rare[name].get('parameters') or {};missing=[key for key in schema.get('required') or [] if key not in raw]
    if missing:raise ValueError('Faltam argumentos: '+', '.join(missing)+'. Consulte acao=ver.')
    unknown=[key for key in raw if key not in (schema.get('properties') or {})]
    if unknown:raise ValueError('Argumentos inexistentes: '+', '.join(unknown)+'. Consulte acao=ver.')
    return name,raw
