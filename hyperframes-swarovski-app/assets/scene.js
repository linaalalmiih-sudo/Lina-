// Concept « appli » cristal — couches 3D, format vertical 1080×1920.
//  13,9–17,3 s : pendentif en cristal qui sort de l'écran du téléphone (canvas transparent par-dessus le DOM)
//  17,3–19,7 s : boutique 3D isométrique qui sort du sol
//  24,4–27 s   : cristal du final au-dessus du logo
import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';

const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const ramp = (t, a, b) => clamp((t - a) / (b - a));
const out3 = (x) => 1 - Math.pow(1 - clamp(x), 3);
const out5 = (x) => 1 - Math.pow(1 - clamp(x), 5);
const io = (x) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2);
const back = (x) => { x = clamp(x); const c = 1.9; return 1 + (c + 1) * Math.pow(x - 1, 3) + c * Math.pow(x - 1, 2); };
const lerp = (a, b, k) => a + (b - a) * k;
const hash = (i) => { const x = Math.sin(i * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };

const PEND = [13.9, 17.3], SHOP = [17.3, 19.7], FIN = [24.4, 27.1];

const canvas = document.getElementById('gl');
const W = 1080, H = 1920;
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true, alpha: true, premultipliedAlpha: true });
renderer.setPixelRatio(1); renderer.setSize(W, H, false);
renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.1;
renderer.outputColorSpace = THREE.SRGBColorSpace;

// ---------------------------------------------------------------- environnement studio (facettes qui scintillent)
const envScene = new THREE.Scene(); envScene.background = new THREE.Color(0.05, 0.055, 0.07);
{
  const strip = (w, h, x, y, z, c, k) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(k), side: THREE.DoubleSide }));
    m.position.set(x, y, z); m.lookAt(0, 0, 0); envScene.add(m);
  };
  strip(0.8, 9, -5, 1, 3, 0xffffff, 3); strip(0.6, 9, 5, 0, 2, 0xdfe9ff, 2.5); strip(9, 0.6, 0, 6, -1, 0xffffff, 3);
  strip(4, 4, 0, -1, -6, 0x8fa8ff, 1.5); strip(0.4, 6, 2, 3, -5, 0xffffff, 7); strip(0.4, 6, -3, -2, -5, 0xfff2e0, 6);
  for (let i = 0; i < 130; i++) { const th = hash(i) * 6.283, ph = Math.acos(2 * hash(i + 50) - 1), r = 6;
    strip(0.25 + hash(i + 9) * 0.6, 0.25 + hash(i + 13) * 0.6, r * Math.sin(ph) * Math.cos(th), r * Math.cos(ph), r * Math.sin(ph) * Math.sin(th), 0xffffff, 1 + hash(i + 17) * 3.5); }
}
const pmrem = new THREE.PMREMGenerator(renderer);
const ENV = pmrem.fromScene(envScene, 0.0).texture;
const cubeRT = new THREE.WebGLCubeRenderTarget(512, { type: THREE.HalfFloatType });
new THREE.CubeCamera(0.1, 50, cubeRT).update(renderer, envScene);
cubeRT.texture.mapping = THREE.CubeRefractionMapping;

