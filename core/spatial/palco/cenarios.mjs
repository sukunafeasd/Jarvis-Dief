// O que compoe o mundo de cada tema. Os nomes de cena sao os mesmos do Painel.
// ceu: pesos do shader; piso: tipo; ar: particulas; obra: estruturas instanciadas.
export const CENARIOS={
  santuario:{ceu:{nebula:.42,stars:.5,fog:.55,horizon:.55},piso:'aneis',ar:{tipo:'poeira',n:900,move:'deriva',cor:0},obra:{geo:'pilar',n:26,plano:'salao',cor:0,brilho:.8}},
  plain:{ceu:{nebula:.22,stars:.25,fog:.3,horizon:.3},piso:'aneis',ar:{tipo:'poeira',n:500,move:'deriva',cor:0}},
  circuit:{ceu:{nebula:.4,circuit:1,horizon:.5,fog:.3},piso:'circuito',ar:{tipo:'quadrado',n:700,move:'sobe',cor:1},obra:{geo:'pilar',n:20,plano:'salao',cor:1,brilho:.9}},
  rain:{ceu:{nebula:.16,horizon:.5,fog:.3},piso:'malha',ar:{tipo:'glifo',n:5200,move:'colunas',cor:0}},
  aurora:{ceu:{nebula:.2,stars:1,aurora:1,ridge:.8,horizon:.4},piso:'agua',ar:{tipo:'poeira',n:700,move:'deriva',cor:2}},
  snowfall:{ceu:{nebula:.06,stars:.9,ridge:.7,disc:1,discX:.42,discY:.2,discSize:.05,horizon:.12},piso:'neve',ar:{tipo:'neve',n:2600,move:'cai',cor:3},obra:{geo:'pinheiro',n:44,plano:'mata',cor:2,brilho:.7}},
  crystal:{ceu:{nebula:.6,stars:.35,rays:.18,horizon:.6,fog:.4},piso:'agua',ar:{tipo:'caco',n:900,move:'sobe',cor:0},obra:{geo:'cristal',n:46,plano:'margens',cor:0,brilho:1}},
  city:{ceu:{nebula:.55,fog:.85,horizon:1},piso:'rua',ar:{tipo:'chuva',n:2600,move:'chuva',cor:3},obra:{geo:'predio',n:120,plano:'cidade',cor:0,brilho:1}},
  orbit:{ceu:{nebula:.55,stars:1.2,disc:3,discX:.62,discY:-.36,discSize:.56},piso:'',ar:{tipo:'poeira',n:900,move:'orbita',cor:1},obra:{geo:'rocha',n:70,plano:'cinturao',cor:0,brilho:.4}},
  abyss:{ceu:{nebula:.3,rays:1,ridge:.5,fog:.7},piso:'agua',ar:{tipo:'bolha',n:900,move:'sobe',cor:0},obra:{geo:'medusa',n:14,plano:'flutua',cor:1,brilho:1}},
  forge:{ceu:{nebula:.5,plates:1,horizon:1.3,fog:.5},piso:'lava',ar:{tipo:'brasa',n:2200,move:'sobe',cor:2},obra:{geo:'pilar',n:18,plano:'salao',cor:2,brilho:1.1}},
  ice:{ceu:{nebula:.35,ridge:.9,rays:.25,horizon:.7,fog:.7,aurora:.35},piso:'agua',ar:{tipo:'neve',n:1300,move:'cai',cor:1},obra:{geo:'cristal',n:52,plano:'margens',cor:1,brilho:.8}},
  petals:{ceu:{nebula:.45,stars:.6,ridge:.55,disc:1,discX:.40,discY:.17,discSize:.10,horizon:.6},piso:'agua',ar:{tipo:'petala',n:1500,move:'cai',cor:0}},
  zen:{ceu:{nebula:.25,ridge:1,fog:.95,horizon:.55,disc:1,discX:-.38,discY:.2,discSize:.055},piso:'agua',ar:{tipo:'vagalume',n:420,move:'deriva',cor:1},obra:{geo:'bambu',n:60,plano:'margens',cor:0,brilho:.5}},
  marble:{ceu:{veins:1,fog:.2,horizon:.25},piso:'marmore',ar:{tipo:'poeira',n:800,move:'deriva',cor:1},obra:{geo:'coluna',n:22,plano:'salao',cor:0,brilho:.7}},
  holo:{ceu:{liquid:.85,light:1,fog:.4},piso:'aneis',ar:{tipo:'caco',n:500,move:'sobe',cor:1},obra:{geo:'placa',n:26,plano:'flutua',cor:0,brilho:.6}},
  synth:{ceu:{nebula:.35,stars:.7,disc:2,discX:0,discY:.05,discSize:.21,horizon:.9,ridge:.35},piso:'malha',ar:{tipo:'estrela',n:500,move:'deriva',cor:2},obra:{geo:'piramide',n:34,plano:'horizonte',cor:0,brilho:1}},
  gears:{ceu:{nebula:.3,plates:.7,fog:.75,horizon:.7},piso:'placas',ar:{tipo:'vapor',n:360,move:'sobe',cor:2},obra:{geo:'engrenagem',n:26,plano:'parede',cor:0,brilho:.7}},
  blocks:{ceu:{nebula:.5,stars:.6,horizon:.7},piso:'malha',ar:{tipo:'quadrado',n:700,move:'sobe',cor:3},obra:{geo:'cubo',n:54,plano:'flutua',cor:3,brilho:1}},
  haunted:{ceu:{nebula:.75,fog:.9,disc:1,discX:-.40,discY:.19,discSize:.075,ridge:.7,horizon:.6},piso:'neve',ar:{tipo:'morcego',n:90,move:'voo',cor:4},obra:{geo:'torre',n:40,plano:'horizonte',cor:0,brilho:.8}},
  stars:{ceu:{nebula:.5,stars:1.4,constel:1,horizon:.25},piso:'aneis',ar:{tipo:'estrela',n:900,move:'orbita',cor:0},obra:{geo:'coluna',n:18,plano:'salao',cor:0,brilho:.6}},
  radar:{ceu:{contour:1,nebula:.18,fog:.35,horizon:.4},piso:'radar',ar:{tipo:'poeira',n:500,move:'deriva',cor:1},obra:{geo:'antena',n:20,plano:'horizonte',cor:0,brilho:.7}},
  liquid:{ceu:{liquid:1,fog:.2},piso:'agua',ar:{tipo:'bolha',n:600,move:'sobe',cor:1},obra:{geo:'gota',n:22,plano:'flutua',cor:1,brilho:1}},
};
export const cenario=nome=>CENARIOS[nome]||CENARIOS.santuario;
