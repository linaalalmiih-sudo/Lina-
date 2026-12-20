// Concept Spotify « néon » — téléphone sur bureau en bois, caméra macro, trait de lumière qui suit l'interface.
// Format vertical 1080×1920. Tout est une fonction pure du temps t (secondes).
import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { TexturePass } from 'three/addons/postprocessing/TexturePass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';

const B = 0.5;
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const ramp = (t, a, b) => clamp((t - a) / (b - a));
const io = (x) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2);
const out3 = (x) => 1 - Math.pow(1 - clamp(x), 3);
const back = (x, s = 1.7) => { x = clamp(x); return 1 + (s + 1) * Math.pow(x - 1, 3) + s * Math.pow(x - 1, 2); };
const lerp = (a, b, k) => a + (b - a) * k;
const V = (x, y, z) => new THREE.Vector3(x, y, z);
const hash = (i) => { const x = Math.sin(i * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
const beatEnv = (t, k = 7) => Math.exp(-(((t % B) + B) % B) * k);
const GREEN = new THREE.Color(0x1ed760);

function spline(keys) {
  return (t) => {
    const n = keys.length - 1;
    if (t <= keys[0][0]) return V(keys[0][1], keys[0][2], keys[0][3]);
    if (t >= keys[n][0]) return V(keys[n][1], keys[n][2], keys[n][3]);
    let i = 0; while (t > keys[i + 1][0]) i++;
    const p = (k) => keys[clamp(k, 0, n)];
    const P0 = p(i - 1), P1 = p(i), P2 = p(i + 1), P3 = p(i + 2);
    const u = (t - P1[0]) / (P2[0] - P1[0]), dt = P2[0] - P1[0];
    const h = (j) => {
      const m1 = (P2[j] - P0[j]) / Math.max(1e-6, P2[0] - P0[0]) * dt, m2 = (P3[j] - P1[j]) / Math.max(1e-6, P3[0] - P1[0]) * dt;
      const u2 = u * u, u3 = u2 * u;
      return (2 * u3 - 3 * u2 + 1) * P1[j] + (u3 - 2 * u2 + u) * m1 + (-2 * u3 + 3 * u2) * P2[j] + (u3 - u2) * m2;
    };
    return V(h(1), h(2), h(3));
  };
}
const scalar = (keys) => { const f = spline(keys.map(([t, v]) => [t, v, 0, 0])); return (t) => f(t).x; };

// ------------------------------------------------------------------ rendu
const canvas = document.getElementById('gl');
const W = 1080, H = 1920;
const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, preserveDrawingBuffer: true });
renderer.setPixelRatio(1); renderer.setSize(W, H, false);
renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.05;
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x0a0605);
scene.fog = new THREE.Fog(0x0a0605, 9, 26);
const camera = new THREE.PerspectiveCamera(38, W / H, 0.02, 80);

function roomEnv() {
  const env = new THREE.Scene(); env.background = new THREE.Color(0x070504);
  const box = (w, h, x, y, z, c, k) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(k), side: THREE.DoubleSide }));
    m.position.set(x, y, z); m.lookAt(0, 0, 0); env.add(m);
  };
  box(3, 6, -7, 3, -3, 0xffc890, 4);     // fenêtre chaude
  box(8, 1.2, 0, 7, 0, 0xffffff, 1.6);   // plafond doux
  box(2, 3, 6, 2, 4, 0xffa060, 1.2);
  return new THREE.PMREMGenerator(renderer).fromScene(env, 0.03).texture;
}
scene.environment = roomEnv(); scene.environmentIntensity = 0.7;

const key = new THREE.SpotLight(0xffb27a, 110, 22, 0.55, 0.75, 1.6);
key.position.set(-3.2, 4.2, -1.2); key.castShadow = true; key.shadow.mapSize.set(2048, 2048); key.shadow.bias = -0.0004; key.shadow.radius = 6;
scene.add(key, key.target);
const amb = new THREE.HemisphereLight(0x5a4030, 0x0a0605, 0.35); scene.add(amb);
const head = new THREE.PointLight(0x1ed760, 0, 2.2, 1.6); scene.add(head);    // la tête du trait néon éclaire le bois

