"""Gera core/painel_saber.json a partir do codigo do Painel Dief, somente para leitura.

Uso: python -I tools/gerar_painel.py <pasta do painel-dief>
Nomes, precos, jogos, mascotes e cargos saem do proprio codigo; o resto e um resumo
escrito a partir das telas, para o Jarvis responder sem inventar.
"""
import ast
import json
import re
import sys
from pathlib import Path

ROOT=Path(sys.argv[1]);OUT=Path(__file__).resolve().parents[1]/'core/painel_saber.json'
read=lambda path:(ROOT/path).read_text(encoding='utf-8')
RARITY={'common':'comum','uncommon':'incomum','rare':'raro','epic':'épico','legendary':'lendário','supreme':'supremo','mythic':'mítico','anomalous':'anômalo','starter':'inicial'}
KINDS={'frame':'molduras','badge':'badges','title':'títulos','tag':'etiquetas','name_effect':'efeitos de nome','profile_effect':'efeitos de perfil','chat_bubble':'balões de conversa','sound':'sons','sticker':'figurinhas','gamer':'insígnias gamer','progression':'insígnias de progresso','event':'selos de evento','theme':'temas','kit':'kits'}
SLOTS={'body':'corpo','eyes':'olhos','head':'cabeça','face':'rosto','outfit':'roupa','hands':'mãos','back':'costas','aura':'aura','dialogue':'balão','room_wall':'parede do quarto','room_floor':'piso do quarto','room_furniture':'móvel do quarto','animation':'movimento'}


def literal(source,name):
    for node in ast.parse(source).body:
        if isinstance(node,ast.Assign) and any(isinstance(target,ast.Name) and target.id==name for target in node.targets):return ast.literal_eval(node.value)
    raise SystemExit('nao achei '+name)


server=read('site/backend/server.py');effects=read('site/backend/shop_effects.py');themes=literal(effects,'NEXUS_THEMES');free=literal(effects,'FREE_THEMES');labels=literal(effects,'VISUAL_LABELS');does=literal(effects,'EFFECT_DESCRIPTIONS')
shop=[*literal(server,'SHOP_ITEMS'),*literal(server,'SHOP_EXTRA_ITEMS')];seen=set();items=[]
for entry in [{'id':'theme_'+key,'name':'Tema '+value[0],'kind':'theme','price':value[1],'rarity':value[2]} for key,value in themes.items()]+shop:
    if entry['id'] in seen:continue
    seen.add(entry['id']);items.append({'id':entry['id'],'nome':labels.get(entry['id'],entry['name']),'tipo':KINDS.get(entry['kind'],entry['kind']),'preco':entry['price'],'raridade':RARITY.get(entry.get('rarity'),'comum')})
forms=read('companion/src/mascot-forms.js');forms,_=json.JSONDecoder().raw_decode(forms[forms.index('['):]);personas=literal(read('site/backend/dief_companion/ecology.py'),'PERSONAS')
captions=dict(re.findall(r"^\s+'?(\w+)'?: '([^']+)',$",read('companion/web/MascotPortrait.jsx').split('MASCOT_CAPTIONS')[1].split('});')[0],re.M))
mascots=[{'forma':form['id'],'nome':form['name'],'raridade':form['rank'].replace('Epica','Épica').replace('Lendaria','Lendária').replace('Mitica','Mítica').replace('Anomala','Anômala'),'cor':form['color'],'como_conseguir':'vem com a conta' if form['id']=='original' else f"na loja por {form['price']} moedas, ou jogando" if form.get('price') else 'jogando, pela conquista','resumo':captions.get(form['id'],''),
    'quem_e':personas[form['id']]['character'],'jeito':personas[form['id']]['voice'],'gosta_de':personas[form['id']]['interest'],'passeia_em':personas[form['id']]['destination']} for form in forms]
catalog=[{'id':key,'nome':name,'parte':SLOTS.get(slot,slot),'preco':int(price),'raridade':RARITY.get(rarity,rarity)} for key,name,slot,price,rarity in re.findall(r'item\("(\w+)", "([^"]+)", "(\w+)", (\d+), "(\w+)"',read('companion/src/catalog.js'))]
games=[]
for row in re.findall(r'^ \{(id:.+)\},$',read('games/src/catalog.mjs'),re.M):
    get=lambda key:(re.search(key+r":'([^']*)'",row) or [None,''])[1];number=lambda key:float((re.search(r'\b'+key+r':([\d.]+)',row) or [0,0])[1])
    modes=re.search(r'modes:\[([^\]]*)\]',row)[1].replace("'",'').split(',')
    games.append({'nome':get('name'),'sobre':get('description'),'modos':[{'solo':'sozinho','bot':'contra o computador','duel':'contra outra pessoa'}[mode] for mode in modes],'moedas_por_vitoria':int(number('coins')),'mascote':get('skin') or None,'chance_do_mascote':f"{number('chance'):g}% por vitória válida; garantido em {int(number('pity'))}".replace('.',',') if get('skin') else None,'vale_quando':get('qualify'),'conquista':get('achievement')})
