import type React from "react";
import { AbsoluteFill, Easing, Img, Sequence, interpolate, spring, staticFile, useCurrentFrame } from "remotion";
import { Audio } from "@remotion/media";
import "../fonts";
import voData from "./vo.json";
import { Check, Count, FPS, Obj, P, Pill, at, clamp, rand, useSpring } from "../explainer/kit";

/* ------------------------------------------------------------------ */
/* Voice-over timing: lines follow each other with a short gap.        */
/* ------------------------------------------------------------------ */
type Line = { d: number; words: [string, number, number][] };
const VOD = voData as unknown as Record<string, Line>;
const GAP = 0.3;
const T: number[] = [0, 0.4];
for (let n = 1; n <= 10; n++) T[n + 1] = T[n] + VOD[String(n)].d + GAP;
export const STORY_DURATION = Math.ceil((T[11] + 3.2) * FPS);

/** On-screen captions, written word by word as they are spoken.
 *  *word* = gold serif accent, [word] = dark chip. A non-breaking space keeps tokens together. */
const CAPTIONS: Record<number, string> = {
  1: "Comment Gloss by K a réglé le problème *numéro* *un* des cheveux\u00a0: la [météo\u00a0?]",
  2: "Et non, ce n'est pas grâce à un énième [sérum.]",
  3: "Tout commence avec K. Une coiffure *parfaite…* [ruinée] dix minutes plus tard par l'humidité.",
  4: "*Sérums,* *sprays,* *crèmes*\u00a0: elle a tout essayé. [Rien] [ne] [tenait.]",
  5: "Alors elle a arrêté de chercher le bon produit… et elle l'a [créé.]",
  6: "*Mirror* *72H.* Une noisette sur cheveux essorés, des longueurs aux pointes, et tu coiffes comme d'habitude, jusqu'à [230] [°C.]",
  7: "Il dépose un voile *invisible* qui protège ta coiffure de l'humidité, jusqu'à [72] [heures*.]",
  8: "Pluie, vapeur, chaleur\u00a0: tes cheveux restent *lisses* et *brillants.*",
  9: "Coiffée une fois. [Impeccable] jusqu'au lendemain.",
  10: "Elle n'a pas inventé le soin. Elle a inventé le [bouclier] [météo.]",
};
const tokens = (n: number) => CAPTIONS[n].split(" ");
/** Whisper words with apostrophe pieces merged back ("n" + "'est"). */
const spoken = (n: number) => {
  const out: [string, number][] = [];
  for (const [w, s] of VOD[String(n)].words) {
    if (w.startsWith("'") && out.length) continue;
    out.push([w, s]);
  }
  return out;
};
/** Time (s) at which caption token i of line n is spoken. */
const tokTime = (n: number, i: number) => {
  const sp = spoken(n);
  const N = tokens(n).length;
  const j = N === sp.length ? i : Math.round((i * (sp.length - 1)) / Math.max(1, N - 1));
  return T[n] + (sp[Math.min(j, sp.length - 1)]?.[1] ?? 0);
};
/** Time (s) at which the first caption token of line n containing `w` is spoken. */
const W = (n: number, w: string) => {
  const i = tokens(n).findIndex((t) => t.toLowerCase().includes(w.toLowerCase()));
  return tokTime(n, Math.max(0, i));
};
const END = (n: number) => T[n] + VOD[String(n)].d;

