// GLOSS BY K — pub premium : deux plans 3D pilotés par HyperFrames
//   A. « 230 °C » géant en or (25,0 → 29,0 s)
//   B. packshot du tube Mirror 72H (37,8 → 44,0 s)
// renderAt(t) est une fonction pure du temps : aucune horloge, aucun Math.random().
import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { Reflector } from 'three/addons/objects/Reflector.js';
import { FontLoader } from 'three/addons/loaders/FontLoader.js';
import { TextGeometry } from 'three/addons/geometries/TextGeometry.js';
import SIL from './sil.js';

export const A0 = 25.0, A1 = 29.0, B0 = 37.8, B1 = 44.0;

const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const ramp = (t, a, b) => clamp((t - a) / (b - a));
const io = (x) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2);
const out3 = (x) => 1 - Math.pow(1 - x, 3);
const lerp = (a, b, k) => a + (b - a) * k;
const V = (x, y, z) => new THREE.Vector3(x, y, z);
const hash = (i) => { const x = Math.sin(i * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };

// spline temporelle (Catmull-Rom sur des clés [t, x, y, z])
function spline(keys) {
  return (t) => {
    if (t <= keys[0][0]) return V(keys[0][1], keys[0][2], keys[0][3]);
    const n = keys.length - 1;
    if (t >= keys[n][0]) return V(keys[n][1], keys[n][2], keys[n][3]);
    let i = 0; while (t > keys[i + 1][0]) i++;
    const p = (k) => keys[clamp(k, 0, n)];
    const P0 = p(i - 1), P1 = p(i), P2 = p(i + 1), P3 = p(i + 2);
    const u = (t - P1[0]) / (P2[0] - P1[0]);
    const h = (j) => {
      const m1 = (P2[j] - P0[j]) / Math.max(1e-6, P2[0] - P0[0]) * (P2[0] - P1[0]);
      const m2 = (P3[j] - P1[j]) / Math.max(1e-6, P3[0] - P1[0]) * (P2[0] - P1[0]);
      const u2 = u * u, u3 = u2 * u;
      return (2 * u3 - 3 * u2 + 1) * P1[j] + (u3 - 2 * u2 + u) * m1 + (-2 * u3 + 3 * u2) * P2[j] + (u3 - u2) * m2;
    };
    return V(h(1), h(2), h(3));
  };
}

// ------------------------------------------------------------------ rendu
const canvas = document.getElementById('gl');
const W = 1920, H = 1080;
const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(1);
renderer.setSize(W, H, false);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.0;
renderer.outputColorSpace = THREE.SRGBColorSpace;

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x120a06);
const camera = new THREE.PerspectiveCamera(30, W / H, 0.05, 200);

function warmEnvironment() {
  const env = new THREE.Scene();
  env.background = new THREE.Color(0x0e0805);
  const box = (w, h, x, y, z, c, k) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(k), side: THREE.DoubleSide }));
    m.position.set(x, y, z); m.lookAt(0, 0, 0); env.add(m);
  };
  box(8, 3, 0, 6, 2, 0xfff0dc, 5);
  box(2, 9, -9, 0, 3, 0xffd9a8, 4.5);
  box(2, 9, 9, 0, -3, 0xffe6c4, 3);
  box(12, 1.5, 0, -1, -9, 0xc98a4e, 2.2);
  box(4, 4, 0, 1, 9, 0xffcf96, 1.4);
  const pm = new THREE.PMREMGenerator(renderer);
  return pm.fromScene(env, 0.02).texture;
}
scene.environment = warmEnvironment();

const key = new THREE.DirectionalLight(0xffe4c2, 2.2); scene.add(key, key.target);
const rim = new THREE.DirectionalLight(0xffc98a, 2.0); scene.add(rim, rim.target);
const glint = new THREE.PointLight(0xffd6a0, 0, 7, 2); scene.add(glint);
const hemi = new THREE.HemisphereLight(0xffe2c0, 0x1a0d06, 0.3); scene.add(hemi);

