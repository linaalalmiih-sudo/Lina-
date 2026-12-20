// GLOSS BY K — Mirror 72H · film 3D cinématique (Three.js piloté par HyperFrames)
// Règle d'or : renderAt(t) est une fonction pure du temps. Aucune horloge, aucun Math.random().
import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { TexturePass } from 'three/addons/postprocessing/TexturePass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { Reflector } from 'three/addons/objects/Reflector.js';
import { FontLoader } from 'three/addons/loaders/FontLoader.js';
import { TextGeometry } from 'three/addons/geometries/TextGeometry.js';
import SIL from './sil.js';

// ------------------------------------------------------------------ outils
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const ramp = (t, a, b) => clamp((t - a) / (b - a));
const io = (x) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2);
const io2 = (x) => (x < 0.5 ? 2 * x * x : 1 - Math.pow(-2 * x + 2, 2) / 2);
const out3 = (x) => 1 - Math.pow(1 - x, 3);
const out5 = (x) => 1 - Math.pow(1 - x, 5);
const in2 = (x) => x * x;
const back = (x, s = 1.6) => 1 + (s + 1) * Math.pow(x - 1, 3) + s * Math.pow(x - 1, 2);
const lerp = (a, b, k) => a + (b - a) * k;
const V = (x, y, z) => new THREE.Vector3(x, y, z);
function mulberry32(a) {
  return function () {
    a |= 0; a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
const rnd = mulberry32(72);
const hash = (i) => { const x = Math.sin(i * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };

// Courbe temporelle (Catmull-Rom à temps non uniformes) : vitesse continue, jamais d'arrêt sec.
function timedSpline(keys) { // keys: [[t, x, y, z], ...]
  return (t) => {
    const n = keys.length;
    if (t <= keys[0][0]) return V(keys[0][1], keys[0][2], keys[0][3]);
    if (t >= keys[n - 1][0]) return V(keys[n - 1][1], keys[n - 1][2], keys[n - 1][3]);
    let i = 0; while (keys[i + 1][0] < t) i++;
    const k0 = keys[Math.max(0, i - 1)], k1 = keys[i], k2 = keys[i + 1], k3 = keys[Math.min(n - 1, i + 2)];
    const h = k2[0] - k1[0], s = (t - k1[0]) / h;
    const out = V(0, 0, 0);
    for (let c = 1; c <= 3; c++) {
      const m1 = (k2[c] - k0[c]) / Math.max(1e-6, k2[0] - k0[0]) * h;
      const m2 = (k3[c] - k1[c]) / Math.max(1e-6, k3[0] - k1[0]) * h;
      const s2 = s * s, s3 = s2 * s;
      const v = (2 * s3 - 3 * s2 + 1) * k1[c] + (s3 - 2 * s2 + s) * m1 + (-2 * s3 + 3 * s2) * k2[c] + (s3 - s2) * m2;
      out.setComponent(c - 1, v);
    }
    return out;
  };
}
const scalarSpline = (keys) => { const f = timedSpline(keys.map(([t, v]) => [t, v, 0, 0])); return (t) => f(t).x; };

// ------------------------------------------------------------------ palette
const C = {
  espresso: 0x1a0f0a, haze: 0x3a2317, choco: 0x3b2419, bronze: 0x7a4b35, caramel: 0xb98153, gold: 0xe1b76a, cream: 0xf3e6d3,
};

// ------------------------------------------------------------------ rendu
const canvas = document.getElementById('gl');
const W = 1920, H = 1080;
const DPR = Math.min(2, window.devicePixelRatio || 1);
const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(DPR);
renderer.setSize(W, H, false);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.0;
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;

const scene = new THREE.Scene();
scene.background = new THREE.Color(C.haze);
scene.fog = new THREE.Fog(C.haze, 9, 36);
const camera = new THREE.PerspectiveCamera(32, W / H, 0.05, 160);

// Environnement : boîtes à lumière chaudes dans une pièce chocolat → reflets réalistes
function warmEnvironment() {
  const env = new THREE.Scene();
  env.background = new THREE.Color(0x120a06);
  const room = new THREE.Mesh(new THREE.BoxGeometry(20, 12, 20), new THREE.MeshBasicMaterial({ color: 0x2a170e, side: THREE.BackSide }));
  env.add(room);
  const box = (w, h, x, y, z, ry, c, k) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(k), side: THREE.DoubleSide }));
    m.position.set(x, y, z); m.rotation.y = ry; m.lookAt(0, 0, 0); env.add(m);
  };
  box(7, 3, 0, 5.5, 2, 0, 0xfff0dc, 6);     // plafond
  box(2.2, 8, -9.5, 0, 2, 0, 0xffd9a8, 4);   // bande gauche
  box(2.2, 8, 9.5, 0, -2, 0, 0xffe6c4, 3);   // bande droite
  box(10, 1.2, 0, -2, -9.5, 0, 0xc98a4e, 2); // contre-jour caramel
  const pm = new THREE.PMREMGenerator(renderer);
  return pm.fromScene(env, 0.02).texture;
}
scene.environment = warmEnvironment();
scene.environmentIntensity = 0.85;

// Lumières
const hemi = new THREE.HemisphereLight(0xffe2c0, 0x2a160c, 0.35); scene.add(hemi);
const key = new THREE.DirectionalLight(0xffe4c2, 2.4);
key.castShadow = true; key.shadow.mapSize.set(2048, 2048); key.shadow.bias = -0.0004; key.shadow.normalBias = 0.02;
key.shadow.radius = 6; key.shadow.blurSamples = 16;
Object.assign(key.shadow.camera, { left: -7, right: 7, top: 7, bottom: -7, near: 0.5, far: 40 });
scene.add(key, key.target);
const rim = new THREE.DirectionalLight(0xffc98a, 1.6); scene.add(rim, rim.target);
const fill = new THREE.PointLight(0xffb070, 6, 12, 2); scene.add(fill);