/* ------------------------------------------------------------------ */
const Caption: React.FC<{ n: number }> = ({ n }) => {
  const f = useCurrentFrame();
  const out = at(f, [T[n + 1] - 0.18, T[n + 1]], [0, 1]);
  return (
    <div style={{ position: "absolute", left: 160, right: 160, top: 58, display: "flex", flexWrap: "wrap", justifyContent: "center",
      columnGap: "0.27em", rowGap: 8, fontFamily: "Montserrat", fontWeight: 700, fontSize: 48, lineHeight: 1.15, color: P.ink,
      opacity: 1 - out, filter: `blur(${out * 8}px)` }}>
      {tokens(n).map((tk, i) => {
        const s = tokTime(n, i) - 0.05;
        const p = interpolate(f, [s * FPS, (s + 0.3) * FPS], [0, 1], { ...clamp, easing: Easing.bezier(0.16, 1, 0.3, 1) });
        const chip = tk.startsWith("[");
        const accent = !chip && tk.startsWith("*");
        const txt = chip ? tk.replace(/[[\]]/g, "") : tk.replace(/\*/g, "");
        return (
          <span key={i} style={{
            display: "inline-block", opacity: p, filter: `blur(${(1 - p) * 10}px)`,
            transform: `translateY(${(1 - p) * 26}px) scale(${chip ? 0.7 + 0.3 * p : 1})`,
            ...(accent ? { fontFamily: "Playfair Display", fontStyle: "italic", fontWeight: 500, fontSize: 56, color: P.gold } : {}),
            ...(chip ? { background: P.ink, color: P.white, borderRadius: 14, padding: "2px 16px", boxShadow: "0 10px 24px rgba(42,24,16,.25)" } : {}),
          }}>
            {txt}
          </span>
        );
      })}
    </div>
  );
};

const Span: React.FC<{ a: number; b: number; children: React.ReactNode }> = ({ a, b, children }) => {
  const f = useCurrentFrame();
  if (f < a * FPS || f >= b * FPS) return null;
  return <>{children}</>;
};

/** Emoji with a pop + float, like the reaction stickers of the reference. */
const Emo: React.FC<{ e: string; x: number; y: number; t: number; out?: number; size?: number; fromX?: number; fromY?: number }> = ({ e, x, y, t, out, size = 90, fromX, fromY }) => {
  const f = useCurrentFrame();
  const p = useSpring(t, 9, 0.6);
  const o = out === undefined ? 0 : at(f, [out, out + 0.35], [0, 1]);
  if (f < t * FPS) return null;
  const sx = fromX ?? x, sy = fromY ?? y;
  const fl = Math.sin(f / 14 + x) * 8;
  return (
    <div style={{ position: "absolute", left: interpolate(p, [0, 1], [sx, x]), top: interpolate(p, [0, 1], [sy, y]) + fl - o * 60, fontSize: size,
      transform: `translate(-50%,-50%) scale(${p * (1 - o)}) rotate(${(1 - p) * 40 + Math.sin(f / 20 + y) * 6}deg)`, opacity: 1 - o,
      filter: "drop-shadow(0 14px 18px rgba(74,42,36,.25))", fontFamily: "Noto Color Emoji" }}>
      {e}
    </div>
  );
};

/** Big X stamp. */
const Cross: React.FC<{ x: number; y: number; t: number; out?: number; size?: number }> = ({ x, y, t, out, size = 220 }) => {
  const f = useCurrentFrame();
  const a = at(f, [t, t + 0.18], [0, 1]);
  const b = at(f, [t + 0.12, t + 0.3], [0, 1]);
  const o = out === undefined ? 0 : at(f, [out, out + 0.3], [0, 1]);
  if (f < t * FPS) return null;
  const L = size * 1.25;
  return (
    <svg width={size} height={size} viewBox="0 0 100 100" style={{ position: "absolute", left: x - size / 2, top: y - size / 2, opacity: 1 - o,
      transform: `scale(${1.25 - 0.25 * a})`, filter: "drop-shadow(0 10px 14px rgba(150,30,30,.35))" }}>
      <line x1="14" y1="14" x2="86" y2="86" stroke="#D2343B" strokeWidth="13" strokeLinecap="round" strokeDasharray={L} strokeDashoffset={L * (1 - a)} />
      <line x1="86" y1="14" x2="14" y2="86" stroke="#D2343B" strokeWidth="13" strokeLinecap="round" strokeDasharray={L} strokeDashoffset={L * (1 - b)} />
    </svg>
  );
};

