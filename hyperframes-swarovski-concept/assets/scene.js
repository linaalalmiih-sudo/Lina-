// Concept cristal — scène 3D (intro 0–4 s et final 16–21 s), format vertical 1080×1920.
// Un vrai cristal taille brillant : transmission, indice de réfraction, dispersion (arc-en-ciel), éclats.
import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';

const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const ramp = (t, a, b) => clamp((t - a) / (b - a));
const io = (x) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2);
const out3 = (x) => 1 - Math.pow(1 - clamp(x), 3);
const out5 = (x) => 1 - Math.pow(1 - clamp(x), 5);
const lerp = (a, b, k) => a + (b - a) * k;
const hash = (i) => { const x = Math.sin(i * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };

const canvas = document.getElementById('gl');
const W = 1080, H = 1920;
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true, alpha: true });
renderer.setPixelRatio(1); renderer.setSize(W, H, false);
renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.1;
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.setClearColor(0x000000, 1);

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x020203);
const camera = new THREE.PerspectiveCamera(30, W / H, 0.05, 100);

// environnement studio : beaucoup de petites sources dures pour faire scintiller les facettes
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
scene.environment = new THREE.PMREMGenerator(renderer).fromScene(envScene, 0.0).texture; scene.environmentIntensity = 1.4;
// cube de l'environnement pour la réfraction (le verre « voit » les sources, pas le fond noir)
const cubeRT = new THREE.WebGLCubeRenderTarget(512, { type: THREE.HalfFloatType });
new THREE.CubeCamera(0.1, 50, cubeRT).update(renderer, envScene);
cubeRT.texture.mapping = THREE.CubeRefractionMapping;

// --------------------------------------------------------------- géométrie taille brillant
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
  const g = new THREE.BufferGeometry().setFromPoints(P);
  g.computeVertexNormals();
  return g;
}

// cristal = 3 couches réfractives R/V/B à indices légèrement différents (vraie dispersion arc-en-ciel)
//          + une couche de reflets spéculaires
const crystal = new THREE.Group();
const geo = brilliant();
[[0xff3030, 0.407], [0x30ff50, 0.415], [0x4060ff, 0.423]].forEach(([c, ratio]) => {
  crystal.add(new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(0.36), envMap: cubeRT.texture, refractionRatio: ratio, blending: THREE.AdditiveBlending, transparent: true, depthWrite: false, side: THREE.DoubleSide })));
});
const shell = new THREE.Mesh(geo, new THREE.MeshPhysicalMaterial({ color: 0x000000, metalness: 0, roughness: 0, specularIntensity: 1, ior: 2.4, envMapIntensity: 2.6, transparent: true, opacity: 1, blending: THREE.AdditiveBlending, depthWrite: false, iridescence: 0.4, iridescenceIOR: 1.7 }));
shell.scale.setScalar(1.002); crystal.add(shell);
const edges = new THREE.LineSegments(new THREE.EdgesGeometry(geo, 1), new THREE.LineBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.05, blending: THREE.AdditiveBlending, depthWrite: false }));
crystal.add(edges);
scene.add(crystal);

// éclats : étoiles à 4 branches posées sur la silhouette du cristal
function starTex() {
  const c = document.createElement('canvas'); c.width = c.height = 256; const g = c.getContext('2d');
  const gr = g.createRadialGradient(128, 128, 0, 128, 128, 128); gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.08, 'rgba(255,255,255,.8)'); gr.addColorStop(0.3, 'rgba(200,220,255,.12)'); gr.addColorStop(1, 'rgba(0,0,0,0)');
  g.fillStyle = gr; g.fillRect(0, 0, 256, 256);
  g.globalCompositeOperation = 'lighter';
  for (const [w, h] of [[256, 6], [6, 256]]) { const l = g.createLinearGradient(128 - w / 2, 128 - h / 2, 128 + w / 2, 128 + h / 2); l.addColorStop(0, 'rgba(255,255,255,0)'); l.addColorStop(0.5, 'rgba(255,255,255,1)'); l.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = l; g.fillRect(128 - w / 2, 128 - h / 2, w, h); }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}
