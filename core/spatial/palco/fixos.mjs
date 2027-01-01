// Fixados: pecas vivas no mesmo espaco do holograma. O aplicativo manda onde e o que; aqui
// cada uma nasce do nucleo por um feixe, respira com ele, sente o mouse e mostra numeros solidos.
import * as THREE from 'three';
import {beam} from './icones.mjs';
import {PECAS,CHEIAS,Numero,larguraDe} from './pecas.mjs';
import {SOZINHAS} from './acervo.mjs';
import {comum,clamp,damp,seeded} from './ruido.mjs';
import {avisar} from './entrada.mjs';
const el=(tag,classe,texto)=>{const n=document.createElement(tag);if(classe)n.className=classe;if(texto!==undefined)n.textContent=texto;return n;},V=(x=0,y=0,z=0)=>new THREE.Vector3(x,y,z),Z=.55;
const FOCO_F=`uniform vec3 uTone;uniform float uTime,uAlive,uBuild,uPulse;varying vec2 vUv;void main(){vec2 p=vUv*2.-1.;float r=length(p),a=atan(p.y,p.x)/6.2832+.5,w=fwidth(r);if(r>1.)discard;float o=smoothstep(.02+w,0.,abs(r-.84))*.8+step(.5,fract(a*40.))*step(abs(r-.94),.03)*.35+pow(fract(a-uTime*.22),4.)*step(abs(r-.70),.03)*.9+exp(-r*3.4)*.35;gl_FragColor=vec4(uTone*o*(.55+uPulse)*uAlive*uBuild,1.);}`;
const CONE_F=`uniform vec3 uTone;uniform float uTime,uAlive,uBuild,uPulse;varying vec2 vUv;varying vec3 vN,vV;void main(){float s=abs(dot(normalize(vN),normalize(vV)));float raio=.6+.4*sin(vUv.x*75.+uTime*.6)*sin(vUv.x*31.-uTime*.4);gl_FragColor=vec4(uTone*s*s*raio*pow(1.-vUv.y,1.6)*(.085+uPulse*.10)*uAlive*uBuild,1.);}`;
const luz={transparent:true,depthWrite:false,depthTest:true,blending:THREE.AdditiveBlending,side:THREE.DoubleSide};
const SIMPLES=`varying vec2 vUv;varying vec3 vN,vV;void main(){vUv=uv;vec4 mv=modelViewMatrix*vec4(position,1.);vN=normalMatrix*normal;vV=-mv.xyz;gl_Position=projectionMatrix*mv;}`;
const CLIMA_V=`attribute vec4 aGota;attribute float aPonta;uniform float uTime,uVento,uNeve,uQuanto;varying float vA;void main(){float t=fract(aGota.z+uTime*mix(.62,.07,uNeve)*(.7+.6*aGota.w));vec3 p=vec3(aGota.x*6.5,mix(3.4,-3.4,t),aGota.y*3.-1.2);p.x+=uVento*(t-.5)*2.2-aPonta*uVento*.10+uNeve*sin(uTime*.7+aGota.w*30.)*.25;p.y+=aPonta*mix(.16+.22*aGota.w,.02,uNeve);vA=step(aGota.w,uQuanto)*(1.-aPonta*.8);gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);}`;
const CLIMA_F=`uniform vec3 uTone;uniform float uForca;varying float vA;void main(){gl_FragColor=vec4(mix(uTone,vec3(.8,.9,1.),.5)*vA*uForca,1.);}`;