// post-production : MSAA → bloom → distorsion de chaleur → ACES/sRGB → étalonnage
const rt = new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, samples: 4 });
const composer = new EffectComposer(renderer, rt);
composer.setPixelRatio(1); composer.setSize(W, H);
composer.addPass(new RenderPass(scene, camera));
const bloom = new UnrealBloomPass(new THREE.Vector2(W, H), 0.45, 0.6, 0.85);
composer.addPass(bloom);
const heat = new ShaderPass({
  uniforms: { tDiffuse: { value: null }, uT: { value: 0 }, uK: { value: 0 } },
  vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
  fragmentShader: `uniform sampler2D tDiffuse; uniform float uT, uK; varying vec2 vUv;
    void main(){
      float w = uK * (0.35 + 0.65 * smoothstep(0.75, 0.0, vUv.y));
      vec2 o = vec2(sin(vUv.y * 46.0 - uT * 7.0) + 0.6 * sin(vUv.y * 93.0 + vUv.x * 21.0 - uT * 11.0),
                    cos(vUv.x * 31.0 + uT * 5.0)) * 0.0022 * w;
      gl_FragColor = texture2D(tDiffuse, vUv + o); }`,
});
composer.addPass(heat);
composer.addPass(new OutputPass());
const grade = new ShaderPass({
  uniforms: { tDiffuse: { value: null }, uTime: { value: 0 } },
  vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
  fragmentShader: `uniform sampler2D tDiffuse; uniform float uTime; varying vec2 vUv;
    float h(vec2 p){ return fract(sin(dot(p, vec2(12.9898,78.233)) + uTime*37.0) * 43758.5453); }
    void main(){
      vec4 c = texture2D(tDiffuse, vUv);
      vec2 d = vUv - 0.5; float v = smoothstep(0.95, 0.2, length(d * vec2(1.0, 0.85)));
      c.rgb *= mix(0.55, 1.0, v);
      c.rgb *= vec3(1.03, 1.0, 0.94);
      c.rgb += (h(vUv * 1000.0) - 0.5) * 0.018;
      gl_FragColor = c; }`,
});
composer.addPass(grade);

// ------------------------------------------------------------------ outils de construction
const loadTex = (url) => new Promise((res, rej) => new THREE.TextureLoader().load(url, (t) => { t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; res(t); }, undefined, rej));
const loadFont = (url) => new Promise((res, rej) => new FontLoader().load(url, res, undefined, rej));

function glyph(ch, font, size, depth, mat) {
  const g = new TextGeometry(ch, { font, size, depth, curveSegments: 10, bevelEnabled: true, bevelThickness: depth * 0.18, bevelSize: size * 0.012, bevelSegments: 4 });
  g.computeBoundingBox(); const bb = g.boundingBox;
  const cx = (bb.min.x + bb.max.x) / 2, cy = (bb.min.y + bb.max.y) / 2;
  g.translate(-cx, -cy, -depth / 2);
  const m = new THREE.Mesh(g, mat); const piv = new THREE.Group(); piv.add(m);
  return { piv, cx, cy, w: bb.max.x - bb.min.x, h: bb.max.y - bb.min.y, adv: font.data.glyphs[ch].ha * size / font.data.resolution };
}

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

function softSprite(inner, outer) {
  const c = document.createElement('canvas'); c.width = c.height = 256;
  const x = c.getContext('2d'); const gr = x.createRadialGradient(128, 128, 0, 128, 128, 128);
  gr.addColorStop(0, inner); gr.addColorStop(0.35, outer); gr.addColorStop(1, 'rgba(0,0,0,0)');
  x.fillStyle = gr; x.fillRect(0, 0, 256, 256);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}
function particles(n, size, color, seed) {
  const g = new THREE.BufferGeometry();
  const base = new Float32Array(n * 4);
  for (let i = 0; i < n; i++) { base[i * 4] = hash(i * 3.1 + seed); base[i * 4 + 1] = hash(i * 7.7 + seed + 1); base[i * 4 + 2] = hash(i * 1.3 + seed + 2); base[i * 4 + 3] = hash(i * 5.9 + seed + 3); }
  g.setAttribute('position', new THREE.Float32BufferAttribute(new Float32Array(n * 3), 3));
  g.setAttribute('aSeed', new THREE.Float32BufferAttribute(base.filter((_, k) => k % 4 === 3), 1));
  const m = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    uniforms: { uSize: { value: size }, uColor: { value: new THREE.Color(color) }, uO: { value: 1 }, uT: { value: 0 } },
    vertexShader: `attribute float aSeed; uniform float uSize, uT; varying float vF;
      void main(){ vec4 mv = modelViewMatrix * vec4(position, 1.0); gl_Position = projectionMatrix * mv;
        vF = 0.55 + 0.45 * sin(uT * (2.0 + aSeed * 5.0) + aSeed * 40.0);
        gl_PointSize = uSize * (0.4 + aSeed) * 300.0 / -mv.z; }`,
    fragmentShader: `uniform vec3 uColor; uniform float uO; varying float vF;
      void main(){ float d = length(gl_PointCoord - 0.5); float a = smoothstep(0.5, 0.0, d); a *= a;
        gl_FragColor = vec4(uColor * a * uO * vF, 1.0); }`,
  });
  const p = new THREE.Points(g, m); p.frustumCulled = false; p.userData.base = base; return p;
}

