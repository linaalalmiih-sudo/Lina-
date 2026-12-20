// Concept Spotify v2 — scène 3D réaliste pilotée par HyperFrames (fonction pure du temps)
import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { TexturePass } from 'three/addons/postprocessing/TexturePass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { Reflector } from 'three/addons/objects/Reflector.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';

const B = 0.5; // 120 BPM
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const ramp = (t, a, b) => clamp((t - a) / (b - a));
const io = (x) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2);
const out3 = (x) => 1 - Math.pow(1 - clamp(x), 3);
const back = (x, s = 1.7) => { x = clamp(x); return 1 + (s + 1) * Math.pow(x - 1, 3) + s * Math.pow(x - 1, 2); };
const lerp = (a, b, k) => a + (b - a) * k;
const V = (x, y, z) => new THREE.Vector3(x, y, z);
const hash = (i) => { const x = Math.sin(i * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
const beatEnv = (t, k = 7) => Math.exp(-(((t % B) + B) % B) * k);
const GREEN = 0x1db954;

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
const W = 1920, H = 1080;
const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, preserveDrawingBuffer: true });
renderer.setPixelRatio(1); renderer.setSize(W, H, false);
renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.0;
renderer.outputColorSpace = THREE.SRGBColorSpace;

const scene = new THREE.Scene();
const BG = new THREE.Color(0x0b0b0b);
scene.background = BG.clone(); scene.fog = new THREE.Fog(0x0b0b0b, 10, 30);
const camera = new THREE.PerspectiveCamera(32, W / H, 0.05, 120);

function studioEnv() {
  const env = new THREE.Scene(); env.background = new THREE.Color(0x050505);
  const box = (w, h, x, y, z, c, k) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(k), side: THREE.DoubleSide }));
    m.position.set(x, y, z); m.lookAt(0, 0, 0); env.add(m);
  };
  box(9, 2.5, 0, 7, 1, 0xffffff, 5);      // softbox plafond
  box(2, 8, -9, 1, 2, 0xffffff, 3.5);     // bande gauche
  box(2, 8, 9, 1, -2, 0xdfffe9, 2.5);     // bande droite légèrement verte
  box(10, 1.2, 0, 0, -9, 0x1db954, 1.4);  // contre-jour vert
  return new THREE.PMREMGenerator(renderer).fromScene(env, 0.02).texture;
}
scene.environment = studioEnv(); scene.environmentIntensity = 0.9;

const key = new THREE.SpotLight(0xffffff, 90, 30, 0.6, 0.6, 1.6); key.position.set(-4, 7, 5); scene.add(key, key.target);
const rim = new THREE.DirectionalLight(0x1db954, 2.2); rim.position.set(4, 3, -6); scene.add(rim, rim.target);
const fill = new THREE.PointLight(0xffffff, 4, 14, 2); fill.position.set(3, 3, 4); scene.add(fill);
const glow = new THREE.PointLight(GREEN, 0, 8, 2); glow.position.set(0, 0.6, 0); scene.add(glow);