// post : MSAA + profondeur → profondeur de champ → bloom → étalonnage chaud
const msRT = new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, samples: 4 });
msRT.depthTexture = new THREE.DepthTexture(W, H); msRT.depthTexture.type = THREE.FloatType;
const composer = new EffectComposer(renderer, new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType }));
composer.setPixelRatio(1); composer.setSize(W, H);
const dof = new ShaderPass({
  uniforms: { tDiffuse: { value: null }, tDepth: { value: msRT.depthTexture }, uFocus: { value: 2 }, uAmount: { value: 10 }, uMax: { value: 22 }, uNear: { value: 0.02 }, uFar: { value: 80 }, uRes: { value: new THREE.Vector2(W, H) } },
  vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
  fragmentShader: `#include <packing>
    uniform sampler2D tDiffuse, tDepth; uniform float uFocus, uAmount, uMax, uNear, uFar; uniform vec2 uRes; varying vec2 vUv;
    float zAt(vec2 uv){ return -perspectiveDepthToViewZ(texture2D(tDepth, uv).x, uNear, uFar); }
    float coc(vec2 uv){ float z = zAt(uv); return min(uMax, uAmount * abs(z - uFocus) / max(z, .05)); }
    void main(){ float c0 = coc(vUv); vec4 base = texture2D(tDiffuse, vUv); if (c0 < .6) { gl_FragColor = base; return; }
      vec3 acc = base.rgb; float ws = 1.0; const int N = 24;
      for (int i = 1; i < N; i++) { float r = sqrt(float(i) / float(N)) * c0; float a = float(i) * 2.39996;
        vec2 o = vec2(cos(a), sin(a)) * r / uRes; float w = 1.0;
        if (i % 3 == 0) { float cs = coc(vUv + o); w = smoothstep(r - 1.5, r + .5, max(cs, c0 * .4)); }
        acc += texture2D(tDiffuse, vUv + o).rgb * w; ws += w; }
      gl_FragColor = vec4(acc / ws, base.a); }`,
});
const bloom = new UnrealBloomPass(new THREE.Vector2(W, H), 0.5, 0.5, 0.9);
const grade = new ShaderPass({
  uniforms: { tDiffuse: { value: null }, uTime: { value: 0 } },
  vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
  fragmentShader: `uniform sampler2D tDiffuse; uniform float uTime; varying vec2 vUv;
    float h(vec2 p){ return fract(sin(dot(p, vec2(12.9898,78.233)) + uTime*37.0) * 43758.5453); }
    void main(){ vec4 c = texture2D(tDiffuse, vUv); vec2 d = vUv - .5;
      c.rgb *= mix(.5, 1.0, smoothstep(.85, .2, length(d * vec2(1.3, .8))));
      float l = dot(c.rgb, vec3(.299,.587,.114)); c.rgb = mix(c.rgb, c.rgb * vec3(1.04, 1.0, .94), smoothstep(.0, .5, l));
      c.rgb += (h(vUv * 1000.0) - .5) * .025; gl_FragColor = c; }`,
});
composer.addPass(new TexturePass(msRT.texture)); composer.addPass(dof); composer.addPass(bloom); composer.addPass(new OutputPass()); composer.addPass(grade);

// ------------------------------------------------------------------ textures
function canvasTex(w, h) { const c = document.createElement('canvas'); c.width = w; c.height = h; const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return { c, g: c.getContext('2d'), t }; }
const PAL = [['#ff4632', '#ffcd2a'], ['#1DB954', '#0b3d2a'], ['#8D67AB', '#f59bff'], ['#2D46B9', '#9cf0e1'], ['#f037a5', '#ff9a3c'], ['#e8115b', '#1e3264'], ['#509bf5', '#fff2a8'], ['#27856a', '#c7f464'],
  ['#ba5d07', '#ffd1a1'], ['#1e3264', '#f037a5'], ['#e1118c', '#ffe5f4'], ['#056952', '#ff6437']];
function drawCover(g, i, x, y, s) {
  const [a, b] = PAL[i % 12]; const k = i % 4;
  g.save(); g.beginPath(); g.rect(x, y, s, s); g.clip();
  const gr = g.createLinearGradient(x, y, x + s, y + s); gr.addColorStop(0, a); gr.addColorStop(0.55, a); gr.addColorStop(1, '#121212');
  g.fillStyle = gr; g.fillRect(x, y, s, s); g.fillStyle = b; g.strokeStyle = b;
  if (k === 0) { g.beginPath(); g.arc(x + s * (0.35 + hash(i) * 0.3), y + s * (0.35 + hash(i + 9) * 0.3), s * 0.22, 0, Math.PI * 2); g.fill(); }
  else if (k === 1) { g.lineWidth = s * 0.05; g.translate(x + s / 2, y + s / 2); g.rotate(hash(i) * 3); for (let j = -8; j <= 8; j++) { g.beginPath(); g.moveTo(-s, j * s * 0.12); g.lineTo(s, j * s * 0.12); g.stroke(); } }
  else if (k === 2) { g.globalAlpha = 0.5; for (let j = 0; j < 4; j++) { g.beginPath(); g.moveTo(x + s * 0.6, y + s * 0.4); g.arc(x + s * 0.6, y + s * 0.4, s, j * 1.6, j * 1.6 + 0.6); g.fill(); } }
  else { g.lineWidth = s * 0.03; g.beginPath(); g.arc(x + s / 2, y + s * 1.2, s * 0.45, 0, Math.PI * 2); g.fill(); g.beginPath(); g.arc(x + s / 2, y + s * 1.2, s * 0.58, 0, Math.PI * 2); g.stroke(); }
  g.restore();
}
function rr(g, x, y, w, h, r) { g.beginPath(); g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r); g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath(); }