// ------------------------------------------------------------------ monde
const A = new THREE.Group(), B = new THREE.Group();
scene.add(A, B);
const world = {};

async function build() {
  const [label, fB] = await Promise.all([loadTex('assets/img/tube-gen.webp'), loadFont('assets/font3d/bodoni-600.json')]);

  // ======== A : 230 °C
  const gold = new THREE.MeshPhysicalMaterial({ color: 0xe8b86a, metalness: 1, roughness: 0.2, clearcoat: 0.6, clearcoatRoughness: 0.12, envMapIntensity: 1.25 });
  const hot = gold.clone(); hot.emissive = new THREE.Color(0xff6a1a); hot.emissiveIntensity = 0;
  world.hot = hot;
  const digits = [];
  const S = 2.4, D = 0.6; let x = 0;
  for (const ch of '230') { const g = glyph(ch, fB, S, D, hot); g.home = V(x + g.cx, 0, 0); x += g.adv * 0.98; digits.push(g); }
  const deg = glyph('°', fB, S * 0.6, D * 0.6, hot); const cc = glyph('C', fB, S * 0.6, D * 0.6, hot);
  deg.home = V(x + deg.cx + 0.02, S * 0.33, 0); x += deg.adv * 0.8; cc.home = V(x + cc.cx, -S * 0.07, 0); x += cc.adv;
  const all = [...digits, deg, cc];
  const off = -x / 2;
  all.forEach((g) => { g.home.x += off; g.piv.position.copy(g.home); A.add(g.piv); });
  world.glyphs = all;
  // lueur derrière les chiffres
  const glow = new THREE.Sprite(new THREE.SpriteMaterial({ map: softSprite('rgba(255,150,60,1)', 'rgba(150,60,15,0.45)'), blending: THREE.AdditiveBlending, depthWrite: false, transparent: true }));
  glow.scale.set(14, 7, 1); glow.position.set(0, 0, -2.5); A.add(glow); world.glowA = glow;
  const backA = new THREE.Mesh(new THREE.PlaneGeometry(80, 45), new THREE.MeshBasicMaterial({ color: 0x0f0805 }));
  backA.position.z = -12; A.add(backA);
  world.embers = particles(700, 0.06, 0xffa044, 11); A.add(world.embers);

  // ======== B : packshot
  const refl = new Reflector(new THREE.PlaneGeometry(60, 60), { textureWidth: 960, textureHeight: 540, color: 0x7a6a60 });
  refl.rotation.x = -Math.PI / 2; B.add(refl);
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(60, 60), new THREE.MeshStandardMaterial({ color: 0x24150d, roughness: 0.5, transparent: true, opacity: 0.82 }));
  floor.rotation.x = -Math.PI / 2; floor.position.y = 0.002; B.add(floor);
  const back = new THREE.Mesh(new THREE.PlaneGeometry(60, 30), new THREE.ShaderMaterial({
    uniforms: {}, depthWrite: false,
    vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
    fragmentShader: `varying vec2 vUv; void main(){ vec2 p = (vUv - vec2(0.56, 0.36)) * vec2(1.6, 1.0);
      float g = exp(-dot(p, p) * 9.0); vec3 c = mix(vec3(0.012, 0.006, 0.003), vec3(0.32, 0.17, 0.08), g);
      gl_FragColor = vec4(c, 1.0);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
    }`,
  }));
  back.position.set(0, 8, -14); B.add(back);
  const ped = new THREE.Group();
  const pedTop = new THREE.Mesh(new THREE.CylinderGeometry(1.25, 1.32, 0.34, 128), new THREE.MeshPhysicalMaterial({ color: 0x3e2418, roughness: 0.16, metalness: 0.1, clearcoat: 1, clearcoatRoughness: 0.06 }));
  pedTop.position.y = 0.17;
  const pedRing = new THREE.Mesh(new THREE.TorusGeometry(1.26, 0.02, 16, 160), new THREE.MeshStandardMaterial({ color: 0xe1b76a, metalness: 1, roughness: 0.22 }));
  pedRing.rotation.x = Math.PI / 2; pedRing.position.y = 0.34;
  ped.add(pedTop, pedRing); B.add(ped);
  const { g: tg, rows } = tubeGeometry();
  const tube = new THREE.Mesh(tg, new THREE.MeshPhysicalMaterial({ map: label, roughness: 0.42, metalness: 0.06, clearcoat: 0.5, clearcoatRoughness: 0.25, envMapIntensity: 1.1, emissive: 0xffffff, emissiveMap: label, emissiveIntensity: 0.22 }));
  const last = rows[rows.length - 1];
  const cap = new THREE.Mesh(new THREE.CircleGeometry((last.r - last.l) / 2 * TUBE_W, 64), new THREE.MeshStandardMaterial({ color: 0x131010, roughness: 0.45 }));
  cap.rotation.x = Math.PI / 2; cap.position.set(((last.l + last.r) / 2 - 0.5) * TUBE_W, (0.5 - last.v) * TUBE_H, 0); tube.add(cap);
  const tubeRoot = new THREE.Group(); tubeRoot.add(tube);
  // le tube debout sur son bouchon
  tubeRoot.position.set(0, 0.34 + TUBE_H / 2, 0);
  B.add(tubeRoot); world.tubeRoot = tubeRoot;
  // ombre de contact douce
  const shadow = new THREE.Mesh(new THREE.PlaneGeometry(2.2, 2.2), new THREE.MeshBasicMaterial({ map: softSprite('rgba(0,0,0,0.85)', 'rgba(0,0,0,0.35)'), transparent: true, depthWrite: false, blending: THREE.MultiplyBlending, premultipliedAlpha: true }));
  shadow.rotation.x = -Math.PI / 2; shadow.position.y = 0.345; B.add(shadow);
  world.dust = particles(420, 0.045, 0xffcc80, 29); B.add(world.dust);
  const halo = new THREE.Sprite(new THREE.SpriteMaterial({ map: softSprite('rgba(255,205,140,0.9)', 'rgba(160,90,40,0.35)'), blending: THREE.AdditiveBlending, depthWrite: false, transparent: true }));
  halo.scale.set(7, 7, 1); halo.position.set(0, 2.0, -2.2); B.add(halo); world.halo = halo;
  B.position.set(0, 0, -100);
}

