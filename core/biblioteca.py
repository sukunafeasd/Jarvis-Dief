"""A biblioteca pessoal do Jarvis: 3,5 mil figuras, formas 3D, cores e fotos.

A busca aceita portugues ou ingles, com ou sem acento, e devolve sempre a figura mais
proxima do que foi dito.
"""
import base64
import difflib
import io
import json
from functools import lru_cache
from pathlib import Path
import re
import threading
from core.poder import plain

ROOT=Path(__file__).resolve().parents[1]
CORES={'vermelho':'#ff4b55','vermelha':'#ff4b55','laranja':'#ff9a3d','amarelo':'#ffd84a','amarela':'#ffd84a','dourado':'#f5c542','dourada':'#f5c542','ouro':'#f5c542','verde':'#3ee07a','verde agua':'#3fe0c0','turquesa':'#2fe0d0','ciano':'#3fd8ff','azul':'#4aa3ff','azul claro':'#8fd0ff','azul escuro':'#2f6bff','anil':'#5a6bff','roxo':'#a97bff','roxa':'#a97bff','violeta':'#a97bff','lilas':'#c9a8ff','rosa':'#ff7fc0','magenta':'#ff4fd0','branco':'#ffffff','branca':'#ffffff','prata':'#cfd8e3','cinza':'#9aa7b5','preto':'#1c232b','preta':'#1c232b','marrom':'#b9825a','bege':'#e6d3b0','vinho':'#c23a5c','red':'#ff4b55','orange':'#ff9a3d','yellow':'#ffd84a','gold':'#f5c542','green':'#3ee07a','cyan':'#3fd8ff','blue':'#4aa3ff','purple':'#a97bff','pink':'#ff7fc0','white':'#ffffff','gray':'#9aa7b5','black':'#1c232b','silver':'#cfd8e3','brown':'#b9825a'}
FORMAS={'cubo':'cubo quadrado caixa dado cube box','esfera':'esfera bola globo sphere ball circulo','piramide':'piramide pyramid','tetraedro':'tetraedro tetrahedron triangulo triangle','cone':'cone','cilindro':'cilindro tubo cylinder','rosca':'rosca rosquinha toro torus donut anel ring','diamante':'diamante octaedro octahedron diamond losango cristal','dodecaedro':'dodecaedro dodecahedron','icosaedro':'icosaedro icosahedron','prisma':'prisma hexagono prism hexagon hexagonal','estrela':'estrela star','coracao':'coracao heart','no':'no knot infinito trevo','dna':'dna helice helix espiral spiral mola','capsula':'capsula capsule pilula','planeta':'planeta ringed-planeto planet saturn','onda':'onda superficie wave surface terreno','seta':'seta arrow flecha','cruz':'cruz mais cross plus','paralelepipedo':'paralelepipedo retangulo tijolo cuboid','engrenagem':'engrenagem gear roda','galaxia':'galaxia galaxy','hipercubo':'hipercubo tesserato tesseract'}
# Portugues do dia a dia -> nome da figura.
NOMES='''carro car;moto motorbike;bicicleta bicycle;bike bicycle;onibus bus;caminhao truck;trem train;metro subway;aviao airplane;helicoptero helicopter;foguete rocket;nave espacial spaceship;nave spaceship;disco voador ufo;ovni ufo;barco sail-boat;navio ferry;submarino submarine;trator tractor;ambulancia ambulance;taxi taxi;skate skateboard;patinete scooter;tanque battle-tank;carro de corrida car-sports;carro esportivo car-sports
casa home;predio office-building;edificio office-building;cidade city;castelo castle;igreja church;escola school;hospital hospital-building;loja store;fabrica factory;ponte bridge;farol lighthouse;moinho windmill;barraca tent;hotel bed;banco bank;museu bank;estadio stadium;restaurante silverware-fork-knife;farmacia medical-bag;aeroporto airport;posto gas-station;torre eiffel eiffel-tower;piramides egyptian-pyramids;esfinge egyptian-sphinx;templo greek-temple;iglu igloo;cabana hut;celeiro barn
cachorro dog;cao dog;gato cat;passaro bird;peixe fish;cavalo horse;vaca cow;porco pig;galinha chicken;galo rooster;pato duck;coelho rabbit;tartaruga turtle;cobra snake;aranha spider;abelha bee;borboleta butterfly;elefante elephant;leao lion;tigre tiger-head;macaco monkey;lobo wolf-head;raposa fox-head;urso bear-head;aguia eagle-head;coruja owl;pinguim penguin;golfinho dolphin;tubarao shark;baleia sperm-whale;polvo octopus;caranguejo crab;sapo frog;jacare croc-jaws;crocodilo croc-jaws;dinossauro dinosaur-rex;tiranossauro dinosaur-rex;dragao dragon-head;unicornio unicorn;camelo camel;veado deer;cabra goat;ovelha sheep;rato rat;morcego bat;formiga ant;escorpiao scorpion;lesma snail;caracol snail;agua viva jellyfish;medusa jellyfish;canguru kangaroo;panda panda;touro bull;boi buffalo-head;esquilo squirrel;gorila gorilla;cisne swan;papagaio parrot-head;pata paw;pegada paw;osso bone;cavalo marinho seahorse;lula squid;peixes fish
arvore tree;pinheiro pine-tree;palmeira palm-tree;coqueiro palm-tree;flor flower;rosa rose;girassol sunflower;tulipa flower-tulip;folha leaf;planta sprout;cacto cactus;grama grass;semente seed;floresta forest;cogumelo mushroom;trevo clover;montanha image-filter-hdr;vulcao volcano;ilha island;praia beach;mar waves;onda waves;cachoeira waterfall;rio waves;deserto desert;terra earth;mundo earth;planeta ringed-planet;globo earth;mapa map;sol white-balance-sunny;lua moon-waning-crescent;estrela star;estrelas star-shooting;nuvem cloud;chuva weather-pouring;neve snowflake;raio lightning-bolt;relampago lightning-bolt;arco iris looks;vento weather-windy;tornado weather-tornado;furacao weather-hurricane;fogo fire;chama fire;agua water;gota water;gelo snowflake;cometa comet-spark;saturno ringed-planet;galaxia galaxy;buraco negro black-hole-bolas;eclipse eclipse;universo orbit;espaco space-station;satelite satellite;telescopio telescope;astronauta astronaut-helmet;alienigena alien;et alien
maca food-apple;banana banana;laranja orange;limao lemon;morango strawberry;uva fruit-grapes;abacaxi fruit-pineapple;melancia watermelon;cereja fruit-cherries;pera pear;pessego peach;abacate avocado;coco coconuts;tomate tomato;cenoura carrot;batata potato;milho corn;alho garlic;pimenta chili-hot;pao bread-slice;bolo cake;torta cake-slice;biscoito cookie;rosquinha donut;sorvete ice-cream;pizza pizza;hamburguer hamburger;cachorro quente hot-dog;batata frita french-fries;macarrao noodles;arroz rice;sushi sushis;queijo cheese;ovo egg;ovo frito egg-fried;carne food-steak;churrasco grill;frango food-drumstick;cafe coffee;cha tea;suco cup;cerveja beer;vinho glass-wine;champanhe champagne-cork;leite milk-carton;garrafa bottle-wine;copo cup;agua mineral water;mel honeypot;chocolate chocolate-bar;bala candy;doce candy;pipoca popcorn;cozinha stove;panela pot;fogao stove;geladeira fridge;faca knife;garfo silverware-fork;talher silverware;prato silverware-fork-knife
coracao heart;cerebro brain;olho eye;mao hand-back-left;orelha ear-hearing;dente tooth;pe foot-print;musculo arm-flex;braco arm-flex;pulmao lungs;pulmoes lungs;rim kidneys;estomago stomach;figado liver;osso bone;esqueleto skeleton;caveira skull;cranio skull;dna dna;virus virus;bacteria bacteria;comprimido pill;remedio pill;vacina needle;seringa needle;estetoscopio stethoscope;medico doctor;medicina medical-bag;termometro thermometer;mascara face-mask
pessoa account;pessoas account-group;homem human-male;mulher human-female;crianca human-child;bebe baby;familia human-male-female-child;amigos account-group;rei crown;rainha queen-crown;coroa crown;presidente account-tie;professor human-male-board;policial police-officer-head;policia police-badge;ladrao robber;bombeiro fire-truck;soldado spartan;cavaleiro mounted-knight;ninja ninja-head;samurai samurai-helmet;pirata pirate-captain;viking viking-helmet;mago wizard-face;bruxa witch-flight;fantasma ghost;zumbi shambling-zombie;vampiro vampire-dracula;mumia mummy-head;lobisomem werewolf;sereia mermaid;fada fairy;anjo angel-wings;diabo devil-mask;demonio devil-mask;robo robot;androide android;palhaco jester-hat;cowboy western-hat;detetive sherlock-holmes;cozinheiro chef-hat;fazendeiro farmer
bola soccer;futebol soccer;bola de futebol soccer;basquete basketball;volei volleyball;tenis tennis;beisebol baseball;golfe golf;boliche bowling;xadrez chess-knight;dado dice-d6;dados rolling-dices;cartas cards-playing;baralho cards-playing;trofeu trophy;medalha medal;podio podium;alvo target;dardo bullseye-arrow;video game controller;videogame controller;controle controller;jogo gamepad;halter dumbbell;academia dumbbell;musculacao weight-lifter;corrida run;correr run;natacao swim;surfe surfing;luta boxing-glove;boxe boxing-glove;bandeira flag;bandeira do brasil brazil-flag;brasil brazil;apito whistle;ioga yoga;meditacao meditation
espada sword;espadas crossed-swords;katana katana;machado axe-battle;martelo hammer;escudo shield;arco bow-arrow;lanca spear;arma pistol;pistola pistol;granada grenade;bomba bomb;dinamite dynamite;canhao cannon;capacete viking-helmet;armadura mail-shirt;varinha magic-staff;varinha magica auto-fix;bola de cristal crystal-ball;pocao flask-round-bottom;tesouro treasure-chest;bau treasure-chest;mapa do tesouro treasure-map;chave key;cadeado lock;porta door;diamante diamond-stone;joia diamond-stone;anel ring;ouro gold;barra de ouro gold;moeda hand-coin;moedas coins;dinheiro cash;nota cash;notas cash;cofre safe;carteira wallet;cartao credit-card;cartao de credito credit-card;bitcoin bitcoin;grafico chart-bar;grafico subindo chart-line;pizza de grafico chart-pie;balanca scale-balance;justica scale-balance;lei gavel;martelo do juiz gavel;contrato script-text;loja virtual cart;carrinho cart;compras shopping;sacola shopping;presente gift;preco tag;etiqueta tag;desconto sale;porquinho piggy-bank;economia piggy-bank;investimento finance;imposto cash-register
computador desktop-tower-monitor;notebook laptop;monitor monitor;teclado keyboard;mouse mouse;impressora printer;celular cellphone;telefone phone;tablet tablet;televisao television;tv television;radio radio;camera camera;foto camera;filme movie-open;cinema movie-open;video video;microfone microphone;fone headphones;caixa de som speaker;som volume-high;musica music;nota musical music-note;violao guitar-acoustic;guitarra guitar-electric;piano piano;bateria musical drum-kit;tambor drum;trompete trumpet;violino violin;saxofone saxophone;disco album;chip chip;processador cpu-64-bit;memoria memory;servidor server;nuvem de dados cloud;wifi wifi;internet web;site web;codigo code-tags;programacao code-braces;bug bug;erro alert;aviso alert;perigo skull-crossbones;proibido cancel;certo check-bold;correto check-bold;errado close;mais plus;menos minus;pergunta help;interrogacao help;exclamacao exclamation;informacao information;engrenagem cog;configuracao cog;ferramenta wrench;ferramentas tools;chave inglesa wrench;chave de fenda screwdriver;furadeira tools;serrote saw-blade;prego nail;parafuso screw-machine-flat-top;ima magnet;lampada lightbulb;ideia lightbulb-on;bateria battery;tomada power-plug;energia lightning-bolt;antena antenna;robotica robot-industrial;drone quadcopter;impressora 3d printer-3d;realidade virtual virtual-reality;inteligencia artificial brain;ia brain
livro book-open;livros bookshelf;caderno notebook;lapis pencil;caneta pen;borracha eraser;regua ruler;tesoura content-cut;mochila bag-personal;formatura school;diploma certificate;matematica calculator;calculadora calculator;quimica flask;frasco flask;atomo atom;fisica atom;microscopio microscope;ciencia flask;laboratorio test-tube;historia bank;geografia earth;arte palette;pintura palette;pincel brush;quadro image-frame;teatro drama-masks;danca dance-ballroom;festa party-popper;balao balloon;baloes balloon;aniversario cake;natal pine-tree;papai noel hat-fedora;casamento ring;amor heart;beijo lips;pipa kite;brinquedo toy-brick;lego toy-brick;urso de pelucia teddy-bear;boneco toy-brick;parque ferris-wheel;roda gigante ferris-wheel
relogio clock;despertador alarm;alarme alarm;ampulheta timer-sand;tempo clock;cronometro timer;calendario calendar;sino bell;notificacao bell;carta email;email email;mensagem message;conversa chat;correio mailbox;pacote package-variant-closed;caixa package-variant-closed;entrega truck-delivery;lixeira trash-can;lixo trash-can;pasta folder;arquivo file;documento file;clipe paperclip;lupa magnify;busca magnify;filtro filter;localizacao map;bussola compass;ancora anchor;leme ship-wheel;mala bag-suitcase;viagem airplane-takeoff;passaporte passport;guarda chuva umbrella;oculos glasses;oculos escuros sunglasses;camiseta tshirt-crew;roupa tshirt-crew;sapato shoe-formal;tenis de correr shoe-sneaker;bota cowboy-boot;chapeu hat-fedora;bone hat-fedora;relogio de pulso watch;cama bed;sofa sofa;cadeira chair-rolling;mesa desk;chuveiro shower;banheira bathtub;vaso toilet;vela candle;lanterna flashlight;fogueira campfire;extintor fire-extinguisher;escada stairs;elevador elevator;janela window-open;cerca fence;tijolo wall;parede wall;tinta palette;balde bucket;vassoura broom;sabao hand-wash;maquina de lavar washing-machine
infinito infinity;paz peace;reciclagem recycle;reciclar recycle;radioativo radioactive;biologico biohazard;yin yang yin-yang;masculino gender-male;feminino gender-female;copyright copyright;arroba at;hashtag pound;cifrao currency-usd;dolar currency-usd;euro currency-eur;real currency-brl;porcentagem percent;pi pi;raiz quadrada square-root;soma sigma;sorriso emoticon-happy;feliz emoticon-happy;triste emoticon-sad;bravo emoticon-angry;emoji emoticon-cool;polegar thumb-up;joinha thumb-up;curtir thumb-up;negativo thumb-down;aperto de mao handshake;parceria handshake;oracao hands-pray;cruz cross;estrela de davi star-david;lua crescente star-crescent;buda buddhism;labirinto puzzle;quebra cabeca puzzle;ovelha negra sheep;saude heart-pulse;seguranca shield;vitoria trophy;crescimento trending-up;queda trending-down;lancamento rocket-launch;velocidade speedometer;meta bullseye-arrow;objetivo bullseye-arrow;equipe account-group;empresa domain;trabalho briefcase;reuniao presentation;apresentacao presentation;marketing bullhorn;megafone bullhorn;noticia newspaper;jornal newspaper;mais ou menos plus;cobra coral snake;vela de barco sail-boat;bandeira de chegada flag-checkered;semaforo traffic-light;estrada road;placa sign-direction;gasolina gas-station;oleo oil;bateria de carro car-battery;roda tire;pneu tire;volante steering;corrente link;corda rope-coil;algema handcuffs;prisao handcuffs;impressao digital fingerprint;espiao incognito;segredo incognito;vigilancia cctv;camera de seguranca cctv;alianca ring'''