function brilliant() {
  const P = [];
  const ring = (n, r, y, off) => { const a = []; for (let i = 0; i < n; i++) { const th = (i + off) / n * Math.PI * 2; a.push(new THREE.Vector3(Math.cos(th) * r, y, Math.sin(th) * r)); } return a; };
  const top = new THREE.Vector3(0, 0.36, 0), table = ring(8, 0.54, 0.36, 0), star = ring(8, 0.80, 0.2, 0.5), gir = ring(16, 1.0, 0.0, 0), girB = ring(16, 1.0, -0.035, 0);
  const pav = ring(8, 0.55, -0.4, 0.5), culet = new THREE.Vector3(0, -0.9, 0);
  const tri = (a, b, c) => P.push(a.clone(), b.clone(), c.clone());
  for (let i = 0; i < 8; i++) tri(top, table[(i + 1) % 8], table[i]);
  for (let i = 0; i < 8; i++) {
    const a = table[i], b = table[(i + 1) % 8], s = star[i];
    tri(a, b, s);
    const g0 = gir[2 * i + 1], gPrev = gir[2 * i], gNext = gir[(2 * i + 2) % 16];
    tri(b, star[(i + 1) % 8], gNext); tri(s, b, gNext);
    tri(s, gNext, g0); tri(s, g0, gPrev); tri(s, gPrev, a);
  }
  for (let i = 0; i < 16; i++) { const j = (i + 1) % 16; tri(gir[i], gir[j], girB[j]); tri(gir[i], girB[j], girB[i]); }
  for (let i = 0; i < 8; i++) {
    const p = pav[i], g0 = girB[2 * i + 1], gPrev = girB[2 * i], gNext = girB[(2 * i + 2) % 16];
    tri(gNext, g0, p); tri(g0, gPrev, p);
    tri(p, culet, pav[(i + 1) % 8]); tri(gNext, p, pav[(i + 1) % 8]);
    const q = pav[(i + 7) % 8]; tri(gPrev, q, p); tri(q, culet, p);
  }
  const g = new THREE.BufferGeometry().setFromPoints(P); g.computeVertexNormals(); return g;
}
const GEO = brilliant();
function makeCrystal() {
  const c = new THREE.Group();
  [[0xff3030, 0.407], [0x30ff50, 0.415], [0x4060ff, 0.423]].forEach(([col, ratio]) => {
    c.add(new THREE.Mesh(GEO, new THREE.MeshBasicMaterial({ color: new THREE.Color(col).multiplyScalar(0.36), envMap: cubeRT.texture, refractionRatio: ratio, blending: THREE.AdditiveBlending, transparent: true, depthWrite: false, side: THREE.DoubleSide })));
  });
  const shell = new THREE.Mesh(GEO, new THREE.MeshPhysicalMaterial({ color: 0x000000, metalness: 0, roughness: 0, specularIntensity: 1, ior: 2.4, envMap: ENV, envMapIntensity: 2.6, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, iridescence: 0.4, iridescenceIOR: 1.7 }));
  shell.scale.setScalar(1.002); c.add(shell);
  c.add(new THREE.LineSegments(new THREE.EdgesGeometry(GEO, 1), new THREE.LineBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.06, blending: THREE.AdditiveBlending, depthWrite: false })));
  return c;
}
function starTex() {
  const c = document.createElement('canvas'); c.width = c.height = 256; const g = c.getContext('2d');
  const gr = g.createRadialGradient(128, 128, 0, 128, 128, 128); gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.08, 'rgba(255,255,255,.8)'); gr.addColorStop(0.3, 'rgba(200,220,255,.12)'); gr.addColorStop(1, 'rgba(0,0,0,0)');
  g.fillStyle = gr; g.fillRect(0, 0, 256, 256); g.globalCompositeOperation = 'lighter';
  for (const [w, h] of [[256, 6], [6, 256]]) { const l = g.createLinearGradient(128 - w / 2, 128 - h / 2, 128 + w / 2, 128 + h / 2); l.addColorStop(0, 'rgba(255,255,255,0)'); l.addColorStop(0.5, 'rgba(255,255,255,1)'); l.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = l; g.fillRect(128 - w / 2, 128 - h / 2, w, h); }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}
function haloTex() {
  const c = document.createElement('canvas'); c.width = c.height = 256; const g = c.getContext('2d');
  const gr = g.createRadialGradient(128, 128, 0, 128, 128, 128); gr.addColorStop(0, 'rgba(215,230,255,.55)'); gr.addColorStop(0.35, 'rgba(170,190,255,.16)'); gr.addColorStop(1, 'rgba(0,0,0,0)');
  g.fillStyle = gr; g.fillRect(0, 0, 256, 256); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}
const STAR = starTex(), HALO = haloTex();
function glintSet(scene, n, seed) {
  const a = [];
  for (let i = 0; i < n; i++) {
    const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: STAR, transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending, toneMapped: false }));
    const th = hash(i + seed) * Math.PI * 2, y = -0.6 + hash(i + seed + 3) * 0.95, r = y > 0 ? lerp(1, 0.55, y / 0.36) : lerp(1, 0.05, -y / 0.9);
    s.userData = { p: new THREE.Vector3(Math.cos(th) * r, y, Math.sin(th) * r), ph: hash(i + seed + 7) * 10, sp: 0.6 + hash(i + seed + 9) * 1.2 };
    scene.add(s); a.push(s);
  }
  return a;
}
const tmp = new THREE.Vector3();
function updGlints(arr, obj, cam, t, on) {
  arr.forEach((s, i) => {
    const d = s.userData; tmp.copy(d.p).applyMatrix4(obj.matrixWorld); s.position.copy(tmp);
    const ph = (t * d.sp + d.ph) % 3.0, tw = Math.max(0, 1 - Math.abs(ph - 1.5) * 3.2);
    s.material.opacity = tw * on; s.visible = s.material.opacity > 0.01;
    s.scale.setScalar(cam.position.distanceTo(tmp) * (0.03 + 0.07 * tw));
    s.material.rotation = 0.3 + 0.2 * Math.sin(t + i);
  });
}