class Fixo{
  constructor(dono,item){
    const {palco}=dono;this.dono=dono;this.palco=palco;this.id=item.id;this.tipo=PECAS[item.tipo]?item.tipo:'data';this.cheia=CHEIAS.has(this.tipo);this.so=SOZINHAS.has(this.tipo);this.build=0;this.sobre=0;this.pulso=0;this.salto=0;this.vel=0;this.tx=this.ty=0;this.giro=[0,0];this.s=.01;this.t=Math.random()*20;this.pos=null;
    this.u={...comum,uTone:{value:new THREE.Color()},uHot:{value:new THREE.Color()},uTinta:{value:new THREE.Color('#ffffff')},uQuente:{value:new THREE.Color('#ff9a4a')},uTime:{value:0},uBuild:{value:0},uAlive:{value:1},uPulse:{value:0},uCalor:{value:0},uLuz:{value:1},uPix:{value:900}};
    this.root=new THREE.Group();this.peca=new PECAS[this.tipo](this.u);this.miolo=new THREE.Group();this.miolo.add(this.peca.root);this.root.add(this.miolo);this.mats=[];
    if(!this.cheia){const f=new THREE.ShaderMaterial({uniforms:this.u,vertexShader:SIMPLES,fragmentShader:FOCO_F,...luz}),c=new THREE.ShaderMaterial({uniforms:this.u,vertexShader:SIMPLES,fragmentShader:CONE_F,...luz});this.mats.push(f,c);this.foco=new THREE.Mesh(dono.geoFoco,f);this.foco.rotation.x=-Math.PI/2;this.foco.position.y=-1.06;this.cone=new THREE.Mesh(dono.geoCone,c);this.cone.position.y=-.52;this.root.add(this.foco,this.cone);}
    this.un={...this.u,uCalor:{value:0},uPulse:{value:0}};this.num=new Numero(this.un);if(this.tipo==='system')this.num.ritmo=2.1;this.numG=new THREE.Group();this.numG.add(this.num.root);palco.scene.add(this.root,this.numG);
    const b=beam('#fff',1+Math.random()*99|0);this.feixe=b;b.uniforms.uAlive.value=0;palco.scene.add(b.mesh);
    const n=this.node=el('article','fixo');n.dataset.tipo=this.tipo;n.dataset.id=item.id;if(this.so)n.dataset.so='sim';this.vao=el('div','lugar');this.dito=el('div','dito');n.append(this.vao,this.dito);dono.dom.append(n);this.root.visible=this.numG.visible=false;
  }
  por(item){
    const novo=!this.item,d=item.dados||{};this.item=item;const chave=JSON.stringify([item.titulo,item.numero,item.forte,item.fraco,item.linhas,item.texto,item.imagem,item.velho,item.aviso]);
    if(item.caixa){const [x,y,w,h]=item.caixa;this.caixa=[x,y,w,h];if(!this.puxado)this.px=null;}
    if(chave!==this.chave){this.chave=chave;this.escrever(item);if(!novo)this.pulsar(this.tipo==='system'?.12:.8);}
    this.andar();this.num.por(this.item.numero||'',novo&&this.palco.state.motion==='reduced');this.peca.dados(d,novo);const jeito=[this.molde,(this.item.numero||'').length,this.item.forte,this.item.fraco].join();if(jeito!==this.jeito){this.jeito=jeito;this.medido='';}
  }
  escrever(item){
    const d=this.dito,linhas=(item.linhas||[]).slice(0,4),molde=[this.cheia,!!item.titulo,!!item.numero,!!item.forte,!!item.fraco,linhas.map(l=>l[1]?1:0).join(''),!!item.velho].join();
    // Mesmo desenho, numeros novos: troca so o texto, sem animar a lista de novo.
    if(molde===this.molde&&!this.cheia){const por=(q,t)=>{const e=d.querySelector(q);if(e&&e.textContent!==t)e.textContent=t;};por('h3',item.titulo||'');por('strong',item.forte||'');por('p',item.fraco||'');d.querySelectorAll('li').forEach((l,i)=>{if(!linhas[i])return;if(l.firstChild.textContent!==linhas[i][0])l.firstChild.textContent=linhas[i][0];if(l.lastChild!==l.firstChild&&l.lastChild.textContent!==linhas[i][1])l.lastChild.textContent=linhas[i][1];});return;}
    this.molde=molde;d.replaceChildren();this.node.dataset.velho=item.velho?'sim':'';
    if(this.so)return;
    if(this.cheia){if(item.imagem){const i=el('img');i.src=item.imagem;i.alt=item.titulo||'';d.append(i);}else d.append(el('p','nota',item.texto||''));if(item.titulo&&item.imagem)d.append(el('h3','',item.titulo));return;}
    d.append(el('h3','',item.titulo||''));if(item.numero){this.vazio=el('div','numero');d.append(this.vazio);}else this.vazio=null;
    if(item.forte)d.append(el('strong','',item.forte));if(item.fraco)d.append(el('p','',item.fraco));
    if(linhas.length){const u=el('ul');linhas.forEach(([a,b],i)=>{const l=el('li');l.style.setProperty('--i',i);l.append(el('span','',a));if(b)l.append(el('em','',b));u.append(l);});d.append(u);}
    if(item.velho)d.append(el('small','',item.aviso||'Sem resposta agora'));
  }
  // Mede uma vez por mudanca de tamanho ou de texto; o resto do tempo so move.
  medir(){
    const W=innerWidth,H=innerHeight,[x,y,w,h]=this.caixa,chave=[W,H,w,h].join();if(chave===this.medido)return;this.medido=chave;const pw=w*W,ph=h*H,n=this.node,deita=pw/ph>1.12;n.dataset.deita=deita?'sim':'';
    n.style.width=pw+'px';n.style.height=ph+'px';let u=Math.min(pw/(deita?25.5:16),ph/(deita?13:19),27);
    // Peca pequena mostra o essencial maior, em vez de tudo miudo.
    const mini=!this.cheia&&!this.so&&u<12.4;n.dataset.mini=mini?'sim':'';if(mini)u=Math.min(pw/(deita?19:12),ph/(deita?8.6:13),15);n.style.fontSize=u.toFixed(2)+'px';
    for(let i=0;i<7&&(this.dito.scrollHeight>this.dito.clientHeight+2);i++){const ul=this.dito.querySelector('ul');if(ul&&ul.children.length>1)ul.lastChild.remove();else{u*=.92;n.style.fontSize=u.toFixed(2)+'px';}}
    const v=this.vao;this.lado=Math.min(v.offsetWidth,v.offsetHeight);this.obj=[v.offsetLeft+v.offsetWidth/2,v.offsetTop+v.offsetHeight/2,v.offsetWidth,v.offsetHeight];
    if(this.vazio){const z=this.vazio,largo=larguraDe(this.item.numero)||1,alto=z.offsetHeight*.74;this.numPx=[z.offsetLeft+this.dito.offsetLeft,z.offsetTop+this.dito.offsetTop+z.offsetHeight*.5,Math.min(alto,z.offsetWidth*.98/largo)];}else this.numPx=null;
    this.peca.proporcao?.(v.offsetWidth/Math.max(1,v.offsetHeight)/(this.tipo==='note'?2:2)*1);
  }
  sombra(v){const d=this.node.dataset.on==='sim';this.penumbra=damp(this.penumbra||0,d?1:0,5,.03);if(!this.pos||!this.obj||this.penumbra<.02){v.set(0,0,0,0);return;}const [,,w,h]=this.caixa,W=innerWidth,H=innerHeight,x0=0,lw=w;v.set(this.pos[0]/W+x0+lw/2,1-(this.pos[1]/H+h/2),lw*(this.dono.solto?.54:.62)*this.penumbra,h*(this.dono.solto?.55:.66)*this.penumbra);}
  // Hora, contagem e manchetes mudam sem o aplicativo mandar nada.
  andar(){
    const d=this.item?.dados||{},agora=Date.now()/1000;let novo=null;
    if(this.tipo==='clock'){const n=new Date(),h=n.toLocaleTimeString('pt-BR',{hour:'2-digit',minute:'2-digit'});if(h!==this.num.texto)novo={numero:h};}
    else if(this.tipo==='timer'&&d.fim){const r=Math.max(0,Math.ceil(d.fim-agora)),z=n=>String(n).padStart(2,'0'),t=r>=3600?`${Math.floor(r/3600)}:${z(Math.floor(r%3600/60))}:${z(r%60)}`:`${z(Math.floor(r/60))}:${z(r%60)}`;if(t!==this.num.texto)novo={numero:t,forte:r?'':'Acabou',quente:r<=10};if(!r&&!this.acabou){this.acabou=true;this.pulsar(1.6);this.salto+=1.2;avisar('fixo_fim',this.id);}}
    else if(this.tipo==='news'&&d.manchetes?.length>1){const k=Math.floor(agora/9)%d.manchetes.length;if(k!==d.foco){const [a,b]=d.manchetes[k];novo={numero:`${k+1}/${d.manchetes.length}`,forte:a,fraco:b,dados:{...d,foco:k}};}}
    else if(this.tipo==='mundo'&&d.fuso){try{const h=new Date().toLocaleTimeString('pt-BR',{hour:'2-digit',minute:'2-digit',timeZone:d.fuso});if(h!==this.num.texto)novo={numero:h};}catch{}}
    else if(this.tipo==='foco'&&d.foco){const q=Math.max(0,agora-d.inicio)%(d.foco+d.pausa),f=q<d.foco,r=Math.ceil(f?d.foco-q:d.foco+d.pausa-q),z=n=>String(n).padStart(2,'0'),t=`${z(Math.floor(r/60))}:${z(r%60)}`;if(t!==this.num.texto)novo={numero:t};if(this.foca!==undefined&&this.foca!==f){novo={...(novo||{numero:t}),titulo:f?'Foco':'Pausa',forte:f?'Concentre':'Respire um pouco'};this.pulsar(1.4);this.salto+=1;avisar('fixo_fase',this.id+(f?':foco':':pausa'));}this.foca=f;}
    if(novo){const mudou=novo.forte!==undefined&&novo.forte!==this.item.forte;this.item={...this.item,...novo};if(mudou){this.chave=JSON.stringify([this.item.forte,this.item.fraco]);this.escrever(this.item);this.medido='';if(this.tipo==='news')this.pulsar(.5);}if(this.num.texto.length!==this.item.numero.length)this.medido='';this.num.por(this.item.numero);this.peca.dados(this.item.dados||{},false);}
  }
  pulsar(k=1){this.pulso=Math.max(this.pulso,k);}
  step(dt,tones,{saindo,oculto,time,reduced}){
    const p=this.palco,c=p.camera,[x,y]=this.caixa,W=innerWidth,H=innerHeight,u=this.u;this.t+=reduced?dt*.25:dt;this.build=clamp(this.build+dt*(saindo||oculto?-2.6:.85));const visivel=this.pronto&&this.build>.002;this.root.visible=visivel;this.numG.visible=visivel&&this.build>.35;this.node.dataset.on=visivel&&this.build>.45&&!saindo&&!oculto?'sim':'';if(!visivel){this.feixe.uniforms.uAlive.value=0;this.feixe.mesh.visible=false;return;}
    this.medir();const ax=this.px??x*W,ay=this.py??y*H;if(!this.pos)this.pos=[ax,ay];const ox=this.pos[0],oy=this.pos[1];this.pos[0]=damp(this.pos[0],ax,this.puxado?26:9,dt);this.pos[1]=damp(this.pos[1],ay,this.puxado?26:9,dt);const vx=dt?(this.pos[0]-ox)/dt/W:0,vy=dt?(this.pos[1]-oy)/dt/H:0;
    this.sobre=damp(this.sobre,this.dono.foco===this.id?1:0,7,dt);this.pulso=damp(this.pulso,0,1.5,dt);const outro=this.dono.foco&&this.dono.foco!==this.id?1:0;this.apaga=damp(this.apaga||0,outro,5,dt);
    // A onda do nucleo balanca quem esta no caminho.
    const q=p.holo.root.position,centro=this.dono.mundo(this.pos[0]+this.obj[0],this.pos[1]+this.obj[1],V()),dist=Math.hypot(centro.x-q.x,centro.y-q.y);if(p.rig.shock<1&&!reduced){const frente=p.rig.shock*6.2;if(Math.abs(frente-dist)<.5&&!this.batida){this.batida=true;this.salto+=.9;}}else this.batida=false;
    this.vel+=(-this.s_*60-this.vel*7)*dt||0;this.s_=(this.s_||0)+this.vel*dt;if(this.salto){this.vel+=this.salto*1.1;this.salto=0;}const mola=clamp(this.s_||0,-.25,.25);
    const g=this.giro,mx=reduced?0:p.rig.px,my=reduced?0:p.rig.py;g[0]=damp(g[0],clamp(vx*1.5,-.7,.7)+mx*.10+(this.dono.foco===this.id?mx*.25:0)+(centro.x>0?-.10:.10),6,dt);g[1]=damp(g[1],clamp(vy*1.5,-.5,.5)+my*.06+(this.dono.foco===this.id?my*.18:0),6,dt);
    const k=this.dono.k,lado=(this.lado*.5*.90)*k*(1+.07*this.sobre+mola*.5)*(.72+.28*Math.min(1,this.build*1.5));
    u.uTime.value=this.t;u.uBuild.value=this.build;u.uTone.value.copy(this.cor||tones.a);if(this.cor)u.uTone.value.lerp(tones.a,.25);u.uHot.value.copy(tones.c);u.uTinta.value.copy(this.dono.tinta);u.uQuente.value.copy(this.dono.quente);u.uPulse.value=this.pulso*.55+this.sobre*.10;u.uAlive.value=(1-.42*this.apaga)*(this.item.velho?.62:1)*(1+.10*(p.holo.level||0))*this.dono.ganho;u.uPix.value=p.ratio*H*(p.ritmo?.nivel?.scale||1)*1.9;
    this.root.position.copy(centro);this.root.position.z+=.10*this.sobre;if(this.cheia){const sy=this.obj[3]*k;this.root.scale.setScalar(sy*(1+.02*this.sobre));this.root.rotation.set(g[1]*.5,g[0]*.6,0);}else{this.root.scale.setScalar(lado);this.miolo.rotation.set(g[1],g[0],0);this.miolo.position.y=.02+mola*.5;}
    this.peca.anda(dt,this.t,p);
    if(this.numPx){const n=this.numPx,w=this.dono.mundo(this.pos[0]+n[0],this.pos[1]+n[1],V(),.16);this.num.step(dt);const a=n[2]*this.dono.kn*(1+.03*this.sobre);this.numG.position.copy(w);this.numG.scale.setScalar(a);this.num.root.position.set(0,-.5+mola*.4,0);this.numG.rotation.set(g[1]*.8+Math.sin(this.t*.8)*.02,g[0]*.8+Math.sin(this.t*.55)*.05,0);this.un.uPulse.value=this.pulso*.5;this.un.uCalor.value=damp(this.un.uCalor.value,this.item.quente?1:0,3,dt);}
    this.node.style.transform=`translate(${this.pos[0].toFixed(1)}px,${(this.pos[1]-mola*18).toFixed(1)}px) perspective(1100px) rotateX(${(g[1]*-14).toFixed(2)}deg) rotateY(${(g[0]*16).toFixed(2)}deg) scale(${(1+.025*this.sobre).toFixed(3)})`;
    const f=this.feixe,fu=f.uniforms,vivo=Math.max(this.pulso,this.build<1&&!saindo?1:0,this.sobre*.55);f.mesh.visible=true;fu.uFrom.value.copy(q);fu.uTo.value.set(centro.x,centro.y-lado*.9,centro.z-.05);fu.uTime.value=this.t;fu.uBuild.value=Math.min(1,this.build*2.2);fu.uFlow.value=.4+vivo*1.6;fu.uTone.value.copy(u.uTone.value);fu.uAlive.value=(reduced||this.dono.solto?0:1)*(.07+.55*vivo)*(oculto||saindo?0:1)*this.dono.ganho;
  }
  dispose(){this.peca.dispose();this.num.dispose();for(const m of this.mats)m.dispose();this.palco.scene.remove(this.root,this.numG,this.feixe.mesh);this.feixe.mesh.geometry.dispose();this.feixe.mesh.material.dispose();this.node.remove();}
}