// ------------------------------------------------------------------ animation
// A : la caméra rase le « 2 » puis recule et révèle le nombre
const camA = spline([[0, -3.6, -0.4, 2.4], [1.2, -1.8, 0.0, 5.0], [2.6, -0.4, 0.45, 8.2], [4.0, -0.1, 0.55, 9.2]]);
const lookA = spline([[0, -2.2, 0.2, 0], [1.2, -1.1, 0.35, 0], [2.6, -0.2, 0.5, 0], [4.0, -0.25, 0.55, 0]]);
// B : macro sur l'étiquette → recul en arc, tube au tiers droit
const camB = spline([[0, 0.9, 2.9, 1.9], [1.6, 1.6, 2.4, 4.0], [3.4, 0.3, 2.3, 8.0], [6.2, -0.4, 2.35, 9.4]]);
const lookB = spline([[0, 0.05, 2.7, 0], [1.6, 0.0, 2.1, 0], [3.4, -1.25, 1.6, 0], [6.2, -1.5, 1.55, 0]]);

function placeA(u) {
  A.visible = true; B.visible = false;
  scene.background.setHex(0x0f0805);
  camera.fov = 30; camera.position.copy(camA(u)); camera.lookAt(lookA(u)); camera.rotation.z += -0.04 * (1 - out3(ramp(u, 0, 2.6)));
  camera.updateProjectionMatrix();
  world.glyphs.forEach((g, i) => {
    const k = out3(ramp(u, 0.05 + i * 0.12, 1.0 + i * 0.12));
    g.piv.position.set(g.home.x, g.home.y - (1 - k) * 1.2, g.home.z - (1 - k) * 4);
    g.piv.rotation.set((1 - k) * 0.9, (1 - k) * -1.4 + 0.05 * Math.sin(u * 0.9 + i), 0);
  });
  // le métal chauffe puis se protège (passe de l'orange incandescent à l'or)
  world.hot.emissiveIntensity = 0.9 * Math.exp(-Math.pow((u - 1.5) / 0.9, 2));
  world.glowA.material.opacity = 0.35 + 0.4 * Math.exp(-Math.pow((u - 1.6) / 1.1, 2));
  key.position.set(-4, 5, 6); key.target.position.set(0, 0, 0); key.intensity = 1.6;
  rim.position.set(5, 2, -6); rim.target.position.set(0, 0, 0); rim.intensity = 3.2;
  glint.position.set(lerp(-6, 6, io(ramp(u, 0.8, 3.4))), 1.6, 2.2); glint.intensity = 22;
  // braises qui montent
  const e = world.embers, pos = e.geometry.attributes.position.array, b = e.userData.base;
  for (let i = 0; i < pos.length / 3; i++) {
    const y = ((b[i * 4 + 1] + (u + 4) * (0.12 + b[i * 4 + 3] * 0.25)) % 1);
    pos[i * 3] = (b[i * 4] - 0.5) * 16 + 0.3 * Math.sin(u * 1.5 + i);
    pos[i * 3 + 1] = -4 + y * 9;
    pos[i * 3 + 2] = -6 + b[i * 4 + 2] * 9;
  }
  e.geometry.attributes.position.needsUpdate = true; e.material.uniforms.uT.value = u;
  heat.uniforms.uK.value = 0.6 + 0.4 * Math.sin(u * 1.3); heat.uniforms.uT.value = u;
  bloom.strength = 0.55;
}