// ================================================================ 1) pendentif (au-dessus du téléphone)
const sceneP = new THREE.Scene(); sceneP.environment = ENV; sceneP.environmentIntensity = 1.4;
const camP = new THREE.PerspectiveCamera(30, W / H, 0.05, 100); camP.position.set(0, 0, 10); camP.lookAt(0, 0, 0);
const pendant = new THREE.Group(); sceneP.add(pendant);
const pCrystal = makeCrystal(); pCrystal.scale.set(0.62, 0.95, 0.62); pCrystal.rotation.x = Math.PI; pendant.add(pCrystal); // pointe en bas → goutte
pCrystal.position.y = -0.05;
const silver = new THREE.MeshStandardMaterial({ color: 0xe8eaf0, metalness: 1, roughness: 0.18, envMap: ENV, envMapIntensity: 1.6 });
const bail = new THREE.Mesh(new THREE.TorusGeometry(0.11, 0.028, 12, 32), silver); bail.position.y = 0.42; pendant.add(bail);
const cap = new THREE.Mesh(new THREE.ConeGeometry(0.16, 0.14, 8), silver); cap.position.y = 0.3; pendant.add(cap);
// chaîne : maillons qui remontent en V
const NL = 2 * 72;
const links = new THREE.InstancedMesh(new THREE.TorusGeometry(0.03, 0.0075, 6, 14), silver, NL); pendant.add(links);
{
  const m = new THREE.Matrix4(), q = new THREE.Quaternion();
  for (let i = 0; i < NL; i++) {
    const side = i < NL / 2 ? -1 : 1, k = (i % (NL / 2)) / (NL / 2 - 1);
    const p = new THREE.Vector3(side * (0.06 + k * 1.15 + 0.25 * k * k), 0.5 + k * 3.0 - 0.35 * Math.sin(k * Math.PI) * 0.4, -0.05);
    const dir = new THREE.Vector3(side * (1.15 + 0.5 * k), 3.0, 0).normalize();
    q.setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir);
    q.multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), (i % 2) * Math.PI / 2));
    m.compose(p, q, new THREE.Vector3(1, 1.5, 1)); links.setMatrixAt(i, m);
  }
}
const halo = new THREE.Sprite(new THREE.SpriteMaterial({ map: HALO, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false }));
sceneP.add(halo);
const glP = glintSet(sceneP, 12, 0);
// petites poussières qui montent de l'écran
const NPD = 40;
const dust = new THREE.InstancedMesh(new THREE.OctahedronGeometry(0.03, 0), new THREE.MeshPhysicalMaterial({ color: 0xffffff, metalness: 0.2, roughness: 0.02, iridescence: 1, iridescenceIOR: 1.8, envMap: ENV, envMapIntensity: 3, clearcoat: 1 }), NPD);
sceneP.add(dust);

function placePendant(t) {
  const k = out5(ramp(t, 14.05, 15.0));
  const y = lerp(-1.1, 1.1, k);
  pendant.position.set(0, y + 0.04 * Math.sin(t * 2.2), 0);
  pendant.scale.setScalar(lerp(0.15, 0.62, k));
  pendant.rotation.set(0.08, (1 - k) * 5.0 + t * 0.6, 0.04 * Math.sin(t * 1.7));
  pendant.updateMatrixWorld(true);
  links.visible = k > 0.4;
  links.material.opacity = 1;
  const hk = ramp(t, 14.2, 15.0) * (1 - ramp(t, 17.0, 17.3));
  halo.position.set(0, y - 0.1, -0.4); halo.scale.setScalar(2.4); halo.material.opacity = 0.6 * hk;
  updGlints(glP, pCrystal, camP, t, ramp(t, 14.6, 15.0));
  const m = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler();
  for (let i = 0; i < NPD; i++) {
    const st = 14.0 + hash(i + 40) * 0.8, u = clamp((t - st) / 2.6);
    const p = new THREE.Vector3((hash(i + 41) - 0.5) * 2.6 * (0.3 + u), -1.0 + u * (1.6 + hash(i + 42) * 1.8), (hash(i + 43) - 0.5) * 1.2);
    e.set(t * (1 + hash(i)), t * 0.7, 0); q.setFromEuler(e);
    const s = u > 0 && u < 1 ? (0.5 + hash(i + 44) * 1.2) * Math.sin(u * Math.PI) : 0;
    m.compose(p, q, new THREE.Vector3(s, s, s)); dust.setMatrixAt(i, m);
  }
  dust.instanceMatrix.needsUpdate = true;
}