// ------------------------------------------------------------------ post-production
// Chaîne : scène (MSAA 4×, HDR) → [accumulation flou de mouvement] → profondeur de champ (shader maison,
// lit la profondeur déjà calculée) → bloom → tonemapping ACES + sRGB → étalonnage (vignette, grain).
const RW = W * DPR, RH = H * DPR;
const msRT = new THREE.WebGLRenderTarget(RW, RH, { type: THREE.HalfFloatType, samples: 4 });
msRT.depthTexture = new THREE.DepthTexture(RW, RH); msRT.depthTexture.type = THREE.FloatType;
const accumRT = new THREE.WebGLRenderTarget(RW, RH, { type: THREE.HalfFloatType });
const composer = new EffectComposer(renderer, new THREE.WebGLRenderTarget(RW, RH, { type: THREE.HalfFloatType }));
composer.setPixelRatio(DPR); composer.setSize(W, H);
const srcPass = new TexturePass(msRT.texture);
const dof = new ShaderPass({
  uniforms: {
    tDiffuse: { value: null }, tDepth: { value: msRT.depthTexture }, uFocus: { value: 8 }, uAmount: { value: 12 },
    uMax: { value: 22 }, uNear: { value: 0.05 }, uFar: { value: 160 }, uRes: { value: new THREE.Vector2(RW, RH) }, uScale: { value: DPR },
  },
  vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
  fragmentShader: `#include <packing>
    uniform sampler2D tDiffuse; uniform sampler2D tDepth; uniform float uFocus, uAmount, uMax, uNear, uFar, uScale; uniform vec2 uRes; varying vec2 vUv;
    float zAt(vec2 uv){ float d = texture2D(tDepth, uv).x; return -perspectiveDepthToViewZ(d, uNear, uFar); }
    float cocAt(vec2 uv){ float z = zAt(uv); return min(uMax, uAmount * abs(z - uFocus) / max(z, 0.05)) * uScale; }
    void main(){
      float c0 = cocAt(vUv);
      vec4 base = texture2D(tDiffuse, vUv);
      if (c0 < 0.6) { gl_FragColor = base; return; }
      vec3 acc = base.rgb; float wsum = 1.0;
      const int N = 24; const float GA = 2.39996323;
      for (int i = 1; i < N; i++) {
        float r = sqrt(float(i) / float(N)) * c0; float a = float(i) * GA;
        vec2 o = vec2(cos(a), sin(a)) * r / uRes;
        float w = 1.0;
        if (i % 3 == 0) { float cs = cocAt(vUv + o); w = smoothstep(r - 1.5, r + 0.5, max(cs, c0 * 0.4)); } // limite les halos
        acc += texture2D(tDiffuse, vUv + o).rgb * w; wsum += w;
      }
      gl_FragColor = vec4(acc / wsum, base.a);
    }`,
});
const bloom = new UnrealBloomPass(new THREE.Vector2(W, H), 0.32, 0.55, 0.92);
const grade = new ShaderPass({
  uniforms: { tDiffuse: { value: null }, uTime: { value: 0 } },
  vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
  fragmentShader: `uniform sampler2D tDiffuse; uniform float uTime; varying vec2 vUv;
    float h(vec2 p){ return fract(sin(dot(p, vec2(12.9898,78.233)) + uTime*37.0) * 43758.5453); }
    void main(){
      vec4 c = texture2D(tDiffuse, vUv);
      vec2 d = vUv - 0.5; float v = smoothstep(0.95, 0.25, length(d * vec2(1.0, 0.85)));
      c.rgb *= mix(0.62, 1.0, v);
      c.rgb *= vec3(1.03, 1.0, 0.95);
      c.rgb += (h(vUv * 1000.0) - 0.5) * 0.016;
      gl_FragColor = c; }`,
});
composer.addPass(srcPass); composer.addPass(dof); composer.addPass(bloom); composer.addPass(new OutputPass()); composer.addPass(grade);

// accumulation (moyenne courante) des sous-images du flou de mouvement
const quadCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
const blendMat = new THREE.ShaderMaterial({
  uniforms: { tNew: { value: null }, uW: { value: 1 } }, transparent: true, depthTest: false, depthWrite: false,
  blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor,
  vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }',
  fragmentShader: 'uniform sampler2D tNew; uniform float uW; varying vec2 vUv; void main(){ gl_FragColor = vec4(texture2D(tNew, vUv).rgb, uW); }',
});
const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), blendMat);
const quadScene = new THREE.Scene(); quadScene.add(quad);

// ------------------------------------------------------------------ monde
const world = {};
const loadTex = (url) => new Promise((res, rej) => new THREE.TextureLoader().load(url, (t) => { t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 12; res(t); }, undefined, rej));
const loadFont = (url) => new Promise((res, rej) => new FontLoader().load(url, res, undefined, rej));