const STAR = starTex();
const glints = [];
for (let i = 0; i < 14; i++) {
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: STAR, color: 0xffffff, transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending, toneMapped: false }));
  const th = hash(i) * Math.PI * 2, y = -0.6 + hash(i + 3) * 0.95, r = y > 0 ? lerp(1, 0.55, y / 0.36) : lerp(1, 0.05, -y / 0.9);
  s.userData = { p: new THREE.Vector3(Math.cos(th) * r, y, Math.sin(th) * r), ph: hash(i + 7) * 10, sp: 0.6 + hash(i + 9) * 1.2 };
  scene.add(s); glints.push(s);
}

// faisceau de lumière (intro) : plan additif fin
const beamMat = new THREE.ShaderMaterial({
  transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uA: { value: 0 } },
  vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
  fragmentShader: 'uniform float uA; varying vec2 vUv; void main(){ float d = abs(vUv.y - .5) * 2.0; float a = exp(-d * d * 30.0) * smoothstep(0.0, .25, vUv.x) * smoothstep(1.0, .55, vUv.x); gl_FragColor = vec4(vec3(1.0, .98, .95) * a * uA * 1.6, 1.0); }',
});
const beam = new THREE.Mesh(new THREE.PlaneGeometry(9, 0.32), beamMat);
beam.position.set(-4.4, 0.1, 0); beam.rotation.z = -0.18; scene.add(beam);
// rayons arc-en-ciel qui sortent du cristal (dispersion « jouée »)
const rays = [];
for (let i = 0; i < 6; i++) {
  const col = new THREE.Color().setHSL(i / 6 * 0.8, 1, 0.55);
  const m = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uA: { value: 0 }, uC: { value: col } },
    vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
    fragmentShader: 'uniform float uA; uniform vec3 uC; varying vec2 vUv; void main(){ float d = abs(vUv.y - .5) * 2.0; float a = exp(-d * d * 12.0) * (1.0 - vUv.x) * smoothstep(0.0, .08, vUv.x); gl_FragColor = vec4(uC * a * uA, 1.0); }',
  });
  const r = new THREE.Mesh(new THREE.PlaneGeometry(6, 0.16), m);
  r.geometry.translate(3, 0, 0); scene.add(r); rays.push(r);
}

// final : poussière de cristal (petits octaèdres réfléchissants irisés)
const NS = 90;
const shardMat = new THREE.MeshPhysicalMaterial({ color: 0xffffff, metalness: 0.2, roughness: 0.02, iridescence: 1, iridescenceIOR: 1.8, iridescenceThicknessRange: [200, 900], envMapIntensity: 3.0, clearcoat: 1 });
const shards = new THREE.InstancedMesh(new THREE.OctahedronGeometry(0.05, 0), shardMat, NS);
scene.add(shards);

// post : bloom + étalonnage froid + grain
const composer = new EffectComposer(renderer, new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, samples: 4 }));
composer.setPixelRatio(1); composer.setSize(W, H);
composer.addPass(new RenderPass(scene, camera));
const bloom = new UnrealBloomPass(new THREE.Vector2(W, H), 0.6, 0.35, 0.86); composer.addPass(bloom);
composer.addPass(new OutputPass());
const grade = new ShaderPass({
  uniforms: { tDiffuse: { value: null }, uTime: { value: 0 } },
  vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
  fragmentShader: `uniform sampler2D tDiffuse; uniform float uTime; varying vec2 vUv;
    float h(vec2 p){ return fract(sin(dot(p, vec2(12.9898,78.233)) + uTime*37.0) * 43758.5453); }
    void main(){ vec4 c = texture2D(tDiffuse, vUv); vec2 d = vUv - .5;
      c.rgb *= mix(.45, 1.0, smoothstep(.8, .15, length(d * vec2(1.25, .75))));
      c.rgb = mix(c.rgb, c.rgb * vec3(.96, 1.0, 1.06), .6);
      c.rgb += (h(vUv * 1000.0) - .5) * .02; gl_FragColor = c; }`,
});
composer.addPass(grade);