// post-production : MSAA + profondeur → profondeur de champ → bloom → ACES → étalonnage
const msRT = new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, samples: 4 });
msRT.depthTexture = new THREE.DepthTexture(W, H); msRT.depthTexture.type = THREE.FloatType;
const composer = new EffectComposer(renderer, new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType }));
composer.setPixelRatio(1); composer.setSize(W, H);
const src = new TexturePass(msRT.texture);
const dof = new ShaderPass({
  uniforms: { tDiffuse: { value: null }, tDepth: { value: msRT.depthTexture }, uFocus: { value: 6 }, uAmount: { value: 10 }, uMax: { value: 16 }, uNear: { value: 0.05 }, uFar: { value: 120 }, uRes: { value: new THREE.Vector2(W, H) } },
  vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
  fragmentShader: `#include <packing>
    uniform sampler2D tDiffuse, tDepth; uniform float uFocus, uAmount, uMax, uNear, uFar; uniform vec2 uRes; varying vec2 vUv;
    float zAt(vec2 uv){ return -perspectiveDepthToViewZ(texture2D(tDepth, uv).x, uNear, uFar); }
    float coc(vec2 uv){ float z = zAt(uv); return min(uMax, uAmount * abs(z - uFocus) / max(z, .05)); }
    void main(){ float c0 = coc(vUv); vec4 base = texture2D(tDiffuse, vUv); if (c0 < .6) { gl_FragColor = base; return; }
      vec3 acc = base.rgb; float ws = 1.0; const int N = 22;
      for (int i = 1; i < N; i++) { float r = sqrt(float(i) / float(N)) * c0; float a = float(i) * 2.39996;
        vec2 o = vec2(cos(a), sin(a)) * r / uRes; float w = 1.0;
        if (i % 3 == 0) { float cs = coc(vUv + o); w = smoothstep(r - 1.5, r + .5, max(cs, c0 * .4)); }
        acc += texture2D(tDiffuse, vUv + o).rgb * w; ws += w; }
      gl_FragColor = vec4(acc / ws, base.a); }`,
});
const bloom = new UnrealBloomPass(new THREE.Vector2(W, H), 0.55, 0.5, 0.82);
const grade = new ShaderPass({
  uniforms: { tDiffuse: { value: null }, uTime: { value: 0 } },
  vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
  fragmentShader: `uniform sampler2D tDiffuse; uniform float uTime; varying vec2 vUv;
    float h(vec2 p){ return fract(sin(dot(p, vec2(12.9898,78.233)) + uTime*37.0) * 43758.5453); }
    void main(){ vec4 c = texture2D(tDiffuse, vUv); vec2 d = vUv - .5;
      c.rgb *= mix(.55, 1.0, smoothstep(.95, .2, length(d * vec2(1.0, .85))));
      c.rgb += (h(vUv * 1000.0) - .5) * .02; gl_FragColor = c; }`,
});
composer.addPass(src); composer.addPass(dof); composer.addPass(bloom); composer.addPass(new OutputPass()); composer.addPass(grade);

// ------------------------------------------------------------------ textures dessinées
export const PAL = [['#ff4632', '#ffcd2a'], ['#1DB954', '#0b3d2a'], ['#8D67AB', '#f59bff'], ['#2D46B9', '#9cf0e1'], ['#f037a5', '#ff9a3c'], ['#e8115b', '#1e3264'], ['#509bf5', '#fff2a8'], ['#27856a', '#c7f464'],
  ['#ba5d07', '#ffd1a1'], ['#1e3264', '#f037a5'], ['#e1118c', '#ffe5f4'], ['#056952', '#ff6437']];
