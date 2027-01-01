// Placas holograficas: texto que precisa ser lido vira vidro em perspectiva,
// preso a um ponto do espaco e ligado ao nucleo por energia.
import * as THREE from 'three';
import {clamp,damp} from './ruido.mjs';
import {ICONES} from './dados.mjs';
import {beam} from './icones.mjs';
const PLACES={
  esquerda:[[-3.05,1.02,.7],[-3.25,-.42,.95],[-2.75,-1.55,1.2]],
  direita:[[3.05,1.02,.7],[3.25,-.42,.95],[2.75,-1.55,1.2]],
  leque:[[-3.2,.55,.55],[3.2,.55,.55],[0,-1.62,1.5],[-2.7,-1.2,.9],[2.7,-1.2,.9]],
  foco:[[0,-1.38,1.7]],
};
export class Plates{
  constructor(palco,host){this.palco=palco;this.root=document.createElement('div');this.root.className='placas';host.append(this.root);this.items=new Map();this.group='';this.focus=-1;this.clock=0;palco.hooks.push(dt=>this.step(dt));}
  // Troca o conjunto inteiro; quem continua so muda de lugar.
  set(group,list,{layout='leque',focus=-1}={}){
    if(this.group!==group){for(const i of this.items.values())i.leaving=true;this.group=group;}
    this.layout=layout;this.focus=focus;const places=typeof layout==='string'?PLACES[layout]:layout,keep=new Set();
    list.forEach((d,index)=>{const id=group+':'+(d.id??index);keep.add(id);let item=this.items.get(id);if(item?.leaving){item.node.remove();this.drop(item);item=null;}
      if(!item){const node=document.createElement(d.action?'button':'article');node.className='placa';node.innerHTML='<i class="varre"></i><header></header><strong></strong><p></p><small></small>';this.root.append(node);
        const link=beam(palcoTone(this.palco),index*7+3);this.palco.scene.add(link.mesh);item={id,node,link,build:-index*.16,at:new THREE.Vector3(0,0,.4),spin:index*1.7};this.items.set(id,item);if(d.action)node.addEventListener('click',d.action);}
      const [icon,strong,p,small]=[...item.node.children].slice(1);icon.innerHTML=d.icon&&ICONES[d.icon]?`<svg viewBox="0 0 24 24" class="${ICONES[d.icon].marca?'marca':''}" aria-hidden="true">${ICONES[d.icon].corpo}</svg>`:'';icon.hidden=!icon.innerHTML;
      strong.textContent=d.title||'';p.textContent=d.detail||'';p.hidden=!d.detail;small.textContent=d.meta||'';small.hidden=!d.meta;item.node.dataset.tom=d.tone||'';item.node.dataset.tipo=d.gauge!==undefined?'medidor':d.row?'linha':d.small?'dado':'';if(d.gauge!==undefined)item.node.style.setProperty('--p',d.gauge);item.node.dataset.valor=d.value?'sim':'';item.place=places[Math.min(index,places.length-1)];item.index=index;});
    for(const item of this.items.values())if(item.id.startsWith(group+':')&&!keep.has(item.id))item.leaving=true;
  }
  clear(group){if(group&&this.group!==group)return;this.group='';for(const i of this.items.values())i.leaving=true;}
  drop(item){this.palco.scene.remove(item.link.mesh);item.link.mesh.geometry.dispose();item.link.mesh.material.dispose();this.items.delete(item.id);}
  get active(){return [...this.items.values()].some(i=>!i.leaving);}
  step(dt){
    this.clock+=dt;const {palco}=this,core=palco.holo.root,v=new THREE.Vector3(),reduced=palco.state.motion==='reduced',wide=clamp(palco.camera.aspect/1.7,.5,1.1);
    for(const item of [...this.items.values()]){
      item.build=reduced?(item.leaving?0:1):clamp(item.build+dt/(item.leaving?-.45:.95),item.leaving?0:-2,1);const b=clamp(item.build),focus=this.focus===item.index,muted=this.focus>=0&&!focus;
      item.node.dataset.foco=focus?'sim':muted?'nao':'';const p=item.place;v.set(p[0]*wide,p[1]+(reduced?0:Math.sin(this.clock*.8+item.spin)*.045),p[2]+(focus?.45:0));item.at.lerp(v,reduced?1:1-Math.exp(-4*dt));
      const depth=item.at.clone().project(palco.camera),x=(depth.x*.5+.5)*innerWidth,y=(.5-depth.y*.5)*innerHeight,w=item.node.offsetWidth/2,h=item.node.offsetHeight/2;
      // Em telas com escala grande as placas se afastam em vez de se cobrir.
      const goal={x:clamp(x,w+14,innerWidth-w-14),y:clamp(y,h+14,innerHeight-h-14)};if(!item.leaving){item.box={x:goal.x,y:goal.y,w,h};}else item.box=null;
      item.shift=damp(item.shift||0,item.push||0,8,dt);const cx=clamp(goal.x+item.shift,w+10,innerWidth-w-10),cy=goal.y,turn=clamp(-item.at.x*5.4,-20,20)+(reduced?0:palco.rig.px*-2.5),lean=(reduced?0:palco.rig.py*2)+(item.at.y>.4?-3:item.at.y<-1?4:0);
      item.node.style.transform=`translate(-50%,-50%) translate(${cx.toFixed(1)}px,${cy.toFixed(1)}px) perspective(900px) rotateY(${(turn+(1-b)*-50*Math.sign(item.at.x||1)).toFixed(2)}deg) rotateX(${lean.toFixed(2)}deg) scale(${((focus?1.05:1)*(.82+.18*b)).toFixed(3)})`;
      item.node.style.setProperty('--b',b.toFixed(3));item.node.style.opacity=(b*(muted&&item.node.dataset.tipo==='linha'?.7:muted&&this.group==='noticia'?.6:1)).toFixed(3);
      const u=item.link.uniforms,t=palco.toned||palco.tint;u.uTime.value=this.clock;u.uBuild.value=b;u.uAlive.value=b*(muted?.35:1);u.uFlow.value=focus?1.7:.7;u.uTone.value.copy(t.a);v.copy(item.at).sub(core.position);u.uFrom.value.copy(v.clone().normalize().multiplyScalar(1.1*core.scale.x)).add(core.position);u.uTo.value.copy(item.at);
      if(item.leaving&&b<=0){item.node.remove();this.drop(item);}
    }
    this.spread();
  }
  spread(){
    const list=[...this.items.values()].filter(i=>i.box).map(i=>({i,...i.box,o:i.box.x})),gap=10;
    for(let n=0;n<6;n++){for(let a=0;a<list.length;a++)for(let b=a+1;b<list.length;b++){const p=list[a],q=list[b];if(Math.abs(p.y-q.y)>=p.h+q.h-4)continue;const need=p.w+q.w+gap-Math.abs(p.x-q.x);if(need<=0)continue;const s=p.x<=q.x?-need/2:need/2;p.x+=s;q.x-=s;}
      for(const p of list)p.x=clamp(p.x,p.w+10,innerWidth-p.w-10);}
    for(const p of list)p.i.push=p.x-p.o;
  }
}
const palcoTone=palco=>(palco.toned||palco.tint||{a:new THREE.Color('#58cfff')}).a;
