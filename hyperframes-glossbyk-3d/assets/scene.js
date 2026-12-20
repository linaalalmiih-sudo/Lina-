// GLOSS BY K — scène 3D (Three.js) pilotée par le temps HyperFrames.
// Tout est une fonction pure du temps t : aucune horloge, aucun Math.random().
import * as THREE from './lib/three.module.min.js';
import { RoomEnvironment } from './lib/RoomEnvironment.js';
import SIL from './sil.js';

// ---------- helpers ----------
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const ramp = (t, a, b) => clamp((t - a) / (b - a));
const io = (x) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2);
const out3 = (x) => 1 - Math.pow(1 - x, 3);
const in3 = (x) => x * x * x;
const back = (x, s = 1.7) => 1 + (s + 1) * Math.pow(x - 1, 3) + s * Math.pow(x - 1, 2);
const lerp = (a, b, k) => a + (b - a) * k;
function mulberry32(a) {
  return function () {
    a |= 0; a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
const rnd = mulberry32(72);

const COL = {
  cream: 0xf6efe6, plum: 0x5e2b33, gold: 0xc8963e, goldHi: 0xffd98a, ivory: 0xf1e4d1, black: 0x1c1716,
};

// ---------- renderer ----------
const canvas = document.getElementById('gl');
const W = 1920, H = 1080;
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(1);
renderer.setSize(W, H, false);
renderer.setClearColor(0x000000, 0);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.05;
renderer.outputColorSpace = THREE.SRGBColorSpace;

const scene = new THREE.Scene();
const pmrem = new THREE.PMREMGenerator(renderer);
scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
scene.environmentIntensity = 0.75;
const key = new THREE.DirectionalLight(0xfff1dd, 1.6); key.position.set(4, 6, 6); scene.add(key);
const rim = new THREE.DirectionalLight(0xd8e4ff, 0.9); rim.position.set(-6, 3, -4); scene.add(rim);
scene.add(new THREE.AmbientLight(0xffffff, 0.25));

const camera = new THREE.PerspectiveCamera(35, W / H, 0.05, 100);
const D = 7.05; // distance qui cadre le tube (3,2 u) sur ~72 % de la hauteur

// ---------- textures ----------
const texLoader = new THREE.TextureLoader();
const loadTex = (url) => new Promise((res, rej) => texLoader.load(url, (t) => { t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; res(t); }, undefined, rej));

// ---------- tube 3D (silhouette du vrai tube + étiquette) ----------
const TUBE_H = 3.2, PX = TUBE_H / SIL.h; // 1 px image = PX unités
const TUBE_W = SIL.w * PX;
function tubeGeometry() {
  const rows = SIL.rows.map((r, i) => (r ? { v: i / (SIL.rows.length - 1), l: r[0], r: r[1] } : null)).filter(Boolean);
  const M = 64; // segments autour (multiple de 4 : ±90° tombent sur des sommets)
  const pos = [], uv = [], idx = [];
  rows.forEach((row) => {
    const cx = (row.l + row.r) / 2, hw = (row.r - row.l) / 2;
    // aplati côté sertissage (haut), rond côté bouchon (bas)
    let f = 0.07 + 0.93 * (row.v < 0.05 ? 0 : io(clamp((row.v - 0.05) / 0.72)));
    if (row.v > 0.8) f = 1;
    for (let k = 0; k <= M; k++) {
      const th = -Math.PI + (2 * Math.PI * k) / M;
      const s = Math.sin(th), c = Math.cos(th);
      pos.push((cx - 0.5 + hw * s) * TUBE_W, (0.5 - row.v) * TUBE_H, hw * TUBE_W * f * c);
      const front = c >= -1e-6;
      const u = front ? cx + hw * s * 0.975 : row.l + (row.r - row.l) * 0.1;
      uv.push(u, 1 - row.v);
    }
  });
  const stride = M + 1;
  for (let i = 0; i < rows.length - 1; i++) for (let k = 0; k < M; k++) {
    const a = i * stride + k, b = a + 1, c = a + stride, d = c + 1;
    idx.push(a, c, b, b, c, d);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(idx); g.computeVertexNormals();
  return { g, rows };
}

// ---------- ruban plat le long d'une courbe ----------
function ribbonGeometry(points, widthDirs, halfW) {
  const pos = [], idx = [];
  points.forEach((p, i) => {
    const w = widthDirs[i];
    pos.push(p.x - w.x * halfW, p.y - w.y * halfW, p.z - w.z * halfW);
    pos.push(p.x + w.x * halfW, p.y + w.y * halfW, p.z + w.z * halfW);
  });
  for (let i = 0; i < points.length - 1; i++) { const a = 2 * i; idx.push(a, a + 2, a + 1, a + 1, a + 2, a + 3); }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setIndex(idx); g.computeVertexNormals();
  g.userData.segs = points.length - 1;
  return g;
}
function setReveal(g, a, b) {
  const n = g.userData.segs; const i0 = Math.floor(clamp(a) * n), i1 = Math.floor(clamp(b) * n);
  g.setDrawRange(6 * i0, Math.max(0, 6 * (i1 - i0)));
}

// ---------- particules étincelles (shader simple) ----------
function sparkMaterial(color, size) {
  return new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    uniforms: { uColor: { value: new THREE.Color(color) }, uSize: { value: size } },
    vertexShader: `attribute float alpha; varying float vA; uniform float uSize;
      void main(){ vA = alpha; vec4 mv = modelViewMatrix * vec4(position,1.0);
      gl_PointSize = uSize * alpha / max(0.1, -mv.z); gl_Position = projectionMatrix * mv; }`,
    fragmentShader: `uniform vec3 uColor; varying float vA;
      void main(){ vec2 d = gl_PointCoord - 0.5; float r = length(d); if (r > 0.5) discard;
      float k = smoothstep(0.5, 0.0, r); gl_FragColor = vec4(uColor * (0.6 + 0.8 * k), k * vA); }`,
  });
}

// ===================================================================
// Construction
// ===================================================================
const world = { };
async function build() {
  await document.fonts.load('800 200px Montserrat');
  await document.fonts.load('600 40px Montserrat');
  const labelTex = await loadTex('assets/img/tube-gen.webp');

  // ---------- tube ----------
  const { g: tg, rows } = tubeGeometry();
  const tubeMat = new THREE.MeshPhysicalMaterial({
    map: labelTex, roughness: 0.6, metalness: 0.05, clearcoat: 0.35, clearcoatRoughness: 0.45,
    transparent: true, envMapIntensity: 0.5,
  });
  const tube = new THREE.Mesh(tg, tubeMat);
  // fond du bouchon
  const last = rows[rows.length - 1];
  const capR = (last.r - last.l) / 2 * TUBE_W;
  const capDisc = new THREE.Mesh(new THREE.CircleGeometry(capR, 48), new THREE.MeshStandardMaterial({ color: 0x141111, roughness: 0.5, transparent: true }));
  capDisc.rotation.x = Math.PI / 2; capDisc.position.set(((last.l + last.r) / 2 - 0.5) * TUBE_W, (0.5 - last.v) * TUBE_H, 0);
  tube.add(capDisc);
  const tubeRoot = new THREE.Group(); tubeRoot.add(tube); scene.add(tubeRoot);
  world.tube = tube; world.tubeRoot = tubeRoot; world.tubeMats = [tubeMat, capDisc.material];

  // ---------- papier (scène 1) ----------
  const paperGroup = new THREE.Group(); scene.add(paperGroup); world.paperGroup = paperGroup;
  const pc = document.createElement('canvas'); pc.width = pc.height = 2048;
  const P = pc.getContext('2d');
  const PS = 14; const toPx = (x) => (x / PS + 0.5) * 2048;
  P.fillStyle = '#F7F1E8'; P.fillRect(0, 0, 2048, 2048);
  P.fillStyle = 'rgba(120,90,70,0.22)';
  for (let x = -7; x <= 7; x += 0.25) for (let z = -7; z <= 7; z += 0.25) { P.beginPath(); P.arc(toPx(x), toPx(z), 1.6, 0, Math.PI * 2); P.fill(); }
  // ligne de cote + mesure
  P.strokeStyle = 'rgba(160,111,28,0.55)'; P.lineWidth = 2.2;
  const cx1 = toPx(1.05); P.beginPath(); P.moveTo(cx1, toPx(-1.6)); P.lineTo(cx1, toPx(1.6)); P.stroke();
  [-1.6, 1.6].forEach((z) => { P.beginPath(); P.moveTo(cx1 - 14, toPx(z)); P.lineTo(cx1 + 14, toPx(z)); P.stroke(); });
  P.save(); P.translate(cx1 + 34, toPx(0)); P.rotate(Math.PI / 2); P.fillStyle = 'rgba(160,111,28,0.8)'; P.font = '600 30px Montserrat'; P.textAlign = 'center'; P.fillText('100 ml', 0, 0); P.restore();
  P.strokeStyle = 'rgba(160,111,28,0.35)'; P.beginPath(); P.moveTo(toPx(-1.4), toPx(1.95)); P.lineTo(toPx(1.4), toPx(1.95)); P.stroke();
  // nuancier
  ['#5E2B33', '#C8963E', '#EFE3D2', '#1C1716'].forEach((c, i) => { P.fillStyle = c; P.fillRect(toPx(-2.3), toPx(-1.4 + i * 0.32), 46, 30); P.strokeStyle = 'rgba(0,0,0,0.08)'; P.strokeRect(toPx(-2.3), toPx(-1.4 + i * 0.32), 46, 30); });
  const paperTex = new THREE.CanvasTexture(pc); paperTex.colorSpace = THREE.SRGBColorSpace; paperTex.anisotropy = 8;
  const paper = new THREE.Mesh(new THREE.PlaneGeometry(PS, PS), new THREE.MeshStandardMaterial({ map: paperTex, roughness: 0.95, transparent: true }));
  paper.rotation.x = -Math.PI / 2; paperGroup.add(paper);

  // contour du tube (posé à plat) → chemin du crayon
  const left = rows.map((r) => new THREE.Vector3((r.l - 0.5) * TUBE_W, 0.004, (r.v - 0.5) * TUBE_H));
  const right = rows.map((r) => new THREE.Vector3((r.r - 0.5) * TUBE_W, 0.004, (r.v - 0.5) * TUBE_H)).reverse();
  const loop = [...left, ...right, left[0].clone()];
  const curve = new THREE.CatmullRomCurve3(loop, false, 'catmullrom', 0.1);
  const NS = 700; const pts = curve.getSpacedPoints(NS);
  const wd = pts.map((p, i) => { const q = pts[Math.min(NS, i + 1)], o = pts[Math.max(0, i - 1)]; const tg2 = q.clone().sub(o).normalize(); return new THREE.Vector3(-tg2.z, 0, tg2.x); });
  world.strokePts = pts;
  const coreG = ribbonGeometry(pts, wd, 0.02), glowG = ribbonGeometry(pts.map((p) => p.clone().setY(0.003)), wd, 0.075);
  const core = new THREE.Mesh(coreG, new THREE.MeshBasicMaterial({ color: 0xb98232, transparent: true, side: THREE.DoubleSide }));
  const glow = new THREE.Mesh(glowG, new THREE.MeshBasicMaterial({ color: 0xe8c27a, transparent: true, opacity: 0.3, depthWrite: false, side: THREE.DoubleSide }));
  paperGroup.add(glow, core); world.strokeCore = core; world.strokeGlow = glow;

  // « 72h » écrit au crayon
  const wc = document.createElement('canvas'); wc.width = 1024; wc.height = 512; world.writeCanvas = wc;
  const wTex = new THREE.CanvasTexture(wc); wTex.colorSpace = THREE.SRGBColorSpace; world.writeTex = wTex;
  const write = new THREE.Mesh(new THREE.PlaneGeometry(1.3, 0.65), new THREE.MeshBasicMaterial({ map: wTex, transparent: true, depthWrite: false }));
  write.rotation.x = -Math.PI / 2; write.position.set(0, 0.006, -0.42); paperGroup.add(write); world.write = write;

  // étincelles du tracé
  const NSP = 260; const spPos = new Float32Array(NSP * 3), spA = new Float32Array(NSP);
  const spG = new THREE.BufferGeometry(); spG.setAttribute('position', new THREE.BufferAttribute(spPos, 3)); spG.setAttribute('alpha', new THREE.BufferAttribute(spA, 1));
  const sparks = new THREE.Points(spG, sparkMaterial(0xffd27a, 60)); paperGroup.add(sparks);
  world.sparks = { g: spG, pos: spPos, a: spA, seeds: Array.from({ length: NSP }, () => [rnd(), rnd(), rnd(), rnd()]) };

  // crayon
  const pencil = new THREE.Group();
  const body = new THREE.Mesh(new THREE.CylinderGeometry(0.075, 0.075, 1.75, 6), new THREE.MeshPhysicalMaterial({ color: COL.plum, roughness: 0.3, clearcoat: 1, metalness: 0.1 }));
  body.position.y = 0.26 + 0.875;
  const wood = new THREE.Mesh(new THREE.CylinderGeometry(0.075, 0.018, 0.24, 6), new THREE.MeshStandardMaterial({ color: 0xe8c79c, roughness: 0.8 }));
  wood.position.y = 0.04 + 0.12 + 0.02;
  const lead = new THREE.Mesh(new THREE.CylinderGeometry(0.018, 0.0, 0.06, 12), new THREE.MeshStandardMaterial({ color: 0xc8963e, metalness: 0.9, roughness: 0.3 }));
  lead.position.y = 0.03;
  const fer = new THREE.Mesh(new THREE.CylinderGeometry(0.079, 0.079, 0.16, 24), new THREE.MeshStandardMaterial({ color: COL.gold, metalness: 1, roughness: 0.3 }));
  fer.position.y = 0.26 + 1.75 + 0.08;
  const eraser = new THREE.Mesh(new THREE.CylinderGeometry(0.074, 0.074, 0.12, 24), new THREE.MeshStandardMaterial({ color: 0xead6c4, roughness: 0.9 }));
  eraser.position.y = 0.26 + 1.75 + 0.16 + 0.06;
  pencil.add(body, wood, lead, fer, eraser); scene.add(pencil); world.pencil = pencil;

  // ---------- anneaux (scène 2) ----------
  const rings = new THREE.Group(); scene.add(rings); world.rings = [];
  [[3.7, 0xf0dfc6], [2.9, 0xe2c08c], [2.15, 0xc99a55], [1.45, 0x8a4a3f]].forEach(([r, c], i) => {
    const m = new THREE.Mesh(new THREE.CircleGeometry(r, 96), new THREE.MeshBasicMaterial({ color: c, transparent: true, depthWrite: false }));
    m.position.z = -1.6 + i * 0.02; rings.add(m); world.rings.push(m);
  });
  world.ringGroup = rings;

  // ---------- rubans (scène 3) ----------
  const ribbonGroup = new THREE.Group(); scene.add(ribbonGroup); world.ribbonGroup = ribbonGroup; world.ribbons = [];
  const ribbonDefs = [
    { color: COL.plum, metal: 0.25, rough: 0.35, a0: 0.0, turns: 1.35, ph: 0.0, r0: 1.05, y0: -1.9, y1: 1.7 },
    { color: COL.gold, metal: 0.85, rough: 0.28, a0: 2.1, turns: 1.2, ph: 1.7, r0: 1.25, y0: -1.5, y1: 2.0 },
    { color: 0xf4e9da, metal: 0.0, rough: 0.45, a0: 4.0, turns: 1.1, ph: 3.1, r0: 1.45, y0: -2.0, y1: 1.4 },
  ];
  ribbonDefs.forEach((d) => {
    const N = 360; const ps = [], ws = [];
    for (let i = 0; i <= N; i++) {
      const s = i / N; const a = d.a0 + s * d.turns * Math.PI * 2;
      const R = d.r0 + 0.38 * Math.sin(Math.PI * 2 * s * 1.5 + d.ph) + 0.25 * Math.sin(s * 9 + d.ph);
      const y = lerp(d.y0, d.y1, s) + 0.28 * Math.sin(s * 7 + d.ph);
      ps.push(new THREE.Vector3(R * Math.cos(a), y, R * Math.sin(a)));
    }
    ps.forEach((p, i) => {
      const q = ps[Math.min(N, i + 1)], o = ps[Math.max(0, i - 1)]; const T = q.clone().sub(o).normalize();
      const Y = new THREE.Vector3(0, 1, 0); const w = Y.sub(T.clone().multiplyScalar(T.y)).normalize();
      w.applyAxisAngle(T, 0.9 * Math.sin((i / N) * Math.PI * 4 + d.ph));
      ws.push(w);
    });
    const g = ribbonGeometry(ps, ws, 0.15);
    const m = new THREE.Mesh(g, new THREE.MeshPhysicalMaterial({ color: d.color, metalness: d.metal, roughness: d.rough, clearcoat: 0.6, side: THREE.DoubleSide }));
    ribbonGroup.add(m); world.ribbons.push(m);
  });

  // perles d'or + gouttes
  const parts = new THREE.Group(); scene.add(parts); world.parts = [];
  const pearlMat = new THREE.MeshStandardMaterial({ color: 0xd9a54b, metalness: 0.9, roughness: 0.22 });
  const dropMat = new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: 0.04, metalness: 0, transparent: true, opacity: 0.45, clearcoat: 1, envMapIntensity: 2.2 });
  for (let i = 0; i < 18; i++) {
    const isPearl = i % 3 !== 0;
    const r = isPearl ? 0.05 + rnd() * 0.06 : 0.08 + rnd() * 0.07;
    const m = new THREE.Mesh(new THREE.SphereGeometry(r, 24, 18), isPearl ? pearlMat : dropMat);
    if (!isPearl) m.scale.y = 1.25;
    const base = new THREE.Vector3(-5.4 + rnd() * 5.3, -2.3 + rnd() * 4.6, -1.8 + rnd() * 3.0);
    parts.add(m); world.parts.push({ m, base, ph: rnd() * 6.28, sp: 0.4 + rnd() * 0.6 });
  }
  world.partGroup = parts;

  // ---------- disques empilés (scène 4) ----------
  const stack = new THREE.Group(); scene.add(stack); world.stack = stack; world.discs = [];
  [[COL.plum, 0.2, 0.35], [COL.gold, 0.9, 0.3], [0xefe3d2, 0.0, 0.5], [COL.black, 0.1, 0.45]].forEach(([c, met, ro]) => {
    const g = new THREE.CylinderGeometry(1.0, 1.0, 0.34, 96, 1);
    const m = new THREE.Mesh(g, new THREE.MeshPhysicalMaterial({ color: c, metalness: met, roughness: ro, clearcoat: 0.8, clearcoatRoughness: 0.2 }));
    stack.add(m); world.discs.push(m);
  });

  renderer.compile(scene, camera);
}