const NAMES = ['Golden Hour', 'Deep Focus', 'Velvet', 'Blue Lines', 'Sunset Tape', 'Midnight', 'Daydream', 'Green Room', 'Amber', 'Neon Rain', 'Pink Noise', 'Weekend'];
function drawCover(g, i, x, y, s, title = true) {
  const [a, b] = PAL[i % 12]; const k = i % 4;
  g.save(); g.beginPath(); g.rect(x, y, s, s); g.clip();
  const gr = g.createLinearGradient(x, y, x + s, y + s); gr.addColorStop(0, a); gr.addColorStop(0.55, a); gr.addColorStop(1, '#121212');
  g.fillStyle = gr; g.fillRect(x, y, s, s); g.fillStyle = b; g.strokeStyle = b;
  if (k === 0) { g.beginPath(); g.arc(x + s * (0.35 + hash(i) * 0.3), y + s * (0.35 + hash(i + 9) * 0.3), s * 0.22, 0, Math.PI * 2); g.fill(); }
  else if (k === 1) { g.lineWidth = s * 0.05; g.translate(x + s / 2, y + s / 2); g.rotate(hash(i) * 3); for (let j = -8; j <= 8; j++) { g.beginPath(); g.moveTo(-s, j * s * 0.12); g.lineTo(s, j * s * 0.12); g.stroke(); } g.setTransform(1, 0, 0, 1, 0, 0); }
  else if (k === 2) { for (let j = 0; j < 4; j++) { g.globalAlpha = 0.5; g.beginPath(); g.moveTo(x + s * 0.6, y + s * 0.4); g.arc(x + s * 0.6, y + s * 0.4, s, j * 1.6, j * 1.6 + 0.6); g.fill(); } g.globalAlpha = 1; }
  else { g.lineWidth = s * 0.03; g.beginPath(); g.arc(x + s / 2, y + s * 1.2, s * 0.45, 0, Math.PI * 2); g.fill(); g.beginPath(); g.arc(x + s / 2, y + s * 1.2, s * 0.58, 0, Math.PI * 2); g.stroke(); }
  if (title) {
    g.fillStyle = '#fff'; g.font = `800 ${Math.round(s * 0.085)}px Montserrat`; g.fillText(NAMES[i % 12], x + s * 0.06, y + s * 0.92);
    g.globalAlpha = 0.85; g.font = `600 ${Math.round(s * 0.04)}px Montserrat`; g.fillText('PLAYLIST', x + s * 0.06, y + s * 0.1); g.globalAlpha = 1;
  }
  g.restore();
}
function canvasTex(w, h) { const c = document.createElement('canvas'); c.width = w; c.height = h; const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return { c, g: c.getContext('2d'), t }; }