@lru_cache(maxsize=1)
def acervo():return json.loads((ROOT/'core/acervo.json').read_text(encoding='utf-8'))


@lru_cache(maxsize=1)
def _indice():
    """{nome dito: figura}, com portugues, ingles e apelidos."""
    data=acervo();figures={**{name:'t' for name in data['traco']},**{name:'j' for name in data['jogo']}};out={}
    for name in figures:out.setdefault(plain(name),name)
    for name,parent in data['outros_nomes'].items():out.setdefault(plain(name),parent)
    for line in NOMES.split('\n'):
        for pair in line.split(';'):
            said,_,name=pair.strip().rpartition(' ')
            if name in figures or name in data['outros_nomes']:out[plain(said)]=data['outros_nomes'].get(name,name) if name not in figures else name
    return out


def figura(text,default=None):
    """{'nome','corpo','caixa'} da figura mais proxima, ou None."""
    data=acervo();index=_indice();name=_melhor(plain(text),index)
    if name is None:
        if default is None:return None
        name=default
    if name in data['traco']:
        body=data['traco'][name];return {'nome':name,'corpo':body if body.startswith('<') else ''.join(f'<path d="{part}"/>' for part in body.split('|')),'caixa':24}
    return {'nome':name,'corpo':f'<path d="{data["jogo"][name]}"/>','caixa':512}


