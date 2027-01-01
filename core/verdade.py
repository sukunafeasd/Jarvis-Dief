"""Trava da verdade: ninguem ouve "pronto" sem que algo tenha sido feito.

Quando a pessoa da uma ordem, a primeira frase da resposta espera um instante. Se ela
afirma que algo foi feito e nenhuma ferramenta deu certo neste pedido, a frase nao sai:
o modelo recebe a conferencia e precisa agir, ou dizer a verdade.
"""
import json
import re
from core.poder import plain

ORDEM=re.compile(r'\b(?:abr[ae]|abrir|fech[ae]|fechar|volt[ae]|voltar|apag[ae]|apagar|exclu[ai]|excluir|delet[ae]|cri[ae]|criar|mand[ae]|mandar|envi[ae]|enviar|respond[ae]|responder|coloc[ae]|colocar|bot[ae]|poe|ponha|tir[ae]|tirar|mov[ae]|mover|mud[ae]|mudar|troc[ae]|trocar|limp[ae]|limpar|instal[ae]|instalar|desinstal[ae]|lig[ae]|ligar|deslig[ae]|desligar|ativ[ae]|ativar|desativ[ae]|aument[ae]|diminu[ai]|entr[ae]|entrar|sai[ar]?|marc[ae]|marcar|clic[ae]|clicar|escrev[ae]|escrever|digit[ae]|toc[ae]|tocar|paus[ae]|salv[ae]|salvar|guard[ae]|organiz[ae]|encerr[ae]|mat[ae]|minimiz[ae]|maximiz[ae]|fica|fique|vai pr|arquiv[ae]|agend[ae]|lembr[ae]|cancel[ae]|renome[ie]|copi[ae]|baix[ae]|atualiz[ae]|reinici[ae]|mostr[ae]|desenh[ae]|faz|faca|some|suma|circul[ae]|rol[ae]|deix[ae]|para|pare|conect[ae]|avis[ae]|ach[ae]|procur[ae]|esvazi[ae]|sent[ae]|encost[ae]|faxina|varredura|aument\w+|diminu\w+|apont[ae]|arrast[ae]|solt[ae]|vai pro|vai pra)\b')
# Pedidos que se cumprem falando: nao ha ferramenta para cobrar.
FALANDO=re.compile(r'\b(?:assunto|me (?:conta|explica|ensina|diz|fala)|explic\w+|ensin\w+|traduz\w*|resum\w+|imagin\w+|inventa\w*|sugere|sugira|como (?:eu|se|que|faz|faco|fazer)|por ?que|o que (?:e|significa|voce acha)|fal[ae] (?:mais|menos|devagar|rapido|baixo|alto|serio|de|em|sobre)|para de (?:falar|rir|brincar)|(?:escrev[ae]|cri[ae]|faz|faca|mand[ae]|bol[ae]|mont[ae]) (?:ai )?(?:um|uma|uns|umas|outr[oa]) (?:\w+ )?(?:poema|piada|historia|frase|texto|nome|musica|letra|rima|legenda|roteiro|receita|ideia|resposta|exemplo|charada|beijo|abraco|plano|treino|dieta|lista de ideias))\b')
EXPLICA=re.compile(r'\b(?:me (?:explica|ensina)|explic\w+|ensin\w+|como (?:eu|se|que|faz|faco|fazer)|por ?que)\b')
NO_PC=re.compile(r'\b(?:na tela|no computador|no pc|arquivo|pasta|documento|word|bloco de notas|e ?mail|zap|whats\w*)\b')
FEITO=re.compile(r'^(?:(?:claro|certo|ok|beleza|perfeito|entendido|opa|dief|senhor) )*(?:pronto|prontinho|feito|tudo certo|ja (?:esta|ta|estou|to|fiz|foi|voltei|abri|fechei|coloquei|mandei|limpei|apaguei|criei|tirei|mudei|enviei)|tocando\b|(?:eu )?(?:abri|fechei|apaguei|exclui|criei|mandei|enviei|respondi|coloquei|pus|botei|tirei|movi|mudei|troquei|limpei|instalei|desinstalei|voltei|deixei|ativei|desativei|liguei|desliguei|salvei|guardei|organizei|encerrei|marquei|cliquei|escrevi|digitei|arquivei|agendei|cancelei|renomeei|copiei|baixei|atualizei|reiniciei|minimizei|maximizei|aumentei|diminui|circulei|rolei|conectei|avisei|esvaziei|sentei|encostei|apontei|arrastei|soltei|removi|fiz|marquei|desenhei|mostrei)\b|(?:estou|to|voce esta|agora estou) (?:de volta|no modo|em modo|normal)|de volta ao)\b|\b(?:foi|foram|esta|estao|ficou|ficaram) (?:(?:tudo|agora|ja) )?(?:abert|fechad|apagad|excluid|criad|enviad|respondid|colocad|limp|instalad|ativad|desativad|ligad|desligad|salv|organizad|movid|mudad|trocad|arquivad|esvaziad|circulad|marcad|conectad|removid|copiad|renomead|atualizad|encostad|agendad|de volta|no modo normal|normal|na (?:sua |minha )?tela|na lixeira|pront)|^aqui (?:esta|estao|ta|tao)\b|^(?:\w+ ){0,3}(?:enviad|respondid|apagad|excluid|criad|fechad|abert|instalad|limp|concluid|salv|arquivad|organizad|esvaziad|circulad|marcad|conectad|removid|copiad|renomead|atualizad|encostad|agendad|movid)[oa]s?\b')
NEGA=re.compile(r'\b(?:nao|nenhum|sem|falh|erro|ainda|preciso|posso|quer que|vou|estou (?:abrindo|fechando|fazendo|limpando|vendo|procurando))\b')
# Perguntas cuja resposta so existe na ferramenta: conteudo de mensagem, conta, mascote, computador.
CONSULTA=re.compile(r'^(?:(?:jarvis|e|ai|agora|entao) )*(?:le|leia|ler)\b|\b(?:me le|le (?:a|o|as|os|essa|esse|pra mim|tudo)|(?:tem|chegou|ve|verifica|checa|confere|olha|quais|quantas|quantos)\b.{0,30}\b(?:mensage\w+|e ?mails?|zap|whats\w*|gmail|avisos?|notificac\w+)|(?:meu|minha) mascote|minhas moedas|quantas moedas|meu nivel|quem (?:ta|esta) online|o que (?:ta|esta) ocupando|minha placa|quanto espaco|(?:tem|peguei|estou com|to com) (?:algum )?virus|versao (?:nova |mais nova )?do exe|quanto custa o tema|(?:ja|ainda) (?:ta|esta|voltou) (?:no |em |pro |ao )?(?:modo )?(?:normal|astral|painel))\b')
# Agenda, dinheiro, redes, pedidos, jogo, casa e musica: numero dito de cabeca e mentira.
VIVO=re.compile(r'\b(?:(?:o que|que) (?:eu )?(?:tenho|tem) (?:pra |para |de )?(?:hoje|amanha|depois|(?:n?[ao] )?(?:segunda|terca|quarta|quinta|sexta|sabado|domingo|semana))|(?:tenho|tem) (?:algum |alguma )?(?:compromisso|reuniao|horario)|minha agenda|(?:quanto (?:ta|esta|vale|custa|deu)|cotacao|preco) (?:d?[oa] )?(?:dolar|euro|bitcoin|btc|ethereum|libra)|quanto (?:eu )?(?:ja )?gastei|(?:cade|quando chega|chegou|onde (?:ta|esta)) (?:o )?meu pedido|(?:novo|novidade\w*|mensage\w+|notificac\w+) .{0,16}(?:insta\w*|face\w*|messenger|linkedin|twitter|discord|telegram|redes?)|quanto (?:foi|ta|esta|ficou) o jogo|placar|tabela do|(?:tem|qual|alguma) .{0,12}(?:luz|lampada) (?:acesa|ligada)|que musica (?:e|ta|esta)|respostas? (?:esta\w* |ta\w* )?(?:muito |bem )?(?:long|curt|comprid)\w*|(?:voce|vc) (?:ta |esta )?fala\w* (?:muito|demais|rapido|devagar|pouco))\b')
PROXIMA=re.compile(r'^(?:(?:ok|ta|vai|agora|e|le) )*(?:a )?(?:proxim[ao]|segunda|terceira|outra|seguinte|continua)(?: (?:mensagem|agora|ai|vai))*$')
SEM_SABER=re.compile(r'\b(?:nao (?:consegui|consigo|sei|tenho|achei|encontrei|vejo|da para|li|esta ligad|estou conectad)|vou (?:ver|ler|abrir|checar|conferir|consultar)|deixa eu|um (?:instante|segundo|momento)|preciso)\b')
FIM=re.compile(r'[.!?…]\s|[.!?…]$|\n')


