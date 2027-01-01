// Figuras e formas em 3D para a tela livre: qualquer desenho vira bloco chanfrado de luz.
import * as THREE from 'three';
import {SVGLoader} from '../vendor/package/examples/jsm/loaders/SVGLoader.js';
import {seeded} from './ruido.mjs';
const loader=new SVGLoader(),TAU=Math.PI*2,cache=new Map();

function unir(partes){
  const soltas=partes.map(g=>g.index?g.toNonIndexed():g),n=soltas.reduce((s,g)=>s+g.attributes.position.count,0),p=new Float32Array(n*3),m=new Float32Array(n*3);let at=0;
  for(const g of soltas){p.set(g.attributes.position.array,at);m.set(g.attributes.normal.array,at);at+=g.attributes.position.array.length;}
  const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(p,3));g.setAttribute('normal',new THREE.BufferAttribute(m,3));return g;
}
// Encaixa em um cubo de lado 2 e marca a ordem em que cada ponto se materializa.
function acabar(g,lado=1.9){
  g.computeBoundingBox();const b=g.boundingBox,c=b.getCenter(new THREE.Vector3()),s=b.getSize(new THREE.Vector3()),k=lado/Math.max(s.x,s.y,.001);g.translate(-c.x,-c.y,-c.z);g.scale(k,k,k);
  const p=g.attributes.position,o=new Float32Array(p.count),h=s.y*k||1;for(let i=0;i<p.count;i++)o[i]=Math.min(1,Math.max(0,p.getY(i)/h+.5));g.setAttribute('aOrder',new THREE.BufferAttribute(o,1));g.computeBoundingSphere();return g;
}
export function figura(nome,corpo,caixa=24){
  const chave='f:'+nome;if(cache.has(chave))return cache.get(chave);const partes=[],c=caixa;
  for(const path of loader.parse(`<svg xmlns="http://www.w3.org/2000/svg">${corpo}</svg>`).paths)for(const shape of path.toShapes()){
    const g=new THREE.ExtrudeGeometry(shape,{depth:c*.10,bevelEnabled:true,bevelThickness:c*.022,bevelSize:c*.010,bevelOffset:-c*.004,bevelSegments:2,curveSegments:c>100?5:9});partes.push(g);
  }
  if(!partes.length)return forma('esfera');const g=unir(partes);g.scale(1,-1,1);
  // Espelhar inverte as faces; troca dois cantos de cada triangulo para devolver o lado certo.
  for(const nomeAtributo of ['position','normal']){const v=g.attributes[nomeAtributo].array;for(let i=0;i<v.length;i+=9)for(let k=0;k<3;k++){const x=v[i+3+k];v[i+3+k]=v[i+6+k];v[i+6+k]=x;}}
  acabar(g);cache.set(chave,g);return g;
}
// So as quinas da frente e de tras: e o que desenha a figura no ar.
export function contorno(nome,g){const chave='c:'+nome;if(!cache.has(chave))cache.set(chave,new THREE.EdgesGeometry(g,38));return cache.get(chave);}
const extrudar=(shape,depth=.42)=>new THREE.ExtrudeGeometry(shape,{depth,bevelEnabled:true,bevelThickness:.045,bevelSize:.025,bevelSegments:2,curveSegments:24});
function poligono(pontos){const s=new THREE.Shape();pontos.forEach(([x,y],i)=>i?s.lineTo(x,y):s.moveTo(x,y));s.closePath();return s;}
const FORMAS={
  cubo:()=>new THREE.BoxGeometry(1.3,1.3,1.3),paralelepipedo:()=>new THREE.BoxGeometry(1.9,1,.9),esfera:()=>new THREE.SphereGeometry(1,56,36),piramide:()=>new THREE.ConeGeometry(1.15,1.5,4,1),tetraedro:()=>new THREE.TetrahedronGeometry(1.2),cone:()=>new THREE.ConeGeometry(.9,1.7,56,1),cilindro:()=>new THREE.CylinderGeometry(.75,.75,1.6,56,1),
  rosca:()=>new THREE.TorusGeometry(.78,.32,28,72),diamante:()=>{const g=new THREE.OctahedronGeometry(1);g.scale(.82,1.15,.82);return g;},dodecaedro:()=>new THREE.DodecahedronGeometry(1),icosaedro:()=>new THREE.IcosahedronGeometry(1),prisma:()=>new THREE.CylinderGeometry(.9,.9,1.4,6,1),no:()=>new THREE.TorusKnotGeometry(.68,.22,190,18),capsula:()=>new THREE.CapsuleGeometry(.55,.9,14,40),
  estrela:()=>extrudar(poligono(Array.from({length:10},(_,i)=>{const r=i%2?.44:1,a=Math.PI/2+i*TAU/10;return [Math.cos(a)*r,Math.sin(a)*r];}))),seta:()=>extrudar(poligono([[-1,.26],[.15,.26],[.15,.7],[1,0],[.15,-.7],[.15,-.26],[-1,-.26]])),cruz:()=>extrudar(poligono([[-.3,1],[.3,1],[.3,.3],[1,.3],[1,-.3],[.3,-.3],[.3,-1],[-.3,-1],[-.3,-.3],[-1,-.3],[-1,.3],[-.3,.3]])),
  coracao:()=>{const s=new THREE.Shape();for(let i=0;i<=72;i++){const t=i/72*TAU,x=.062*16*Math.sin(t)**3,y=.062*(13*Math.cos(t)-5*Math.cos(2*t)-2*Math.cos(3*t)-Math.cos(4*t));i?s.lineTo(x,y):s.moveTo(x,y);}return new THREE.ExtrudeGeometry(s,{depth:.3,bevelEnabled:true,bevelThickness:.2,bevelSize:.14,bevelSegments:7});},
  engrenagem:()=>{const n=10,s=new THREE.Shape();for(let i=0;i<n;i++)for(const [f,r] of [[0,.74],[.16,.74],[.24,1],[.58,1],[.66,.74]]){const a=(i+f)/n*TAU,x=Math.cos(a)*r,y=Math.sin(a)*r;i||f?s.lineTo(x,y):s.moveTo(x,y);}s.closePath();const h=new THREE.Path();h.absarc(0,0,.32,0,TAU,true);s.holes.push(h);return extrudar(s,.34);},
  planeta:()=>{const anel=new THREE.TorusGeometry(1.15,.10,3,96);anel.scale(1,1,.12);anel.rotateX(1.25);return unir([new THREE.SphereGeometry(.68,48,32),anel]);},
  dna:()=>{const partes=[],h=n=>{const c=new THREE.CatmullRomCurve3(Array.from({length:60},(_,i)=>{const t=i/59,a=t*TAU*1.6+n*Math.PI;return new THREE.Vector3(Math.cos(a)*.48,t*2-1,Math.sin(a)*.48);}));partes.push(new THREE.TubeGeometry(c,140,.062,9));};h(0);h(1);for(let i=1;i<15;i++){const t=i/15,a=t*TAU*1.6,g=new THREE.CylinderGeometry(.028,.028,.96,6);g.rotateZ(Math.PI/2);g.rotateY(-a);g.translate(0,t*2-1,0);partes.push(g);}return unir(partes);},
  onda:()=>{const g=new THREE.PlaneGeometry(2.4,2.4,64,64),p=g.attributes.position;for(let i=0;i<p.count;i++){const r=Math.hypot(p.getX(i),p.getY(i));p.setZ(i,Math.cos(r*7)*.22*Math.exp(-r*.8));}g.computeVertexNormals();g.rotateX(-1.05);return g;},
};
export const conhecidas=Object.keys(FORMAS).concat('galaxia','hipercubo');
export function forma(nome){const chave='s:'+nome;if(cache.has(chave))return cache.get(chave);const g=acabar(unir([(FORMAS[nome]||FORMAS.esfera)()]));cache.set(chave,g);return g;}
// Linhas da forma: arestas vivas, ou a malha inteira no estilo aramado.
export function linhas(nome,malha){
  const chave='l:'+nome+malha;if(cache.has(chave))return cache.get(chave);const curvas=['esfera','rosca','no','capsula','onda','planeta','dna'];
  const base=forma(nome),g=malha?(curvas.includes(nome)?reduzida(nome):new THREE.WireframeGeometry(base)):curvas.includes(nome)?null:new THREE.EdgesGeometry(base,24);cache.set(chave,g);return g;
}
function reduzida(nome){const g=({esfera:()=>new THREE.SphereGeometry(.95,20,14),rosca:()=>new THREE.TorusGeometry(.67,.275,10,32),no:()=>new THREE.TorusKnotGeometry(.6,.19,90,7),capsula:()=>new THREE.CapsuleGeometry(.52,.86,6,16),planeta:()=>new THREE.SphereGeometry(.6,18,12)}[nome]||(()=>new THREE.IcosahedronGeometry(.95,2)))();const w=new THREE.WireframeGeometry(g);g.dispose();return w;}
export function galaxia(){const chave='galaxia';if(cache.has(chave))return cache.get(chave);const r=seeded(9),n=5200,p=new Float32Array(n*3);for(let i=0;i<n;i++){const d=Math.pow(r(),.6),braco=Math.floor(r()*3)/3*TAU,a=braco+d*4.6+(r()-.5)*.55/(d+.25),e=(r()-.5)*.16*(1.15-d);p.set([Math.cos(a)*d,e,Math.sin(a)*d],i*3);}const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(p,3));cache.set(chave,g);return g;}
// Hipercubo: 16 cantos em quatro dimensoes, projetados a cada quadro.
export class Hipercubo{
  constructor(){this.geometry=new THREE.BufferGeometry();this.v=Array.from({length:16},(_,i)=>[i&1?1:-1,i&2?1:-1,i&4?1:-1,i&8?1:-1]);this.e=[];for(let i=0;i<16;i++)for(let b=0;b<4;b++)if(!(i&1<<b))this.e.push([i,i|1<<b]);this.p=new Float32Array(this.e.length*6);this.geometry.setAttribute('position',new THREE.BufferAttribute(this.p,3));this.step(0);}
  step(t){const a=t*.5,b=t*.33,q=this.v.map(([x,y,z,w])=>{let X=x*Math.cos(a)-w*Math.sin(a),W=x*Math.sin(a)+w*Math.cos(a),Y=y*Math.cos(b)-z*Math.sin(b),Z=y*Math.sin(b)+z*Math.cos(b);const k=1.15/(2.6-W);return [X*k,Y*k,Z*k];});this.e.forEach(([i,j],n)=>{this.p.set(q[i],n*6);this.p.set(q[j],n*6+3);});this.geometry.attributes.position.needsUpdate=true;this.geometry.boundingSphere=new THREE.Sphere(new THREE.Vector3(),2);}
}