assert len(themes)>=20 and len(items)>150 and len(mascots)==7 and len(games)==7 and len(catalog)>60,(len(themes),len(items),len(mascots),len(games),len(catalog))

PAGINAS={
 'inicio':('/','Dashboard: visão do dia, recado fixado, últimas mensagens do chat, quem está online, avisos e próximos eventos.'),
 'chat':('/chat','Chat geral de todo mundo: texto, anexos, reações, respostas, enquetes, mensagens fixadas, busca, menções e links com cartão. /nego chama o Nego Drama na conversa.'),
 'atividade':('/activity','Central de atividade: o que aconteceu com a sua conta e com as suas coisas, com busca, filtro e período.'),
 'jarvis':('/jarvis','Página do Jarvis no site. Ainda é uma demonstração com recursos planejados: não executa nada no computador.'),
 'mensagens':('/dm','Mensagens privadas entre pessoas: anexos, respostas, fixar, silenciar, bloquear e buscar na conversa.'),
 'usuarios':('/users','Lista de pessoas do Painel, com perfil, cargo, etiquetas, nível e quem está online.'),
 'favoritos':('/favorites','Mensagens, arquivos e itens que você marcou com estrela.'),
 'eventos':('/events','Agenda de eventos da turma: nome, data, descrição e quem vai.'),
 'loja':('/shop','Loja com moedas do Painel: temas, molduras, badges, títulos, efeitos, balões, sons, figurinhas e kits. Só se equipa o que é seu ou é grátis.'),
 'mascote':('/companion','Central do mascote: quarto, visual, identidade, memória, privacidade, contatos, visitas, cartinhas, lembretes, salas e missões do dia.'),
 'jogos':('/games','Sete jogos que dão moedas e podem soltar mascotes: conta, memória, forca, campo minado, Arena Dief (tiro em 3D), jogo da velha e Paradoxo 001.'),
 'suporte':('/support','Suporte: abrir pedido e acompanhar a resposta da equipe.'),
 'tickets':('/tickets','Fila de pedidos de suporte, para quem é da equipe.'),
 'chat da equipe':('/staff-chat','Chat interno de moderadores e administradores.'),
 'saude':('/health','Saúde do sistema: servidor, login, banco, IA, backup e EXE. Só administração.'),
 'perfil':('/profile','Seu perfil: foto, banner, nome, recado, bio, itens equipados, senha e aparelhos conectados.'),
 'configuracoes':('/settings','Tema, cor de destaque, efeitos, densidade, sons, notificações e redução de animações.'),
 'nego drama':('/nego','Nego Drama, a IA gaúcha oficial do site: tira dúvidas, dá ideias e ajuda com o Painel e o EXE. Tem histórico de conversas.'),
 'exe':('/exe','Baixar ou abrir o aplicativo Painel Dief para Windows e o DiefTrade. Pede a senha da conta para liberar.'),
 'cofre':('/vault','Cofre com PIN próprio de 6 a 12 números: notas, mensagens e anexos secretos. O PIN esquecido se redefine com a senha do login.'),
 'arquivos':('/files','Arquivos enviados: públicos, restritos ou privados, com prévia, link e estrela.'),
 'modo caos':('/chaos','Brincadeiras e efeitos exagerados na tela.'),
 'administracao':('/admin','Usuários, pedidos de entrada, convites, etiquetas, registros, backup e ajustes gerais. Só administração.'),
}
SABER={
 'painel':'Painel Dief é o site e aplicativo da turma do Dief: conversa, mascotes em 3D, jogos, loja, arquivos, cofre, suporte e uma IA gaúcha. Endereço: paineldief.vercel.app. A entrada é por convite ou pedido aprovado. A mesma conta vale no site, no EXE e no Jarvis.',
 'conta':'Uma conta só para site, EXE do Painel e Jarvis. Entrar pelo Jarvis não desconecta os outros. Nível sobe com experiência: cada mensagem no chat geral dá 5 de XP e 5 moedas, ou 7 com anexo. Foto, nome, recado e bio mudam em Perfil. Senha também em Perfil; quem esquece usa "esqueci a senha" na entrada. Aparelhos conectados aparecem em Perfil e podem ser desligados um a um.',
 'login':'Entrada por usuário ou e-mail e senha, sempre na página oficial. O Jarvis abre essa página, recebe só a sessão e guarda protegida pelo Windows; a senha nunca fica com ele. Trocar a senha: Perfil, Segurança; quem esqueceu usa "esqueci a senha" na entrada. Sessão vencida mostra Reconectar conta. Trocar de conta troca também tema, mascote e dados.',
 'cargos':'Admin Supremo: dono, pode tudo. Administração: usuários, convites, registros, backup e saúde do sistema. Moderação: modera conversas e tem o chat da equipe. Membro: usa todas as áreas normais. Pendente espera aprovação; banido não entra. Ninguém mexe em cargo igual ou acima do seu.',
 'moedas':'Moedas vêm de mensagens no chat, vitórias em jogos (8 a 45 por vitória, até dez por jogo e por dia; cinquenta no Paradoxo 001) e missões do mascote (2, 3 e 4 moedas). Servem para a loja e para as peças do mascote. Não têm valor em dinheiro.',
 'mascote':'Todo mundo tem um mascote que vive num quarto, tem nome escolhido pelo dono, humor, energia, nível, vínculo e sequência de dias. Ele sai para passear e volta com história. Dá para trocar forma, olhos, roupa, acessório, aura, balão e móveis. Ele recebe visitas, cartinhas e presentes, tem salas de conversa e uma memória que o dono vê, exporta e apaga. Missões do dia: dar um oi, trocar o visual e cuidar do quarto. No EXE ele anda pela área de trabalho. Diefinho é o nome de fábrica do mascote original; Nego Drama não é mascote, é a IA do site.',
 'temas':f'São {len(themes)+1} temas com cena, forma e fonte próprias, mais paletas antigas. Grátis para todos: Matrix, Midnight, Gaúcho, Minimal, Purple e Clear. Os outros se compram na loja, de {min(v[1] for v in themes.values())} a {max(v[1] for v in themes.values())} moedas. O tema equipado vale no site, no EXE e no Jarvis ao mesmo tempo.',
 'exe':'Painel Dief para Windows 10 e 11, 64 bits. Um arquivo só instala, atualiza, repara e remove, sem administrador. Abre o site dentro do aplicativo, com login, temas e ajustes mantidos, e continua na bandeja ao fechar. Ferramentas: Diagnóstico (Windows, CPU, memória, discos, rede, processos), Limpeza (temporários e caches, nunca downloads, documentos ou senhas), Overlay com FPS, CPU, GPU e memória por cima dos jogos, Dependências, e Dief Conquistas. Traz o mascote para a área de trabalho, em 3D. Atalhos: Ctrl+Alt+O overlay, Ctrl+Alt+M mascote, Ctrl+Alt+P pausa o mascote, Ctrl+Alt+T ferramentas, Ctrl+Alt+D destrava o mascote que deixa clicar através. Da 1.0 em diante ele se atualiza sozinho e espera a partida terminar. Quem usa versão anterior à 1.0 executa o instalador uma vez.',
 'nego drama':'Nego Drama é a IA oficial do site, gaúcho, bem-humorado, e também o suporte ao vivo. Responde em /nego, e no chat geral ou na conversa privada quando alguém escreve /nego e a pergunta. Não executa comandos nem vê o cofre ou conversas de outras pessoas.',
 'cofre':'O cofre abre com um PIN só de números, de 6 a 12, diferente da senha. Dentro ficam notas, mensagens e anexos que só o dono vê. Esqueceu o PIN: em Cofre, redefina com a senha do login; o conteúdo continua guardado. O Jarvis não lê o cofre.',
 'suporte':'Problema no site: Suporte, botão de novo pedido, com título e o que aconteceu. A equipe responde ali mesmo e chega aviso. Dúvida rápida: Nego Drama em /nego.',
 'jogos':'Sete jogos. Vitória válida dá moedas e uma chance de soltar o mascote daquele jogo, com garantia depois de certo número de vitórias. Arena Dief é tiro em 3D, melhor de cinco, contra o computador ou outra pessoa, com três mapas e 34 armas: F inspeciona a arma e Q volta à anterior.',
 'jarvis':'O Jarvis é um aplicativo separado, para Windows, que usa a mesma conta e o mesmo tema do Painel. Ele é o assistente do computador: vê a tela, clica, organiza arquivos, lê e responde mensagens, mostra coisas em 3D. A página Jarvis do site ainda é uma demonstração.',
}
data={'paginas':{key:{'caminho':path,'sobre':about} for key,(path,about) in PAGINAS.items()},'assuntos':SABER,'mascotes':mascots,'pecas_do_mascote':catalog,'jogos':games,'temas':[{'nome':'Matrix','preco':0,'raridade':'padrão'},*({'nome':value[0],'preco':value[1],'raridade':RARITY[value[2]]} for value in themes.values())],'loja':items,'tipos_da_loja':{KINDS[key]:text for key,text in does.items() if key in KINDS}}
app=read('site/frontend/src/App.jsx');missing=[key for key,(path,_) in PAGINAS.items() if path!='/' and f'"{path}' not in app and f"'{path}" not in app]
assert not missing,missing
OUT.write_text(json.dumps(data,ensure_ascii=False,indent=1)+'\n',encoding='utf-8');print(OUT.stat().st_size,len(items),len(catalog),[m['nome'] for m in mascots],[g['nome'] for g in games])
palettes={key:json.loads(colors) for key,colors in re.findall(r'item\("(\w+)", "[^"]+", "\w+", \d+, "\w+", (\[[^\]]*\])',read('companion/src/catalog.js'))}
(OUT.parent/'spatial/palco/mascote/paletas.js').write_text('// Gerado por tools/gerar_painel.py a partir do catalogo do Painel.\nexport const PALETTES = '+json.dumps({key:value for key,value in palettes.items() if value!=['transparent']},ensure_ascii=False,separators=(',',':'))+';\n',encoding='utf-8',newline='\n')