// écran du téléphone (dessiné à chaque image selon le temps)
const SCR = canvasTex(620, 1340);
const MOODS = [['Focus', '#2D46B9'], ['Workout', '#E8571E'], ['Chill', '#8D67AB'], ['Night drive', '#B8237E']];
function rr(g, x, y, w, h, r) { g.beginPath(); g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r); g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath(); }
function drawScreen(t) {
  const { g } = SCR; const Wd = 620, Hd = 1340;
  g.fillStyle = '#121212'; g.fillRect(0, 0, Wd, Hd);
  g.fillStyle = '#fff'; g.font = '600 26px Montserrat'; g.fillText('21:12', 46, 62);
  g.fillRect(520, 44, 44, 20);
  if (t < 12) {                                         // bibliothèque qui défile
    const scroll = Math.max(0, (t - 8) * 60);
    g.save(); g.translate(0, -scroll);
    g.font = '800 54px Montserrat'; g.fillText('Bonsoir', 40, 170);
    for (let i = 0; i < 12; i++) {
      const col = i % 2, row = Math.floor(i / 2);
      drawCover(g, i, 40 + col * 280, 220 + row * 330, 260, false);
      g.fillStyle = '#fff'; g.font = '700 26px Montserrat'; g.fillText(NAMES[i], 40 + col * 280, 220 + row * 330 + 296);
    }
    g.restore();
  } else if (t < 17) {                                  // playlist du mood
    const m = clamp(Math.floor((t - 12) / 1.25), 0, 3); const [name, col] = MOODS[m];
    const gr = g.createLinearGradient(0, 80, 0, 760); gr.addColorStop(0, col); gr.addColorStop(1, '#121212');
    g.fillStyle = gr; g.fillRect(0, 80, Wd, 700);
    drawCover(g, [1, 0, 2, 9][m], 130, 140, 360, false);
    g.fillStyle = '#fff'; g.font = '800 58px Montserrat'; g.fillText(name, 40, 590);
    g.fillStyle = '#b3b3b3'; g.font = '600 24px Montserrat'; g.fillText('Playlist · 50 titres · concept', 40, 632);
    g.fillStyle = '#1DB954'; g.beginPath(); g.arc(540, 690, 46, 0, Math.PI * 2); g.fill();
    g.fillStyle = '#121212'; g.beginPath(); g.moveTo(528, 668); g.lineTo(528, 712); g.lineTo(562, 690); g.fill();
    for (let r = 0; r < 6; r++) {
      const y = 790 + r * 92; drawCover(g, (m * 3 + r) % 12, 40, y, 70, false);
      g.fillStyle = r === 0 ? '#1DB954' : '#fff'; g.font = '700 28px Montserrat'; g.fillText(['Intro', 'Lumière', 'Encore', 'Vertige', 'Ici', 'Demain'][r] + ' ' + (m + 1), 130, y + 32);
      g.fillStyle = '#b3b3b3'; g.font = '500 22px Montserrat'; g.fillText('Artiste concept', 130, y + 62);
    }
  } else {                                              // lecture en cours
    const gr = g.createLinearGradient(0, 0, 0, Hd); gr.addColorStop(0, '#5a2a6e'); gr.addColorStop(0.7, '#121212'); g.fillStyle = gr; g.fillRect(0, 80, Wd, Hd);
    g.fillStyle = '#fff'; g.font = '700 24px Montserrat'; g.fillText('LECTURE EN COURS', 200, 140);
    drawCover(g, 9, 50, 200, 520, false);
    g.font = '800 50px Montserrat'; g.fillText('Night Drive', 50, 820);
    g.fillStyle = '#b3b3b3'; g.font = '600 26px Montserrat'; g.fillText('Original Mix · Concept', 50, 862);
    const liked = t > 19;
    g.strokeStyle = liked ? '#1DB954' : '#b3b3b3'; g.fillStyle = '#1DB954'; g.lineWidth = 4;
    g.save(); g.translate(540, 820); const hs = liked ? 1 + 0.4 * Math.exp(-(t - 19) * 8) : 1; g.scale(hs, hs);
    g.beginPath(); g.moveTo(0, 18); g.bezierCurveTo(-36, -6, -22, -34, 0, -14); g.bezierCurveTo(22, -34, 36, -6, 0, 18); liked ? g.fill() : g.stroke(); g.restore();
    const p = 0.3 + (t - 17) * 0.06;
    g.fillStyle = 'rgba(255,255,255,.25)'; rr(g, 50, 920, 520, 8, 4); g.fill();
    g.fillStyle = '#fff'; rr(g, 50, 920, 520 * p, 8, 4); g.fill(); g.beginPath(); g.arc(50 + 520 * p, 924, 12, 0, Math.PI * 2); g.fill();
    const s = 72 + Math.floor((t - 17)); g.fillStyle = '#b3b3b3'; g.font = '600 22px Montserrat';
    g.fillText(`${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`, 50, 970); g.fillText('3:48', 520, 970);
    g.fillStyle = '#fff'; g.beginPath(); g.arc(310, 1080, 62, 0, Math.PI * 2); g.fill();
    g.fillStyle = '#121212'; g.fillRect(290, 1055, 14, 50); g.fillRect(316, 1055, 14, 50);
    g.fillStyle = '#fff'; [[170, -1], [450, 1]].forEach(([x, d]) => { g.beginPath(); g.moveTo(x - 18 * d, 1060); g.lineTo(x - 18 * d, 1100); g.lineTo(x + 14 * d, 1080); g.fill(); g.fillRect(x + 14 * d - (d > 0 ? 0 : 6), 1060, 6, 40); });
  }
  SCR.t.needsUpdate = true;
}