// ================================================================ 2) boutique isométrique
const sceneB = new THREE.Scene(); sceneB.background = new THREE.Color(0x040406); sceneB.environment = ENV; sceneB.environmentIntensity = 0.55;
sceneB.fog = new THREE.Fog(0x040406, 22, 40);
const camB = new THREE.PerspectiveCamera(24, W / H, 0.1, 100);
sceneB.add(new THREE.HemisphereLight(0xcfd8ff, 0x1a1410, 0.7));
const sun = new THREE.DirectionalLight(0xffffff, 1.6); sun.position.set(-6, 10, 7); sceneB.add(sun);
const shop = new THREE.Group(); sceneB.add(shop);
const M = (c, r = 0.6, m = 0, e = 0, ec = 0x000000) => new THREE.MeshStandardMaterial({ color: c, roughness: r, metalness: m, emissive: ec, emissiveIntensity: e });
const box = (w, h, d, mat, x, y, z, parent = shop) => { const b = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat); b.position.set(x, y, z); parent.add(b); return b; };
// socle (dalle sombre, comme une maquette)
box(7.2, 0.28, 5.6, M(0x16161b, 0.35, 0.3), 0, -0.14, 0);
box(7.0, 0.02, 5.4, M(0x202027, 0.2, 0.4), 0, 0.01, 0);
for (let i = 0; i < 5; i++) box(0.05, 0.012, 1.3, M(0xdadde6, 0.5), -2.4 + i * 1.2, 0.03, 1.95); // places
box(7.0, 0.012, 0.05, M(0xdadde6, 0.5), 0, 0.03, 1.3);
// bâtiment (sort du sol)
const bld = new THREE.Group(); shop.add(bld); bld.position.set(0, 0, -0.9);
const wall = M(0xe8e9ee, 0.55), dark = M(0x23262e, 0.4, 0.3);
box(4.4, 1.9, 2.6, wall, 0, 0.95, 0, bld);
box(4.6, 0.16, 2.8, M(0x4a4e5a, 0.5, 0.2), 0, 1.98, 0, bld);
box(4.6, 0.5, 0.08, M(0x0b0b0e, 0.3, 0.4), 0, 1.62, 1.34, bld); // bandeau d'enseigne
const winMat = M(0x1a1206, 0.15, 0.2, 0, 0xffd7a0);
const wins = [];
for (const x of [-1.45, 1.45]) wins.push(box(1.1, 1.05, 0.06, winMat, x, 0.75, 1.32, bld));
const door = box(0.9, 1.2, 0.06, M(0x0d0d10, 0.2, 0.5, 0, 0xffe3b8), 0, 0.62, 1.32, bld); wins.push(door);
for (const x of [-2.02, -0.88, 0.88, 2.02]) box(0.08, 1.25, 0.1, dark, x, 0.68, 1.34, bld);
// enseigne (texte en texture)
{
  const c = document.createElement('canvas'); c.width = 1024; c.height = 112; const g = c.getContext('2d');
  g.fillStyle = '#000'; g.fillRect(0, 0, 1024, 112); g.fillStyle = '#fff'; g.font = '500 76px Bodoni, serif'; g.textAlign = 'center'; g.textBaseline = 'middle';
  if (g.letterSpacing !== undefined) g.letterSpacing = '18px';
  g.fillText('SWAROVSKI', 520, 60);
  const tx = new THREE.CanvasTexture(c); tx.colorSpace = THREE.SRGBColorSpace; tx.anisotropy = 4;
  const sign = new THREE.Mesh(new THREE.PlaneGeometry(4.1, 0.45), new THREE.MeshBasicMaterial({ map: tx, toneMapped: false }));
  sign.position.set(0, 1.62, 1.385); bld.add(sign);
}
// arbres + lampadaires
const trees = [];
for (const [x, z, s] of [[-3.0, -1.6, 1.0], [3.05, -1.4, 0.85], [-3.1, 0.3, 0.7], [3.1, 0.6, 0.75]]) {
  const g = new THREE.Group(); g.position.set(x, 0, z); shop.add(g);
  box(0.08, 0.5, 0.08, M(0x3a2a1c, 0.8), 0, 0.25, 0, g);
  const crown = new THREE.Mesh(new THREE.IcosahedronGeometry(0.42, 1), M(0x22412c, 0.85)); crown.position.y = 0.78; crown.scale.set(1, 1.25, 1); g.add(crown);
  g.userData.s = s; trees.push(g);
}
const lamps = [];
for (const x of [-2.6, 2.6]) {
  const g = new THREE.Group(); g.position.set(x, 0, 1.0); shop.add(g);
  box(0.05, 1.1, 0.05, dark, 0, 0.55, 0, g);
  const bulb = new THREE.Mesh(new THREE.SphereGeometry(0.09, 16, 12), M(0xffffff, 0.3, 0, 0, 0xffe2b0)); bulb.position.y = 1.15; g.add(bulb);
  lamps.push(bulb);
}
const glB = glintSet(sceneB, 10, 77);
function placeShop(t) {
  const u = t - SHOP[0];
  const ang = lerp(0.95, 0.55, io(ramp(t, SHOP[0], SHOP[1])));
  const R = lerp(28, 23, out3(ramp(t, SHOP[0], SHOP[1])));
  camB.position.set(Math.sin(ang) * R, R * 0.62, Math.cos(ang) * R); camB.lookAt(0, 0.5, -0.2);
  shop.scale.setScalar(lerp(0.75, 1, out5(ramp(t, SHOP[0], SHOP[0] + 0.5))));
  bld.scale.set(1, Math.max(0.001, back(ramp(t, 17.5, 18.15))), 1);
  trees.forEach((g, i) => g.scale.setScalar(g.userData.s * Math.max(0.001, back(ramp(t, 17.85 + i * 0.08, 18.35 + i * 0.08)))));
  const lit = ramp(t, 18.3, 18.7);
  winMat.emissiveIntensity = 0.85 * lit; door.material.emissiveIntensity = 0.6 * lit;
  lamps.forEach((b) => (b.material.emissiveIntensity = 2 * lit));
  shop.updateMatrixWorld(true);
  updGlints(glB, bld, camB, t, lit * 0.6);
  return u;
}