// bois : texture procédurale (veines + pores)
function woodTex() {
  const { c, g, t } = canvasTex(2048, 1024);
  const gr = g.createLinearGradient(0, 0, 0, 1024); gr.addColorStop(0, '#5a3420'); gr.addColorStop(1, '#4a2a18');
  g.fillStyle = gr; g.fillRect(0, 0, 2048, 1024);
  for (let i = 0; i < 520; i++) {
    const y0 = hash(i) * 1024, amp = 6 + hash(i + 3) * 26, f = 0.002 + hash(i + 5) * 0.004, ph = hash(i + 7) * 6;
    const dark = hash(i + 11) > 0.55;
    g.strokeStyle = dark ? `rgba(30,14,6,${0.12 + hash(i + 13) * 0.25})` : `rgba(150,95,55,${0.05 + hash(i + 17) * 0.12})`;
    g.lineWidth = 0.6 + hash(i + 19) * (dark ? 3.5 : 2);
    g.beginPath();
    for (let x = 0; x <= 2048; x += 16) { const y = y0 + amp * Math.sin(x * f + ph) + 4 * Math.sin(x * 0.02 + i); x ? g.lineTo(x, y) : g.moveTo(x, y); }
    g.stroke();
  }
  for (let i = 0; i < 9000; i++) { g.fillStyle = `rgba(20,8,2,${0.15 * hash(i * 3.1)})`; g.fillRect(hash(i * 1.7) * 2048, hash(i * 2.3) * 1024, 3 + hash(i) * 6, 1); }
  t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(1.2, 1.6);
  const rough = canvasTex(512, 256); { const r = rough.g; r.drawImage(c, 0, 0, 512, 256); const d = r.getImageData(0, 0, 512, 256); for (let i = 0; i < d.data.length; i += 4) { const v = 150 + (90 - d.data[i]) * 0.9; d.data[i] = d.data[i + 1] = d.data[i + 2] = clamp(v, 60, 230); } r.putImageData(d, 0, 0); }
  rough.t.colorSpace = THREE.NoColorSpace; rough.t.wrapS = rough.t.wrapT = THREE.RepeatWrapping; rough.t.repeat.copy(t.repeat);
  return { map: t, rough: rough.t };
}

