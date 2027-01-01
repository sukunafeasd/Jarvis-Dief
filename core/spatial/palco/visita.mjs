// O mascote da conta visita o Jarvis: a arte 3D do proprio Painel, sobre um projetor.
// So existe enquanto esta na tela; a cena dele e fechada quando ele vai embora.
import {clamp} from './ruido.mjs';
const el=(tag,classe,texto)=>{const n=document.createElement(tag);if(classe)n.className=classe;if(texto!==undefined)n.textContent=texto;return n;};
const DESCANSO=['stretch','inspect','think','giggle','dance','special','wave','yawn'],SEGUNDOS={wave:3.2,dance:5.2,cheer:3.4,special:4.2,think:4,sleep:9,sit:7,talk:3.5};
let arte=null;const carregar=()=>arte??=Promise.all([import('./mascote/stage.js'),import('./mascote/paletas.js')]);

export function visita(corpo,item,palco){
  const m=item.mascote||{},tela=el('canvas','bicho'),luz=el('div','feixe'),base=el('div','base'),nome=el('strong','nome',m.nome||'');corpo.append(luz,base,tela,nome);
  let cena=null,fim=false,proximo=performance.now()+(SEGUNDOS[m.gesto]||3.2)*1000,parado=false,economia=null;
  carregar().then(([{MascotStage,available,setEconomy},{PALETTES}])=>{
    if(fim||!available()){corpo.dataset.sem='sim';return;}
    economia=setEconomy;cena=new MascotStage(tela,{form:m.forma||'original',loadout:m.loadout||{},palettes:PALETTES,action:m.gesto||'wave',headroom:.22,reduced:palco.state?.motion==='reduced',onReady:()=>{corpo.dataset.pronto='sim';},onFail:()=>{corpo.dataset.sem='sim';}});
  }).catch(()=>{corpo.dataset.sem='sim';});
  return {
    // Acorda de vez em quando, olha quando o Jarvis escuta e fica quieto enquanto ele fala.
    tique(){
      if(!cena||fim)return;economia?.((palco.state?.quality??2)<1);const agora=performance.now(),fase=palco.state?.phase;if(agora<proximo)return;
      if(!parado){cena.set({action:'idle'});parado=true;proximo=agora+(fase==='speaking'?9000:5200)+Math.random()*5200;return;}
      const gesto=fase==='thinking'||fase==='processing'?'think':fase==='speaking'?'idle':DESCANSO[Math.floor(Math.random()*DESCANSO.length)];cena.set({action:gesto});parado=false;proximo=agora+(SEGUNDOS[gesto]||3.6)*1000;
    },
    gesto(action){if(cena){cena.set({action});parado=false;proximo=performance.now()+(SEGUNDOS[action]||3.6)*1000;}},
    fim(){fim=true;cena?.dispose();cena=null;},
  };
}