// ================================================================ 3) cristal du final
const sceneF = new THREE.Scene(); sceneF.background = new THREE.Color(0x000000); sceneF.environment = ENV; sceneF.environmentIntensity = 1.4;
const camF = new THREE.PerspectiveCamera(30, W / H, 0.05, 100); camF.position.set(0, 0, 10); camF.lookAt(0, 0, 0);
const fCrystal = makeCrystal(); sceneF.add(fCrystal);
const glF = glintSet(sceneF, 14, 200);
function placeFinal(t) {
  const k = out5(ramp(t, 24.55, 25.4));
  fCrystal.position.set(0, 1.0, 0);
  fCrystal.scale.setScalar(lerp(0.05, 0.62, k));
  fCrystal.rotation.set(0.42, (1 - k) * 4 + t * 0.5, 0);
  fCrystal.updateMatrixWorld(true);
  updGlints(glF, fCrystal, camF, t, ramp(t, 25.0, 25.4));
}

// ---------------------------------------------------------------- post
const composer = new EffectComposer(renderer, new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, samples: 4 }));
composer.setPixelRatio(1); composer.setSize(W, H);
const rp = new RenderPass(sceneB, camB); composer.addPass(rp);
const bloom = new UnrealBloomPass(new THREE.Vector2(W, H), 0.6, 0.4, 0.82); composer.addPass(bloom);
composer.addPass(new OutputPass());

export function renderAt(t) {
  if (t >= PEND[0] && t < PEND[1]) {
    placePendant(t);
    renderer.setClearColor(0x000000, 0);
    renderer.render(sceneP, camP);
  } else if (t >= SHOP[0] && t < SHOP[1]) {
    placeShop(t);
    rp.scene = sceneB; rp.camera = camB; bloom.strength = 0.45; bloom.threshold = 0.85;
    composer.render();
  } else if (t >= FIN[0]) {
    placeFinal(t);
    rp.scene = sceneF; rp.camera = camF; bloom.strength = 0.3; bloom.threshold = 0.92;
    composer.render();
  } else {
    renderer.setRenderTarget(null);
    renderer.setClearColor(0x000000, 0); renderer.clear();
  }
}
export const ready = document.fonts ? document.fonts.ready.then(() => {}) : Promise.resolve();
window.__dbg = { renderAt };
