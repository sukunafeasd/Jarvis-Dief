"""Fatos dos astros: uma fonte so para a tela (planet-facts.mjs) e para a voz (planet-facts.json).

Valores arredondados das paginas de fatos da NASA; `source` aponta a de cada astro. Tambem gera o
mapa das nuvens da Terra no formato que o palco le. Uso: python tools/gerar_planetas.py
"""
import json
from pathlib import Path

PASTA=Path(__file__).resolve().parents[1]/'core/spatial'


def astro(name,type,frase,diameter,distancia,gravidade,temperatura,dia,year,luas,atmosphere,curiosidades,source):
    return {'name':name,'type':type,'frase':frase,'diameter':diameter,'distancia':distancia,'gravidade':gravidade,'temperatura':temperatura,'dia':dia,'year':year,'luas':luas,'atmosphere':atmosphere,'fact':curiosidades[0],'curiosidades':curiosidades,'source':'https://science.nasa.gov/'+source}


FATOS={
 'sun':astro('Sol','Estrela, no centro de tudo','Uma bola de plasma que funde hidrogênio em hélio e segura todos os planetas.','1.392.000 km','149,6 milhões de km da Terra','274 m/s²','5.500 °C na superfície','25 dias no equador','230 milhões de anos','8 planetas e muito mais','Plasma; por fora, a coroa',
    ['Ele guarda 99,8% de toda a massa do Sistema Solar.','A luz que você vê agora saiu de lá há uns 8 minutos e 20 segundos.','Caberiam mais de 1 milhão de Terras dentro dele.','A coroa, a camada de fora, passa de 1 milhão de graus. É bem mais quente que a superfície, e ainda se estuda o motivo.'],'sun/facts/'),
 'mercury':astro('Mercúrio','Planeta rochoso','O menor e o mais perto do Sol, todo marcado de crateras.','4.879 km','57,9 milhões de km do Sol','3,7 m/s²','De -180 a 430 °C','59 dias terrestres','88 dias terrestres','Nenhuma','Exosfera muito tênue',
    ['Do nascer do Sol ao seguinte passam 176 dias terrestres: dois anos inteiros de lá.','Apesar de ser o mais próximo do Sol, não é o planeta mais quente.','Ele está encolhendo: o núcleo esfria e a crosta se enruga em penhascos enormes.','Existe gelo de água em crateras dos polos, onde o Sol nunca bate.'],'mercury/facts/'),
 'venus':astro('Vênus','Planeta rochoso','Quase do tamanho da Terra, escondido por nuvens de ácido sulfúrico.','12.104 km','108,2 milhões de km do Sol','8,9 m/s²','465 °C','243 dias terrestres','225 dias terrestres','Nenhuma','Densa, rica em dióxido de carbono',
    ['É o planeta mais quente: as nuvens prendem o calor, dia e noite.','Um giro completo demora mais que a volta no Sol: 243 dias contra 225.','Lá o Sol nasce no oeste, porque Vênus gira ao contrário.','A pressão no chão é parecida com a de 900 metros de profundidade no mar.'],'venus/venus-facts/'),
 'earth':astro('Terra','Planeta rochoso','O nosso: oceanos, nuvens em movimento e cidades acesas do lado da noite.','12.756 km','149,6 milhões de km do Sol','9,8 m/s²','15 °C em média','23 h 56 min','365,25 dias','1, a Lua','Nitrogênio e oxigênio',
    ['É o único mundo onde a existência de vida foi confirmada.','Neste momento você viaja a uns 107 mil km/h em volta do Sol.','Cerca de 71% da superfície é coberta por água.','A aurora nasce quando partículas do Sol batem no ar perto dos polos.'],'earth/facts/'),
 'moon':astro('Lua','Satélite natural da Terra','A nossa companheira, com mares escuros de lava que endureceu há bilhões de anos.','3.475 km','384.400 km da Terra','1,6 m/s²','De -130 a 120 °C','27,3 dias','27,3 dias','Nenhuma','Exosfera muito tênue',
    ['Ela mostra sempre a mesma face: gira no mesmo ritmo em que dá a volta na Terra.','As pegadas dos astronautas continuam lá; não há vento para apagar.','Doze pessoas já pisaram nela, entre 1969 e 1972.','A cada ano ela se afasta uns 3,8 cm da Terra.'],'moon/facts/'),
 'mars':astro('Marte','Planeta rochoso','O planeta vermelho: ferrugem no chão, cânions gigantes e tempestades de poeira.','6.792 km','227,9 milhões de km do Sol','3,7 m/s²','-65 °C em média','24 h 37 min','687 dias terrestres','2: Fobos e Deimos','Tênue, rica em dióxido de carbono',
    ['O Monte Olimpo, um vulcão, tem umas duas vezes e meia a altura do Everest.','O pôr do Sol de Marte é azul.','O cânion Valles Marineris tem uns 4 mil km: quase a largura do Brasil.','Às vezes uma tempestade de poeira cobre o planeta inteiro.'],'mars/facts/'),
 'jupiter':astro('Júpiter','Gigante gasoso','O maior de todos, com faixas de nuvens que correm em sentidos opostos.','142.984 km','778 milhões de km do Sol','24,8 m/s²','-110 °C no topo das nuvens','9 h 56 min','11,9 anos terrestres','Mais de 90','Hidrogênio e hélio',
    ['A Grande Mancha Vermelha é uma tempestade maior que a Terra, acompanhada há mais de 150 anos.','Ele tem mais que o dobro da massa de todos os outros planetas juntos.','É o dia mais curto do Sistema Solar: menos de 10 horas.','Ganimedes, uma das luas dele, é maior que Mercúrio.'],'jupiter/jupiter-facts/'),
 'saturn':astro('Saturno','Gigante gasoso','Os anéis são bilhões de pedaços de gelo e rocha, do grão de areia ao tamanho de uma casa.','120.536 km','1,4 bilhão de km do Sol','10,4 m/s²','-140 °C','10 h 42 min','29,4 anos terrestres','Mais de 270','Hidrogênio e hélio',
    ['Os anéis principais têm só uns 10 metros de espessura.','Saturno é menos denso que a água.','No polo norte existe uma tempestade em forma de hexágono, mais larga que a Terra.','Da lua Encélado saem jatos de água direto para o espaço.'],'saturn/facts/'),
 'uranus':astro('Urano','Gigante de gelo','Gira deitado, com anéis finos em pé e uma névoa azul-esverdeada de metano.','51.118 km','2,9 bilhões de km do Sol','8,9 m/s²','-195 °C','17 h 14 min','84 anos terrestres','Quase 30','Hidrogênio, hélio e metano',
    ['Ele gira deitado: o eixo é inclinado uns 98 graus.','Cada polo passa 42 anos no claro e 42 no escuro.','Foi o primeiro planeta descoberto com um telescópio, em 1781.','Tem 13 anéis conhecidos, finos e escuros.'],'uranus/facts/'),
 'neptune':astro('Netuno','Gigante de gelo','O mais distante, azul profundo e com os ventos mais rápidos de todos.','49.528 km','4,5 bilhões de km do Sol','11,2 m/s²','-200 °C','16 horas','165 anos terrestres','16 conhecidas','Hidrogênio, hélio e metano',
    ['Os ventos passam de 2.000 km/h, os mais rápidos do Sistema Solar.','Foi achado primeiro no papel: calcularam onde ele estaria e apontaram o telescópio, em 1846.','Desde que foi descoberto, só completou uma volta no Sol, em 2011.','Tritão, a maior lua, dá a volta ao contrário.'],'neptune/neptune-facts/'),
}