class Trava:
    """Um turno por vez. Nao decide nada alem de: esta frase pode sair?"""
    LIMITE=150

    def __init__(self):self.novo('')

    def novo(self,text):self.pedido=str(text or '');said=plain(text);self.ordem=bool(ORDEM.search(said)) and not (EXPLICA.search(said) or FALANDO.search(said) and not NO_PC.search(said));self.consulta=self._consulta(plain(text));self.certas=[];self.falhas=[];self.andando=[];self.texto='';self.solta=not (self.ordem or self.consulta);self.vezes=0

    @staticmethod
    def _consulta(said):
        if CONSULTA.search(said) or VIVO.search(said):return True
        # 'proxima' so e pedido de leitura quando ha uma fila aberta.
        import sys
        queue=getattr(sys.modules.get('core.mensagens'),'_estado',{}).get('fila');return bool(queue and PROXIMA.match(said))

    def ferramenta(self,name,result):
        """Resultado de uma ferramenta deste pedido."""
        value=result
        if isinstance(value,str):
            try:value=json.loads(value)
            except ValueError:pass
        if isinstance(value,dict) and (value.get('em_andamento') or value.get('precisa_confirmar')):self.andando.append(str(name));self.texto='';return
        bad=isinstance(value,dict) and (value.get('ok') is False or value.get('error')) or isinstance(value,str) and bool(re.match(r'(?:erro|error|n[aã]o consegui|n[aã]o foi|falha)',value,re.I))
        (self.falhas if bad else self.certas).append((str(name),value));self.texto='';self.solta=bool(self.certas) or not (self.ordem or self.consulta)

    def segurando(self):return not self.solta and self.vezes<2

    def ouvir(self,text,final=False):
        """'esperar', 'soltar' ou 'corrigir' para o que ele esta comecando a dizer."""
        if not self.segurando():return 'soltar'
        self.texto+=str(text or '')
        if not final and not FIM.search(self.texto) and len(self.texto)<self.LIMITE:return 'esperar'
        first=plain(FIM.split(self.texto+' ')[0]);rest=plain(self.texto)
        if FEITO.search(first) and not NEGA.search(first) or FEITO.search(rest) and not NEGA.search(rest):self.vezes+=1;self.texto='';return 'corrigir'
        # Consulta sem ferramenta: pergunta e 'nao sei' podem; afirmacao seria inventada.
        if self.consulta and not self.falhas and not SEM_SABER.search(rest) and not self.texto.strip().endswith('?'):self.vezes+=1;self.texto='';return 'corrigir'
        self.solta=True;return 'soltar'

    def afirma(self,text):
        """O que ele disse antes de agir ja dava por feito?"""
        said=plain(text);return bool(FEITO.search(said)) and not NEGA.search(said)

    def honesta(self):
        """Insistiu em afirmar sem fazer: o aplicativo fala por ele."""
        if self.andando and not self.falhas:return 'Ainda estou fazendo. Eu aviso quando terminar.'
        reason=next((str(value.get('error')) for _,value in reversed(self.falhas) if isinstance(value,dict) and value.get('error')),'')
        return 'Não consegui fazer isso.'+(' '+reason.partition(' Diga ')[0][:160] if reason else ' Pode pedir de novo com outras palavras?')

    def correcao(self):
        if self.andando and not self.falhas:return f'[CONFERÊNCIA] {self.andando[-1]} ainda está em andamento ou esperando um sim. Não diga que terminou: diga em uma frase como está.'
        if self.consulta and not self.falhas:return f'[CONFERÊNCIA] Você ia responder sem consultar. Isso só existe na ferramenta: o pedido foi {json.dumps(self.pedido[:500],ensure_ascii=False)}. Chame agora (mensagens, painel ou exame) e responda só com o que vier. Nunca invente o texto de uma mensagem.'
        why='Uma ferramenta falhou: '+'; '.join(f'{name}: {str((value or {}).get("error") if isinstance(value,dict) else value)[:200]}' for name,value in self.falhas[-2:]) if self.falhas else 'Nenhuma ferramenta rodou neste pedido.'
        return f'[CONFERÊNCIA] Você ia dizer que fez, mas não fez. {why} O pedido foi: {json.dumps(self.pedido[:500],ensure_ascii=False)}. Chame a ferramenta certa agora e confira o resultado. Se não der para fazer, diga a verdade em uma frase: o que não foi feito e por quê.'