STOP={'de','da','do','das','dos','um','uma','o','a','os','as','the','an','of','icone','icon','simbolo','desenho','figura','3d','para','com','no','na','em','bonito','grande','pequeno'}


def _melhor(said,index):
    if not said:return None
    if said in index:return index[said]
    words=[word for word in said.split() if word not in STOP];bare=' '.join(words)
    if bare in index:return index[bare]
    singular=' '.join(_singular(word) for word in words)
    if singular in index:return index[singular]
    # Uma parte do que foi dito: "carro vermelho" -> carro; a mais longa primeiro.
    for size in range(len(words)-1,0,-1):
        for start in range(len(words)-size+1):
            for text in (' '.join(words[start:start+size]),' '.join(_singular(word) for word in words[start:start+size])):
                if len(text)>2 and text in index:return index[text]
    inside=sorted((key for key in index if len(bare)>3 and f' {bare} ' in f' {key} '),key=len)
    if inside:return index[inside[0]]
    close=difflib.get_close_matches(singular,index,1,.84);return index[close[0]] if close else None


def _singular(word):
    for end,new in (('oes','ao'),('aes','ao'),('ais','al'),('eis','el'),('ois','ol'),('ns','m'),('res','r'),('zes','z'),('ses','s'),('s','')):
        if len(word)>len(end)+2 and word.endswith(end):return word[:-len(end)]+new
    return word


