// Palco do Jarvis: junta mundo, holograma e luz, e atende os comandos do aplicativo.
import * as THREE from 'three';
import './seguro.mjs';
import {animo} from './vida.mjs';
import {World} from './mundo.mjs';
import {Hologram} from './nucleo.mjs';
import {Light} from './luz.mjs';
import {temaPorId,aplicarCss,coresHolograma} from './temas.mjs';
import {clamp,damp,ease} from './ruido.mjs';
import {Manifestations} from './icones.mjs';
import {Topics} from './assuntos.mjs';
import {Entry,avisar} from './entrada.mjs';
import {Ritmo} from './ritmo.mjs';
import {Quadro} from './quadro.mjs';
import {Fixos} from './fixos.mjs';
import {Dia} from './dia.mjs';
import {Preludio} from './preludio.mjs';
import {presentes,varrer} from './presentes.mjs';

const query=new URLSearchParams(location.search),so=query.get('so'),only=so==='nucleo'||so==='tela',manual=query.get('manual')==='1';
const host=document.getElementById('palco');if(only)document.body.classList.add('limpo');
const state={visible:true,motion:matchMedia('(prefers-reduced-motion: reduce)').matches?'reduced':'full',phase:'idle',level:0,resting:false,staging:query.get('staged')==='1',alert:0};
const tint=(k,...c)=>({k,tint:c.map(x=>new THREE.Color(x))});
// Cor como linguagem: cada modo e estado puxa o conjunto para o seu tom.
const MOODS={forja:tint(.82,'#ff9a3d','#ff5a36','#ffd76a'),escudo:tint(.86,'#ff4652','#ff7a3c','#ffd9b0'),galaxia:tint(.6,'#9aa4ff','#c07bff','#8ff0ff'),astral:tint(.7,'#66f0ff','#9a6bff','#eafcff'),cerebro:tint(.45,'#ff8fc4','#8a7bff','#ffd0f0'),erro:tint(.9,'#ff3b46','#ff2a6a','#ffd0a8'),aviso:tint(.7,'#ffb43a','#ff8a3a','#fff0c0')};
let renderer,world,holo,light,ritmo,previous=0,raf=0,frames=0,disposed=false,vivo=false,turno=0;const marcas={inicio:performance.now()};
const camera=new THREE.PerspectiveCamera(36,1,.1,90),scene=new THREE.Scene();
const rig={x:0,y:.12,z:only?6.7:8.6,fov:36,px:0,py:0,tx:0,ty:0,coreX:0,coreY:0,scale:1,targetX:0,targetY:0,targetScale:1,dolly:0,reveal:1,shock:2,flash:0,worldGain:1};
export const palco={state,rig,camera,scene,get holo(){return holo;},get world(){return world;},get light(){return light;},hooks:[],pulse(strength=1){holo.pulse(0,-1.2,.6);if(world)world.beat=0;rig.shock=0;rig.flash=.05*strength;}};