// Tube : silhouette et étiquette du vrai tube
const TUBE_H = 3.2, TUBE_W = SIL.w * TUBE_H / SIL.h;
function tubeGeometry() {
  const rows = SIL.rows.map((r, i) => (r ? { v: i / (SIL.rows.length - 1), l: r[0], r: r[1] } : null)).filter(Boolean);
  const M = 96, pos = [], uv = [], idx = [];
  rows.forEach((row) => {
    const cx = (row.l + row.r) / 2, hw = (row.r - row.l) / 2;
    let f = 0.07 + 0.93 * (row.v < 0.05 ? 0 : io(clamp((row.v - 0.05) / 0.72)));
    if (row.v > 0.8) f = 1;
    for (let k = 0; k <= M; k++) {
      const th = -Math.PI + (2 * Math.PI * k) / M, s = Math.sin(th), c = Math.cos(th);
      pos.push((cx - 0.5 + hw * s) * TUBE_W, (0.5 - row.v) * TUBE_H, hw * TUBE_W * f * c);
      uv.push(c >= -1e-6 ? cx + hw * s * 0.975 : row.l + (row.r - row.l) * 0.1, 1 - row.v);
    }
  });
  for (let i = 0; i < rows.length - 1; i++) for (let k = 0; k < M; k++) {
    const a = i * (M + 1) + k, b = a + 1, c2 = a + M + 1, d = c2 + 1; idx.push(a, c2, b, b, c2, d);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(idx); g.computeVertexNormals();
  return { g, rows };
}

// Texte 3D lettre par lettre (chaque lettre est un objet)
function word3D(text, font, size, mat, { depth = 0.12, align = 'center', bevel = true } = {}) {
  const group = new THREE.Group(); const letters = [];
  const scale = size / font.data.resolution;
  let x = 0;
  for (const ch of text) {
    const gl = font.data.glyphs[ch] || font.data.glyphs['?'];
    const adv = (gl ? gl.ha : font.data.resolution * 0.3) * scale;
    if (ch !== ' ') {
      const g = new TextGeometry(ch, { font, size, depth, curveSegments: 7, bevelEnabled: bevel, bevelThickness: depth * 0.22, bevelSize: size * 0.018, bevelSegments: 3 });
      g.computeBoundingBox(); const bb = g.boundingBox; const cx = (bb.min.x + bb.max.x) / 2, cy = (bb.min.y + bb.max.y) / 2;
      g.translate(-cx, -cy, -depth / 2);
      const m = new THREE.Mesh(g, mat); m.castShadow = true;
      const pivot = new THREE.Group(); pivot.add(m);
      pivot.userData.home = V(x + cx, cy, 0);
      group.add(pivot); letters.push(pivot);
    }
    x += adv;
  }
  const off = align === 'center' ? -x / 2 : align === 'right' ? -x : 0;
  letters.forEach((p) => { p.userData.home.x += off; p.position.copy(p.userData.home); });
  group.userData = { letters, width: x };
  return group;
}
// Animation d'un mot : surgit de la profondeur en tournant, puis se désagrège
function animWord(w, t, tIn, tOut, { st = 0.045, from = 5, spin = 1.4, outDur = 0.55 } = {}) {
  const L = w.userData.letters; let vis = false;
  L.forEach((p, i) => {
    const a = tIn + i * st; const k = out5(ramp(t, a, a + 0.9));
    const e = in2(ramp(t, tOut + i * st * 0.6, tOut + i * st * 0.6 + outDur));
    const h = p.userData.home; const r = hash(i + L.length * 7);
    p.position.set(h.x + (r - 0.5) * 2.2 * (1 - k) + (r - 0.5) * 1.2 * e, h.y + (hash(i + 3) - 0.5) * 1.4 * (1 - k) + e * 0.8, h.z - from * (1 - k) + e * 1.5);
    p.rotation.set((1 - k) * spin * (r - 0.3), (1 - k) * spin * 1.6 + e * 2.5 * (r - 0.5), (1 - k) * (r - 0.5) * 1.2);
    const s = Math.max(0.0001, k * (1 - e));
    p.scale.setScalar(s);
    if (s > 0.001) vis = true;
  });
  w.visible = vis;
  return vis;
}

// Emoji en volume : couches empilées d'une texture emoji (tranche plus sombre = épaisseur)
function emoji3D(ch, size) {
  const cv = document.createElement('canvas'); cv.width = cv.height = 256;
  const x = cv.getContext('2d'); x.font = '200px "Noto Color Emoji"'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText(ch, 128, 140);
  const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 8;
  const g = new THREE.Group(); const layers = 14, th = size * 0.16;
  for (let i = 0; i < layers; i++) {
    const front = i === layers - 1;
    const shade = front ? 1 : 0.42 + 0.3 * (i / layers);
    const m = new THREE.Mesh(new THREE.PlaneGeometry(size, size), new THREE.MeshStandardMaterial({
      map: tex, alphaTest: 0.5, side: THREE.DoubleSide, color: new THREE.Color(shade, shade, shade),
      roughness: front ? 0.35 : 0.6, metalness: 0, emissive: 0xffffff, emissiveMap: tex, emissiveIntensity: front ? 0.25 : 0.05,
    }));
    m.position.z = -th / 2 + (th * i) / (layers - 1); m.castShadow = true; g.add(m);
  }
  return g;
}

// Système de particules (shader) — poussière d'or, désagrégations
function pointsMaterial(color, size) {
  return new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false,
    uniforms: { uColor: { value: new THREE.Color(color) }, uSize: { value: size * DPR } },
    vertexShader: `attribute float alpha; attribute float psize; varying float vA; uniform float uSize;
      void main(){ vA = alpha; vec4 mv = modelViewMatrix * vec4(position,1.0);
      gl_PointSize = uSize * psize / max(0.2, -mv.z); gl_Position = projectionMatrix * mv; }`,
    fragmentShader: `uniform vec3 uColor; varying float vA;
      void main(){ float r = length(gl_PointCoord - 0.5); if (r > 0.5) discard;
      float k = smoothstep(0.5, 0.0, r); gl_FragColor = vec4(uColor * (0.7 + 0.9 * k * k), k * vA); }`,
  });
}
function makePoints(n, color, size) {
  const g = new THREE.BufferGeometry();
  const pos = new Float32Array(n * 3), a = new Float32Array(n), s = new Float32Array(n);
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  g.setAttribute('alpha', new THREE.BufferAttribute(a, 1));
  g.setAttribute('psize', new THREE.BufferAttribute(s, 1));
  const p = new THREE.Points(g, pointsMaterial(color, size)); p.frustumCulled = false;
  return { p, pos, a, s, g };
}

// Mèches : géométrie fusionnée, deux états (crépu / lisse) interpolés sommet par sommet
const STRAND_N = 190, SEG = 80, RAD = 5;
function strandCurves(i) {
  let x, z;
  do { x = -5 + rnd() * 10; z = -21 - rnd() * 14; } while (Math.hypot(x, z + 31) < 1.9 || (Math.abs(x) < 0.9 && z > -27) || (z > -31.5 && z < -25.2 && Math.abs(x) < 3.6));
  const h = 2.0 + rnd() * 2.9, ph = rnd() * 6.28, lean = (rnd() - 0.5) * 0.7, curlR = 0.07 + rnd() * 0.14, curlF = 5 + rnd() * 8, ph2 = rnd() * 6.28;
  const frizz = [], smooth = [];
  for (let k = 0; k <= 60; k++) {
    const s = k / 60, y = s * h;
    const n1 = Math.sin(s * 13 + ph) * 0.25 + Math.sin(s * 29 + ph * 2) * 0.12;
    const cr = curlR * (0.35 + s) * (0.7 + 0.5 * Math.sin(s * 7 + ph2)); const fr = s * curlF * 6.28 + ph + 1.5 * Math.sin(s * 5 + ph2);
    frizz.push(V(x + lean * s + Math.cos(fr) * cr + n1 * s * 1.3, y * (0.9 + 0.1 * Math.sin(s * 9 + ph)), z + Math.sin(fr) * cr * 1.2 + n1 * 0.8 * s));
    smooth.push(V(x + lean * s * 0.5 + Math.sin(s * 3.1 + ph) * 0.18 * s, y, z + Math.sin(s * 2.3 + ph) * 0.12 * s));
  }
  return { frizz: new THREE.CatmullRomCurve3(frizz), smooth: new THREE.CatmullRomCurve3(smooth), d: Math.hypot(x, z + 31), r: 0.008 + rnd() * 0.008 };
}