// ------------------------------------------------------------------ écran (canvas 1000×2160 → l'interface)
const SW = 1000, SH = 2160;
const SCR = canvasTex(SW, SH);
// géométrie de l'interface « playlist », réutilisée par le trait néon (coordonnées écran en pixels)
const ROW0 = 1180, ROWH = 150;
function drawScreen(t) {
  const { g } = SCR;
  const on = out3(ramp(t, 0.3, 1.1));
  g.fillStyle = '#121212'; g.fillRect(0, 0, SW, SH);
  g.globalAlpha = on;
  g.fillStyle = '#fff'; g.font = '600 40px Montserrat'; g.fillText('21:12', 80, 100); rr(g, 820, 70, 90, 38, 10); g.fill();
  if (t < 11.6) {                                   // playlist « Night Drive »
    const gr = g.createLinearGradient(0, 140, 0, 1100); gr.addColorStop(0, '#6a2b8a'); gr.addColorStop(1, '#121212');
    g.fillStyle = gr; g.fillRect(0, 140, SW, 1000);
    drawCover(g, 9, 220, 200, 560);
    g.fillStyle = '#fff'; g.font = '800 92px Montserrat'; g.fillText('Night Drive', 60, 900);
    g.fillStyle = '#b3b3b3'; g.font = '600 38px Montserrat'; g.fillText('Playlist · 50 titres · 2 h 48', 60, 962);
    g.fillStyle = '#1DB954'; g.beginPath(); g.arc(870, 1060, 74, 0, Math.PI * 2); g.fill();
    g.fillStyle = '#121212'; g.beginPath(); g.moveTo(848, 1024); g.lineTo(848, 1096); g.lineTo(906, 1060); g.fill();
    const titles = ['Intro', 'Lumière', 'Encore', 'Vertige', 'Ici', 'Demain', 'Minuit', 'Retour'];
    for (let r = 0; r < 8; r++) {
      const y = ROW0 + r * ROWH, act = t > 3.2 && r === Math.min(7, Math.floor((t - 3.2) / 0.55));
      if (act) { g.fillStyle = 'rgba(30,215,96,.12)'; rr(g, 30, y - 10, 940, ROWH - 10, 20); g.fill(); }
      drawCover(g, (r * 5 + 2) % 12, 60, y, 110);
      g.fillStyle = act ? '#1ed760' : '#fff'; g.font = '700 48px Montserrat'; g.fillText(titles[r], 200, y + 52);
      g.fillStyle = '#b3b3b3'; g.font = '500 34px Montserrat'; g.fillText('Artiste concept · ' + (2 + r % 3) + ':' + String(10 + r * 7).padStart(2, '0'), 200, y + 98);
      g.fillStyle = '#b3b3b3'; for (let d = 0; d < 3; d++) { g.beginPath(); g.arc(900, y + 30 + d * 22, 6, 0, Math.PI * 2); g.fill(); }
    }
  } else {                                          // lecture en cours
    const gr = g.createLinearGradient(0, 0, 0, SH); gr.addColorStop(0, '#5a2a6e'); gr.addColorStop(0.65, '#121212'); g.fillStyle = gr; g.fillRect(0, 130, SW, SH);
    g.fillStyle = '#fff'; g.font = '700 36px Montserrat'; g.textAlign = 'center'; g.fillText('LECTURE EN COURS', SW / 2, 220); g.textAlign = 'left';
    drawCover(g, 9, 80, 300, 840);
    g.font = '800 80px Montserrat'; g.fillText('Night Drive', 80, 1300);
    g.fillStyle = '#b3b3b3'; g.font = '600 40px Montserrat'; g.fillText('Original Mix · Concept', 80, 1362);
    const liked = t > 13.0; const hs = liked ? 1 + 0.5 * Math.exp(-(t - 13.0) * 8) : 1;
    g.save(); g.translate(870, 1290); g.scale(hs * 1.5, hs * 1.5); g.lineWidth = 4;
    g.beginPath(); g.moveTo(0, 18); g.bezierCurveTo(-36, -6, -22, -34, 0, -14); g.bezierCurveTo(22, -34, 36, -6, 0, 18);
    if (liked) { g.fillStyle = '#1ed760'; g.fill(); } else { g.strokeStyle = '#b3b3b3'; g.stroke(); } g.restore();
    const p = 0.3 + (t - 11.6) * 0.04;
    g.fillStyle = 'rgba(255,255,255,.25)'; rr(g, 80, 1460, 840, 12, 6); g.fill();
    g.fillStyle = '#fff'; rr(g, 80, 1460, 840 * p, 12, 6); g.fill(); g.beginPath(); g.arc(80 + 840 * p, 1466, 18, 0, Math.PI * 2); g.fill();
    const s = 72 + Math.floor(t - 11.6); g.fillStyle = '#b3b3b3'; g.font = '600 34px Montserrat';
    g.fillText(Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0'), 80, 1530); g.fillText('3:48', 840, 1530);
    g.fillStyle = '#fff'; g.beginPath(); g.arc(500, 1720, 100, 0, Math.PI * 2); g.fill();
    g.fillStyle = '#121212'; g.fillRect(465, 1680, 24, 80); g.fillRect(511, 1680, 24, 80);
    g.fillStyle = '#fff'; [[260, -1], [740, 1]].forEach(([x, d]) => { g.beginPath(); g.moveTo(x - 30 * d, 1688); g.lineTo(x - 30 * d, 1752); g.lineTo(x + 22 * d, 1720); g.fill(); g.fillRect(d > 0 ? x + 22 : x - 32, 1688, 10, 64); });
  }
  g.globalAlpha = 1;
  SCR.t.needsUpdate = true;
}

// ------------------------------------------------------------------ monde
const world = {};
const PW = 1.5, PHh = 3.18, PD = 0.16;           // téléphone (unités ≈ décimètres)
const SCW = 1.40, SCH = SCW * SH / SW;            // écran
// pixel d'écran → point local du téléphone (sur la vitre)
const s2l = (px, py, lift = 0.0045) => V((px / SW - 0.5) * SCW, (0.5 - py / SH) * SCH, PD / 2 + lift);

function neonMat(k = 3) { return new THREE.MeshBasicMaterial({ color: GREEN.clone().multiplyScalar(k), toneMapped: false, transparent: true, depthWrite: false }); }
function makeTrail(points, radius, k, segs) {
  const curve = new THREE.CatmullRomCurve3(points, false, 'catmullrom', 0.02);
  const geo = new THREE.TubeGeometry(curve, segs, radius, 6, false);
  const core = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ color: new THREE.Color(0xeaffef).multiplyScalar(k * 1.3), toneMapped: false }));
  const halo = new THREE.Mesh(new THREE.TubeGeometry(curve, segs, radius * 3.2, 6, false), neonMat(k * 0.55));
  halo.material.opacity = 0.55; halo.material.blending = THREE.AdditiveBlending;
  return { curve, core, halo, segs, idx: geo.index.count / segs };
}
function setTrail(tr, k, len) {             // k 0..1 : la tête entre, parcourt, puis la queue sort
  const head = k * (1 + len); const a = clamp(head - len), b = clamp(head);
  const s = Math.floor(a * tr.segs), e = Math.ceil(b * tr.segs);
  const vis = e > s;
  for (const m of [tr.core, tr.halo]) { m.visible = vis; m.geometry.setDrawRange(s * tr.idx, Math.max(0, e - s) * tr.idx); }
}