const Logo: React.FC<{ x: number; y: number; size: number; t: number; out?: number }> = ({ x, y, size, t, out }) => {
  const f = useCurrentFrame();
  const p = useSpring(t, 12);
  const o = out === undefined ? 0 : at(f, [out, out + 0.4], [0, 1]);
  if (f < t * FPS) return null;
  return (
    <div style={{ position: "absolute", left: x - size / 2, top: y - size / 2 + Math.sin(f / 22) * 8, width: size, height: size, borderRadius: "50%", overflow: "hidden",
      transform: `scale(${p * (1 - o * 0.4)}) rotate(${(1 - p) * -20}deg)`, opacity: Math.min(1, p * 2) * (1 - o),
      boxShadow: "0 40px 70px rgba(42,24,16,.35), 0 0 0 6px rgba(232,194,122,.35)" }}>
      <Img src={staticFile("logo-fr.png")} style={{ width: "100%", transform: "scale(1.04)" }} />
    </div>
  );
};

/* ------------------------------------------------------------------ */
/* The hero tube travels through the whole second half, like the       */
/* food box of the reference.                                          */
/* ------------------------------------------------------------------ */
const HeroTube: React.FC = () => {
  const f = useCurrentFrame();
  const born = W(5, "créé");
  if (f < born * FPS) return null;
  const drop = useSpringStatic(f, born);
  const K = [born, T[6], T[6] + 0.6, T[8], T[8] + 0.6, T[10], T[10] + 0.7];
  const x = at(f, K, [960, 960, 300, 300, 1640, 1640, 960]);
  const y = at(f, K, [600, 600, 640, 640, 660, 660, 600]);
  const w = at(f, K, [300, 300, 220, 220, 200, 200, 240]);
  const rot = at(f, K, [0, 0, -6, -6, 6, 6, 0]);
  const fl = Math.sin(f / 18) * 8;
  const h = w * (1600 / 655);
  const burst = at(f, [born, born + 0.9], [0, 1], Easing.out(Easing.cubic));
  return (
    <>
      <div style={{ position: "absolute", left: x - 360, top: y - 360, width: 720, height: 720, borderRadius: "50%",
        background: "radial-gradient(circle, rgba(232,194,122,.55), rgba(232,194,122,0) 62%)", opacity: 0.6 + 0.4 * (1 - burst) }} />
      {[0, 1, 2].map((i) => {
        const r = at(f, [born + i * 0.15, born + 1.1 + i * 0.15], [0, 1], Easing.out(Easing.cubic));
        return <div key={i} style={{ position: "absolute", left: x - 300 * r, top: y - 300 * r, width: 600 * r, height: 600 * r, borderRadius: "50%",
          border: `${3 - i}px solid ${P.goldLight}`, opacity: (1 - r) * 0.9 }} />;
      })}
      <div style={{ position: "absolute", left: x - w / 2, top: y - h / 2 + fl - (1 - drop) * 500, width: w,
        transform: `rotate(${rot + (1 - drop) * 25}deg)`, opacity: Math.min(1, drop * 3),
        filter: "drop-shadow(0 40px 40px rgba(74,42,36,.30)) drop-shadow(0 8px 10px rgba(74,42,36,.2))" }}>
        <Img src={staticFile("x/tube-gen.webp")} style={{ width: "100%", display: "block" }} />
      </div>
    </>
  );
};
const useSpringStatic = (f: number, t: number) => spring({ frame: f - t * FPS, fps: FPS, config: { damping: 11, mass: 0.7, stiffness: 120 } });

