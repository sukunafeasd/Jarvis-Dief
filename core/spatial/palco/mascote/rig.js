import * as THREE from 'three';
import { buildOwner001 } from './owner001.js';

/* Reads the sculpted forms (tools/forge-mascots.py) and turns them into skinned toys. */
const files = { original: new URL('./models/original.dm3d', import.meta.url), byte: new URL('./models/byte.dm3d', import.meta.url), mimi: new URL('./models/mimi.dm3d', import.meta.url), ori: new URL('./models/ori.dm3d', import.meta.url), nox: new URL('./models/nox.dm3d', import.meta.url), null: new URL('./models/null.dm3d', import.meta.url) };
// Pagina aberta do disco: o pedido comum de arquivo nao passa por fetch.
const lerArquivo = (url) => new Promise((done, fail) => { const r = new XMLHttpRequest(); r.open('GET', url); r.responseType = 'arraybuffer'; r.onload = () => r.response?.byteLength ? done(r.response) : fail(new Error('mascote vazio')); r.onerror = () => fail(new Error('mascote indisponivel')); r.send(); });
const cache = new Map();
export function loadForm(id) {
  if (!cache.has(id)) cache.set(id, (id === '001' ? Promise.resolve().then(buildOwner001) : lerArquivo(files[id] || files.original).then(decode)).catch((e) => { cache.delete(id); throw e; }));
  return cache.get(id);
}
function decode(buffer) {
  const view = new DataView(buffer), size = view.getUint32(4, true), head = JSON.parse(new TextDecoder().decode(new Uint8Array(buffer, 8, size))), types = { uint16: Uint16Array, int8: Int8Array, uint8: Uint8Array }, geometry = new THREE.BufferGeometry(); let at = 8 + size;
  for (const [name, items, type] of head.arrays) {
    const raw = new types[type](buffer, at, head.count * items); at += Math.ceil(raw.byteLength / 4) * 4;
    if (name === 'position') { const p = new Float32Array(head.count * 3); for (let i = 0; i < p.length; i++) p[i] = head.lo[i % 3] + raw[i] / 65535 * (head.hi[i % 3] - head.lo[i % 3]); geometry.setAttribute(name, new THREE.BufferAttribute(p, 3)); }
    else if (name === 'color') { const c = new Float32Array(raw.length); for (let i = 0; i < c.length; i++) c[i] = (raw[i] / 255) ** 2; geometry.setAttribute(name, new THREE.BufferAttribute(c, 3)); }
    else geometry.setAttribute(name, new THREE.BufferAttribute(raw, items, name !== 'skinIndex'));
  }
  geometry.setIndex(new THREE.BufferAttribute(new Uint16Array(buffer, at, head.triangles * 3), 1)); geometry.computeBoundingSphere();
  return { geometry, bones: head.bones };
}