async function build() {
  for (const f of ['800 40px Montserrat', '700 40px Montserrat', '600 40px Montserrat', '500 40px Montserrat']) await document.fonts.load(f);

  const wood = woodTex();
  const table = new THREE.Mesh(new THREE.PlaneGeometry(16, 12), new THREE.MeshPhysicalMaterial({ map: wood.map, roughnessMap: wood.rough, roughness: 1, clearcoat: 0.3, clearcoatRoughness: 0.4 }));
  table.rotation.x = -Math.PI / 2; table.receiveShadow = true; scene.add(table);

  // bokeh : petites lampes lointaines, floutées par la profondeur de champ
  for (let i = 0; i < 26; i++) {
    const m = new THREE.Mesh(new THREE.SphereGeometry(0.05 + hash(i) * 0.07, 12, 8), new THREE.MeshBasicMaterial({ color: new THREE.Color().setHSL(0.07 + hash(i + 4) * 0.05, 0.8, 0.6).multiplyScalar(2 + hash(i + 8) * 3), toneMapped: false }));
    m.position.set(-7 + hash(i + 1) * 14, 1.2 + hash(i + 2) * 4.5, -9 - hash(i + 3) * 6); scene.add(m);
  }
  // quelques objets de bureau : câble et pièces (comme sur un vrai bureau)
  const cable = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3([V(-6, 0.04, -1.8), V(-2.6, 0.04, -2.2), V(-1.2, 0.04, -3.2), V(1.5, 0.04, -3.6), V(6, 0.04, -2.5)]), 80, 0.04, 8), new THREE.MeshStandardMaterial({ color: 0x111111, roughness: 0.45 }));
  cable.castShadow = true; scene.add(cable);

  // téléphone
  const phone = new THREE.Group();
  const body = new THREE.Mesh(new RoundedBoxGeometry(PW, PHh, PD, 10, 0.22), new THREE.MeshPhysicalMaterial({ color: 0x2a2a2e, metalness: 0.9, roughness: 0.25, clearcoat: 1, clearcoatRoughness: 0.08 }));
  body.castShadow = true;
  const screen = new THREE.Mesh(new THREE.PlaneGeometry(SCW, SCH), new THREE.MeshBasicMaterial({ map: SCR.t, toneMapped: false, color: new THREE.Color(0.82, 0.82, 0.82) }));
  screen.position.z = PD / 2 + 0.002;
  const glass = new THREE.Mesh(new THREE.PlaneGeometry(PW - 0.06, PHh - 0.06), new THREE.MeshPhysicalMaterial({ color: 0x000000, roughness: 0.03, transparent: true, opacity: 0.18, envMapIntensity: 2.2, specularIntensity: 0, clearcoat: 0 }));
  glass.position.z = PD / 2 + 0.003;
  const island = new THREE.Mesh(new RoundedBoxGeometry(0.4, 0.11, 0.01, 2, 0.05), new THREE.MeshBasicMaterial({ color: 0x000000 }));
  island.position.set(0, PHh / 2 - 0.15, PD / 2 + 0.004);
  phone.add(body, screen, glass, island);
  scene.add(phone); world.phone = phone;

  // trait n°1 : marches d'escalier le long des lignes de la playlist (comme sur la référence)
  const p1 = [];
  p1.push(s2l(-40, ROW0 - 40)); p1.push(s2l(30, ROW0 - 40));
  for (let r = 0; r < 8; r++) {
    const y = ROW0 - 40 + r * ROWH, x = 30 + r * 110;
    p1.push(s2l(x, y)); p1.push(s2l(x + 110, y)); p1.push(s2l(x + 110, y + ROWH));
  }
  p1.push(s2l(SW + 60, SH - 120));
  world.t1 = makeTrail(p1, 0.007, 4, 900);
  // trait n°2 : fait le tour du bouton lecture et de la barre de progression (écran « lecture en cours »)
  const p2 = [s2l(-60, 1466)];
  for (let a = 0; a <= 64; a++) { const th = Math.PI + a / 64 * Math.PI * 2; p2.push(s2l(80 + 840 * (a / 64), 1466 + Math.sin(th * 3) * 4)); }
  for (let a = 0; a <= 72; a++) { const th = Math.PI - a / 72 * Math.PI * 2; p2.push(s2l(500 + Math.cos(th) * 150, 1720 + Math.sin(th) * 150)); }
  p2.push(s2l(500, 2020)); p2.push(s2l(500, SH + 80));
  world.t2 = makeTrail(p2, 0.007, 4, 700);
  [world.t1, world.t2].forEach((tr) => phone.add(tr.core, tr.halo));

  // carte « Ton titre n°1 » qui sort de l'écran
  const CW = 1000, CH = 560; const ct = canvasTex(CW, CH);
  { const g = ct.g; rr(g, 0, 0, CW, CH, 60); g.fillStyle = '#181818'; g.fill(); g.save(); g.clip();
    const gr = g.createLinearGradient(0, 0, CW, CH); gr.addColorStop(0, 'rgba(30,215,96,.35)'); gr.addColorStop(0.6, 'rgba(30,215,96,0)'); g.fillStyle = gr; g.fillRect(0, 0, CW, CH); g.restore();
    g.fillStyle = '#1ed760'; g.font = '700 38px Montserrat'; g.fillText('TON TITRE N°1 DE L\u2019ANNÉE', 60, 100);
    drawCover(g, 9, 60, 150, 200);
    g.fillStyle = '#fff'; g.font = '800 86px Montserrat'; g.fillText('Night Drive', 300, 240);
    g.fillStyle = '#b3b3b3'; g.font = '600 38px Montserrat'; g.fillText('Artiste concept', 300, 296);
    g.fillStyle = '#fff'; g.font = '800 120px Montserrat'; g.fillText('1 284', 60, 490); g.fillStyle = '#b3b3b3'; g.font = '600 44px Montserrat'; g.fillText('écoutes', 420, 486);
    g.fillStyle = '#1ed760'; g.font = '700 44px Montserrat'; g.fillText('+38 %', 790, 486); ct.t.needsUpdate = true; }
  const card = new THREE.Group();
  const cardMesh = new THREE.Mesh(new RoundedBoxGeometry(1.36, 1.36 * CH / CW, 0.03, 4, 0.05), [
    ...Array(4).fill(new THREE.MeshStandardMaterial({ color: 0x0e0e0e })),
    new THREE.MeshBasicMaterial({ map: ct.t, toneMapped: false }), new THREE.MeshStandardMaterial({ color: 0x0e0e0e })]);
  cardMesh.castShadow = true;
  // contour néon de la carte
  const cw = 1.36 / 2 + 0.01, chh = 1.36 * CH / CW / 2 + 0.01;
  const cpts = []; for (let a = 0; a <= 120; a++) { const th = a / 120 * Math.PI * 2; const c = Math.cos(th), s = Math.sin(th); cpts.push(V(Math.sign(c) * Math.pow(Math.abs(c), 0.18) * cw, Math.sign(s) * Math.pow(Math.abs(s), 0.18) * chh, 0.02)); }
  world.t3 = makeTrail(cpts, 0.006, 4, 400);
  card.add(cardMesh, world.t3.core, world.t3.halo); phone.add(card); world.card = card;

  // traits n°4 : éclats néon qui partent du téléphone sur le bois
  world.bursts = [];
  for (let j = 0; j < 7; j++) {
    const a = -0.4 + j * 0.47 + hash(j) * 0.2, L = 2.4 + hash(j + 2) * 2.2;
    const pts = [V(0, 0.02, 0)]; for (let k = 1; k <= 10; k++) { const u = k / 10; pts.push(V(Math.cos(a) * L * u + 0.3 * Math.sin(u * 3 + j) * u, 0.02, -Math.sin(a) * L * u * 0.8 + 0.25 * Math.cos(u * 4 + j) * u)); }
    const tr = makeTrail(pts, 0.012, 3.5, 120); scene.add(tr.core, tr.halo);
    const dot = new THREE.Mesh(new THREE.SphereGeometry(0.05, 16, 8), new THREE.MeshBasicMaterial({ color: GREEN.clone().multiplyScalar(5), toneMapped: false }));
    scene.add(dot); world.bursts.push({ tr, dot, end: pts[pts.length - 1] });
  }

  // logo final : mot-symbole en néon (contour lumineux) + bouton
  const LT = canvasTex(1600, 520);
  world.logoTex = LT;
  const logo = new THREE.Mesh(new THREE.PlaneGeometry(2.6, 0.845), new THREE.MeshBasicMaterial({ map: LT.t, transparent: true, toneMapped: false, depthWrite: false, blending: THREE.AdditiveBlending }));
  scene.add(logo); world.logo = logo;
}

