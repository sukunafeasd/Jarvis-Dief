import * as THREE from 'three';
import { SVGLoader } from 'three/addons/loaders/SVGLoader.js';
import { mergeGeometries, mergeVertices } from 'three/addons/utils/BufferGeometryUtils.js';
import { TessellateModifier } from 'three/addons/modifiers/TessellateModifier.js';
import { OWNER_ART } from './owner001-art.js';

// The owner's contours are the source of truth. Depth is added behind them,
// without generating a replacement face, changing the clothes or rounding the spikes.
const SCALE = .003;
const colors = { skin: '#cbbcab', hair: '#a8d2e3', coat: '#f8f8f5', shirt: '#99ced0', pants: '#625c39', shoe: '#292b2b', eyeWhite: '#ffffff', pupil: '#151515' };
const point = (x, y, z = 0) => [(x - 194) * SCALE, (670 - y) * SCALE, z];
export const OWNER_BONES = [
  ['hips', null, point(194, 520)], ['chest', 'hips', point(194, 345)],
  ['neck', 'chest', point(194, 320)], ['head', 'neck', point(194, 280)],
  ['armR', 'chest', point(94, 355)], ['foreR', 'armR', point(85, 440)], ['handR', 'foreR', point(85, 535)],
  ['armL', 'chest', point(290, 355)], ['foreL', 'armL', point(300, 440)], ['handL', 'foreL', point(300, 535)],
  ['legR', 'hips', point(166, 525)], ['shinR', 'legR', point(166, 580)], ['footR', 'shinR', point(163, 637)],
  ['legL', 'hips', point(224, 525)], ['shinL', 'legL', point(224, 580)], ['footL', 'shinL', point(230, 637)],
  ['mouthClosed', 'head', point(194, 273, .15)], ['mouthOpen', 'head', point(194, 273, .15)],
  ['pupilR', 'head', point(157, 189, .15)], ['pupilL', 'head', point(230, 188, .15)],
];