async function build() {
  await Promise.all([
    document.fonts.load('200px "Noto Color Emoji"', '💧🔥✨🌀😩'),
  ]);
  const [label, fBold, fSemi, fSerif] = await Promise.all([
    loadTex('assets/img/tube-gen.webp'),
    loadFont('assets/font3d/montserrat-800.json'), loadFont('assets/font3d/montserrat-600.json'), loadFont('assets/font3d/playfair-italic.json'),
  ]);

  // Sol laqué : réflecteur + couche chocolat semi-transparente (reflet doux)
  const refl = new Reflector(new THREE.PlaneGeometry(240, 240), { textureWidth: 960 * DPR, textureHeight: 540 * DPR, color: 0x8a7a70 });
  refl.rotation.x = -Math.PI / 2; refl.position.y = -0.002; scene.add(refl);
  { const ob = refl.onBeforeRender; refl.onBeforeRender = function (...a) { if (!skipRefl) ob.apply(this, a); }; }
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(240, 240), new THREE.MeshStandardMaterial({ color: 0x2b1a12, roughness: 0.55, metalness: 0, transparent: true, opacity: 0.8 }));
  floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; scene.add(floor);

  // Ciel / cyclo : dégradé caramel → espresso (hors brouillard)
  const sky = new THREE.Mesh(new THREE.SphereGeometry(120, 48, 24), new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, fog: false,
    vertexShader: 'varying vec3 vP; void main(){ vP = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
    uniforms: { uFog: { value: new THREE.Color(C.haze) } },
    fragmentShader: `uniform vec3 uFog; varying vec3 vP; void main(){ float h = vP.y;
      vec3 glow = uFog * 1.35; vec3 top = vec3(0.006, 0.0035, 0.002);
      vec3 c = mix(uFog, glow, smoothstep(0.0, 0.08, h));
      c = mix(c, top, smoothstep(0.08, 0.55, h));
      gl_FragColor = vec4(c, 1.0);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
    }`,
  }));
  scene.add(sky); world.sky = sky;

  // Faisceaux de lumière volumétriques (cônes additifs très doux)
  const beamMat = (o) => new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, fog: false,
    uniforms: { uO: { value: o } },
    vertexShader: 'varying float vY; varying vec3 vN; varying vec3 vV; void main(){ vY = uv.y; vec4 mv = modelViewMatrix*vec4(position,1.0); vN = normalize(normalMatrix*normal); vV = normalize(-mv.xyz); gl_Position = projectionMatrix*mv; }',
    fragmentShader: 'uniform float uO; varying float vY; varying vec3 vN; varying vec3 vV; void main(){ float f = pow(abs(dot(vN, vV)), 2.0); gl_FragColor = vec4(vec3(1.0,0.78,0.5) * uO * f * smoothstep(0.0, 1.0, vY), 1.0); }',
  });
  world.beams = [];
  [[-3, -12, 0.16], [2.5, -18, 0.12], [0, -31, 0.2], [0, -68, 0.22], [-3.5, -50, 0.1], [3.2, -42, 0.1]].forEach(([x, z, o]) => {
    const b = new THREE.Mesh(new THREE.CylinderGeometry(0.25, 2.6, 14, 48, 1, true), beamMat(o));
    b.position.set(x, 7, z); scene.add(b); world.beams.push(b);
  });

  // ---- tube héros
  const { g: tg, rows } = tubeGeometry();
  const tubeMat = new THREE.MeshPhysicalMaterial({ map: label, roughness: 0.56, metalness: 0.06, clearcoat: 0.25, clearcoatRoughness: 0.4, envMapIntensity: 0.55 });
  const tube = new THREE.Mesh(tg, tubeMat); tube.castShadow = true; tube.receiveShadow = true;
  const last = rows[rows.length - 1];
  const capDisc = new THREE.Mesh(new THREE.CircleGeometry((last.r - last.l) / 2 * TUBE_W, 64), new THREE.MeshStandardMaterial({ color: 0x131010, roughness: 0.45 }));
  capDisc.rotation.x = Math.PI / 2; capDisc.position.set(((last.l + last.r) / 2 - 0.5) * TUBE_W, (0.5 - last.v) * TUBE_H, 0);
  tube.add(capDisc);
  const tubeRoot = new THREE.Group(); tubeRoot.add(tube); scene.add(tubeRoot); world.tubeRoot = tubeRoot;
  const ring = new THREE.Mesh(new THREE.TorusGeometry(1, 0.012, 12, 160), new THREE.MeshBasicMaterial({ color: 0xffd38a, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, fog: false }));
  scene.add(ring); world.ring = ring;

  // ---- socle final
  const ped = new THREE.Group();
  const pedTop = new THREE.Mesh(new THREE.CylinderGeometry(1.35, 1.42, 0.32, 128), new THREE.MeshPhysicalMaterial({ color: 0x4a2c1e, roughness: 0.18, metalness: 0.1, clearcoat: 1, clearcoatRoughness: 0.08 }));
  pedTop.position.y = 0.16; pedTop.castShadow = pedTop.receiveShadow = true;
  const pedRing = new THREE.Mesh(new THREE.TorusGeometry(1.36, 0.022, 16, 160), new THREE.MeshStandardMaterial({ color: C.gold, metalness: 1, roughness: 0.25 }));
  pedRing.rotation.x = Math.PI / 2; pedRing.position.y = 0.32;
  ped.add(pedTop, pedRing); ped.position.set(-1.25, 0, -68); scene.add(ped); world.ped = ped;

  // ---- pluie (gouttes étirées en verre)
  const RAIN = 900;
  const drop = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.006, 0.006, 0.42, 6), new THREE.MeshPhysicalMaterial({ color: 0xffe8cc, roughness: 0.05, transmission: 0, transparent: true, opacity: 0.55, envMapIntensity: 2.5, emissive: 0x3a2410 }), RAIN);
  drop.frustumCulled = false; scene.add(drop);
  world.rain = { mesh: drop, seeds: Array.from({ length: RAIN }, () => [-7 + rnd() * 14, rnd() * 14, 2 - rnd() * 36, 0.8 + rnd() * 0.4]) };

  // ---- mèches
  const strands = Array.from({ length: STRAND_N }, (_, i) => strandCurves(i));
  const per = (SEG + 1) * (RAD + 1);
  const posF = new Float32Array(STRAND_N * per * 3), posS = new Float32Array(STRAND_N * per * 3);
  const nF = new Float32Array(STRAND_N * per * 3), nS = new Float32Array(STRAND_N * per * 3);
  const colors = new Float32Array(STRAND_N * per * 3); const idx = [];
  const palette = [new THREE.Color(0x3a2014), new THREE.Color(0x5a3320), new THREE.Color(0x7a4b2e), new THREE.Color(0x2a160d), new THREE.Color(0x9a6a42)];
  strands.forEach((s, i) => {
    const gF = new THREE.TubeGeometry(s.frizz, SEG, s.r, RAD, false), gS = new THREE.TubeGeometry(s.smooth, SEG, s.r, RAD, false);
    posF.set(gF.attributes.position.array, i * per * 3); posS.set(gS.attributes.position.array, i * per * 3);
    nF.set(gF.attributes.normal.array, i * per * 3); nS.set(gS.attributes.normal.array, i * per * 3);
    const c = palette[i % palette.length];
    for (let v = 0; v < per; v++) colors.set([c.r, c.g, c.b], (i * per + v) * 3);
    gF.index.array.forEach((v) => idx.push(v + i * per));
  });
  const sg = new THREE.BufferGeometry();
  sg.setAttribute('position', new THREE.BufferAttribute(posF.slice(), 3));
  sg.setAttribute('normal', new THREE.BufferAttribute(nF.slice(), 3));
  sg.setAttribute('color', new THREE.BufferAttribute(colors, 3));
  sg.setIndex(idx);
  const strandMat = new THREE.MeshPhysicalMaterial({ vertexColors: true, roughness: 0.32, metalness: 0.05, sheen: 1, sheenColor: new THREE.Color(0xffd6a0), sheenRoughness: 0.3, clearcoat: 0.6, clearcoatRoughness: 0.2 });
  const strandMesh = new THREE.Mesh(sg, strandMat); strandMesh.castShadow = true; strandMesh.frustumCulled = false;
  scene.add(strandMesh);
  world.strands = { mesh: strandMesh, posF, posS, nF, nS, per, d: strands.map((s) => s.d) };

  // ---- matières du texte
  const goldMat = new THREE.MeshPhysicalMaterial({ color: 0xe2b467, metalness: 1, roughness: 0.3, clearcoat: 0.4, envMapIntensity: 1.5, emissive: 0x2a1606 });
  const creamMat = new THREE.MeshPhysicalMaterial({ color: C.cream, metalness: 0, roughness: 0.32, clearcoat: 0.8, clearcoatRoughness: 0.15 });
  const caramelMat = new THREE.MeshPhysicalMaterial({ color: 0xc08a58, metalness: 0.6, roughness: 0.3, clearcoat: 0.5 });

  // ---- textes
  const T = {};
  T.pct = word3D('87 %', fBold, 1.15, goldMat, { depth: 0.24 }); T.pct.position.set(0.4, 3.55, -13); scene.add(T.pct);
  T.hum = word3D("d'humidité", fSemi, 0.5, creamMat, { depth: 0.1 }); T.hum.position.set(0.4, 2.5, -13); scene.add(T.hum);
  T.frz = word3D('Frisottis ?', fBold, 0.56, creamMat, { depth: 0.14 }); T.frz.position.set(0.9, 2.55, -24.5); scene.add(T.frz);
  T.lis = word3D('lisses', fBold, 0.62, goldMat, { depth: 0.2, align: 'right' }); T.lis.position.set(-0.6, 2.75, -31.0); scene.add(T.lis);
  T.h72 = word3D("jusqu'à 72h*", fSemi, 0.3, creamMat, { depth: 0.07, align: 'right' }); T.h72.position.set(-0.62, 2.2, -31.0); scene.add(T.h72);
  world.text = T;
  // émoji « frisottis »
  world.emFrz = emoji3D('😩', 0.62); world.emFrz.position.set(-0.95, 3.1, -24.3); scene.add(world.emFrz);

  // ---- bénéfices (emoji 3D + texte 3D)
  const benef = [
    { e: '🌀', l1: 'Anti-frisottis', z: -38, side: -1 },
    { e: '💧', l1: 'Anti-humidité', z: -45, side: 1 },
    { e: '🔥', l1: 'Protection thermique', l2: "jusqu'à 230 °C", z: -52, side: -1 },
    { e: '✨', l1: 'Brillance', z: -59, side: 1 },
  ];
  world.benef = benef.map((b, i) => {
    const g = new THREE.Group();
    const sz = b.l2 ? 0.3 : 0.36;
    const w1 = word3D(b.l1, fBold, sz, i % 2 ? caramelMat : creamMat, { depth: 0.09, align: 'left' });
    const em = emoji3D(b.e, 0.66);
    const wid = 0.62 + w1.userData.width;
    em.position.set(-wid / 2 + 0.28, 0.06, 0); w1.position.set(-wid / 2 + 0.66, 0, 0); g.add(em, w1);
    let w2 = null;
    if (b.l2) { w2 = word3D(b.l2, fSemi, 0.24, goldMat, { depth: 0.06 }); w2.position.set(0.3, -0.42, 0); g.add(w2); }
    g.userData.off = b.side * 0.45;
    g.position.set(g.userData.off, 1.25, b.z); scene.add(g);
    return { g, em, w1, w2, ...b };
  });

  // ---- signature
  world.sig = {
    brand: word3D('GLOSS BY K', fBold, 0.44, goldMat, { depth: 0.12 }),
    name: word3D('MIRROR 72H', fSemi, 0.2, creamMat, { depth: 0.05 }),
    s1: word3D('Tes cheveux ne devraient', fSerif, 0.24, creamMat, { depth: 0.04, bevel: false }),
    s2: word3D('jamais dépendre de la météo.', fSerif, 0.24, creamMat, { depth: 0.04, bevel: false }),
  };
  const sx = 1.4;
  world.sig.brand.position.set(sx, 3.05, -68.3); world.sig.name.position.set(sx, 2.55, -68.3);
  world.sig.s1.position.set(sx, 1.95, -68.3); world.sig.s2.position.set(sx, 1.6, -68.3);
  Object.values(world.sig).forEach((w) => scene.add(w));

  // ---- poussière d'or ambiante
  const DUST = 1400; const dust = makePoints(DUST, 0xffd08a, 26); scene.add(dust.p);
  world.dust = { ...dust, seeds: Array.from({ length: DUST }, () => [-9 + rnd() * 18, 0.2 + rnd() * 7, 4 - rnd() * 80, rnd() * 6.28, 0.3 + rnd() * 0.9]) };

  // ---- désagrégations (bursts) : points émis depuis les lettres
  const BURST = 2600; const burst = makePoints(BURST, 0xffcc7a, 34); scene.add(burst.p);
  world.burst = burst;
  // [mot, instant, nombre]
  world.bursts = [];
  const addBurst = (w, t0, n) => { world.bursts.push({ w, t0, n }); };
  addBurst(T.pct, 3.85, 420); addBurst(T.hum, 3.95, 300); addBurst(T.frz, 7.75, 380);
  addBurst(T.lis, 12.35, 300); addBurst(T.h72, 12.4, 200);
  // origines des particules : sommets échantillonnés sur chaque mot (en local)
  world.bursts.forEach((b, j) => {
    const pts = [];
    b.w.userData.letters.forEach((p) => { const a = p.children[0].geometry.attributes.position; for (let k = 0; k < a.count; k += 7) pts.push(V(a.getX(k), a.getY(k), a.getZ(k)).add(p.userData.home)); });
    const r = mulberry32(100 + j);
    b.src = Array.from({ length: b.n }, () => pts[Math.floor(r() * pts.length)].clone());
    b.vel = Array.from({ length: b.n }, () => V((r() - 0.5) * 2.4, (r() - 0.2) * 1.6, (r() - 0.5) * 2.4 + 1.2));
    b.life = Array.from({ length: b.n }, () => 0.9 + r() * 1.1);
  });
  // particules qui convergent pour former GLOSS BY K
  {
    const w = world.sig.brand; const pts = [];
    w.userData.letters.forEach((p) => { const a = p.children[0].geometry.attributes.position; for (let k = 0; k < a.count; k += 3) pts.push(V(a.getX(k), a.getY(k), a.getZ(k)).add(p.userData.home)); });
    const r = mulberry32(999);
    world.form = { n: 700, dst: [], src: [] };
    for (let i = 0; i < 700; i++) {
      world.form.dst.push(pts[Math.floor(r() * pts.length)].clone());
      world.form.src.push(V((r() - 0.5) * 10, (r() - 0.5) * 6 + 1, (r() - 0.5) * 8 + 4));
    }
  }

  renderer.compile(scene, camera);
}

