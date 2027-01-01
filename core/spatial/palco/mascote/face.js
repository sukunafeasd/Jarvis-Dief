import * as THREE from 'three';

/* Faces: screens draw their expression; living eyes are glass spheres with real lids. */
const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
const SPECS = {
  original: { screen: { size: [.389, .279, .309], at: [0, 1.405, .115], arc: [1.75, 1.55] }, ink: '#7dffc0', style: 'soft' },
  byte: { screen: { flat: [.78, .50], at: [0, 1.46, .3185] }, ink: '#62e6ff', style: 'pixel' },
  mimi: { eyes: [[.178, 1.365, .318]], r: .100, tall: 1.18, iris: '#7a2f55', iris2: '#ff9fc9', lid: '#ef93bb', mouth: [0, 1.198, .428], size: .036, cat: true, brow: '#c9527f', blush: [.275, 1.232, .318] },
  ori: { eyes: [[.185, 1.455, .312]], r: .056, iris: '#ff9d2e', iris2: '#ffe08a', glow: 1.6, lid: '#241a17', mouth: [0, 1.246, .352], size: .036, blush: [.255, 1.305, .285] },
  nox: { eyes: [[0, 1.445, .238]], r: .172, iris: '#5b2be0', iris2: '#c4a5ff', glow: .55, slit: true, lid: '#2c1a52', mouth: [0, 1.150, .322], size: .070, fang: true, brow: '#120a24' },
  null: { eyes: [[.150, 1.672, .268]], r: .070, white: '#f3f6f8', iris: '#0a0b0d', iris2: '#3c444c', slit: true, glow: .5, lid: '#121418', mouth: [0, 1.520, .322], size: .062, fang: true, brow: '#0a0b0d' },
  nego: { eyes: [[.115, 1.458, .252]], r: .066, iris: '#1f9b57', iris2: '#8dffc0', lid: '#965a35', mouth: [0, 1.232, .283], size: .042, brows: false },
};
function irisMap({ iris, iris2, white = '#fdfdff', slit }) {
  const c = document.createElement('canvas'); c.width = c.height = 256; const g = c.getContext('2d'); g.fillStyle = white; g.fillRect(0, 0, 256, 256);
  // The front of the sphere sits at the middle of its map (u .25 is +z after the turn below).
  g.save(); g.translate(128, 128); g.scale(.5, 1); const R = 84, f = g.createRadialGradient(0, 14, 6, 0, 0, R); f.addColorStop(0, iris2); f.addColorStop(.62, iris); f.addColorStop(1, '#0a0610'); g.fillStyle = f; g.beginPath(); g.arc(0, 0, R, 0, 7); g.fill();
  g.strokeStyle = iris2; g.globalAlpha = .28; g.lineWidth = 2; for (let i = 0; i < 40; i++) { const a = i * .157; g.beginPath(); g.moveTo(Math.cos(a) * 36, Math.sin(a) * 36); g.lineTo(Math.cos(a) * 74, Math.sin(a) * 74); g.stroke(); } g.globalAlpha = 1;
  g.fillStyle = '#050308'; g.beginPath(); if (slit) g.ellipse(0, 0, 17, 62, 0, 0, 7); else g.arc(0, 0, 44, 0, 7); g.fill(); g.restore();
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.offset.x = 0; return t;
}
const EYE_STYLES = { eyes_pixel: 'pixel', eyes_heart: 'heart', eyes_void: 'void' };