export function buildOwner001() {
  const doc = new DOMParser().parseFromString(OWNER_ART, 'image/svg+xml');
  const svg = doc.documentElement;
  for (const node of svg.querySelectorAll('path,ellipse,circle,rect')) {
    for (const [name, color] of Object.entries(colors)) if (node.classList.contains(name)) node.setAttribute('fill', color);
    if (node.classList.contains('ink')) {
      node.setAttribute('stroke', '#242b2d'); node.setAttribute('stroke-width', '5');
      node.setAttribute('stroke-linejoin', 'round'); node.setAttribute('stroke-linecap', 'round');
    }
  }
  const { paths } = new SVGLoader().parse(new XMLSerializer().serializeToString(svg));
  const parts = [];
  paths.forEach((path, index) => {
    const node = path.userData.node, style = path.userData.style, cls = node.getAttribute('class') || '';
    let bone = index === 0 || index >= 19 ? 'head' : 'chest';
    if (cls.includes('lab-arm')) bone = cls.includes('left') ? 'armR' : 'armL';
    if (cls.includes('lab-leg')) bone = cls.includes('left') ? 'legR' : 'legL';
    if (node.parentNode.id === 'mouthClosed' || node.parentNode.id === 'mouthOpen') bone = node.parentNode.id;
    if (node.id === 'p1' || node.id === 'p2') bone = node.id === 'p1' ? 'pupilR' : 'pupilL';
    const facial = index >= 22;
    const z = index === 0 ? -.10 : index >= 19 ? .045 + (index - 19) * .002 : index * .003;
    const depth = facial ? .008 : cls.includes('hair') ? .11 : cls.includes('skin') ? .13 : .07;
    const roughness = cls.includes('coat') || cls.includes('pants') ? .88 : cls.includes('hair') ? .42 : .6;
    function relief(x, y) {
      if (index >= 21) return .11 * Math.sqrt(Math.max(0, 1 - ((x - 194) / 85) ** 2)) * Math.sqrt(Math.max(0, 1 - ((y - 210) / 115) ** 2));
      if (index === 0) return .07 * Math.max(0, 1 - ((x - 194) / 175) ** 2) * Math.max(0, 1 - ((y - 150) / 150) ** 2);
      return .06 * Math.max(0, 1 - ((x - 194) / 150) ** 2);
    }
    function add(geometry, color, stroke = false) {
      if (!stroke) { const old = geometry; geometry = new TessellateModifier(18, 4).modify(old); old.dispose(); }
      geometry.deleteAttribute('uv');
      const pos = geometry.attributes.position, count = pos.count;
      const rgb = new THREE.Color(color), c = [], finish = [], ao = [], region = [], indices = [], weights = [];
      for (let i = 0; i < count; i++) {
        const x = pos.getX(i), y = pos.getY(i);
        const localZ = pos.getZ(i) * SCALE;
        pos.setXYZ(i, (x - 194) * SCALE, (670 - y) * SCALE, localZ + z + relief(x,y) * THREE.MathUtils.clamp(1 + localZ / depth, 0, 1));
        let first = bone, second = bone, w = 0;
        if (/^arm/.test(bone)) { second = bone.replace('arm', 'fore'); w = THREE.MathUtils.smoothstep(y, 415, 465); }
        if (/^leg/.test(bone)) { second = bone.replace('leg', 'shin'); w = THREE.MathUtils.smoothstep(y, 555, 605); }
        c.push(rgb.r, rgb.g, rgb.b); finish.push(stroke ? .8 : roughness, 0, 0, 0); ao.push(1, 1, 1, 1); region.push(0, 0, 0, 0);
        indices.push(OWNER_BONES.findIndex(b => b[0] === first), OWNER_BONES.findIndex(b => b[0] === second), 0, 0); weights.push(1 - w, w, 0, 0);
      }
      // SVG has a downward Y axis: reverse winding after the reflection.
      if (geometry.index) geometry = geometry.toNonIndexed();
      const p = geometry.attributes.position.array;
      for (let i = 0; i < p.length; i += 9) for (let j = 0; j < 3; j++) [p[i + 3 + j], p[i + 6 + j]] = [p[i + 6 + j], p[i + 3 + j]];
      // Attributes must follow the same winding, including per-vertex skin weights.
      for (const [a, stride] of [[c, 3], [finish, 4], [ao, 4], [region, 4], [indices, 4], [weights, 4]])
        for (let i = 0; i < count; i += 3) for (let j = 0; j < stride; j++) [a[(i+1)*stride+j], a[(i+2)*stride+j]] = [a[(i+2)*stride+j], a[(i+1)*stride+j]];
      geometry.computeVertexNormals();
      for (const [name, array, size] of [['color', c, 3], ['finish', finish, 4], ['ao', ao, 4], ['region', region, 4], ['skinWeight', weights, 4]]) geometry.setAttribute(name, new THREE.Float32BufferAttribute(array, size));
      geometry.setAttribute('skinIndex', new THREE.Uint16BufferAttribute(indices, 4));
      if (!stroke) { geometry.deleteAttribute('normal'); const old = geometry; geometry = mergeVertices(old, .00001); geometry.computeVertexNormals(); old.dispose(); }
      else geometry = geometry.index ? geometry : (() => { const old = geometry, welded = mergeVertices(old, .00001); old.dispose(); return welded; })();
      parts.push(geometry);
    }
    if (style.fill && style.fill !== 'none') {
      for (const shape of path.toShapes()) {
        const geo = new THREE.ExtrudeGeometry(shape, { depth: depth / SCALE, bevelEnabled: !facial, bevelSize: facial ? 0 : 1.1, bevelThickness: facial ? 0 : 2.4, bevelSegments: 3, steps: 1, curveSegments: 10 });
        geo.translate(0, 0, -depth / SCALE); add(geo, style.fill);
      }
    }
    if (style.stroke && style.stroke !== 'none') for (const sub of path.subPaths) {
      const geo = SVGLoader.pointsToStroke(sub.getPoints(12), style, 6);
      if (geo) { geo.translate(0, 0, 4.5); add(geo, style.stroke, true); }
    }
  });
  const geometry = mergeGeometries(parts, false); parts.forEach(p => p.dispose());
  geometry.computeBoundingSphere(); geometry.computeBoundingBox();
  return { geometry, bones: OWNER_BONES };
}

// Keep the original sleepy eyes and frown. Only the supplied pupils and speaking
// mouth move; the generic mascot face must never replace this character's face.
export class OwnerFace {
  constructor(bones) { this.bones = bones; }
  update(face, dt, time, reduced) {
    const opening = reduced ? 0 : THREE.MathUtils.clamp(face.mouth || 0, 0, 1);
    this.bones.mouthOpen.scale.setScalar(opening > .18 ? 1 : .001);
    this.bones.mouthClosed.scale.setScalar(opening > .18 ? .001 : 1);
    for (const name of ['pupilR', 'pupilL']) {
      const b = this.bones[name]; b.position.copy(b.userData.rest);
      if (!reduced) { b.position.x += (face.look?.[0] || 0) * .009; b.position.y += (face.look?.[1] || 0) * .006; }
    }
  }
  dispose() {}
}
