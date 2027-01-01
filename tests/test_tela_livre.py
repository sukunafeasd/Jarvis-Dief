"""A tela livre: entende o que foi pedido, acha a figura certa e nunca perde o que esta exposto."""
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import Mock,patch
from core import biblioteca,eu,tela

ROOT=Path(__file__).resolve().parents[1]


class Library(unittest.TestCase):
    def test_everyday_portuguese_finds_the_figure(self):
        for said,name in (('carro','car'),('carros vermelhos','car'),('um dragão','dragon-head'),('Leão','lion'),('ícone de foguete','rocket'),('xícara de café','coffee'),('aviões','airplane'),('Torre Eiffel','eiffel-tower'),('car','car'),('coroa de rei','crown')):self.assertEqual(biblioteca.figura(said)['nome'],name,said)
        self.assertIsNone(biblioteca.figura('qwertyuiop'))

    def test_every_word_of_the_dictionary_points_to_a_real_figure(self):
        data=biblioteca.acervo();known=set(data['traco'])|set(data['jogo'])|set(data['outros_nomes']);self.assertGreater(len(data['traco'])+len(data['jogo']),3400)
        bad=[pair for line in biblioteca.NOMES.split('\n') for pair in line.split(';') if pair.strip().rpartition(' ')[2] not in known];self.assertEqual(bad,[])

    def test_shapes_and_colors(self):
        for said,name in (('um cubo','cubo'),('rosquinha','rosca'),('estrelas','estrela'),('diamante azul','diamante')):self.assertEqual(biblioteca.forma(said),name)
        self.assertIsNone(biblioteca.forma('caneca'));self.assertEqual(biblioteca.cor('azul claro'),'#8fd0ff');self.assertEqual(biblioteca.cor('#FFAA00'),'#ffaa00');self.assertIsNone(biblioteca.cor(''))

    def test_the_stage_knows_every_shape_python_can_ask(self):
        source=(ROOT/'core/spatial/palco/solidos.mjs').read_text(encoding='utf-8')
        for name in biblioteca.FORMAS:self.assertTrue(name+':' in source or f"'{name}'" in source,name)


class Screen(unittest.TestCase):
    def setUp(self):
        tela._itens.clear();self.addCleanup(tela._itens.clear);offline=patch.object(biblioteca,'foto',return_value=None);offline.start();self.addCleanup(offline.stop)

    def show(self,**p):answer=tela.comando({'acao':'mostrar',**p});self.assertTrue(answer['ok'],answer);return tela._itens[answer['id']] if 'id' in answer else answer

    def test_each_kind_of_content(self):
        self.assertEqual(self.show(tipo='lista',titulo='Presidentes',itens=['Lula | desde 2023'])['linhas'],[['Lula','desde 2023']])
        self.assertEqual(self.show(tipo='tabela',itens=['A | B','1 | 2'])['tabela'],[['A','B'],['1','2']])
        chart=self.show(tipo='grafico',itens=['Jan | 10','Fev | R$ 1.250,50','Mar | 3 mil'])['grafico'];self.assertEqual([point[1] for point in chart['pontos']],[10.,1250.5,3000.])
        self.assertEqual(self.show(tipo='linha_do_tempo',itens=['1985: Sarney'])['linhas'][0][:2],['1985','Sarney'])
        self.assertEqual(self.show(tipo='forma3d',nome='cubo',cor='vermelho')['cor'],'#ff4b55');self.assertEqual(self.show(tipo='icone3d',nome='carro')['figura']['nome'],'car')
        pieces=self.show(tipo='desenho',itens=['circulo 50 50 20 vermelho cheio','texto 50 50 Olá mundo azul'])['pecas'];self.assertTrue(pieces[0]['cheio']);self.assertEqual(pieces[1]['texto'],'Olá mundo')
        self.assertAlmostEqual(self.show(tipo='contagem',texto='1h30')['fim'],time.time()+5400,delta=3)

    def test_flow_with_a_loop_keeps_levels_short(self):
        flow=self.show(tipo='fluxo',itens=['Carrinho -> Pagamento','Pagamento -> Pronto: aprovado','Pagamento -> Tentar de novo: recusado','Tentar de novo -> Pagamento'])['fluxo'];levels={box['nome']:box['nivel'] for box in flow['caixas']}
        self.assertEqual(levels,{'Carrinho':0,'Pagamento':1,'Pronto':2,'Tentar de novo':2})

    def test_guesses_the_kind_when_the_model_forgets(self):
        for rows,kind in ((['1939 | Começa','1945 | Termina'],'linha_do_tempo'),(['A -> B','B -> C'],'fluxo'),(['Jan | 10','Fev | 12%'],'grafico'),(['A | B | C','1 | 2 | 3'],'tabela'),(['Lula | desde 2023','Temer | 2016 a 2018'],'lista'),([],'texto')):self.assertEqual(tela.adivinhar(rows),kind)

    def test_several_figures_in_one_request(self):
        answer=tela.comando({'acao':'mostrar','tipo':'icone3d','nome':'dragão | castelo'});self.assertEqual(answer['ids'],['dragao','castelo']);self.assertEqual(len(tela._itens),2)

    def test_change_move_and_remove_by_what_people_say(self):
        self.show(tipo='icone3d',nome='carro');self.show(tipo='grafico',titulo='Vendas',itens=['A | 1','B | 2'])
        self.assertTrue(tela.comando({'acao':'mudar','id':'vendas','estilo':'pizza'})['ok']);self.assertEqual(tela._itens['vendas']['grafico']['forma'],'pizza')
        self.assertTrue(tela.comando({'acao':'mover','id':'carro','posicao':'cima direita'})['ok']);self.assertEqual(tela._itens['carro']['lugar'],[.83,.18])
        self.assertEqual(tela.comando({'acao':'tirar','id':'ícones'})['restam'],['vendas']);missing=tela.comando({'acao':'tirar','id':'xyz'});self.assertFalse(missing['ok']);self.assertIn('vendas',missing['error'])
        self.assertEqual(tela.comando({'acao':'limpar'})['tirados'],1)

    def test_same_subject_replaces_and_other_subject_adds(self):
        self.show(tipo='lista',titulo='Compras',itens=['Pão']);self.show(tipo='lista',titulo='Compras',itens=['Pão','Leite']);self.assertEqual(len(tela._itens),1);self.show(tipo='lista',titulo='Tarefas',itens=['x']);self.assertEqual(len(tela._itens),2)

    def test_unknown_things_become_a_photo_or_an_honest_error(self):
        answer=tela.comando({'acao':'mostrar','tipo':'icone3d','nome':'qwertyuiop'});self.assertFalse(answer['ok']);self.assertIn('Tente outra palavra',answer['error'])
        with patch.object(biblioteca,'foto',return_value=('data:image/jpeg;base64,xx',(800,600),'Wikipédia: X')):self.assertEqual(self.show(tipo='icone3d',nome='qwertyuiop')['tipo'],'imagem')

    def test_saved_screens_come_back(self):
        with tempfile.TemporaryDirectory() as folder,patch.object(tela,'_arquivo',return_value=Path(folder)/'telas.json'):
            self.show(tipo='lista',titulo='Pauta',itens=['um']);self.assertTrue(tela.comando({'acao':'guardar','nome':'Reunião'})['ok']);tela.comando({'acao':'limpar'});self.assertTrue(tela.comando({'acao':'abrir','nome':'reuniao'})['ok']);self.assertIn('pauta',tela._itens)

    def test_only_public_fields_reach_the_page(self):
        item=self.show(tipo='lista',titulo='X',itens=['a']);self.assertFalse([key for key in tela.publico(item) if key.startswith('_')]);json.dumps(tela.publico(item))

    def test_content_never_becomes_markup(self):
        source=(ROOT/'core/spatial/palco/quadro.mjs').read_text(encoding='utf-8');used=[line for line in source.split('\n') if 'innerHTML' in line];self.assertEqual(len(used),1);self.assertIn('c.figura.corpo',used[0])