function placeB(u) {
  A.visible = false; B.visible = true;
  scene.background.setHex(0x050302);
  const o = B.position;
  camera.fov = 32; camera.position.copy(camB(u)).add(o); camera.lookAt(lookB(u).add(o));
  camera.updateProjectionMatrix();
  const tr = world.tubeRoot;
  tr.rotation.y = lerp(-0.9, 0.28, io(ramp(u, 0, 4.2))) + 0.04 * Math.sin(u * 0.7);
  key.position.set(o.x - 3, 5, o.z + 6); key.target.position.set(o.x, 1.8, o.z); key.intensity = 3.4;
  rim.position.set(o.x + 5, 3.5, o.z - 4); rim.target.position.set(o.x, 2, o.z); rim.intensity = 2.6;
  // reflet qui balaie le tube
  glint.position.set(o.x + lerp(-3, 3, io(ramp(u, 0.6, 3.8))), 2.4, o.z + 2.2); glint.intensity = 14;
  world.halo.material.opacity = 0.55 + 0.2 * out3(ramp(u, 2, 5));
  const d = world.dust, pos = d.geometry.attributes.position.array, b = d.userData.base;
  for (let i = 0; i < pos.length / 3; i++) {
    const y = ((b[i * 4 + 1] + (u + 2) * (0.02 + b[i * 4 + 3] * 0.04)) % 1);
    pos[i * 3] = o.x + (b[i * 4] - 0.5) * 12 + 0.25 * Math.sin(u * 0.6 + i);
    pos[i * 3 + 1] = 0.2 + y * 6.5;
    pos[i * 3 + 2] = o.z - 5 + b[i * 4 + 2] * 9;
  }
  d.geometry.attributes.position.needsUpdate = true; d.material.uniforms.uT.value = u;
  heat.uniforms.uK.value = 0;
  bloom.strength = 0.4;
}

export function renderAt(t) {
  if (t >= A0 - 0.05 && t <= A1 + 0.05) placeA(clamp(t - A0, 0, A1 - A0));
  else if (t >= B0 - 0.05 && t <= B1 + 0.05) placeB(clamp(t - B0, 0, B1 - B0));
  else return; // hors des plans 3D : rien à dessiner (le canevas est masqué)
  grade.uniforms.uTime.value = Math.floor(t * 30) / 30;
  composer.render();
}

export const ready = build();
window.__dbg = { renderer, scene, camera, renderAt, world };