// --------------------------------------------------------------- chorégraphie
const v = new THREE.Vector3();
function place(t) {
  const intro = t < 4.2, fin = t >= 15.9;
  // le canvas n'est montré qu'en intro et en final (les plans vidéo couvrent le milieu)
  let camR, camY, rotY, rotX, sc, lookY;
  if (!fin) {
    const k = io(ramp(t, 0, 4.0));
    camR = lerp(8.0, 10.5, k); camY = lerp(1.6, 2.4, k); lookY = lerp(-0.75, -0.95, k);
    rotY = t * 0.55 + 0.4; rotX = lerp(0.5, 0.28, k); sc = lerp(0.9, 1.0, k);
  } else {
    const u = t - 16;
    const k = out5(ramp(t, 15.9, 17.2));
    camR = lerp(6.0, 11.5, k); camY = lerp(0.6, 2.2, k); lookY = lerp(0.2, -0.15, k);
    rotY = 1.3 + u * 0.6 + (1 - k) * 3.0; rotX = 0.18; sc = lerp(0.2, 0.82, out3(ramp(t, 15.9, 16.7)));
  }
  const ang = -0.25 + (fin ? -0.15 : 0.05) * t;
  camera.position.set(Math.sin(ang) * camR, camY, Math.cos(ang) * camR);
  camera.lookAt(0, lookY, 0);
  crystal.rotation.set(rotX, rotY, 0.0);
  crystal.position.set(0, fin ? 1.25 : 0, 0);
  crystal.scale.setScalar(sc);
  crystal.updateMatrixWorld(true);

  // faisceau + rayons (intro)
  const bk = intro ? out3(ramp(t, 0.6, 1.4)) * (1 - ramp(t, 3.6, 4.1)) : 0;
  beamMat.uniforms.uA.value = bk; beam.visible = bk > 0.001;
  beam.lookAt(camera.position); beam.rotation.z = -0.18;
  rays.forEach((r, i) => {
    const a = (intro ? out3(ramp(t, 1.0 + i * 0.06, 1.6 + i * 0.06)) * (1 - ramp(t, 3.6, 4.1)) : 0) * (0.75 + 0.25 * Math.sin(t * 3 + i));
    r.material.uniforms.uA.value = a; r.visible = a > 0.001;
    r.position.set(0.15, 0.05, 0.1); r.quaternion.copy(camera.quaternion);
    r.rotateZ(0.35 - i * 0.07 + 0.05 * Math.sin(t * 0.8));
  });

  // éclats qui scintillent
  glints.forEach((s, i) => {
    const d = s.userData; v.copy(d.p).applyMatrix4(crystal.matrixWorld); s.position.copy(v);
    const ph = (t * d.sp + d.ph) % 3.0;
    const tw = Math.max(0, 1 - Math.abs(ph - 1.5) * 3.2);
    const on = intro ? ramp(t, 0.8, 1.4) : (fin ? ramp(t, 16.4, 16.9) : 0);
    s.material.opacity = tw * on; s.visible = s.material.opacity > 0.01;
    const z = camera.position.distanceTo(v);
    s.scale.setScalar(z * (0.03 + 0.07 * tw));
    s.material.rotation = 0.3 + 0.2 * Math.sin(t + i);
  });

  // poussière de cristal du final : arrive en spirale depuis l'extérieur et se rassemble
  shards.visible = fin;
  if (fin) {
    const m = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler();
    for (let i = 0; i < NS; i++) {
      const r0 = 1.4 + hash(i) * 3.2, th0 = hash(i + 1) * Math.PI * 2, y0 = (hash(i + 2) - 0.5) * 5;
      const g = out5(ramp(t, 15.9 + hash(i + 3) * 0.4, 17.0 + hash(i + 3) * 0.5));
      const r = lerp(r0 * 2.2, r0, g), th = th0 + (1 - g) * 2.5 + t * 0.12 * (hash(i + 4) - 0.5);
      const pos = new THREE.Vector3(Math.cos(th) * r, 1.25 + y0 * lerp(1.6, 1, g) + Math.sin(t * 0.7 + i) * 0.05, Math.sin(th) * r - 0.6);
      e.set(t * (0.5 + hash(i + 5)), t * (0.3 + hash(i + 6)), 0); q.setFromEuler(e);
      const s = (0.5 + hash(i + 8) * 1.4) * (0.4 + 0.6 * g);
      m.compose(pos, q, new THREE.Vector3(s, s, s)); shards.setMatrixAt(i, m);
    }
    shards.instanceMatrix.needsUpdate = true;
  }
}

export function renderAt(t) {
  place(t);
  grade.uniforms.uTime.value = Math.floor(t * 30) / 30;
  composer.render();
}
export const ready = Promise.resolve();
window.__dbg = { renderAt, camera, scene };