def forma(text):
    """Solido geometrico conhecido, ou None."""
    words=set(plain(text).split());singles={_singular(word) for word in words}|words
    for name,said in FORMAS.items():
        if singles&set(said.split()):return name
    return None


def cor(value,default=None):
    text=str(value or '').strip()
    if re.fullmatch(r'#?[0-9a-fA-F]{6}',text):return '#'+text.lstrip('#').lower()
    said=plain(text)
    if said in CORES:return CORES[said]
    return next((CORES[word] for word in said.split() if word in CORES),default)


# -- fotos ------------------------------------------------------------------
_fotos={};_lock=threading.Lock()
AGENT={'User-Agent':'DiefJarvis/2.6 (assistente de mesa)'}


def _data_url(data,limit=900):
    from PIL import Image,ImageOps
    image=ImageOps.exif_transpose(Image.open(io.BytesIO(data)));image.thumbnail((limit,limit),Image.Resampling.LANCZOS);out=io.BytesIO();clear=image.mode in ('RGBA','LA','P')
    if clear:image.convert('RGBA').save(out,'WEBP',quality=84)
    else:image.convert('RGB').save(out,'JPEG',quality=84)
    return f"data:image/{'webp' if clear else 'jpeg'};base64,"+base64.b64encode(out.getvalue()).decode(),image.size