// ------------------------------------------------------------------ chorégraphie
// Caméra : un seul plan-séquence
const camPos = timedSpline([
  [0.0, 0.0, 9.5, 7.0],
  [2.0, 0.9, 5.6, -1.0],
  [3.7, -0.6, 3.5, -8.5],
  [5.3, 0.7, 2.1, -16.0],
  [6.9, -1.5, 1.25, -21.6],
  [8.4, 1.9, 1.8, -25.6],
  [9.6, 2.6, 2.2, -27.6],
  [10.6, 0.9, 2.35, -28.7],
  [11.7, -1.4, 2.3, -27.2],
  [12.6, -1.2, 2.3, -27.6],
  [13.6, -0.6, 2.4, -30.5],
  [16.0, 0.5, 2.25, -38.5],
  [18.4, -0.4, 2.3, -46.5],
  [20.6, 0.3, 2.2, -54.0],
  [22.6, 0.6, 2.25, -59.4],
  [25.0, 0.3, 2.3, -60.9],
  [28.0, 0.2, 2.25, -61.7],
]);
const camLook = timedSpline([
  [0.0, 0.0, 6.0, -8.0],
  [2.0, 0.2, 3.6, -13.0],
  [3.7, 0.6, 2.9, -17.0],
  [5.3, 0.0, 2.0, -26.0],
  [6.9, 0.2, 2.1, -27.0],
  [8.4, 0.0, 1.95, -31.0],
  [9.6, 0.1, 2.25, -31.0],
  [10.6, 0.0, 2.35, -31.0],
  [11.7, -0.9, 2.3, -31.0],
  [12.6, -0.6, 2.3, -32.0],
  [13.6, 0.0, 2.3, -40.0],
  [16.0, 0.0, 2.2, -47.0],
  [18.4, 0.0, 2.2, -55.0],
  [20.6, 0.0, 2.1, -64.0],
  [22.6, 0.0, 2.2, -68.2],
  [28.0, 0.1, 2.25, -68.4],
]);
const camRoll = scalarSpline([[0, 0], [2, -0.05], [3.7, 0.04], [5.3, -0.03], [6.9, 0.05], [8.4, -0.02], [9.9, 0.03], [12.2, -0.04], [13.6, 0.02], [16, -0.03], [18.4, 0.03], [20.6, -0.02], [22.6, 0], [28, 0]]);
const camFov = scalarSpline([[0, 38], [3.7, 34], [6.9, 40], [9.6, 31], [10.6, 28], [11.7, 34], [13.6, 38], [20.6, 38], [24, 40], [28, 40]]);
// distance de mise au point (suit le sujet)
const focusAt = scalarSpline([[0, 12], [2.5, 9], [3.6, 5], [5.3, 9], [6.6, 3.6], [8.4, 6.2], [9.6, 3.8], [10.6, 2.4], [11.7, 4.1], [12.6, 4.4], [13.6, 6.5], [20.6, 8], [24, 7.2], [28, 6.8]]);
const apertureAt = scalarSpline([[0, 10], [6.6, 16], [10.6, 22], [11.7, 13], [13.6, 10], [21, 10], [24, 7], [28, 7]]); // flou max (px) à l'infini