function drawLogo(t) {
  const { g, t: tex } = world.logoTex; g.clearRect(0, 0, 1600, 520);
  const k = ramp(t, 20.6, 21.6);                       // le néon se dessine de gauche à droite
  const flick = t < 21.9 ? (hash(Math.floor(t * 30)) > 0.25 ? 1 : 0.35) : 1;
  g.save(); g.beginPath(); g.rect(0, 0, 1600 * io(k), 520); g.clip();
  g.font = '800 250px Montserrat'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.lineJoin = 'round';
  g.shadowColor = 'rgba(30,215,96,1)'; g.shadowBlur = 40; g.strokeStyle = 'rgba(30,215,96,.9)'; g.lineWidth = 16; g.strokeText('Spotify', 800, 250);
  g.shadowBlur = 10; g.strokeStyle = '#eafff0'; g.lineWidth = 5; g.strokeText('Spotify', 800, 250);
  g.restore();
  world.logo.material.color.setScalar(1.6 * flick * (0.92 + 0.08 * beatEnv(t, 5)));
  tex.needsUpdate = true;
}

// ------------------------------------------------------------------ chorégraphie
// position / visée de la caméra (le téléphone est couché à plat au centre, puis se redresse)
const camPos = spline([
  [0, 1.6, 1.3, 3.6], [2.6, -0.4, 1.1, 2.6],
  [3.0, -1.1, 0.42, 0.9], [5.2, 0.6, 0.38, 0.2], [7.0, 1.4, 0.55, -0.9],
  [8.0, 0.2, 2.6, 2.4], [11.4, -0.3, 2.9, 1.6],
  [12.0, 0.9, 1.2, 1.3], [14.8, -0.5, 1.4, 1.5],
  [15.4, 0.4, 3.6, 3.6], [18.8, -0.4, 3.0, 4.6],
  [20.2, 0.5, 2.7, 8.0], [25, 0, 2.5, 9.0]]);