// ------------------------------------------------------------------ monde
const world = {};
async function build() {
  await document.fonts.load('800 40px Montserrat'); await document.fonts.load('600 20px Montserrat'); await document.fonts.load('700 20px Montserrat');

  const refl = new Reflector(new THREE.PlaneGeometry(80, 80), { textureWidth: 960, textureHeight: 540, color: 0x6a6a6a });
  refl.rotation.x = -Math.PI / 2; scene.add(refl);
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(80, 80), new THREE.MeshStandardMaterial({ color: 0x0c0c0c, roughness: 0.5, transparent: true, opacity: 0.86 }));
  floor.rotation.x = -Math.PI / 2; floor.position.y = 0.002; scene.add(floor); world.floor = floor;

  // ---- platine + vinyle
  const plinth = new THREE.Mesh(new RoundedBoxGeometry(5.4, 0.3, 4.4, 6, 0.08), new THREE.MeshPhysicalMaterial({ color: 0x161616, roughness: 0.35, metalness: 0.2, clearcoat: 0.6 }));
  plinth.position.set(0.3, 0.15, 0); scene.add(plinth); world.plinth = plinth;
  const platter = new THREE.Mesh(new THREE.CylinderGeometry(2.05, 2.05, 0.08, 128), new THREE.MeshStandardMaterial({ color: 0x9a9a9a, metalness: 1, roughness: 0.25 }));
  platter.position.set(0, 0.34, 0); scene.add(platter); world.platter = platter;
  const groove = canvasTex(1024, 1024);
  { const g = groove.g; g.fillStyle = '#0a0a0a'; g.fillRect(0, 0, 1024, 1024);
    for (let r = 160; r < 505; r += 1.6) { g.strokeStyle = `rgba(255,255,255,${0.04 + 0.05 * hash(r)})`; g.lineWidth = 0.8; g.beginPath(); g.arc(512, 512, r, 0, Math.PI * 2); g.stroke(); }
    for (const r of [250, 330, 410]) { g.strokeStyle = 'rgba(0,0,0,1)'; g.lineWidth = 5; g.beginPath(); g.arc(512, 512, r, 0, Math.PI * 2); g.stroke(); } }
  const lab = canvasTex(512, 512);
  { const g = lab.g; g.fillStyle = '#1DB954'; g.beginPath(); g.arc(256, 256, 256, 0, Math.PI * 2); g.fill();
    g.fillStyle = '#121212'; g.font = '800 44px Montserrat'; g.textAlign = 'center'; g.fillText('NIGHT DRIVE', 256, 190);
    g.font = '600 24px Montserrat'; g.fillText('CONCEPT · 33 ⅓', 256, 350); g.beginPath(); g.arc(256, 256, 14, 0, Math.PI * 2); g.fill(); }
  const vinyl = new THREE.Group();
  const disc = new THREE.Mesh(new THREE.CylinderGeometry(2, 2, 0.03, 160), [
    new THREE.MeshPhysicalMaterial({ color: 0x0a0a0a, roughness: 0.3 }),
    new THREE.MeshPhysicalMaterial({ map: groove.t, roughness: 0.28, metalness: 0.1, clearcoat: 1, clearcoatRoughness: 0.15, sheen: 0.4, sheenColor: new THREE.Color(0x444444) }),
    new THREE.MeshPhysicalMaterial({ color: 0x0a0a0a, roughness: 0.3 })]);
  const label = new THREE.Mesh(new THREE.CircleGeometry(0.62, 64), new THREE.MeshStandardMaterial({ map: lab.t, roughness: 0.55 }));
  label.rotation.x = -Math.PI / 2; label.position.y = 0.0165;
  vinyl.add(disc, label); vinyl.position.set(0, 0.395, 0); scene.add(vinyl); world.vinyl = vinyl;
  // bras de lecture
  const metal = new THREE.MeshStandardMaterial({ color: 0xd8d8d8, metalness: 1, roughness: 0.18 });
  const arm = new THREE.Group(); arm.position.set(2.4, 0.3, -1.5);
  const post = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.2, 0.5, 32), metal); post.position.y = 0.25;
  const pivot = new THREE.Group(); pivot.position.y = 0.48;
  const tube = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.035, 2.4, 16), metal); tube.rotation.x = Math.PI / 2; tube.position.z = 1.1;
  const head = new THREE.Mesh(new RoundedBoxGeometry(0.22, 0.08, 0.38, 3, 0.03), new THREE.MeshStandardMaterial({ color: 0x1DB954, metalness: 0.3, roughness: 0.35 }));
  head.position.set(0, -0.06, 2.3);
  const cw = new THREE.Mesh(new THREE.CylinderGeometry(0.14, 0.14, 0.22, 32), metal); cw.rotation.x = Math.PI / 2; cw.position.z = -0.25;
  pivot.add(tube, head, cw); arm.add(post, pivot); scene.add(arm); world.pivot = pivot; world.arm = arm;

  // ---- anneau d'égaliseur
  const NB = 72;
  const bars = new THREE.InstancedMesh(new RoundedBoxGeometry(0.1, 1, 0.1, 2, 0.03), new THREE.MeshPhysicalMaterial({ color: GREEN, emissive: GREEN, emissiveIntensity: 0.35, roughness: 0.2, metalness: 0.1, clearcoat: 1 }), NB);
  scene.add(bars); world.bars = bars; world.NB = NB;

  // ---- téléphone
  const phone = new THREE.Group();
  const body = new THREE.Mesh(new RoundedBoxGeometry(1.55, 3.2, 0.16, 8, 0.2), new THREE.MeshPhysicalMaterial({ color: 0x1b1b1d, metalness: 0.85, roughness: 0.28, clearcoat: 1, clearcoatRoughness: 0.1 }));
  const screen = new THREE.Mesh(new THREE.PlaneGeometry(1.42, 3.07), new THREE.MeshBasicMaterial({ map: SCR.t, toneMapped: false }));
  screen.position.z = 0.0815;
  const glass = new THREE.Mesh(new THREE.PlaneGeometry(1.42, 3.07), new THREE.MeshPhysicalMaterial({ color: 0x000000, roughness: 0.02, metalness: 0, transparent: true, opacity: 0.12, envMapIntensity: 1.6, clearcoat: 1 }));
  glass.position.z = 0.083;
  const island = new THREE.Mesh(new RoundedBoxGeometry(0.42, 0.12, 0.01, 2, 0.05), new THREE.MeshBasicMaterial({ color: 0x000000 }));
  island.position.set(0, 1.42, 0.085);
  phone.add(body, screen, glass, island); scene.add(phone); world.phone = phone;

  // ---- pochettes 3D
  world.covers = [];
  for (let i = 0; i < 12; i++) {
    const ct = canvasTex(512, 512); drawCover(ct.g, i, 0, 0, 512); ct.t.needsUpdate = true;
    const m = new THREE.Mesh(new RoundedBoxGeometry(1.2, 1.2, 0.03, 2, 0.02), [
      ...Array(4).fill(new THREE.MeshStandardMaterial({ color: 0x111111 })),
      new THREE.MeshPhysicalMaterial({ map: ct.t, roughness: 0.35, clearcoat: 0.8, clearcoatRoughness: 0.2 }),
      new THREE.MeshStandardMaterial({ color: 0x111111 })]);
    scene.add(m); world.covers.push(m);
  }

  // ---- final : sphère verte + anneaux
  const orb = new THREE.Mesh(new THREE.SphereGeometry(0.5, 64, 32), new THREE.MeshPhysicalMaterial({ color: GREEN, emissive: GREEN, emissiveIntensity: 1.6, roughness: 0.15, clearcoat: 1 }));
  scene.add(orb); world.orb = orb;
  world.rings = [];
  for (let j = 0; j < 5; j++) {
    const r = new THREE.Mesh(new THREE.TorusGeometry(1, 0.012, 8, 160), new THREE.MeshBasicMaterial({ color: GREEN, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false }));
    scene.add(r); world.rings.push(r);
  }
}