// Tube : arrive à 7,7 s depuis derrière la caméra, recule devant elle dans le couloir, se pose sur le socle
const tubePos = timedSpline([
  [7.2, 2.6, 3.2, -22.5],
  [8.1, 0.0, 1.95, -31.0],
  [12.4, 0.0, 1.95, -31.0],
  [14.0, 0.0, 3.0, -41.0],
  [16.0, 0.0, 3.25, -49.5],
  [18.4, 0.0, 3.2, -57.5],
  [20.6, -0.4, 2.7, -63.5],
  [22.4, -1.25, 1.95, -68.0],
  [28.0, -1.25, 1.95, -68.0],
]);

function setStrands(t) {
  const S = world.strands; const a = S.mesh.geometry.attributes;
  const P = a.position.array, N = a.normal.array; const per3 = S.per * 3;
  for (let i = 0; i < S.d.length; i++) {
    const t0 = 8.1 + S.d[i] * 0.16; const k = io(ramp(t, t0, t0 + 1.1));
    const sway = 0.0;
    const o = i * per3;
    if (k <= 0) { P.set(S.posF.subarray(o, o + per3), o); N.set(S.nF.subarray(o, o + per3), o); continue; }
    if (k >= 1) { P.set(S.posS.subarray(o, o + per3), o); N.set(S.nS.subarray(o, o + per3), o); continue; }
    for (let j = o; j < o + per3; j++) { P[j] = S.posF[j] + (S.posS[j] - S.posF[j]) * k + sway; N[j] = S.nF[j] + (S.nS[j] - S.nF[j]) * k; }
  }
  a.position.needsUpdate = true; a.normal.needsUpdate = true;
  S.mesh.geometry.computeBoundingSphere();
}