# No Sol e na Lua a mesma linha mede outra coisa.
FATOS['sun']['rotulos']={'year':'Volta na galáxia','luas':'Em volta dele','dia':'Um giro'};FATOS['moon']['rotulos']={'year':'Volta na Terra','dia':'Um giro','luas':'Luas dela'}


def gerar():
    (PASTA/'planet-facts.json').write_text(json.dumps(FATOS,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (PASTA/'planet-facts.mjs').write_text('// Gerado por tools/gerar_planetas.py. Nao edite.\nexport const PLANET_FACTS='+json.dumps(FATOS,ensure_ascii=False,separators=(',',':'))+';\n'+FIM,encoding='utf-8')
    clouds=json.loads((PASTA/'assets/earth_clouds-sss.json').read_text(encoding='utf-8'))['image'];(PASTA/'palco/planetas/nuvens.mjs').write_text('export default '+json.dumps(clouds)+';\n',encoding='utf-8')


FIM='''export function fillPlanetFacts(element,id) {
 const fact=PLANET_FACTS[id];if(!fact)return;
 element.querySelector('strong').textContent=fact.name;
 element.querySelector('.planet-kind').textContent=fact.type;
 const list=element.querySelector('dl');list.replaceChildren();
 for(const [label,value] of [['Diâmetro',fact.diameter],[id==='moon'?'Período orbital':id==='sun'?'Rotação':'Ano',fact.year],['Atmosfera',fact.atmosphere]]) {
  const term=document.createElement('dt'),detail=document.createElement('dd');term.textContent=label;detail.textContent=value;list.append(term,detail);
 }
 element.querySelector('.planet-fact').textContent=fact.fact;
 element.dataset.planet=id;
}
'''
if __name__=='__main__':gerar();print('ok')