/** Physical toy surface: per-vertex finish, wardrobe colours, wrapped light and a soft rim. */
export function toyMaterial(shared, { shell = null, rim = '#ffffff', ownerFinish = false } = {}) {
  const material = new THREE.MeshPhysicalMaterial({ vertexColors: true, roughness: 1, metalness: 1, clearcoat: shell ? 0 : .35, clearcoatRoughness: .3, transparent: !!shell, depthWrite: !shell, envMapIntensity: 1 });
  const uniforms = { ...shared, shellAt: { value: shell || 0 }, rimTint: { value: new THREE.Color(rim) } };
  material.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, uniforms);
    s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>
      attribute vec4 finish;attribute vec4 ao;attribute vec4 region;varying vec4 vFinish;varying vec4 vRegion;varying float vAo;varying vec3 vRest;uniform float shellAt,time;`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>
      vFinish=finish;vRegion=region;vAo=ao.x;vRest=position;
      if(shellAt>0.){float l=finish.w*.062*shellAt;vec3 droop=vec3(sin(time*1.7+position.y*5.)*.006,-.020,cos(time*1.3+position.x*5.)*.006)*shellAt*shellAt*finish.w;transformed+=normal*l+droop;}`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
      varying vec4 vFinish;varying vec4 vRegion;varying float vAo;varying vec3 vRest;uniform float shellAt,time,surface;uniform vec3 tints[5],rimTint;uniform float tinted;
      float hh(vec3 p){p=fract(p*.3183099+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
      float nn(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(mix(hh(i),hh(i+vec3(1,0,0)),f.x),mix(hh(i+vec3(0,1,0)),hh(i+vec3(1,1,0)),f.x),f.y),mix(mix(hh(i+vec3(0,0,1)),hh(i+vec3(1,0,1)),f.x),mix(hh(i+vec3(0,1,1)),hh(i+vec3(1,1,1)),f.x),f.y),f.z);}`)
      .replace('#include <color_fragment>', `#include <color_fragment>
      float ao=vAo;float crack=0.;float coat=vRegion.x+vRegion.z;float dyed=clamp(coat+vRegion.y+vRegion.w,0.,1.);
      if(tinted>.5)diffuseColor.rgb=mix(diffuseColor.rgb,(tints[1]*vRegion.x+tints[2]*vRegion.y+tints[3]*vRegion.z+tints[4]*vRegion.w)/max(dyed,.001),dyed);
      if(surface>.5&&coat>.5){
       if(surface<1.5){float w=nn(vRest*4.+time*.15);diffuseColor.rgb=mix(diffuseColor.rgb,tints[4],smoothstep(.35,.8,w)*.75);}
       else if(surface<2.5){vec2 g=fract(vRest.xy*26.+vec2(floor(vRest.y*52.)*.5,0.));diffuseColor.rgb*=.62+.5*step(.5,fract((vRest.x+vRest.y)*30.))*step(.5,fract((vRest.x-vRest.y)*30.));}
       else if(surface<3.5){float p=nn(vRest*7.);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(1.,.86,.93),smoothstep(.62,.68,p)*.8);}
       else if(surface<4.5){float c=abs(nn(vRest*5.5)-.5)+abs(nn(vRest*11.)-.5)*.35;crack=1.-smoothstep(.02,.075,c);diffuseColor.rgb=mix(diffuseColor.rgb*.30,tints[4],crack);}
       else{float c=abs(nn(vRest*6.)-.5);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(1.),(1.-smoothstep(.0,.05,c))*.6);}
      }
      if(shellAt>0.){if(vFinish.w<.05)discard;float n=hh(floor(vRest*92.));if(n<.18+shellAt*.74)discard;diffuseColor.rgb*=.66+.50*shellAt;diffuseColor.a=1.-shellAt*.55;}else diffuseColor.rgb*=1.-.45*smoothstep(.1,.4,vFinish.w);
      diffuseColor.rgb*=mix(vec3(ao*ao),vec3(1.),ao);`)
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor=clamp(vFinish.x+(shellAt>0.?.1:0.),.045,1.);if(surface>4.5&&coat>.5)roughnessFactor=.08;if(surface>1.5&&surface<2.5&&coat>.5)roughnessFactor=.42;')
      .replace('#include <lights_physical_fragment>', '#include <lights_physical_fragment>\n#ifdef USE_CLEARCOAT\nmaterial.clearcoat*=(1.-smoothstep(.05,.2,vFinish.w))*(1.-smoothstep(.45,.7,vFinish.x));\n#endif\n')
      .replace('#include <metalnessmap_fragment>', 'float metalnessFactor=vFinish.y;if(surface>1.5&&surface<2.5&&coat>.5)metalnessFactor=.75;')
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
      totalEmissiveRadiance+=diffuseColor.rgb*(vFinish.z*1.5+crack*2.2*(.8+.2*sin(time*2.+vRest.y*6.)));`)
      .replace('#include <opaque_fragment>', `float fres=pow(1.-saturate(dot(normalize(vViewPosition),normal)),2.6);outgoingLight+=rimTint*fres*.42*ao*(1.-.85*float(shellAt==0.)*smoothstep(.1,.3,vFinish.w))+diffuseColor.rgb*fres*.25;
      #include <opaque_fragment>`);
  };
  if (ownerFinish) {
    const compile = material.onBeforeCompile;
    material.onBeforeCompile = (shader) => {
      compile(shader);
      shader.fragmentShader = shader.fragmentShader.replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
        if(vFinish.x>.82){float weave=sin(vRest.x*220.)*sin(vRest.y*220.);normal=normalize(normal+vec3(dFdx(weave),dFdy(weave),0.)*.035);}`);
    };
  }
  material.customProgramCacheKey = () => `toy-${shell ? 'fur' : 'skin'}-${ownerFinish ? 'owner001' : 'standard'}`; material.userData.uniforms = uniforms; return material;
}

export function buildRig({ geometry, bones }, material, shells) {
  const map = {}, list = []; const spots = Object.fromEntries(bones.map(([n, , p]) => [n, p])), root = new THREE.Group();
  for (const [name, parent, p] of bones) { const b = new THREE.Bone(), q = parent ? spots[parent] : [0, 0, 0]; b.name = name; b.position.set(p[0] - q[0], p[1] - q[1], p[2] - q[2]); b.userData.rest = b.position.clone(); (parent ? map[parent] : root).add(b); map[name] = b; list.push(b); }
  root.updateMatrixWorld(true); const skeleton = new THREE.Skeleton(list), meshes = [];
  for (const m of [material, ...shells]) { const mesh = new THREE.SkinnedMesh(geometry, m); mesh.bind(skeleton, new THREE.Matrix4()); mesh.frustumCulled = false; mesh.castShadow = m === material; mesh.receiveShadow = true; mesh.renderOrder = meshes.length; root.add(mesh); meshes.push(mesh); }
  return { root, bones: map, spots, skeleton, meshes };
}