/* ------------------------------------------------------------------ */
const L1: React.FC = () => {
  const m = W(1, "météo");
  const em = [["🌧️", 560, 430], ["💧", 1380, 400], ["☁️", 1420, 760], ["🌫️", 520, 780], ["☔", 760, 900], ["💦", 1200, 920]] as const;
  return (
    <>
      <Logo x={960} y={600} size={360} t={T[1] + 0.1} out={T[3] - 0.1} />
      {em.map(([e, x, y], i) => <Emo key={i} e={e} x={x} y={y} t={m + i * 0.05} out={W(2, "énième") - 0.2} fromX={960} fromY={600} />)}
      <Pill x={960} y={890} at={m + 0.2} outAt={T[2]} size={30}>💧 Humidité <Count from={40} to={90} start={m + 0.25} end={T[2]} suffix=" %" /></Pill>
    </>
  );
};
const L2: React.FC = () => {
  const s = W(2, "sérum");
  return (
    <>
      <Obj src="serum" x={1480} y={620} w={250} inAt={W(2, "énième") - 0.3} outAt={T[3]} from="right" />
      <Cross x={1480} y={620} t={s + 0.1} out={T[3]} size={300} />
    </>
  );
};
const L3: React.FC = () => {
  const f = useCurrentFrame();
  const r = W(3, "ruinée");
  const shake = f > r * FPS && f < (r + 0.5) * FPS ? Math.sin(f * 2.2) * 10 : 0;
  return (
    <>
      <div style={{ position: "absolute", inset: 0, opacity: 1 - at(f, [r, r + 0.35], [0, 1]) }}>
        <Obj src="woman-smooth" x={960} y={650} w={560} inAt={T[3] + 0.1} outAt={T[4]} />
      </div>
      <div style={{ position: "absolute", inset: 0, opacity: at(f, [r, r + 0.35], [0, 1]), transform: `translateX(${shake}px)` }}>
        <Obj src="woman-frizz" x={960} y={650} w={600} inAt={r - 0.05} outAt={T[4] - 0.1} from="scale" />
      </div>
      <Emo e="✨" x={720} y={430} t={W(3, "parfaite")} out={r} size={80} />
      <Emo e="✨" x={1210} y={520} t={W(3, "parfaite") + 0.1} out={r} size={60} />
      <Obj src="vapor" x={560} y={620} w={520} inAt={r + 0.1} outAt={T[4] - 0.1} from="left" shadow={false} float={18} style={{ mixBlendMode: "multiply" }} />
      <Pill x={1480} y={560} at={W(3, "parfaite") + 0.1} outAt={T[4] - 0.1} size={34}>
        ⏱️ <Count from={0} to={10} start={W(3, "parfaite") + 0.2} end={W(3, "minutes") + 0.2} /> min
      </Pill>
      <Emo e="😩" x={1430} y={760} t={W(3, "humidité")} out={T[4] - 0.1} size={110} />
    </>
  );
};
const L4: React.FC = () => {
  const rien = W(4, "rien");
  const items = [["serum", 540, 250, "sérums"], ["spray", 900, 230, "sprays"], ["jar", 1330, 400, "crèmes"]] as const;
  return (
    <>
      {items.map(([src, x, w, word], i) => (
        <Obj key={src} src={src} x={x} y={620} w={w} inAt={W(4, word) - 0.1} outAt={rien + 0.55 + i * 0.12} exitTo="down" rot={(i - 1) * 5} />
      ))}
      {items.map(([, x], i) => <Cross key={i} x={x} y={620} t={rien + i * 0.12} out={rien + 0.55 + i * 0.12} size={200} />)}
      <Pill x={960} y={900} at={W(4, "essayé")} outAt={rien + 0.6} size={30}>✅ Tout testé</Pill>
    </>
  );
};
const L5: React.FC = () => {
  const f = useCurrentFrame();
  const c = W(5, "chercher");
  const born = W(5, "créé");
  const txt = "mon soin anti-humidité qui tient";
  const typed = Math.floor(at(f, [c, W(5, "produit") + 0.4], [0, txt.length], Easing.linear));
  const sp = useSpring(T[5] + 0.1, 14);
  const out = at(f, [born - 0.3, born], [0, 1]);
  const res = at(f, [W(5, "produit") + 0.3, W(5, "produit") + 0.6], [0, 1]);
  return (
    <div style={{ position: "absolute", left: 960 - 470, top: 420, width: 940, opacity: sp * (1 - out),
      transform: `translateY(${(1 - sp) * 60 - out * 80}px) scale(${0.9 + 0.1 * sp})` }}>
      <div style={{ background: P.white, borderRadius: 999, padding: "26px 40px", display: "flex", alignItems: "center", gap: 22,
        boxShadow: "0 24px 50px rgba(74,42,36,.16)", fontFamily: "Montserrat", fontWeight: 600, fontSize: 34, color: P.ink }}>
        <span style={{ fontFamily: "Noto Color Emoji" }}>🔍</span>
        <span>{txt.slice(0, typed)}<span style={{ opacity: Math.floor(f / 12) % 2 ? 1 : 0, color: P.gold }}>|</span></span>
      </div>
      {[0, 1, 2].map((i) => (
        <div key={i} style={{ marginTop: 22, marginLeft: 40, marginRight: 40, height: 64, borderRadius: 18, background: "rgba(255,253,249,.9)",
          boxShadow: "0 10px 24px rgba(74,42,36,.08)", display: "flex", alignItems: "center", gap: 18, padding: "0 24px",
          opacity: res * (1 - i * 0.2), transform: `translateY(${(1 - res) * 20 * (i + 1)}px)`, fontFamily: "Montserrat", fontSize: 26, color: P.soft }}>
          <span style={{ width: 36, height: 36, borderRadius: 10, background: "#EEE6DA" }} />
          <span style={{ width: 300 - i * 60, height: 14, borderRadius: 7, background: "#E7DED2" }} />
          <span style={{ marginLeft: "auto", fontFamily: "Noto Color Emoji" }}>❌</span>
        </div>
      ))}
    </div>
  );
};
const STEPS = [
  { t: "Une noisette", w: "noisette", done: "essorés" },
  { t: "Cheveux essorés, longueurs → pointes", w: "essorés", done: "coiffes" },
  { t: "Coiffe comme d'habitude", w: "coiffes", done: "°C" },
];
const L6: React.FC = () => {
  const f = useCurrentFrame();
  const fin = W(6, "°C") + 0.3;
  return (
    <>
      {STEPS.map((s, i) => {
        const a = W(6, s.w);
        const p = useSpring(T[6] + 0.4 + i * 0.1, 14);
        const act = at(f, [a - 0.15, a + 0.15], [0, 1]);
        const isDone = f >= W(6, s.done) * FPS;
        return (
          <div key={i} style={{ position: "absolute", left: 520, top: 380 + i * 150, display: "flex", alignItems: "center", gap: 22,
            opacity: p * (0.35 + 0.65 * act), transform: `translateX(${(1 - p) * -60 + act * 10}px)` }}>
            <div style={{ width: 64, height: 64, borderRadius: 32, background: P.white, display: "flex", alignItems: "center", justifyContent: "center",
              fontFamily: "Montserrat", fontWeight: 800, fontSize: 30, color: P.ink, boxShadow: `0 12px 24px rgba(74,42,36,.14), 0 0 0 ${act * 4}px ${P.goldLight}` }}>
              {isDone ? <Check at={W(6, s.done)} size={64} /> : i + 1}
            </div>
            <div style={{ fontFamily: "Montserrat", fontWeight: 700, fontSize: 34, color: P.ink, width: 470, lineHeight: 1.15 }}>{s.t}</div>
          </div>
        );
      })}
      <Obj src="finger-gel" x={1450} y={600} w={540} inAt={W(6, "noisette") - 0.1} outAt={W(6, "essorés") - 0.1} from="bottom" rot={-4} />
      <Obj src="towel" x={1450} y={620} w={640} inAt={W(6, "essorés")} outAt={W(6, "longueurs") - 0.05} from="right" />
      <Obj src="smooth-lock" x={1450} y={600} w={360} inAt={W(6, "longueurs")} outAt={W(6, "coiffes") - 0.1} from="top" />
      <Span a={W(6, "longueurs") + 0.2} b={W(6, "coiffes")}>
        <div style={{ position: "absolute", left: 1600, top: interpolate(f, [(W(6, "longueurs") + 0.2) * FPS, W(6, "pointes") * FPS + 15], [430, 800], clamp),
          fontSize: 60, fontFamily: "Noto Color Emoji", transform: "translate(-50%,-50%)" }}>👇</div>
      </Span>
      <Obj src="flat-iron" x={1430} y={580} w={720} inAt={W(6, "coiffes")} outAt={T[7]} from="right" rot={-6} />
      <Pill x={1430} y={850} at={W(6, "jusqu") - 0.1} outAt={T[7]} size={38}>
        🔥 Jusqu'à <span style={{ color: P.gold }}><Count from={0} to={230} start={W(6, "jusqu")} end={fin} suffix=" °C" /></span>
      </Pill>
    </>
  );
};
const L7: React.FC = () => {
  const f = useCurrentFrame();
  const v = W(7, "voile");
  const wipe = at(f, [v, W(7, "invisible") + 0.7], [0, 100]);
  const n72 = W(7, "72");
  return (
    <>
      <Obj src="fiber-open" x={1150} y={600} w={1180} inAt={T[7] + 0.05} outAt={v + 1.6} from="right" float={0} shadow={false}
        style={{ maskImage: "linear-gradient(to right, transparent, black 14%, black 86%, transparent)" }} />
      <div style={{ position: "absolute", inset: 0, clipPath: `inset(0 ${100 - wipe}% 0 0)` }}>
        <Obj src="fiber-sealed" x={1150} y={600} w={1180} inAt={v - 0.2} outAt={T[8]} from="scale" float={0}
          style={{ maskImage: "linear-gradient(to right, transparent, black 14%, black 86%, transparent)" }} />
      </div>
      {wipe > 0 && wipe < 100 ? <div style={{ position: "absolute", left: 560 + (1180 * wipe) / 100 - 20, top: 390, width: 40, height: 420,
        background: "radial-gradient(ellipse, rgba(255,230,160,.95), rgba(232,194,122,0) 70%)", filter: "blur(6px)" }} /> : null}
      <Pill x={760} y={880} at={W(7, "protège")} outAt={T[8]} size={30}><Check at={W(7, "protège") + 0.1} size={32} /> Anti-frisottis</Pill>
      <Pill x={1160} y={880} at={W(7, "humidité")} outAt={T[8]} size={30}><Check at={W(7, "humidité") + 0.1} size={32} /> Anti-humidité</Pill>
      <Pill x={1600} y={880} at={n72 - 0.1} outAt={T[8]} size={46} dark>
        <span style={{ color: P.goldLight }}><Count from={0} to={72} start={n72} end={END(7) + 0.2} />h*</span>
      </Pill>
    </>
  );
};
const L8: React.FC = () => {
  const cards = [["🌧️", "Pluie", "pluie", 420], ["🌫️", "Vapeur", "vapeur", 760], ["☀️", "Chaleur", "chaleur", 1100]] as const;
  const l = W(8, "lisses");
  return (
    <>
      {cards.map(([e, label, w, x], i) => {
        const t = W(8, w);
        return (
          <CardPop key={i} x={x} y={430} t={t} out={T[9]}>
            <div style={{ fontFamily: "Noto Color Emoji", fontSize: 100 }}>{e}</div>
            <div style={{ fontFamily: "Montserrat", fontWeight: 700, fontSize: 32, color: P.ink, display: "flex", gap: 10, alignItems: "center" }}>
              {label} <Check at={l + i * 0.1} size={34} />
            </div>
          </CardPop>
        );
      })}
      <Obj src="rain-strands" x={820} y={800} w={1150} inAt={l - 0.15} outAt={T[9]} from="left"
        style={{ maskImage: "linear-gradient(to right, transparent, black 10%)" }} />
    </>
  );
};
const CardPop: React.FC<{ x: number; y: number; t: number; out: number; children: React.ReactNode }> = ({ x, y, t, out, children }) => {
  const f = useCurrentFrame();
  const p = useSpring(t, 11, 0.6);
  const o = at(f, [out - 0.3, out], [0, 1]);
  if (f < t * FPS) return null;
  return (
    <div style={{ position: "absolute", left: x - 140, top: y - 150 + Math.sin(f / 16 + x) * 6, width: 280, height: 300, borderRadius: 36, background: P.white,
      boxShadow: "0 30px 60px rgba(74,42,36,.16)", display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 16,
      transform: `scale(${p * (1 - o * 0.3)}) rotate(${(1 - p) * 10}deg)`, opacity: 1 - o }}>
      {children}
    </div>
  );
};
const L9: React.FC = () => {
  const f = useCurrentFrame();
  const a = W(9, "coiffée"), b = W(9, "lendemain") + 0.4;
  const sp = useSpring(T[9], 14);
  const o = at(f, [T[10] - 0.3, T[10]], [0, 1]);
  const p = at(f, [a + 0.2, b], [0, 1], Easing.inOut(Easing.cubic));
  const x0 = 360, x1 = 1360;
  const sky = p < 0.5 ? "☀️" : p < 0.8 ? "🌙" : "☀️";
  return (
    <div style={{ position: "absolute", inset: 0, opacity: sp * (1 - o) }}>
      <Obj src="smooth-lock" x={860} y={470} w={330} inAt={T[9] + 0.05} outAt={T[10] - 0.3} from="scale" />
      <div style={{ position: "absolute", left: x0, top: 800, width: x1 - x0, height: 10, borderRadius: 5, background: "#E9E0D4" }} />
      <div style={{ position: "absolute", left: x0, top: 800, width: (x1 - x0) * p, height: 10, borderRadius: 5, background: `linear-gradient(90deg, ${P.goldLight}, ${P.gold})` }} />
      <div style={{ position: "absolute", left: x0 + (x1 - x0) * p - 40, top: 765, width: 80, height: 80, fontSize: 64, fontFamily: "Noto Color Emoji", textAlign: "center" }}>{sky}</div>
      <div style={{ position: "absolute", left: x0 - 80, top: 850, fontFamily: "Montserrat", fontWeight: 700, fontSize: 30, color: P.soft }}>Aujourd'hui 8h</div>
      <div style={{ position: "absolute", left: x1 - 80, top: 850, fontFamily: "Montserrat", fontWeight: 700, fontSize: 30, color: p > 0.98 ? P.ink : P.soft,
        display: "flex", gap: 10, alignItems: "center" }}>Lendemain {p > 0.98 ? <Check at={b} size={34} /> : null}</div>
    </div>
  );
};
const L10: React.FC = () => {
  const f = useCurrentFrame();
  const soin = W(10, "soin");
  const bq = W(10, "bouclier");
  const draw = at(f, [bq - 0.1, bq + 0.8], [0, 1], Easing.out(Easing.cubic));
  const endT = END(10) + 0.4;
  const items = [["serum", 380, 150], ["spray", 560, 140], ["jar", 1400, 200]] as const;
  return (
    <>
      {items.map(([s, x, w], i) => (
        <div key={s} style={{ position: "absolute", inset: 0, filter: "grayscale(1)", opacity: 0.8 }}>
          <Obj src={s} x={x} y={640} w={w} inAt={T[10] + 0.1 + i * 0.08} outAt={W(10, "inventé") > soin ? soin + 0.5 + i * 0.06 : soin + 0.5} exitTo="down" />
        </div>
      ))}
      {items.map(([, x], i) => <Cross key={i} x={x} y={640} t={soin + i * 0.06} out={soin + 0.5 + i * 0.06} size={140} />)}
      {/* golden shield around the tube */}
      <svg width={1920} height={1080} style={{ position: "absolute", inset: 0, overflow: "visible" }}>
        <defs>
          <linearGradient id="sg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#F3D58E" /><stop offset="1" stopColor="#B07A22" /></linearGradient>
        </defs>
        <path d="M960 215 C1100 265 1190 270 1270 270 C1285 560 1190 790 960 945 C730 790 635 560 650 270 C730 270 820 265 960 215 Z"
          fill="rgba(243,213,142,.10)" stroke="url(#sg)" strokeWidth={10} strokeLinejoin="round" pathLength={1} strokeDasharray={1} strokeDashoffset={1 - draw}
          style={{ filter: "drop-shadow(0 0 18px rgba(232,194,122,.8))", opacity: 1 - at(f, [endT + 1.4, endT + 1.9], [0, 0.6]) }} />
      </svg>
      {new Array(22).fill(0).map((_, i) => {
        if (f < bq * FPS) return null;
        const per = 0.6 + rand(i) * 0.4;
        const ph = (((f / FPS - bq) + rand(i + 3) * per) % per) / per;
        const x = 600 + rand(i + 7) * 720;
        const dx = Math.abs(x - 960);
        const stop = 215 + (dx / 310) * 55 - 40; // top edge of the shield
        const y = interpolate(ph, [0, 1], [120, stop]);
        return <div key={i} style={{ position: "absolute", left: x, top: y, width: 4, height: 40, borderRadius: 2,
          background: "linear-gradient(rgba(127,166,201,0), rgba(127,166,201,.85))", opacity: draw * (ph > 0.92 ? 0 : 1) }} />;
      })}
      <Logo x={300} y={560} size={260} t={endT} />
      <Pill x={1620} y={560} at={endT + 0.3} size={34} dark>glossbyk.com</Pill>
      <Span a={endT + 0.5} b={99}>
        <div style={{ position: "absolute", left: 0, right: 0, top: 960, textAlign: "center", fontFamily: "Playfair Display", fontStyle: "italic",
          fontSize: 46, color: P.gold, opacity: at(f, [endT + 0.5, endT + 1.0], [0, 1]) }}>Tes cheveux ne devraient jamais dépendre de la météo.</div>
      </Span>
    </>
  );
};

