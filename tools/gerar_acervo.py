"""Gera core/acervo.json: o acervo de figuras que o Jarvis usa na tela.

Uso: python tools/gerar_acervo.py <icons.json do @iconify-json/mdi> <icons.json do @iconify-json/game-icons>
Fontes: Material Design Icons (Apache 2.0) e Game-icons.net (CC BY 3.0, creditado em NOTICE.md).
"""
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
# Variacoes de um mesmo desenho (contorno, com sinal de mais, cadeado...) nao ajudam aqui.
VARIANTS=('outline','off','variant','box','circle','multiple','remove','plus','minus','check','alert','edit','cog','lock','key','search','cancel','clock','star','heart','eye','sync','refresh','settings','import','export','percent','badge','hexagon','octagon','marker','boxed','rounded','thin','thick')
GAMES='''lion tiger tiger-head monkey wolf-head wolf-howl fox fox-head bear-head bear-face polar-bear eagle-head gorilla dinosaur-rex dinosaur-egg camel camel-head deer deer-head goat sheep frog sperm-whale whale-tail octopus crab unicorn rat bat swan hummingbird flamingo ostrich parrot-head peacock croc-jaws gecko sea-turtle snail squid scorpion ant mosquito dragonfly caterpillar jellyfish starfish seahorse koala kangaroo panda sloth hippo rhinoceros-horn buffalo-head bull bull-horns ram squirrel hedgehog beaver raccoon-head badger mole otter walrus-head sea-lion angler-fish piranha stingray tropical-fish boar chicken rooster plucked-chicken
dragon-head double-dragon dragon-spiral sea-dragon hydra griffin-symbol pegasus minotaur cyclops medusa-head mermaid centaur phoenix cerberus kraken-tentacle spiked-dragon-head wyvern goblin-head orc-head troll ogre vampire-dracula werewolf mummy-head shambling-zombie ghost ghost-ally alien-skull alien-stare robot-golem android-mask devil-mask angel-wings fairy fairy-wand wizard-face wizard-staff witch-flight crystal-ball magic-hat magic-lamp djinn
ninja-head ninja-mask ninja-heroic-stance ninja-star samurai-helmet katana pirate-captain pirate-hat pirate-flag viking-helmet viking-head viking-shield viking-longhouse black-knight-helm mounted-knight spartan spartan-helmet gladius roman-shield centurion-helmet cowboy-boot western-hat native-american robin-hood-hat astronaut-helmet police-officer-head fireman detective cook farmer blacksmith jester-hat crown-of-thorns queen-crown throne-king jewel-crown imperial-crown
broadsword crossed-swords battle-axe warhammer trident crossbow bow-arrow high-shot longbow shield round-shield spears whip nunchaku boxing-glove boomerang cannon revolver desert-eagle ak47 grenade bomb dynamite missile-swarm tank battle-tank helicopter jet-fighter battleship submarine galleon sailboat spaceship ufo starfighter light-sabers ray-gun time-bomb
egyptian-pyramids egyptian-sphinx great-pyramid mayan-pyramid greek-temple greek-sphinx pagoda japan torii-gate windmill lighthouse volcano island palm-tree oasis mountains desert waterfall river hills campfire medieval-gate castle hut igloo barn church colombian-statue moai stonehenge louvre-pyramid eiffel tower-bridge big-wave treasure-map open-treasure-chest locked-chest chest gold-stack gold-bar coins two-coins crystal-growth big-diamond-ring diamond-ring cut-diamond gems emerald ruby
violin saxophone drum drum-kit harp lyre banjo accordion harmonica trumpet flute maracas grand-piano musical-notes microphone
rose lotus-flower sunflower tulip daisy vine-flower cherry lemon orange banana pineapple watermelon strawberry pear peach grapes tomato carrot potato corn garlic mushroom coconuts avocado bread croissant cheese-wedge hamburger hot-dog french-fries sushi-boats sushis noodles steak meat sausage bacon fried-eggs donut cupcake cake-slice ice-cream-cone chocolate-bar candy-canes honeypot milk-carton teapot coffee-cup wine-glass beer-stein martini champagne-cork
anatomy human-ear brain heart-organ lungs kidneys liver stomach skeleton skull-crossed-bones ribcage tooth footprint fist hand muscle-up biceps weight-lifting-up run body-height eye-target lips
sun moon eclipse galaxy comet-spark saturn planet-core ringed-planet solar-system meteor-impact black-hole-bolas tornado snowflake-1 rainbow-star fire flame lightning-storm wave-surfer
trophy-cup laurel-crown medal podium-winner soccer-ball soccer-kick basketball-ball tennis-racket baseball-bat golf-flag skateboard surf-board skis ice-skate dart chess-king chess-queen chess-knight chess-rook chess-bishop chess-pawn dice-six-faces-six rolling-dices poker-hand card-ace-spades joystick game-console jigsaw-piece yo-yo kite teddy-bear
anvil saw claw-hammer screwdriver spanner gears cogsplosion compass hourglass telescope microscope-lens candle-light lantern-flame feather quill scroll-unfurled book-cover spell-book open-book mail-shirt key anchor ship-wheel barrel shovel pickaxe wheelbarrow ladder rope-coil handcuffs prisoner jail police-badge scales gavel balance flying-flag brazil brazil-flag soccer-field samba chainsaw katana sherlock-holmes'''.split()


def main(mdi,games):
    out={}
    source=json.loads(Path(mdi).read_text(encoding='utf-8'));icons=source['icons'];names=set(icons)
    for name,icon in icons.items():
        parts=name.split('-')
        if icon.get('hidden') or any('-'.join(parts[:i]) in names and '-'.join(parts[i:]) and all(p in VARIANTS or p.isdigit() for p in parts[i:]) for i in range(1,len(parts))):continue
        if name.startswith(('format-','file-','folder-','table-','border-','page-layout','alpha-','numeric-','roman-numeral','dots-','arrow-','chevron-','menu-','sort-','select-','database-','view-','application-','set-','vector-','transfer-','order-','gesture-','sticker-','checkbox-','battery-','signal-','network-strength','wifi-strength','gate-')) :continue
        out[name]=icon['body'].replace('<path fill="currentColor" d="','').replace('"/>','|').rstrip('|') if icon['body'].count('<')==1 else icon['body']
    aliases={name:item['parent'] for name,item in source.get('aliases',{}).items() if item['parent'] in out and name not in out}
    extra=json.loads(Path(games).read_text(encoding='utf-8'));taken={}
    for name in dict.fromkeys(GAMES):
        icon=extra['icons'].get(name)
        if icon and icon['body'].count('<path')==1:taken[name]=icon['body'].split(' d="')[1].split('"')[0]
        elif icon:print('fora (composto):',name)
    data={'fonte':{'mdi':source['info']['version'] if 'version' in source.get('info',{}) else '','jogos':'game-icons.net CC BY 3.0'},'traco':out,'jogo':taken,'outros_nomes':aliases}
    path=ROOT/'core/acervo.json';path.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')),encoding='utf-8');print(len(out),'figuras,',len(taken),'de jogos,',len(aliases),'apelidos,',path.stat().st_size//1024,'KB')
    print('sem figura de jogo:',' '.join(n for n in GAMES if n not in extra['icons']))


if __name__=='__main__':main(*sys.argv[1:3])