const quadroLivre=()=>new Promise(done=>manual?done():setTimeout(done,0));
// Compila sem travar: a placa prepara os programas em paralelo e a pagina segue viva.
async function preparar(...objetos){
  const temporaria=new THREE.Scene(),pais=objetos.map(o=>[o,o.parent]);for(const o of objetos)temporaria.add(o);const lista=renderer.compile(temporaria,camera);for(const [o,pai] of pais){temporaria.remove(o);pai?.add(o);}
  if(manual)return;const props=renderer.properties,limite=performance.now()+20000;
  while(performance.now()<limite){let falta=0;for(const m of lista){const p=props.get(m).currentProgram;if(p&&!p.isReady())falta++;}if(!falta)return;await new Promise(r=>setTimeout(r,12));}
}
palco.preparar=preparar;
async function start(){
  const inicial=query.has('ritmo')?Number(query.get('ritmo')):null,fixo=query.has('q')?clamp(Number(query.get('q')),0,3):manual?2:null;
  renderer=new THREE.WebGLRenderer({alpha:true,antialias:false,depth:false,stencil:false,powerPreference:'high-performance',premultipliedAlpha:true,preserveDrawingBuffer:manual});
  renderer.outputColorSpace=THREE.LinearSRGBColorSpace;renderer.info.autoReset=false;renderer.debug.checkShaderErrors=manual;host.prepend(renderer.domElement);
  ritmo=palco.ritmo=new Ritmo(renderer.getContext(),{fixo,inicial,aplicar:aplicarNivel,avisar:motivo=>contar(motivo)});
  renderer.domElement.addEventListener('webglcontextlost',perdeu);renderer.domElement.addEventListener('webglcontextrestored',voltou);
  const fontes=Promise.all(["600 20px 'Share Tech Mono'","600 20px 'Chakra Petch'"].map(f=>document.fonts.load(f).catch(()=>{})));await Promise.race([fontes,new Promise(r=>setTimeout(r,250))]);
  const n=Number(query.get('n'))||(so==='tela'?64:only?12000:ritmo.fixo?ritmo.nivel.count:26000);holo=new Hologram({count:n,quality:ritmo.i>1?1:.5});scene.add(holo.root);marcas.nucleo=performance.now();await quadroLivre();
  if(only)holo.base.root.visible=false;else scene.add(holo.base.root);if(so==='tela'){holo.root.visible=false;state.visible=false;rig.z=8.6;}
  palco.presentes=presentes(palco);palco.varrer=varrer(palco);light=new Light(renderer);if(!only){world=new World(layer=>preparar(layer.sky,layer.root));world.density=ritmo.nivel.density;palco.icons=new Manifestations(palco,host);palco.topics=new Topics(palco.icons);palco.entry=new Entry(palco,host);palco.preludio=new Preludio(palco,host);}if(so!=='nucleo'){palco.quadro=new Quadro(palco,host,{solto:so==='tela'});palco.fixos=new Fixos(palco,host,{solto:so==='tela'});if(so!=='tela')palco.dia=new Dia(palco,host);palco.preparar=preparar;}
  if(state.staging){holo.assembly=holo.assemblyTarget=0;rig.reveal=0;}
  const temaInicial=temaPorId(query.get('tema')||'matrix');vestir(temaInicial,true);resize();
  // Daqui em diante os comandos do aplicativo ja valem; a imagem chega em seguida.
  document.body.dataset.ready='true';marcas.pronto=performance.now();dispatchEvent(new Event('palco-pronto'));if(so!=='nucleo')avisar('pronto');
  await acender();
  if(world){const mundo=world.set(palco.theme,{instant:manual});if(manual)await mundo;else mundo.then(()=>{marcas.mundo=performance.now();world.dawn();if(document.body.dataset.preludio)world.wipe=.999;contar('aberto');aquecer();});}
  if(manual)frame(performance.now(),true);
}
// Programas do holograma e da luz; so depois deles a cena aparece.
async function acender(){
  const plano=new THREE.PlaneGeometry(2,2),luzes=new THREE.Group();for(const m of light.materials())luzes.add(new THREE.Mesh(plano,m));const corpos=holo.bodies.root;corpos.removeFromParent();
  await preparar(holo.root,...(only?[]:[holo.base.root]),luzes);holo.body.add(corpos);plano.dispose();if(disposed)return;vivo=true;marcas.vivo=performance.now();previous=0;frame(performance.now(),true);document.body.dataset.vivo='sim';if(!manual&&!raf)loop();
}
// Com a cena no ar, prepara devagar o que ainda vai ser usado: o primeiro icone ou
// a primeira troca de forma nao pode engasgar.
async function aquecer(){
  if(only||manual)return;await new Promise(r=>setTimeout(r,1500));if(disposed||!vivo)return;const grupo=palco.icons.amostra();await preparar(grupo);palco.icons.descartar(grupo);await new Promise(r=>setTimeout(r,400));await palco.dia?.preparar();if(disposed||!vivo)return;await preparar(holo.bodies.root);await palco.espetaculo?.preparar();await new Promise(r=>setTimeout(r,400));await palco.forja?.aquecer();marcas.aquecido=performance.now();contar('aquecido');
}
function contar(motivo){if(!only&&ritmo)avisar('ritmo',JSON.stringify({motivo,...ritmo.resumo(),marcas:Object.fromEntries(Object.entries(marcas).map(([k,v])=>[k,Math.round(v)])),tela:[innerWidth,innerHeight,devicePixelRatio],quedas}));}
// A placa reiniciou: a pagina fica, a semente de luz volta e a cena e refeita.
let quedas=0;
function perdeu(event){event.preventDefault();quedas++;vivo=false;cancelAnimationFrame(raf);raf=0;delete document.body.dataset.vivo;document.body.dataset.perdido=String(Date.now());if(quedas>1&&ritmo){ritmo.teto=Math.max(0,ritmo.i-1);ritmo.i=Math.max(0,ritmo.i-2);}contar('placa');}
async function voltou(){delete document.body.dataset.perdido;ritmo.queries=[];ritmo.medindo=null;ritmo.timer=renderer.getContext().getExtension('EXT_disjoint_timer_query_webgl2');light.key='';light.probe();resize();await acender();if(world?.layers.length)await preparar(...world.layers.flatMap(l=>[l.sky,l.root]));contar('voltou');}
function vestir(theme,instant){
  palco.theme=theme;aplicarCss(theme);const c=coresHolograma(theme);palco.tint=c;if(instant||state.motion==='reduced'||!palco.now){palco.now={a:c.a.clone(),b:c.b.clone(),c:c.c.clone()};holo.palette(c.a,c.b,c.c);}else{holo.pulse(0,0,0);rig.shock=0;}
  light.final.uniforms.uInk.value.set(theme.colors.text);
}
export function setTheme(id,{instant=false}={}){
  const theme=typeof id==='object'?id:temaPorId(id);if(palco.theme?.id===theme.id)return theme;vestir(theme,instant);world?.set(theme,{instant});dispatchEvent(new CustomEvent('tema',{detail:theme}));return theme;
}
// A tela tem tamanho fixo; o regulador so muda os alvos internos.
function resize(){
  if(!renderer||innerWidth<2||innerHeight<2)return;const area=innerWidth*innerHeight,teto=ritmo.i===6?2:1.5,ratio=Math.min(devicePixelRatio||1,teto,Math.sqrt(3.4e6/area));
  if(ratio!==palco.ratio||palco.w!==innerWidth||palco.h!==innerHeight){palco.w=innerWidth;palco.h=innerHeight;palco.ratio=ratio;renderer.setPixelRatio(ratio);renderer.setSize(innerWidth,innerHeight,false);camera.aspect=innerWidth/innerHeight;camera.updateProjectionMatrix();}
  aplicarNivel(ritmo.nivel);
}
function aplicarNivel(n){
  if(!light)return;light.resize(innerWidth,innerHeight,palco.ratio,n);holo.shared.uPix.value=palco.ratio*n.scale*innerHeight/900;holo.geometry.setDrawRange(0,Math.min(holo.count,n.count));if(world)world.density=n.density;document.body.dataset.quality=String(ritmo.i);
}
addEventListener('resize',()=>{resize();if(vivo&&state.visible&&!manual)frame(performance.now(),true);});
if(!only)addEventListener('pointermove',e=>{rig.tx=(e.clientX/innerWidth-.5)*2;rig.ty=(e.clientY/innerHeight-.5)*2;});
let resting=false;
// Voo no Astral: ele se inclina para onde vai, fica um pouco para tras e assenta balancando.
function voar(dt,reduced){const v=rig.voo;v.t+=dt;const r=holo.root,fim=v.t-v.d;if(reduced||fim>1.1){rig.voo=null;r.rotation.set(0,0,0);return;}const k=fim<0?Math.sin(Math.PI*Math.min(.5,v.t/v.d)):Math.exp(-5.2*fim)*Math.cos(11*fim);r.rotation.set(-v.y*.34*k,v.x*.30*k,-v.x*.46*k);r.position.x-=v.x*.34*k;r.position.y-=v.y*.34*k;}
function frame(now,force=false){
  if(disposed||!vivo)return;const dt=force&&!previous?0:Math.min(.08,Math.max(0,(now-previous)/1000));previous=now;if(!state.visible&&!force)return;const reduced=state.motion==='reduced';
  if(palco.now){for(const k of ['a','b','c'])palco.now[k].lerp(palco.tint[k],1-Math.exp(-2.6*dt));const mood=MOODS[palco.humor||(state.phase==='error'?'erro':state.phase==='warning'?'aviso':holo.form)],want=mood?mood.k:0;if(mood)palco.mood=mood;palco.mix=damp(palco.mix||0,want,2.6,dt);palco.alarm=damp(palco.alarm||0,holo.form==='escudo'||state.phase==='error'?1:0,2.4,dt);
    const tone=palco.toned||={a:new THREE.Color(),b:new THREE.Color(),c:new THREE.Color()};['a','b','c'].forEach((k,i)=>{tone[k].copy(palco.now[k]);if(palco.mood)tone[k].lerp(palco.mood.tint[i],palco.mix);});holo.palette(tone.a,tone.b,tone.c);}
  for(const hook of palco.hooks)hook(dt,now/1000);
  const k=reduced?1:1-Math.exp(-3.4*dt);rig.coreX+=(rig.targetX-rig.coreX)*k;rig.coreY+=(rig.targetY-rig.coreY)*k;rig.scale+=(rig.targetScale-rig.scale)*k;rig.px=damp(rig.px,reduced?0:rig.tx,2.2,dt);rig.py=damp(rig.py,reduced?0:rig.ty,2.2,dt);
  const t=holo.clock,z=rig.z+rig.dolly;camera.position.set(rig.px*.42+Math.sin(t*.13)*.10,rig.y-rig.py*.22+Math.sin(t*.19)*.05,z);if(palco.tremor>.0006&&!reduced){const q=palco.tremor;camera.position.x+=(Math.random()-.5)*q*2.4;camera.position.y+=(Math.random()-.5)*q*2.4;}camera.lookAt(rig.px*.06,.02,0);if(palco.tremor>.0006&&!reduced)camera.rotateZ((Math.random()-.5)*palco.tremor*.30);
  const fit=Math.min(1,camera.aspect/1.15);holo.root.position.set(rig.coreX,rig.coreY+.10,0);holo.root.scale.setScalar(rig.scale*fit*.98);if(rig.voo)voar(dt,reduced);camera.updateMatrixWorld();
  state.pointer=[rig.px,rig.py];holo.step(dt,state);const base=holo.base;base.root.position.set(holo.root.position.x,-2.52,0);base.root.scale.setScalar(rig.scale*fit);base.root.visible=!only&&!palco.escuro;base.u.uBuild.value=clamp(holo.assembly*1.2)*(holo.look.shell*.55+.45);base.base.rotation.z=t*.03;
  world?.step(dt,{mood:palco.mood?.tint,moodK:palco.mix||0,voice:holo.level,alert:palco.alarm||0,dim:holo.alive*(holo.look.corona??1),reduced,core:holo.root.position,camera,pix:palco.ratio*ritmo.nivel.world*innerHeight/900,quiet:state.quiet||0});
  rig.shock=Math.min(2,rig.shock+dt/1.25);rig.flash=damp(rig.flash,0,5,dt);const u=light.final.uniforms,p=holo.root.position.clone().project(camera);
  u.uTime.value=t;u.uCenter.value.set(p.x*.5+.5,p.y*.5+.5,0);u.uShock.value=reduced?1:Math.min(1,rig.shock);u.uLight.value=palco.theme.tone==='light'&&!only&&!palco.escuro?1:0;u.uSplit.value=.0011+.006*holo.glitch+.0026*holo.high;u.uGlitch.value=holo.glitch;u.uFlash.value.copy(palco.now.a).multiplyScalar(rig.flash);u.uReveal.value=rig.reveal;u.uWorldGain.value=rig.worldGain;
  renderer.info.reset();ritmo.antes();light.render({world,hologram:scene,camera,clear:only,skip:ritmo.nivel.skip&&(++turno&1)===1&&!force&&(!world||world.wipe>=1)});ritmo.depois();frames++;if(!force)ritmo.quadro(dt,resting);
}
// Ate 72 quadros por segundo; meio ritmo quando a pessoa esta em outra janela e nada
// acontece aqui, ou quando a placa so sustenta trinta sem engasgar.
function loop(now=performance.now()){
  if(disposed||!vivo){raf=0;return;}if(so==='tela'){const antes=state.visible;state.visible=palco.quadro.volumes.size>0||palco.fixos.itens.size>0;if(!state.visible){raf=0;if(antes)frame(now,true);return;}}raf=requestAnimationFrame(loop);const passou=now-previous;resting=state.away&&state.phase==='idle'&&holo.morph>=1&&(!world||world.wipe>=1)&&!palco.entry?.playing;
  if(passou<12.4||(resting||ritmo.lento30||palco.calmo)&&passou<30)return;frame(now);
}
palco.acordar=()=>{if(vivo&&!manual&&!raf)loop();};
palco.quality=level=>{ritmo.fixar(level);resize();if(vivo)frame(performance.now(),true);contar('escolha');};palco.animo=v=>{animo.v=Math.max(.3,Math.min(3,Number(v)||1));};palco.frame=frame;palco.setTheme=setTheme;palco.ease=ease;window.palco=palco;
window.quadro=(seconds=1/30)=>{previous=previous||performance.now();const next=previous+seconds*1000;frame(next);return holo.clock;};
window.stageDiagnostics=()=>({frames,...ritmo.resumo(),vivo,marcas,quedas,theme:palco.theme?.id,form:holo.form,morph:holo.morph,phase:state.phase,assembly:holo.assembly,calls:renderer.info.render.calls,triangles:renderer.info.render.triangles,points:renderer.info.render.points,geometries:renderer.info.memory.geometries,textures:renderer.info.memory.textures,wipe:world?.wipe??1,reveal:rig.reveal});
document.addEventListener('visibilitychange',()=>{previous=performance.now();});
setInterval(()=>{if(vivo&&!manual)contar('ronda');},300000);
addEventListener('pagehide',()=>{disposed=true;cancelAnimationFrame(raf);holo?.dispose();world?.dispose();light?.dispose();renderer?.dispose();});
window.palcoPronto=start().catch(error=>{document.body.dataset.error=error?.message||'webgl';console.error(error);});