export const Story: React.FC = () => {
  const f = useCurrentFrame();
  const disc = at(f, [T[7], T[7] + 0.4], [0, 1]);
  return (
    <AbsoluteFill style={{ background: "radial-gradient(ellipse 80% 75% at 50% 45%, #FFFFFF 0%, #FBF8F4 60%, #F1EAE1 100%)", overflow: "hidden" }}>
      {/* soft floor shadow */}
      <div style={{ position: "absolute", left: 360, right: 360, top: 900, height: 90, borderRadius: "50%", background: "radial-gradient(ellipse, rgba(74,42,36,.10), rgba(74,42,36,0) 70%)" }} />
      <Span a={0} b={T[3]}><L1 /></Span>
      <Span a={T[2] - 0.4} b={T[3]}><L2 /></Span>
      <Span a={T[3]} b={T[4]}><L3 /></Span>
      <Span a={T[4]} b={T[5]}><L4 /></Span>
      <Span a={T[5]} b={T[6]}><L5 /></Span>
      <Span a={T[6]} b={T[7]}><L6 /></Span>
      <Span a={T[7]} b={T[8]}><L7 /></Span>
      <Span a={T[8]} b={T[9]}><L8 /></Span>
      <Span a={T[9]} b={T[10]}><L9 /></Span>
      <Span a={T[10]} b={99}><L10 /></Span>
      <HeroTube />
      {[1, 2, 3, 4, 5, 6, 7, 8, 9, 10].map((n) => <Span key={n} a={T[n] - 0.1} b={n === 10 ? 99 : T[n + 1]}><Caption n={n} /></Span>)}
      <div style={{ position: "absolute", left: 0, right: 0, bottom: 22, textAlign: "center", fontFamily: "Montserrat", fontSize: 18, color: P.soft, opacity: disc }}>
        *Selon le type de cheveux, le coiffage et la météo. Les résultats peuvent varier.
      </div>
      {[1, 2, 3, 4, 5, 6, 7, 8, 9, 10].map((n) => (
        <Sequence key={n} name={`Voix ${n}`} from={Math.round(T[n] * FPS)} durationInFrames={Math.ceil((VOD[String(n)].d + 0.2) * FPS)} layout="none">
          <Audio src={staticFile(`audio/k/vo${n}.wav`)} />
        </Sequence>
      ))}
      <Audio name="Musique et bruitages" src={staticFile("audio/musique-story.wav")} volume={0.55} />
    </AbsoluteFill>
  );
};