class Himself(unittest.TestCase):
    def test_size_words(self):
        self.assertLess(eu.fator('menor'),1);self.assertLess(eu.fator('muito menor'),eu.fator('menor'));self.assertGreater(eu.fator('maior'),1);self.assertEqual(eu.fator('60%'),.6);self.assertEqual(eu.fator('normal'),1.)
        with self.assertRaises(ValueError):eu.fator('azul')

    def test_pages_people_ask_for(self):
        for said,key in (('configurações','profile'),('configurações de voz','appearance'),('conexões','connections'),('chave da ia','ai'),('atualização','system'),('tema','account')):self.assertEqual(eu.pagina(said),key,said)

    def player(self):
        window=Mock();window._spectro_controller=None;window._eu_lugar=None;window._settings_hub=None;codes=[];window._stage_run.side_effect=codes.append;player=Mock();player._win=window;player.on_gui.side_effect=lambda run,seconds=5:run();return player,codes

    def test_moves_inside_the_panel(self):
        from core import estado_real
        seen=patch.object(estado_real,'esperar',return_value=(True,{'modo':'painel','janela':'tela cheia'}));seen.start();self.addCleanup(seen.stop);scene=patch.object(estado_real,'cena',return_value={'anchor':[0,0,1.]});scene.start();self.addCleanup(scene.stop)
        player,codes=self.player();self.assertTrue(eu.comando({'acao':'mover','valor':'canto superior esquerdo'},player)['ok']);place=json.loads(codes[-1][12:-1]);self.assertLess(place['x'],.3);self.assertLess(place['y'],.4);self.assertLess(place['s'],1)
        eu.comando({'acao':'tamanho','valor':'menor'},player);self.assertLess(json.loads(codes[-1][12:-1])['s'],.42);eu.comando({'acao':'tamanho','valor':'normal'},player);eu.comando({'acao':'mover','valor':'centro'},player);self.assertEqual(codes[-1],'palco.place(null)')

    def test_opening_settings_never_reports_failure_while_loading(self):
        player,_=self.player()
        with patch.object(eu.time,'monotonic',side_effect=[0,99]),patch('PyQt6.QtCore.QTimer.singleShot'):answer=eu.comando({'acao':'abrir','valor':'configurações'},player)
        self.assertTrue(answer['ok']);self.assertIn('Não repita',answer['nota'])


if __name__=='__main__':unittest.main()