// ------------------------------------------------------------------ chorégraphie
const PH = V(0, 2.15, 0); // position du téléphone
const camPos = spline([
  [0, 1.5, 0.62, 1.55], [1.4, 2.4, 1.0, 2.3], [2.9, 2.2, 3.2, 4.4], [4.8, -1.8, 4.6, 5.6], [6.8, 0, 2.6, 7.6],
  [8.5, 3.0, 2.9, 7.1], [10.2, -2.6, 2.6, 7.2], [12.0, -0.6, 2.4, 7.4], [17.0, 0.4, 2.3, 7.6],
  [18.0, 0.25, 2.2, 6.6], [20.8, -0.1, 2.15, 6.0], [22.0, 0, 2.2, 7.8], [25, 0, 2.25, 8.4]]);
const camLook = spline([
  [0, 1.1, 0.4, 0.45], [1.4, 0.9, 0.45, 0.1], [2.9, 0, 0.4, 0], [4.8, 0, 0.6, 0], [6.8, 0, 1.4, 0],
  [8.5, -1.35, 2.0, 0], [10.2, -1.4, 2.0, 0], [12.0, -1.3, 2.0, 0], [17.0, -1.3, 2.0, 0],
  [18.0, -1.35, 2.15, 0], [20.8, -1.3, 2.15, 0], [22.0, 0, 2.3, 0], [25, 0, 2.3, 0]]);