const _m = new THREE.Matrix4(), _q = new THREE.Quaternion(), _s = new THREE.Vector3(), _p = new THREE.Vector3();
function placeWorld(t) {
  // ---- caméra
  const cp = camPos(t), cl = camLook(t);
  camera.position.copy(cp); camera.up.set(0, 1, 0); camera.lookAt(cl);
  camera.rotateZ(camRoll(t));
  camera.fov = camFov(t); camera.updateProjectionMatrix();
  const fd = focusAt(t);
  dof.uniforms.uFocus.value = fd; dof.uniforms.uAmount.value = apertureAt(t);

  // ---- lumières qui suivent l'action
  const target = cl.clone();
  key.position.set(target.x + 4, 9, target.z + 6); key.target.position.copy(target).setY(0);
  rim.position.set(target.x - 5, 5, target.z - 7); rim.target.position.copy(target);
  fill.position.set(cp.x * 0.5 + 1.5, 3.2, cp.z - 3);

  // ---- pluie
  const R = world.rain; const rainOn = 1 - ramp(t, 7.9, 8.6);
  const shock = Math.max(0, t - 8.0);
  R.mesh.visible = t < 9.4;
  if (R.mesh.visible) {
    R.seeds.forEach(([x, y0, z, sp], i) => {
      let y = ((y0 - t * 9 * sp) % 14 + 14) % 14;
      _p.set(x, y, z);
      // l'onde de choc du tube chasse les gouttes
      const dx = x, dz = z + 31, d = Math.hypot(dx, dz) + 0.001;
      const push = shock > 0 ? Math.max(0, shock * 9 - d) * 0.9 : 0;
      _p.x += (dx / d) * push; _p.z += (dz / d) * push; _p.y += push * 0.15;
      const s = Math.max(0.0001, rainOn + (shock > 0 ? Math.max(0, 1 - shock) : 0) * 0.0);
      _q.setFromAxisAngle(V(0, 0, 1), 0.08);
      _s.set(1, 1 + sp * 0.6, 1).multiplyScalar(s);
      _m.compose(_p, _q, _s); R.mesh.setMatrixAt(i, _m);
    });
    R.mesh.instanceMatrix.needsUpdate = true;
  }

  // ---- mèches
  world.strands.mesh.visible = t > 3.5 && t < 14.5;
  if (world.strands.mesh.visible) setStrands(t);

  // ---- tube
  const tr = world.tubeRoot; tr.visible = t > 7.2;
  if (tr.visible) {
    const p = tubePos(t); tr.position.copy(p);
    const arrive = out3(ramp(t, 7.2, 8.1));
    let ry = lerp(-2.6, 0, arrive) + 0.18 * Math.sin((t - 8) * 0.9);
    // il se tourne doucement vers la caméra pendant l'arc
    if (t > 8.1 && t < 13.5) ry += 0.3 * Math.sin((t - 8.1) / 5.4 * Math.PI) * clamp(camPos(t).x - p.x, -1, 1);
    if (t > 13.0 && t < 21.5) ry += 0.45 * Math.sin((t - 13) * 0.75);
    const land = io(ramp(t, 20.6, 22.4)); ry = lerp(ry, 0.32 + 0.12 * Math.sin((t - 22.4) * 0.6), land);
    tr.rotation.set(lerp(0.5, 0.03, arrive) * (1 - land), ry, lerp(-0.4, 0, arrive) + 0.04 * Math.sin(t * 1.1) * (1 - land));
    tr.scale.setScalar(lerp(0.6, 1, out3(ramp(t, 7.2, 7.9))));
    // ombre portée réaliste : le tube flotte → il se pose
  }
  // onde de choc dorée
  const rk = ramp(t, 8.02, 9.2); world.ring.visible = rk > 0 && rk < 1;
  if (world.ring.visible) { world.ring.position.set(0, 0.04, -31); world.ring.rotation.x = Math.PI / 2; world.ring.scale.setScalar(0.4 + out3(rk) * 9); world.ring.material.opacity = (1 - rk) * 0.9; }

  // ---- textes
  const T = world.text;
  animWord(T.pct, t, 1.15, 3.85, { st: 0.07, from: 7, spin: 1.6 });
  animWord(T.hum, t, 1.65, 3.95, { st: 0.04, from: 5 });
  [T.pct, T.hum].forEach((w) => { w.rotation.y = -0.18 + 0.1 * Math.sin(t * 0.8); });
  animWord(T.frz, t, 5.05, 7.75, { st: 0.05, from: 6, spin: 2 });
  T.frz.rotation.set(0.05, 0.25 * Math.sin(t * 0.9) + 0.2, 0.06 * Math.sin(t * 1.3));
  {
    const e = world.emFrz; const k = back(ramp(t, 5.3, 6.0), 2); const o = in2(ramp(t, 7.65, 8.0));
    e.visible = k > 0.001 && o < 0.999; e.scale.setScalar(Math.max(0.0001, k * (1 - o)));
    e.rotation.set(0.1 * Math.sin(t * 2), -0.6 + 0.5 * Math.sin(t * 1.4) + (1 - k) * 3, 0.15 * Math.sin(t * 1.7));
    e.position.y = 3.1 + 0.08 * Math.sin(t * 2.2) + o * 0.6;
  }
  animWord(T.lis, t, 10.75, 12.35, { st: 0.06, from: 4, spin: 1.8 });
  animWord(T.h72, t, 11.05, 12.4, { st: 0.025, from: 3 });
  [T.lis, T.h72].forEach((w) => { const c = camPos(t); w.rotation.y = Math.atan2(c.x - w.position.x, c.z - w.position.z) * 0.55; });

  // ---- bénéfices : surgissent de la profondeur, se tournent vers la caméra, la frôlent
  world.benef.forEach((b, i) => {
    const tIn = 13.35 + i * 2.05, tOut = tIn + 1.95;
    const k = out5(ramp(t, tIn, tIn + 1.0));
    b.g.visible = t > tIn - 0.05 && t < tOut + 0.8;
    if (!b.g.visible) return;
    const c = camPos(t);
    b.g.position.set(b.g.userData.off + b.side * 1.2 * (1 - k), lerp(0.1, 1.3, out3(ramp(t, tIn, tIn + 0.9))) + 0.04 * Math.sin(t * 1.6 + i), b.z);
    const face = Math.atan2(c.x - b.g.position.x, c.z - b.g.position.z) * 0.5;
    b.g.rotation.set(-0.12 * k, lerp(-b.side * 1.2, face, k) + 0.08 * Math.sin(t * 0.9 + i), 0.03 * Math.sin(t * 1.2 + i));
    const ek = back(ramp(t, tIn - 0.05, tIn + 0.6), 2.2);
    b.em.scale.setScalar(Math.max(0.0001, ek)); b.em.rotation.y = (1 - clamp(ek)) * 4 + 0.25 * Math.sin(t * 2 + i);
    animWord(b.w1, t, tIn + 0.15, tOut, { st: 0.03, from: 3.5, spin: 1.3, outDur: 0.5 });
    if (b.w2) animWord(b.w2, t, tIn + 0.45, tOut, { st: 0.025, from: 3, outDur: 0.5 });
    const eo = in2(ramp(t, tOut, tOut + 0.45)); b.em.scale.multiplyScalar(Math.max(0.0001, 1 - eo)); b.em.position.y = 0.06 + eo * 0.6;
  });

  // ---- signature
  const S = world.sig;
  world.ped.visible = t > 18;
  ['brand', 'name', 's1', 's2'].forEach((k2) => { S[k2].rotation.y = -0.12 + 0.04 * Math.sin(t * 0.5); });
  // GLOSS BY K se forme à partir de la poussière d'or
  const fk = ramp(t, 22.3, 23.6);
  S.brand.visible = fk > 0.7;
  S.brand.userData.letters.forEach((p, i) => { const k = out3(ramp(t, 23.0 + i * 0.025, 23.6 + i * 0.025)); p.position.copy(p.userData.home); p.rotation.set(0, (1 - k) * 0.6, 0); p.scale.setScalar(Math.max(0.0001, k)); });
  animWord(S.name, t, 23.7, 99, { st: 0.04, from: 2.5, spin: 1 });
  animWord(S.s1, t, 24.25, 99, { st: 0.02, from: 2, spin: 0.8 });
  animWord(S.s2, t, 24.7, 99, { st: 0.02, from: 2, spin: 0.8 });

  // ---- particules
  const D = world.dust;
  D.seeds.forEach(([x, y, z, ph, sp], i) => {
    D.pos[3 * i] = x + 0.35 * Math.sin(t * 0.25 * sp + ph); D.pos[3 * i + 1] = y + 0.3 * Math.sin(t * 0.33 * sp + ph * 2); D.pos[3 * i + 2] = z + 0.25 * Math.cos(t * 0.2 + ph);
    D.a[i] = 0.25 + 0.35 * (0.5 + 0.5 * Math.sin(t * 2.2 * sp + ph * 3)); D.s[i] = 0.4 + sp;
  });
  D.g.attributes.position.needsUpdate = true; D.g.attributes.alpha.needsUpdate = true; D.g.attributes.psize.needsUpdate = true;

  const B = world.burst; let n = 0;
  const wp = new THREE.Vector3();
  world.bursts.forEach((b) => {
    const age0 = t - b.t0;
    b.w.updateMatrixWorld(true);
    for (let i = 0; i < b.n && n < B.a.length; i++, n++) {
      const age = age0 - (i % 17) * 0.012; const life = b.life[i];
      if (age < 0 || age > life) { B.a[n] = 0; B.pos[3 * n + 1] = -50; continue; }
      const drag = (1 - Math.exp(-age * 2.2)) / 2.2;
      wp.copy(b.src[i]).applyMatrix4(b.w.matrixWorld);
      B.pos[3 * n] = wp.x + b.vel[i].x * drag; B.pos[3 * n + 1] = wp.y + b.vel[i].y * drag + 0.25 * age * age; B.pos[3 * n + 2] = wp.z + b.vel[i].z * drag;
      B.a[n] = Math.pow(1 - age / life, 1.5) * 1.1; B.s[n] = 0.6 + (i % 5) * 0.2;
    }
  });
  // formation de GLOSS BY K
  {
    const F = world.form; S.brand.updateMatrixWorld(true);
    for (let i = 0; i < F.n && n < B.a.length; i++, n++) {
      const d0 = 22.3 + (i % 50) * 0.012; const k = io2(ramp(t, d0, d0 + 1.2));
      if (k <= 0 || t > 24.2) { B.a[n] = 0; B.pos[3 * n + 1] = -50; continue; }
      wp.copy(F.dst[i]).applyMatrix4(S.brand.matrixWorld);
      const src = F.src[i].clone().add(V(0, 0, -68));
      B.pos[3 * n] = lerp(src.x, wp.x, k); B.pos[3 * n + 1] = lerp(src.y, wp.y, k) + Math.sin(k * Math.PI) * 0.4; B.pos[3 * n + 2] = lerp(src.z, wp.z, k);
      B.a[n] = (k < 1 ? 0.9 : 0.9 * (1 - ramp(t, 23.4, 24.2))) ; B.s[n] = 0.7;
    }
  }
  for (; n < B.a.length; n++) { B.a[n] = 0; B.pos[3 * n + 1] = -50; }
  B.g.attributes.position.needsUpdate = true; B.g.attributes.alpha.needsUpdate = true; B.g.attributes.psize.needsUpdate = true;

  // faisceaux qui respirent
  world.beams.forEach((b, i) => { b.material.uniforms.uO.value = (0.08 + 0.05 * Math.sin(t * 0.7 + i * 1.7)) * (i === 3 ? 1.6 * ramp(t, 20, 23) + 0.4 : 1); });
  grade.uniforms.uTime.value = Math.floor(t * 30) / 30;
}

