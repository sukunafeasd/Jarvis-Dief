// Regulador: mede os quadros de verdade e ajusta so o que nao aparece (resolucao
// interna, particulas, amostras). Nunca muda o tamanho da tela nem para a cena.
const N=(nome,scale,world,samples,bloom,count,density,skip)=>({nome,scale,world,samples,bloom,count,density,skip});
export const ESCADA=[
  N('leve',.55,.28,0,.28,5000,.30,true),N('leve',.68,.34,0,.34,8000,.45,true),
  N('media',.80,.40,0,.40,12000,.60,true),N('media',.92,.45,0,.46,16000,.75,true),
  N('alta',1,.50,0,.5,20000,.9,false),N('alta',1,.60,0,.5,26000,1,false),N('maxima',1,.75,4,.5,36000,1.2,false)];
export const FIXO=[1,3,5,6];
// Ponto de partida pelo nome da placa; a medicao corrige depois.
export function palpite(nome){
  const n=String(nome).toLowerCase();if(/swiftshader|basic render|llvmpipe|software|warp/.test(n))return 0;
  if(/rtx|radeon rx [5-9]\d{3}|arc.*[ab]\d{3}/.test(n))return 5;if(/gtx|quadro|radeon rx|radeon pro/.test(n))return 4;if(/iris|arc|vega|radeon|adreno|apple/.test(n))return 3;if(/hd graphics (2|3|4)\d{3}|hd graphics\s*\(/.test(n))return 1;return 2;
}
export class Ritmo{
  constructor(gl,{fixo=null,inicial=null,aplicar,avisar=()=>{}}){
    this.gl=gl;this.aplicar=aplicar;this.avisar=avisar;const info=gl.getExtension('WEBGL_debug_renderer_info');this.placa=String(info?gl.getParameter(info.UNMASKED_RENDERER_WEBGL):gl.getParameter(gl.RENDERER)||'');
    this.fixo=fixo!==null;this.i=this.fixo?FIXO[fixo]:Number.isFinite(inicial)&&inicial!==null?Math.max(0,Math.min(ESCADA.length-1,inicial)):palpite(this.placa);this.teto=ESCADA.length-1;
    this.timer=gl.getExtension('EXT_disjoint_timer_query_webgl2');this.queries=[];this.gpu=0;this.t=0;this.n=0;this.lentos=0;this.pior=0;this.folga=0;this.pausa=2.5;this.fps=0;this.subiu=-99;this.relogio=0;this.lento30=false;this.contagem=0;
  }
  get nivel(){return ESCADA[this.i];}
  fixar(level){this.fixo=level!==null;this.i=this.fixo?FIXO[Math.max(0,Math.min(3,Number(level)))]:palpite(this.placa);this.teto=ESCADA.length-1;this.pausa=2;this.lento30=false;this.aplicar(this.nivel);}
  // Tempo real da placa num quadro a cada vinte, sem esperar por ele.
  antes(){if(!this.timer||this.medindo||++this.contagem%20)return;const q=this.gl.createQuery();this.gl.beginQuery(this.timer.TIME_ELAPSED_EXT,q);this.medindo=q;}
  depois(){
    const gl=this.gl;if(this.medindo){gl.endQuery(this.timer.TIME_ELAPSED_EXT);this.queries.push(this.medindo);this.medindo=null;}
    for(const q of [...this.queries]){if(!gl.getQueryParameter(q,gl.QUERY_RESULT_AVAILABLE)){if(this.queries.length>4){gl.deleteQuery(q);this.queries.shift();}break;}
      if(!gl.getParameter(this.timer.GPU_DISJOINT_EXT)){const ms=gl.getQueryParameter(q,gl.QUERY_RESULT)/1e6;if(ms>0&&ms<400)this.gpu=this.gpu?this.gpu*.7+ms*.3:ms;}gl.deleteQuery(q);this.queries.shift();}
  }
  mudar(i,motivo){i=Math.max(0,Math.min(this.teto,i));if(i===this.i)return;this.i=i;this.pausa=1.6;this.gpu=0;this.aplicar(this.nivel);this.avisar(motivo);}
  // Um intervalo entre quadros; `calmo` marca o meio ritmo proposital.
  quadro(dt,calmo){
    this.relogio+=dt;if(calmo||dt>.25){this.t=this.n=this.lentos=0;this.pausa=Math.max(this.pausa,.8);return;}if(this.pausa>0){this.pausa-=dt;return;}
    this.t+=dt;this.n++;if(dt>.0245)this.lentos++;this.pior=Math.max(this.pior,dt);if(this.t<1.3)return;
    const fps=this.n/this.t,ruim=this.lentos/this.n;this.fps=fps;this.t=this.n=this.lentos=0;if(this.fixo)return;
    const alvo=this.lento30?27:48;
    if(fps<alvo&&ruim>.22){this.folga=0;this.mal=(this.mal||0)+1;if(this.mal>=2||fps<alvo*.6){this.mal=0;if(this.relogio-this.subiu<90)this.teto=Math.max(0,this.i-1);if(this.i>0)this.mudar(this.i-(fps<alvo*.55?2:1),'desceu');else if(!this.lento30&&fps<40){this.lento30=true;this.avisar('trinta');}}return;}
    this.mal=0;this.folga+=1.3;const sobra=this.gpu?this.gpu<6.2:this.relogio<40;if(this.i<this.teto&&!this.lento30&&this.folga>6.5&&sobra){this.folga=0;this.subiu=this.relogio;this.mudar(this.i+1,'subiu');}
  }
  resumo(){return {i:this.i,nivel:this.nivel.nome,fps:Math.round(this.fps*10)/10,gpu:Math.round(this.gpu*100)/100,placa:this.placa.slice(0,160),pior:Math.round(this.pior*1000),fixo:this.fixo,trinta:this.lento30};}
}