const fovAt = scalar([[0, 30], [2.9, 34], [6.8, 30], [12, 30], [17, 30], [18, 32], [21, 32], [25, 30]]);
const focusAt = (t) => camPos(t).distanceTo(t < 6.8 ? V(0.8, 0.4, 0.3) : PH);
const apertureAt = scalar([[0, 14], [1.4, 12], [2.9, 7], [6.8, 8], [12, 9], [17, 9], [18, 12], [21, 8], [25, 6]]);
const MOODC = [0x2d46b9, 0xe8571e, 0x8d67ab, 0xb8237e];

function bgColorAt(t) {
  const c = new THREE.Color(0x0b0b0b);
  if (t > 11.8 && t < 17.2) {
    const m = clamp(Math.floor((t - 12) / 1.25), 0, 3), u = (t - 12) - m * 1.25;
    const k = (m === 0 ? out3(ramp(t, 11.8, 12.3)) : 1) * (m === 3 ? 1 - ramp(t, 16.8, 17.2) : 1);
    const prev = m === 0 ? new THREE.Color(0x0b0b0b) : new THREE.Color(MOODC[m - 1]).multiplyScalar(0.55);
    const cur = new THREE.Color(MOODC[m]).multiplyScalar(0.55);
    c.copy(prev.lerp(cur, out3(u / 0.35))).lerp(new THREE.Color(0x0b0b0b), 1 - k);
  }
  return c;
}