const camLook = spline([
  [0, 0, 0.1, 0], [2.6, 0, 0.1, 0],
  [3.0, -0.3, 0.1, -0.6], [5.2, 0.1, 0.1, -0.4], [7.0, 0.4, 0.1, -1.2],
  [8.0, 0, 0.1, -0.2], [11.4, 0, 0.1, 0.2],
  [12.0, 0.2, 0.1, 0.6], [14.8, -0.1, 0.1, 0.9],
  [15.4, 0, 0.9, 0], [18.8, 0, 0.4, 0],
  [20.2, 0, 2.45, 0], [25, 0, 2.45, 0]]);
const fovAt = scalar([[0, 38], [3, 46], [7, 46], [8, 36], [12, 42], [15, 42], [15.4, 38], [19, 40], [20.2, 40], [25, 40]]);

function phonePose(t) {
  // couché à plat (écran vers le haut), puis redressé et posé en biais au final
  const up = io(ramp(t, 19.4, 20.4));
  const pos = V(0, lerp(PD / 2, PHh / 2 + 0.01, up), lerp(0, 0.3, up));
  const rot = new THREE.Euler(lerp(-Math.PI / 2, -0.04, up), lerp(0, 0.32, up), lerp(0.18, 0, up), 'YXZ');
  return { pos, rot };
}