// ===================================================================
// Rendu à l'instant t
// ===================================================================
function drawWriting(p) {
  const c = world.writeCanvas, x = c.getContext('2d');
  x.clearRect(0, 0, c.width, c.height);
  if (p <= 0) return;
  x.save(); x.beginPath(); x.rect(0, 0, 90 + p * 860, c.height); x.clip();
  x.font = '800 300px Montserrat'; x.textAlign = 'center'; x.textBaseline = 'middle';
  x.lineJoin = 'round';
  x.shadowColor = 'rgba(255,210,120,0.9)'; x.shadowBlur = 28;
  x.strokeStyle = '#C8963E'; x.lineWidth = 9; x.strokeText('72h', 512, 270);
  x.shadowBlur = 0; x.strokeStyle = '#8A5A1A'; x.lineWidth = 3; x.strokeText('72h', 512, 270);
  x.restore();
  world.writeTex.needsUpdate = true;
}

function strokeTip(k) { const pts = world.strokePts; const i = clamp(k) * (pts.length - 1); const a = Math.floor(i), b = Math.min(pts.length - 1, a + 1); return pts[a].clone().lerp(pts[b], i - a); }

const camKeys = [
  [0.0, new THREE.Vector3(2.7, 2.0, 3.4), new THREE.Vector3(0.3, 0, 0.6)],
  [1.6, new THREE.Vector3(-2.2, 2.3, 2.5), new THREE.Vector3(-0.1, 0, 0.1)],
  [3.0, new THREE.Vector3(-0.9, 3.2, 2.3), new THREE.Vector3(0, 0, -0.3)],
];
function sceneOneCamera(t) {
  if (t < 3.0) {
    const i = t < 1.6 ? 0 : 1; const [ta, pa, la] = camKeys[i], [tb, pb, lb] = camKeys[i + 1];
    const k = io(ramp(t, ta, tb));
    camera.up.set(0, 1, 0); camera.position.copy(pa).lerp(pb, k); camera.lookAt(la.clone().lerp(lb, k));
  } else {
    const k = io(ramp(t, 3.0, 4.6)); const [, pa, la] = camKeys[2];
    const pb = new THREE.Vector3(0, D, 0.0001), lb = new THREE.Vector3(0, 0, 0);
    camera.up.set(0, 1 - k, -k).normalize();
    // arc : on monte en hauteur plus vite qu'on ne recentre
    camera.position.set(lerp(pa.x, pb.x, k), lerp(pa.y, pb.y, out3(k)), lerp(pa.z, pb.z, k));
    camera.lookAt(la.clone().lerp(lb, k));
  }
}