function place(t) {
  const W_ = world;
  // caméra
  camera.fov = fovAt(t); camera.position.copy(camPos(t)); camera.lookAt(camLook(t)); camera.updateProjectionMatrix();
  dof.uniforms.uFocus.value = focusAt(t); dof.uniforms.uAmount.value = apertureAt(t);
  // fond / brouillard / lumière d'ambiance selon le mood
  const bg = bgColorAt(t); scene.background.copy(bg); scene.fog.color.copy(bg);
  rim.color.set(t > 11.8 && t < 17.2 ? MOODC[clamp(Math.floor((t - 12) / 1.25), 0, 3)] : GREEN);
  // vinyle + bras
  W_.vinyl.rotation.y = -t * 3.5;
  const drop = io(ramp(t, 0.5, 1.45));
  W_.pivot.rotation.y = lerp(0.15, -0.42, drop); W_.pivot.rotation.x = lerp(-0.06, 0.035, io(ramp(t, 1.2, 1.5)));
  glow.intensity = 4 * Math.exp(-Math.max(0, t - 1.5) * 1.5) * (t > 1.5 ? 1 : 0) + (t > 3 && t < 12 ? 3 * beatEnv(t) : 0);
  // égaliseur en anneau
  const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), s = new THREE.Vector3(), p = new THREE.Vector3();
  const vis = out3(ramp(t, 2.9, 3.6)) * (1 - out3(ramp(t, 11.5, 12.2)));
  for (let i = 0; i < W_.NB; i++) {
    const a = i / W_.NB * Math.PI * 2;
    const spec = 0.25 + 0.75 * Math.abs(Math.sin(i * 0.37 + t * 3.1) * Math.cos(i * 0.13 - t * 1.7)) + 0.2 * hash(i + Math.floor(t / B) * 13);
    const h = Math.max(0.001, vis * (0.15 + spec * 1.5 * (0.55 + 0.45 * beatEnv(t))));
    p.set(Math.cos(a) * 2.55, 0.3 + h / 2, Math.sin(a) * 2.55); q.setFromAxisAngle(V(0, 1, 0), -a); s.set(1, h, 1);
    m4.compose(p, q, s); W_.bars.setMatrixAt(i, m4);
  }
  W_.bars.instanceMatrix.needsUpdate = true; W_.bars.visible = vis > 0.001;
  // téléphone : sort du vinyle, flotte, se tourne vers nous
  const up = back(ramp(t, 6.6, 7.6), 1.4), shrink = io(ramp(t, 20.9, 21.6));
  W_.phone.visible = t > 6.55 && shrink < 0.999;
  W_.phone.position.set(PH.x, lerp(0.4, PH.y, up) + 0.05 * Math.sin(t * 1.3), PH.z);
  W_.phone.rotation.set(lerp(-1.2, 0, up) + 0.03 * Math.sin(t * 0.9), lerp(2.5, 0, up) + (t < 17.5 ? 0.18 * Math.sin((t - 7) * 0.6) : 0) * (1 - ramp(t, 17, 18)), 0.03 * Math.sin(t * 0.7));
  W_.phone.scale.setScalar(Math.max(0.001, up * (1 - shrink)));
  if (W_.phone.visible) drawScreen(t);
  // pochettes : jaillissent du téléphone et forment un arc derrière lui
  W_.covers.forEach((c, i) => {
    const tin = 7.8 + i * 0.12, k = out3(ramp(t, tin, tin + 0.9)), kout = io(ramp(t, 16.9, 17.6));
    c.visible = k > 0.001 && kout < 0.999;
    const a = (i - 5.5) / 12 * Math.PI * 1.25 + (t - 8) * 0.05;
    const target = V(Math.sin(a) * 4.2, 2.2 + Math.cos(i * 1.7) * 0.9, -2.6 + Math.cos(a) * -1.2);
    c.position.copy(PH).lerp(target, k); c.position.y += kout * 4;
    c.lookAt(camera.position.x * 0.3, 2.2, 8);
    c.rotateY((1 - k) * 3 + 0.1 * Math.sin(t + i));
    const mood = t > 12 && t < 17 ? clamp(Math.floor((t - 12) / 1.25), 0, 3) : -1;
    const sc = k * (mood >= 0 && i % 4 === mood ? 1.18 + 0.06 * beatEnv(t) : 1) * (1 - kout);
    c.scale.setScalar(Math.max(0.001, sc));
  });
  // final
  const ok = back(ramp(t, 21.2, 21.7), 2.2) * (1 - io(ramp(t, 24.3, 24.9)));
  W_.orb.visible = ok > 0.001; W_.orb.position.set(0, 2.25 + 0.95 * io(ramp(t, 21.7, 22.3)), 0); W_.orb.scale.setScalar(Math.max(0.001, ok * (0.9 + 0.12 * beatEnv(t, 9)) * lerp(1, 0.45, io(ramp(t, 21.7, 22.3)))));
  W_.rings.forEach((r, j) => {
    const pr = ((t - 21.3) / 1.0 + j / 5) % 1, on = t > 21.3 && t < 25;
    r.visible = on; r.position.copy(W_.orb.position); r.lookAt(camera.position);
    r.scale.setScalar(0.4 + pr * 5); r.material.opacity = (1 - pr) * 0.6 * clamp((t - 21.3) / 0.4) * (1 - ramp(t, 24.2, 24.8));
  });
  const gone = t < 21.28; W_.vinyl.visible = W_.plinth.visible = W_.platter.visible = W_.arm.visible = gone;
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