// vitesse apparente de la caméra → nombre de sous-images de flou de mouvement
function motionSamples(t) {
  const a = camPos(t), b = camPos(t + 1 / 60); const la = camLook(t), lb = camLook(t + 1 / 60);
  const v = a.distanceTo(b) * 60 + la.distanceTo(lb) * 25;
  const fast = (t > 7.15 && t < 8.3) || (t > 3.8 && t < 4.4) || (t > 7.7 && t < 8.0);
  return clamp(Math.round(v / 2.5) + (fast ? 2 : 0), 1, 3);
}

const SHUTTER = 1 / 120; // obturateur 180° à 60 i/s
let skipRefl = false;
export function renderAt(t) {
  const K = motionSamples(t);
  // instants des sous-images ; l'instant central est rendu en dernier (sa profondeur sert à la mise au point)
  const offs = [];
  for (let i = 0; i < K; i++) offs.push(K === 1 ? 0 : SHUTTER * (i / (K - 1) - 0.5));
  offs.sort((a, b) => Math.abs(b) - Math.abs(a));
  renderer.shadowMap.autoUpdate = false;
  for (let i = 0; i < K; i++) {
    placeWorld(t + offs[i]);
    renderer.shadowMap.needsUpdate = i === 0;
    skipRefl = i > 0 && i < K - 1;
    renderer.setRenderTarget(msRT); renderer.clear(); renderer.render(scene, camera);
    if (K > 1) {
      blendMat.uniforms.tNew.value = msRT.texture; blendMat.uniforms.uW.value = 1 / (i + 1);
      renderer.setRenderTarget(accumRT); renderer.autoClear = false;
      renderer.render(quadScene, quadCam); renderer.autoClear = true;
    }
  }
  skipRefl = false;
  srcPass.map = K > 1 ? accumRT.texture : msRT.texture;
  srcPass.material.uniforms.tDiffuse.value = srcPass.map;
  renderer.setRenderTarget(null);
  composer.renderToScreen = true; composer.render();
}

export const ready = build();

// outil de mesure (lecture seule, ne change pas le rendu)
window.__dbg = { renderer, composer, dof, bloom, msRT, renderAt, world, placeWorld, scene, camera, key, motionSamples };