function setOpacity(mats, o) { mats.forEach((m) => { m.opacity = o; m.visible = o > 0.002; }); }

export function renderAt(t) {
  const S1_END = 4.6;
  // ---------------- scène 1 : croquis ----------------
  const inS1 = t < S1_END;
  world.paperGroup.visible = inS1;
  world.pencil.visible = t < 4.25;
  if (inS1) {
    sceneOneCamera(t);
    const ks = io(ramp(t, 0.25, 2.75));
    setReveal(world.strokeCore.geometry, 0, ks); setReveal(world.strokeGlow.geometry, 0, ks);
    const fade = 1 - ramp(t, 4.2, 4.55);
    world.strokeCore.material.opacity = fade; world.strokeGlow.material.opacity = (0.3 + 0.4 * Math.max(0, 1 - Math.abs(t - 3.95) / 0.35)) * fade;
    world.paperGroup.children[0].material.opacity = 1 - ramp(t, 4.1, 4.55);
    const kw = ramp(t, 2.85, 3.75); drawWriting(kw); world.write.material.opacity = 1 - ramp(t, 4.05, 4.4);

    // crayon
    let tip;
    if (t < 2.8) tip = strokeTip(ks);
    else if (t < 3.8) { const p = kw; tip = new THREE.Vector3(lerp(-0.55, 0.62, p), 0.004, -0.42 + 0.12 * Math.sin(p * Math.PI * 7)); }
    else tip = new THREE.Vector3(0.62, 0.004, -0.42);
    const lift = in3(ramp(t, 3.8, 4.25)) * 3.5 + (t < 0.25 ? (1 - out3(ramp(t, 0, 0.25))) * 1.2 : 0);
    world.pencil.position.set(tip.x + lift * 0.6, tip.y + lift, tip.z + lift * 0.5);
    const dir = new THREE.Vector3(0.42 + 0.06 * Math.sin(t * 5), 1, 0.5).normalize();
    world.pencil.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir);

    // étincelles émises au bout du crayon
    const S = world.sparks; const n = S.a.length;
    for (let i = 0; i < n; i++) {
      const [r1, r2, r3, r4] = S.seeds[i];
      const tb = 0.25 + (i / n) * 3.5; const age = t - tb, life = 0.5 + r4 * 0.6;
      if (age < 0 || age > life || tb > 3.75) { S.a[i] = 0; S.pos[3 * i + 1] = -10; continue; }
      const p0 = tb < 2.8 ? strokeTip(io(ramp(tb, 0.25, 2.75))) : new THREE.Vector3(lerp(-0.55, 0.62, ramp(tb, 2.85, 3.75)), 0, -0.42);
      S.pos[3 * i] = p0.x + (r1 - 0.5) * 0.5 * age; S.pos[3 * i + 1] = 0.02 + (0.15 + r2 * 0.5) * age; S.pos[3 * i + 2] = p0.z + (r3 - 0.5) * 0.5 * age;
      S.a[i] = (1 - age / life) * (0.5 + r2 * 0.8);
    }
    S.g.attributes.position.needsUpdate = true; S.g.attributes.alpha.needsUpdate = true;
  } else {
    camera.up.set(0, 1, 0); camera.position.set(0, 0, D); camera.lookAt(0, 0, 0);
  }

  // ---------------- tube : transformations ----------------
  const tr = world.tubeRoot; const tube = world.tube;
  let tubeOp = 0;
  tr.position.set(0, 0, 0); tr.rotation.set(0, 0, 0); tr.scale.setScalar(1); tube.rotation.set(0, 0, 0); tube.position.set(0, 0, 0);
  let blur = 0;
  if (inS1) {
    tubeOp = ramp(t, 3.95, 4.5);
    tr.rotation.x = -Math.PI / 2; // posé à plat, face vers le haut
  } else if (t < 12.25) {
    tubeOp = 1;
    // scène 2 : léger mouvement + coup de fouet
    const sway = 0.28 * Math.sin((t - S1_END) * 1.3) * ramp(t, S1_END, 5.4);
    let ry = sway;
    const whip = io(ramp(t, 6.35, 7.35)); ry += whip * Math.PI * 2;
    const vel = Math.max(0, 1 - Math.abs(t - 6.85) / 0.45);
    blur = Math.max(blur, vel * 9);
    // scène 3 : à gauche, incliné, rubans
    const toLeft = io(ramp(t, 6.75, 7.35));
    let x = lerp(0, -2.35, toLeft), rz = lerp(0, -0.16, toLeft), sc = lerp(1, 0.92, toLeft);
    ry += toLeft * 0.3 * Math.sin((t - 7) * 0.9);
    // sortie scène 3 : retour au centre + spin, puis rétrécit
    const ex = io(ramp(t, 11.25, 12.1));
    x = lerp(x, -2.0, ex); ry += ex * Math.PI * 3; rz = lerp(rz, 0, ex);
    const shrink = in3(ramp(t, 11.85, 12.25)); sc *= 1 - shrink;
    blur = Math.max(blur, Math.max(0, 1 - Math.abs(t - 11.8) / 0.4) * 8);
    tr.position.set(x, 0.06 * Math.sin(t * 1.7), 0); tr.rotation.set(0.05, ry, rz); tr.scale.setScalar(Math.max(0.0001, sc));
    tubeOp = sc > 0.001 ? 1 : 0;
  } else if (t >= 21.6) {
    // packshot final
    const k = out3(ramp(t, 21.6, 22.45));
    tubeOp = ramp(t, 21.6, 21.95);
    tr.position.set(-2.25, lerp(-0.6, 0, k) + 0.05 * Math.sin(t * 1.4), 0);
    tr.rotation.set(0.04, lerp(-1.2, 0, k) + 0.22 * Math.sin((t - 21.6) * 0.8), -0.05);
    tr.scale.setScalar(lerp(0.8, 1.02, k));
  }
  setOpacity(world.tubeMats, tubeOp);
  world.tubeRoot.visible = tubeOp > 0.002;

  // ---------------- anneaux ----------------
  world.ringGroup.visible = t > 4.7 && t < 7.0;
  world.rings.forEach((m, i) => {
    const a = 4.75 + (3 - i) * 0.09;
    const s = back(ramp(t, a, a + 0.55), 1.4) * (1 + 0.03 * Math.sin((t - a) * 3 + i)) * (1 - io(ramp(t, 6.3 + i * 0.05, 6.75 + i * 0.05)));
    m.scale.setScalar(Math.max(0.0001, s)); m.material.opacity = 1;
  });

  // ---------------- rubans + particules ----------------
  const inS3 = t > 6.9 && t < 12.3;
  world.ribbonGroup.visible = inS3; world.partGroup.visible = inS3;
  if (inS3) {
    world.ribbonGroup.position.set(-2.35, 0, 0);
    world.ribbonGroup.rotation.set(0.12, (t - 6.9) * 0.55, -0.22);
    world.ribbons.forEach((m, i) => {
      const a = 7.05 + i * 0.18; const grow = out3(ramp(t, a, a + 1.25));
      const un = io(ramp(t, 11.1 + i * 0.06, 11.85 + i * 0.06));
      setReveal(m.geometry, un, grow);
    });
    const pk = out3(ramp(t, 7.1, 7.9)) * (1 - io(ramp(t, 11.2, 11.9)));
    world.parts.forEach(({ m, base, ph, sp }) => {
      m.position.set(base.x + 0.15 * Math.sin(t * sp + ph), base.y + 0.25 * Math.sin(t * sp * 0.8 + ph * 2), base.z);
      m.rotation.y = t * sp; m.scale.setScalar(Math.max(0.0001, pk) * (m.material.transparent ? 1 : 1));
    });
  }

  // ---------------- disques ----------------
  const inS4 = t > 11.9 && t < 16.0;
  world.stack.visible = inS4;
  if (inS4) {
    const appear = back(ramp(t, 11.95, 12.55), 1.3);
    const spread = io(ramp(t, 12.35, 13.0)) * (1 - io(ramp(t, 15.15, 15.6)));
    const dive = in3(ramp(t, 15.45, 16.0));
    world.stack.position.set(lerp(-2.0, 0, dive), 0, lerp(0, 5.2, dive));
    world.stack.rotation.set(0.42 + 0.1 * dive, (t - 12) * 0.7, lerp(-0.08, 0, dive));
    world.stack.scale.setScalar(Math.max(0.0001, appear * 0.95));
    const hl = [12.95, 13.55, 14.15, 14.75];
    world.discs.forEach((m, i) => {
      const gap = lerp(0.35, 0.82, spread);
      const pop = Math.max(0, 1 - Math.abs(t - hl[i] - 0.15) / 0.35);
      m.position.set(0.25 * pop, (1.5 - i) * gap, 0);
      m.rotation.y = i * 0.6 + (t - 12) * (0.4 + i * 0.15);
      m.scale.set(1 + 0.12 * pop, 1, 1 + 0.12 * pop);
    });
    blur = Math.max(blur, dive * 10);
  }

  // canvas : flou de mouvement simulé + fondu global
  const canvasOp = t < 15.75 ? 1 : t < 21.6 ? 1 - ramp(t, 15.75, 15.95) : 1;
  canvas.style.opacity = String(canvasOp);
  canvas.style.filter = blur > 0.05 ? `blur(${blur.toFixed(2)}px)` : 'none';

  renderer.render(scene, camera);
}

export const ready = build();
