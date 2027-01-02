// A trilha da entrada: uma por vez, com volume macio. Quem manda no volume e o aplicativo.
const LACO={espera:24},MISTURA=1.6;
export class Som{
  constructor(){this.volume=0;this.agora=null;this.sobras=new Set();}
  // `v` de 0 a 1; zero e mudo. Muda na hora o que ja esta tocando.
  ajustar(v){this.volume=Math.max(0,Math.min(1,Number(v)||0));if(this.agora)this.nivel(this.agora,this.agora.ganho*this.volume,.3);}
  nivel(f,alvo,segundos=.6){cancelAnimationFrame(f.raf);const de=f.a.volume,t0=performance.now(),passo=()=>{const k=Math.min(1,(performance.now()-t0)/(segundos*1000||1));f.a.volume=Math.max(0,Math.min(1,de+(alvo-de)*k));if(k<1)f.raf=requestAnimationFrame(passo);else if(!alvo&&f.fim){f.a.pause();f.a.removeAttribute('src');this.sobras.delete(f);}};passo();}
  solta(nome,ganho){const a=new Audio(new URL('./som/'+nome+'.opus',import.meta.url).href);a.preload='auto';a.volume=0;return {a,nome,ganho,raf:0};}
  // Devolve quando o som comecou de verdade; sem saida de audio, a cena segue assim mesmo.
  async tocar(nome,{ganho=1,entrada=.05}={}){
    this.parar(.8);const f=this.agora=this.solta(nome,ganho);if(!this.volume&&!LACO[nome])return false;this.nivel(f,ganho*this.volume,entrada);
    if(LACO[nome])this.emendar(f);
    try{await Promise.race([f.a.play(),new Promise((_,nao)=>setTimeout(()=>nao(new Error('demorou')),450))]);return true;}catch{return false;}
  }
  // O fundo do login nao tem emenda: a volta seguinte entra por baixo da que termina.
  emendar(f){f.a.addEventListener('timeupdate',()=>{if(f.fim||f.trocou||this.agora!==f||f.a.currentTime<LACO[f.nome]-MISTURA)return;f.trocou=true;const n=this.agora=this.solta(f.nome,f.ganho);this.nivel(n,f.ganho*this.volume,MISTURA);this.emendar(n);n.a.play().catch(()=>{});this.morrer(f,MISTURA);});}
  morrer(f,segundos){f.fim=true;this.sobras.add(f);this.nivel(f,0,segundos);}
  parar(segundos=1.2){if(this.agora){this.morrer(this.agora,segundos);this.agora=null;}}
}
export const som=new Som();