export class Face {
  constructor(form, head, origin, { ink, eyes = 'eyes_matrix' } = {}) {
    const s = this.spec = SPECS[form]; this.form = form; this.group = new THREE.Group(); this.group.position.set(-origin[0], -origin[1], -origin[2]); head.add(this.group); this.own = []; this.state = { open: 1, happy: 0, mouth: 0, smile: .5, brow: 0, look: [0, 0], blush: .2, wink: 0 }; this.blink = 2 + Math.random() * 2;
    if (s.screen) { this.ink = eyes === 'eyes_matrix' ? s.ink : ink || s.ink; this.style = EYE_STYLES[eyes] || s.style; this.buildScreen(s.screen); } else this.buildEyes(s, eyes === 'eyes_matrix' ? null : ink);
  }
  keep(...x) { this.own.push(...x); return x[0]; }
  buildScreen(k) {
    const c = this.canvas = document.createElement('canvas'); c.width = 256; c.height = 176; const map = this.map = this.keep(new THREE.CanvasTexture(c)); map.colorSpace = THREE.SRGBColorSpace;
    let g; if (k.flat) g = new THREE.PlaneGeometry(k.flat[0], k.flat[1], 24, 16); else { g = new THREE.PlaneGeometry(1, 1, 36, 24); const p = g.attributes.position; for (let i = 0; i < p.count; i++) { const a = p.getX(i) * k.arc[0], b = p.getY(i) * k.arc[1]; p.setXYZ(i, Math.sin(a) * Math.cos(b) * k.size[0], Math.sin(b) * k.size[1], Math.cos(a) * Math.cos(b) * k.size[2]); } }
    const m = this.keep(new THREE.MeshBasicMaterial({ map, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false })); this.keep(g); const mesh = new THREE.Mesh(g, m); mesh.position.set(...k.at); mesh.renderOrder = 20;
    this.group.add(mesh); this.last = '';
  }
  buildEyes(s, tint) {
    const sphere = this.keep(new THREE.SphereGeometry(s.r, 32, 24)), map = this.keep(irisMap(tint ? { ...s, iris2: tint } : s)), eye = this.keep(new THREE.MeshPhysicalMaterial({ map, roughness: .08, clearcoat: 1, clearcoatRoughness: .02, emissive: '#fff', emissiveMap: map, emissiveIntensity: s.glow ? s.glow * .42 : .06 })), lid = this.keep(new THREE.MeshStandardMaterial({ color: s.lid, roughness: .75 })), shine = this.keep(new THREE.MeshBasicMaterial({ color: '#fff', toneMapped: false })), half = this.keep(new THREE.SphereGeometry(s.r * 1.055, 28, 12, 0, Math.PI * 2, 0, Math.PI / 2)), dot = this.keep(new THREE.SphereGeometry(s.r * .15, 12, 10)), line = this.keep(new THREE.MeshBasicMaterial({ color: s.glow ? s.iris2 : '#3a1526' })), arc = this.keep(new THREE.TorusGeometry(s.r * .80, s.r * .13, 8, 24, Math.PI * .86));
    const spots = s.eyes[0][0] === 0 ? [s.eyes[0]] : [s.eyes[0], [-s.eyes[0][0], s.eyes[0][1], s.eyes[0][2]]];
    this.eyes = spots.map((p, i) => {
      const side = spots.length === 1 ? 0 : i ? -1 : 1, g = new THREE.Group(); g.position.set(...p); g.scale.y = s.tall || 1; g.rotation.y = side * .20; this.group.add(g);
      const ball = new THREE.Mesh(sphere, eye), top = new THREE.Mesh(half, lid), low = new THREE.Mesh(half, lid), a = new THREE.Mesh(dot, shine), b = new THREE.Mesh(dot, shine), happy = new THREE.Mesh(arc, line); ball.rotation.y = -Math.PI / 2; const gaze = new THREE.Group(); gaze.add(ball); a.position.set(-s.r * .34, s.r * .40, s.r * .84); b.position.set(s.r * .30, -s.r * .30, s.r * .90); b.scale.setScalar(.5); happy.position.set(0, -s.r * .25, s.r * .92); happy.rotation.z = Math.PI * .07; happy.scale.y = .8; g.add(gaze, top, low, a, b, happy);
      let brow = null; if (s.brow) { brow = new THREE.Mesh(this.keep(new THREE.CapsuleGeometry(s.r * .10, s.r * (side ? 1.0 : 1.5), 4, 10)), this.keep(new THREE.MeshStandardMaterial({ color: s.brow, roughness: .9 }))); brow.position.set(0, s.r * 1.28, s.r * .72); g.add(brow); }
      return { g, gaze, top, low, a, b, happy, brow, side };
    });
    if (s.mouth) {
      const g = this.mouth = new THREE.Group(); g.position.set(...s.mouth); this.group.add(g); const dark = this.keep(new THREE.MeshBasicMaterial({ color: this.form === 'null' || this.form === 'nox' ? '#f3f0ff' : '#5a1f2e' })), hole = this.keep(new THREE.MeshStandardMaterial({ color: '#3a0d18', roughness: .9 })), tongue = this.keep(new THREE.MeshStandardMaterial({ color: '#f2708f', roughness: .5 })), z = s.size;
      const curve = (dx, w, h) => new THREE.Mesh(this.keep(new THREE.TubeGeometry(new THREE.QuadraticBezierCurve3(new THREE.Vector3(dx - w, 0, 0), new THREE.Vector3(dx, -h, z * .25), new THREE.Vector3(dx + w, 0, 0)), 14, z * .11, 6)), dark);
      this.lines = s.cat ? [curve(-z * .85, z * .85, z * 1.0), curve(z * .85, z * .85, z * 1.0)] : [curve(0, z * 1.35, z * 1.3)]; g.add(...this.lines); this.hole = new THREE.Mesh(this.keep(new THREE.SphereGeometry(z, 20, 14)), hole); this.hole.scale.z = .35; const tn = new THREE.Mesh(this.keep(new THREE.SphereGeometry(z * .62, 14, 10)), tongue); tn.position.set(0, -z * .42, z * .25); tn.scale.y = .6; this.hole.add(tn); this.hole.position.y = -z * .35; g.add(this.hole);
      if (s.fang) for (const x of [-1, 1]) { const f = new THREE.Mesh(this.keep(new THREE.ConeGeometry(z * .13, z * .42, 8)), this.keep(new THREE.MeshStandardMaterial({ color: '#fff', roughness: .3 }))); f.rotation.x = Math.PI; f.position.set(x * z * .72, -z * .55, z * .14); g.add(f); }
    }
    if (s.blush) { const c = document.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d'), f = g.createRadialGradient(32, 32, 2, 32, 32, 31); f.addColorStop(0, '#ff5f86'); f.addColorStop(1, '#ff5f8600'); g.fillStyle = f; g.fillRect(0, 0, 64, 64); this.blush = this.keep(new THREE.MeshBasicMaterial({ map: this.keep(new THREE.CanvasTexture(c)), transparent: true, depthWrite: false, opacity: .3 })); for (const x of [-1, 1]) { const m = new THREE.Mesh(this.keep(new THREE.PlaneGeometry(.17, .11)), this.blush); m.position.set(s.blush[0] * x, s.blush[1], s.blush[2] + .045); m.rotation.y = x * .62; m.renderOrder = 18; this.group.add(m); } }
  }
  update(target, dt, now, reduced) {
    const s = this.state, k = 1 - Math.exp(-dt * 13); for (const key of ['open', 'happy', 'mouth', 'smile', 'brow', 'blush']) s[key] += ((target[key] ?? 0) - s[key]) * k; s.wink += ((target.wink || 0) - s.wink) * k; s.look = s.look.map((v, i) => v + ((target.look?.[i] || 0) - v) * k);
    this.blink -= dt; if (this.blink < 0) this.blink = 2.2 + Math.random() * 3.4; const shut = reduced ? 0 : this.blink < .16 ? Math.sin(this.blink / .16 * Math.PI) : 0, open = clamp(s.open * (1 - shut), 0, 1.2);
    if (this.canvas) return this.draw(s, open, target, now);
    const r = this.spec.r;
    this.eyes.forEach((e) => {
      const o = clamp(open * (e.side === -1 ? 1 - s.wink : 1), 0, 1.2), smiling = s.happy > .5 || (e.side === -1 && s.wink > .6); const asleep = !smiling && o < .14; e.happy.visible = smiling || asleep; e.happy.rotation.z = Math.PI * (asleep ? 1.07 : .07); e.happy.position.y = this.spec.r * (asleep ? .18 : -.25); e.happy.scale.y = asleep ? .5 : .8; e.gaze.visible = e.a.visible = e.b.visible = !smiling && !asleep; e.top.visible = e.low.visible = !smiling && o < .97;
      e.gaze.rotation.set(-s.look[1] * .5, s.look[0] * .6 - e.side * .10, 0); e.top.rotation.x = -.55 + (1 - o) * 1.95; e.low.rotation.x = Math.PI + .55 - (1 - o) * .55; e.a.visible &&= o > .35; e.b.visible &&= o > .35; e.g.scale.x = 1 + (o - 1) * .15;
      if (e.brow) { e.brow.rotation.z = Math.PI / 2 + (e.side || 0) * s.brow * -.55; e.brow.position.y = r * (1.28 + s.brow * .16 + (o - 1) * .3); e.brow.visible = Math.abs(s.brow) > .12; }
    });
    if (this.mouth) { const m = clamp(s.mouth); this.hole.visible = m > .06; this.hole.scale.set(.62 + m * .30, Math.max(.05, m * 1.05), .35); for (const l of this.lines) { l.scale.y = s.smile; l.visible = this.spec.cat || m < .30; l.position.y = s.smile < 0 ? -.012 : 0; } }
    if (this.blush) this.blush.opacity = s.blush * .85;
  }
  draw(s, open, target, now) {
    const pixel = this.style === 'pixel', key = [open.toFixed(2), s.happy.toFixed(1), s.mouth.toFixed(1), s.smile.toFixed(1), s.brow.toFixed(1), s.look.map((v) => v.toFixed(2)), s.wink.toFixed(1), target.glitch || target.rainbow ? Math.floor(now * 14) : 0].join(); if (key === this.last) return; this.last = key;
    const g = this.canvas.getContext('2d'), W = 256, H = 176; g.clearRect(0, 0, W, H); g.save(); const ink = target.rainbow ? `hsl(${now * 220 % 360} 95% 66%)` : this.ink; g.fillStyle = g.strokeStyle = ink; g.shadowColor = ink; g.shadowBlur = pixel ? 5 : 13; g.lineCap = g.lineJoin = 'round'; if (target.glitch) g.translate((Math.sin(Math.floor(now * 14) * 78.2) * 10), 0);
    const lx = s.look[0] * 15, ly = -s.look[1] * 11, cat = this.form === 'byte' ? 58 : 50;
    for (const e of [-1, 1]) {
      const x = W / 2 + e * cat + lx, y = 72 + ly, wink = e === 1 ? s.wink : 0, o = clamp(open * (1 - wink), .06, 1.2), happy = s.happy > .5 || wink > .6; g.lineWidth = 9;
      if (happy) { if (pixel) for (const [a, b] of [[-3, 1], [-2, 0], [-1, -1], [0, -1.4], [1, -1], [2, 0], [3, 1]]) g.fillRect(x + a * 8 - 4, y + b * 9, 9, 9); else { g.beginPath(); g.arc(x, y + 12, 21, Math.PI * 1.13, Math.PI * 1.87); g.stroke(); } }
      else if (this.style === 'heart') { const q = 22 * o; g.beginPath(); g.moveTo(x, y + q); g.bezierCurveTo(x - q * 1.7, y - q * .1, x - q * .8, y - q * 1.3, x, y - q * .35); g.bezierCurveTo(x + q * .8, y - q * 1.3, x + q * 1.7, y - q * .1, x, y + q); g.fill(); }
      else if (this.style === 'void') { g.beginPath(); g.ellipse(x, y, 21, 27 * o, 0, 0, 7); g.stroke(); g.beginPath(); g.ellipse(x, y, 7, 9 * o, 0, 0, 7); g.fill(); }
      else if (pixel) { const h = Math.max(7, Math.round(5 * o) * 9.4); g.fillRect(x - 21, y - h / 2, 42, h); g.shadowBlur = 0; g.clearRect(x - 14 + lx * .3, y - h / 2 + 7, 9, Math.min(9, h - 10)); }
      else { g.beginPath(); g.ellipse(x, y, 19, 27 * o, 0, 0, 7); g.fill(); g.shadowBlur = 0; g.globalCompositeOperation = 'destination-out'; g.beginPath(); g.ellipse(x - 6, y - 10 * o, 5.5, 7 * o, 0, 0, 7); g.fill(); g.globalCompositeOperation = 'source-over'; g.shadowBlur = 13; }
      if (Math.abs(s.brow) > .12) { g.lineWidth = 7; g.beginPath(); g.moveTo(x - 23, y - 39 + e * -s.brow * -11 * -1); g.lineTo(x + 23, y - 39 + e * s.brow * -11); g.stroke(); }
    }
    const mx = W / 2 + lx * .5, my = 124 + ly * .4, m = clamp(s.mouth); g.lineWidth = 7; if (m > .12) { g.beginPath(); if (pixel) g.fillRect(mx - 22, my - 5, 44, 8 + Math.round(m * 3) * 8); else { g.ellipse(mx, my, 17 + m * 4, 5 + m * 15, 0, 0, 7); g.fill(); } } else if (pixel) { g.fillRect(mx - 24, my, 48, 7); if (s.smile > .3) { g.fillRect(mx - 32, my - 8, 8, 8); g.fillRect(mx + 24, my - 8, 8, 8); } if (s.smile < -.3) { g.fillRect(mx - 32, my + 7, 8, 8); g.fillRect(mx + 24, my + 7, 8, 8); } } else { g.beginPath(); g.moveTo(mx - 20, my); g.quadraticCurveTo(mx, my + 17 * s.smile, mx + 20, my); g.stroke(); }
    if (s.blush > .45 && !pixel) { g.globalAlpha = (s.blush - .3) * .8; g.fillStyle = '#ff7fa8'; g.shadowColor = '#ff7fa8'; for (const e of [-1, 1]) { g.beginPath(); g.ellipse(W / 2 + e * 88, 104, 13, 8, 0, 0, 7); g.fill(); } }
    if (this.form === 'byte') { g.globalAlpha = .13; g.globalCompositeOperation = 'destination-out'; for (let y = 0; y < H; y += 4) g.fillRect(0, y, W, 1.4); }
    g.restore(); this.map.needsUpdate = true;
  }
  dispose() { for (const x of this.own) x.dispose(); this.group.removeFromParent(); }
}