export class Fixos{
  constructor(palco,host,{solto=false,sempre=false}={}){
    this.palco=palco;this.solto=solto;this.sempre=sempre;this.ganho=solto?1.5:1;this.dom=el('section','fixos');if(solto)this.dom.dataset.solto='sim';host.append(this.dom);this.itens=new Map();this.foco=null;this.tinta=new THREE.Color('#fff');this.quente=new THREE.Color('#ff9a4a');this.alarme=new THREE.Color('#ff4a3c');this.geoFoco=new THREE.PlaneGeometry(1.7,1.7);this.geoCone=new THREE.CylinderGeometry(.92,.42,1.05,48,1,true);this.raio=V();setInterval(()=>{for(const f of this.itens.values())if(!f.saindo)f.andar();},250);palco.hooks.push(dt=>this.step(dt));
    const n=260,r=seeded(12),q=new Float32Array(n*8),p=new Float32Array(n*2);for(let i=0;i<n;i++){const a=[r()*2-1,r()*2-1,r(),r()];q.set(a,i*8);q.set(a,i*8+4);p[i*2+1]=1;}const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(new Float32Array(n*6),3));g.setAttribute('aGota',new THREE.BufferAttribute(q,4));g.setAttribute('aPonta',new THREE.BufferAttribute(p,1));
    this.au={uTone:{value:new THREE.Color()},uTime:{value:0},uVento:{value:0},uNeve:{value:0},uQuanto:{value:0},uForca:{value:0}};this.ar=new THREE.LineSegments(g,new THREE.ShaderMaterial({uniforms:this.au,vertexShader:CLIMA_V,fragmentShader:CLIMA_F,transparent:true,depthWrite:false,depthTest:false,blending:THREE.AdditiveBlending}));this.ar.frustumCulled=false;this.ar.visible=false;palco.scene.add(this.ar);
  }
  // Ponto da tela para o plano das pecas, exato: o texto e o objeto andam juntos.
  mundo(px,py,v,frente=0){const c=this.palco.camera,z=Z+frente;v.set(px/innerWidth*2-1,1-py/innerHeight*2,.5).unproject(c).sub(c.position);return v.multiplyScalar((z-c.position.z)/v.z).add(c.position);}
  async set(lista){
    const vivos=new Set(lista.map(i=>i.id));for(const [id,f] of this.itens)if(!vivos.has(id)&&!f.saindo){f.saindo=true;if(this.foco===id)this.foco=null;}
    for(const item of lista){let f=this.itens.get(item.id);if(f&&(f.saindo||f.tipo!==(PECAS[item.tipo]?item.tipo:'data'))){f.dispose();this.itens.delete(item.id);f=null;}
      if(!f){f=new Fixo(this,item);this.itens.set(item.id,f);f.cor=item.cor?new THREE.Color(item.cor):null;f.por(item);const nova=f;
        // Os programas da peca compilam em paralelo; so depois ela nasce, sem engasgar.
        Promise.resolve(this.palco.preparar?.(f.root,f.numG,f.feixe.mesh)).catch(()=>{}).then(()=>{nova.pronto=true;nova.pulsar(1);if(!this.solto)this.palco.holo?.pulse(1.2,-.3,.6);this.palco.acordar?.();});}
      else f.por(item);}
    if(this.solto)this.palco.state.visible=true;this.palco.acordar?.();document.fonts?.ready.then(()=>{for(const f of this.itens.values())f.medido='';});
  }
  sobre(id){this.foco=id||null;this.palco.acordar?.();}
  puxar(id,x,y){const f=this.itens.get(id);if(!f)return;f.puxado=true;f.px=x*innerWidth;f.py=y*innerHeight;}
  soltar(id){const f=this.itens.get(id);if(f){f.puxado=false;f.caixa=[f.px/innerWidth,f.py/innerHeight,f.caixa[2],f.caixa[3]];f.px=f.py=null;f.salto=.5;}}
  // Ele foi perguntado sobre algo que ja esta fixado: a peca responde.
  chamar(id){const f=this.itens.get(id);if(!f)return false;f.pulsar(1.4);f.salto+=1.1;this.foco=id;clearTimeout(this.solta);this.solta=setTimeout(()=>{if(this.foco===id)this.foco=null;},5200);return true;}
  step(dt){
    const p=this.palco,tones=p.toned||p.tint;if(!tones||!p.camera||!this.itens.size&&!this.ar.visible)return;const c=p.camera,alt=2*Math.tan(c.fov*Math.PI/360);c.updateMatrixWorld();this.k=alt*(c.position.z-Z)/innerHeight;this.kn=alt*(c.position.z-Z-.16)/innerHeight;if(p.theme?.tone==='light')this.tinta.copy(tones.a).multiplyScalar(1.5);else this.tinta.set(p.theme?.colors?.text||'#fff').lerp(tones.a,.10);this.quente.set(p.theme?.colors?.warm||'#ff9a4a').lerp(this.alarme,.62);
    const reduced=p.state.motion==='reduced',oculto=!this.solto&&!this.sempre&&p.ocupado?.();let clima=null,n=0;const sombras=p.light.final.uniforms.uSombras.value;for(const [id,f] of this.itens){if(n<6)f.sombra(sombras[n++]);f.step(dt,tones,{saindo:f.saindo,oculto,reduced});if(f.saindo&&f.build<=0){f.dispose();this.itens.delete(id);}else if(f.tipo==='weather'&&!oculto&&!f.saindo)clima=f.peca.ambiente;}
    while(n<6)sombras[n++].set(0,0,0,0);
    // O tempo la fora tambem passa de leve pelo painel inteiro.
    const a=this.au,quer=clima&&!reduced&&!this.solto?clima:null,forca=quer?(quer.chuva>.05?.16:quer.neve>.05?.30:0):0;a.uForca.value=damp(a.uForca.value,forca,1.2,dt);this.ar.visible=a.uForca.value>.004;if(this.ar.visible){a.uTime.value+=dt;a.uTone.value.copy(tones.a);if(quer){a.uVento.value=quer.vento;if(forca){a.uNeve.value=quer.neve>.05?1:0;a.uQuanto.value=.35+.6*Math.max(quer.chuva,quer.neve);}}}
  }
  lugares(){return Object.fromEntries([...this.itens].filter(([,f])=>!f.saindo).map(([id,f])=>[id,f.caixa]));}
}