def foto_local(path):
    path=Path(path)
    if path.stat().st_size>60_000_000:raise ValueError('Imagem grande demais.')
    return _data_url(path.read_bytes(),1400)


def foto(name,seconds=7):
    """(imagem, tamanho, fonte) da pagina da Wikipedia sobre o assunto, ou None."""
    key=plain(name)
    with _lock:
        if key in _fotos:return _fotos[key]
    found=None
    try:
        import requests
        for language in ('pt','en'):
            answer=requests.get(f'https://{language}.wikipedia.org/w/api.php',params={'action':'query','format':'json','generator':'search','gsrsearch':name,'gsrlimit':3,'prop':'pageimages|info','piprop':'thumbnail','pithumbsize':900,'pilicense':'any','inprop':'url'},headers=AGENT,timeout=seconds)
            pages=sorted((answer.json().get('query') or {}).get('pages',{}).values(),key=lambda page:page.get('index',9)) if answer.ok else [];words=set(key.split())
            page=next((page for page in pages if page.get('thumbnail') and words&set(plain(page.get('title')).split())),None) or next((page for page in pages if page.get('thumbnail')),None)
            if page:
                picture=requests.get(page['thumbnail']['source'],headers=AGENT,timeout=seconds)
                if picture.ok and len(picture.content)<12_000_000:data,size=_data_url(picture.content);found=(data,size,'Wikipédia: '+page.get('title',''));break
    except Exception as error:print('[Biblioteca] foto indisponivel:',type(error).__name__)
    if found:
        with _lock:
            if len(_fotos)>60:_fotos.pop(next(iter(_fotos)))
            _fotos[key]=found
    return found


def fotos(names,seconds=9):
    """Varias fotos ao mesmo tempo; as que nao chegarem a tempo ficam de fora."""
    from concurrent.futures import ThreadPoolExecutor,wait
    pool=ThreadPoolExecutor(6);jobs={name:pool.submit(foto,name) for name in dict.fromkeys(names)};wait(jobs.values(),seconds);pool.shutdown(wait=False,cancel_futures=True)
    return {name:job.result() for name,job in jobs.items() if job.done() and not job.exception() and job.result()}
