// Temas do Painel no palco: dados, variaveis de CSS e cores para os shaders.
import * as THREE from 'three';
import {TEMAS} from './dados.mjs';
export const FONTES={tech:"'Chakra Petch'",mono:"'Share Tech Mono'",serif:"'Cinzel'",fun:"'Fredoka'",retro:"'Audiowide'",festive:"'Mountains of Christmas'",gothic:"'Grenze Gotisch'",round:"'Quicksand'"};
const lista=TEMAS;
export const temaPorId=id=>lista.find(t=>t.id===id)||lista.find(t=>t.id===String(id||'').replace(/^theme_/,''))||lista[0];
export const todos=()=>lista;
export function aplicarCss(tema,raiz=document.documentElement){
  for(const [k,v] of Object.entries(tema.colors))raiz.style.setProperty('--'+k,v);
  raiz.style.setProperty('--display',FONTES[tema.font]+",'Exo 2','Segoe UI',sans-serif");raiz.style.colorScheme=tema.tone;
  Object.assign(raiz.dataset,{tema:tema.id,forma:tema.form,tom:tema.tone,rgb:tema.rgb?'on':'off'});
}
// O holograma precisa de luz propria: clareia o que o tema tem de escuro demais.
export function coresHolograma(tema){
  const c=k=>new THREE.Color(tema.colors[k]),lift=(x,min)=>{const h={};x.getHSL(h);return x.setHSL(h.h,Math.min(1,h.s*1.06),Math.max(min,Math.min(.72,h.l)));};
  return {a:lift(c('accent'),.52),b:lift(c('accent2'),.46),c:lift(c('warm'),.54)};
}