function place(t) {
  const w = world;
  camera.fov = fovAt(t); camera.position.copy(camPos(t)); camera.lookAt(camLook(t)); camera.updateProjectionMatrix();

  const { pos, rot } = phonePose(t);
  w.phone.position.copy(pos); w.phone.rotation.copy(rot); w.phone.updateMatrixWorld(true);
  drawScreen(t);

  // trait 1 (3.0–7.2) — 2e passage rapide (7.9–9.4)
  const h1 = t < 7.6 ? ramp(t, 3.0, 7.2) : ramp(t, 7.9, 9.6);
  setTrail(w.t1, h1, t < 7.6 ? 0.22 : 0.4);
  // trait 2 (12.0–14.8)
  setTrail(w.t2, ramp(t, 12.0, 14.6), 0.3);
  // carte (15.2–19.2) : sort de l'écran et flotte
  const ck = back(ramp(t, 15.2, 16.0), 1.4), cout = io(ramp(t, 18.9, 19.4));
  w.card.visible = t > 15.15 && cout < 0.999;
  w.card.position.set(0, 0.1 + 0.08 * Math.sin(t * 1.4), PD / 2 + lerp(0.0, 0.75, ck) + cout * 0.4);
  w.card.rotation.set(lerp(0.6, -0.08, ck), 0.06 * Math.sin(t * 0.9), lerp(-0.25, 0.02, ck));
  w.card.scale.setScalar(Math.max(0.001, lerp(0.4, 1, ck) * (1 - cout)));
  { const hd = ramp(t, 15.6, 16.8), L = 0.3 + 0.7 * ramp(t, 16.4, 17.2); for (const m of [w.t3.core, w.t3.halo]) { const e = Math.ceil(hd * w.t3.segs), s0 = Math.floor(clamp(hd - L) * w.t3.segs); m.visible = e > s0; m.geometry.setDrawRange(s0 * w.t3.idx, (e - s0) * w.t3.idx); } }

  // éclats sur le bois (17.6–19.8)
  w.bursts.forEach((b, j) => {
    const st = 17.6 + j * 0.08, hk = out3(ramp(t, st, st + 0.9));
    const p = w.phone.position;
    b.tr.core.position.set(p.x, 0, p.z); b.tr.halo.position.copy(b.tr.core.position);
    setTrail(b.tr, hk * 0.69, 0.45);
    const fade = 1 - ramp(t, 19.4, 19.9);
    b.dot.visible = hk > 0.98 && fade > 0; b.dot.position.copy(b.end).add(b.tr.core.position);
    b.dot.scale.setScalar(Math.max(0.001, fade * (1 + 0.6 * Math.exp(-(t - st - 0.9) * 6))));
    if (fade <= 0) { b.tr.core.visible = b.tr.halo.visible = false; }
  });

  // logo néon
  const lk = ramp(t, 20.5, 20.6);
  w.logo.visible = lk > 0; w.logo.position.set(0, 4.4, 0); w.logo.lookAt(camera.position);
  if (w.logo.visible) drawLogo(t);

  // la tête lumineuse éclaire le bois et le téléphone
  let hp = null;
  const headOf = (tr, hk, obj, len) => { const u = clamp(hk * (1 + len)); return obj.localToWorld(tr.curve.getPointAt(u)); };
  if (t > 3.0 && t < 7.4) hp = headOf(w.t1, ramp(t, 3.0, 7.2), w.phone, 0.22);
  else if (t > 7.9 && t < 9.8) hp = headOf(w.t1, ramp(t, 7.9, 9.6), w.phone, 0.4);
  else if (t > 12 && t < 14.8) hp = headOf(w.t2, ramp(t, 12, 14.6), w.phone, 0.3);
  else if (t > 17.6 && t < 19.6) hp = w.phone.position.clone().add(V(0, 0.2, 0));
  head.intensity = hp ? (t > 17.6 && t < 19.6 ? 6 * (1 - ramp(t, 18.6, 19.6)) : 2.5) : 0;
  if (hp) head.position.copy(hp).add(V(0, 0.35, 0));

  // caméra macro qui suit la tête du trait (comme la référence)
  const mk1 = io(ramp(t, 2.9, 3.4)) * (1 - io(ramp(t, 6.8, 7.6))), mk2 = io(ramp(t, 11.7, 12.2)) * (1 - io(ramp(t, 14.5, 15.2)));
  const mk = Math.max(mk1, mk2);
  if (mk > 0 && hp) {
    const u = mk1 > 0 ? ramp(t, 3.0, 7.2) : ramp(t, 12, 14.6);
    const a = mk1 > 0 ? lerp(-1.1, 0.9, u) : lerp(0.9, -0.7, u), d = mk1 > 0 ? 0.95 : 1.25, hgt = mk1 > 0 ? 0.32 : 0.55;
    const cp = hp.clone().add(V(Math.sin(a) * d, hgt, Math.cos(a) * d));
    const lk = hp.clone().add(V(0, -0.05, 0));
    camera.position.lerp(cp, mk); camera.lookAt(camLook(t).lerp(lk, mk)); camera.fov = lerp(camera.fov, 44, mk); camera.updateProjectionMatrix();
  }

  // mise au point : sur le téléphone / la tête du trait / la carte
  const target = t > 15.2 && t < 19 ? w.card.getWorldPosition(V(0, 0, 0)) : hp && t < 15 ? hp : (t > 20 ? w.phone.position.clone().lerp(w.logo.position, 0.4) : w.phone.position);
  dof.uniforms.uFocus.value = camera.position.distanceTo(target);
  dof.uniforms.uAmount.value = t > 2.9 && t < 7.2 ? 13 : t > 11.8 && t < 15 ? 11 : t > 20 ? 7 : 10;
  key.target.position.set(0, 0, 0);
}

export function renderAt(t) {
  place(t);
  renderer.setRenderTarget(msRT); renderer.clear(); renderer.render(scene, camera);
  renderer.setRenderTarget(null);
  grade.uniforms.uTime.value = Math.floor(t * 30) / 30;
  composer.render();
}
export const ready = build();
window.__dbg = { renderAt, camera, scene, world };
