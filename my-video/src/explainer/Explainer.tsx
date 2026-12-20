import type React from "react";
import { AbsoluteFill, Easing, Img, Sequence, interpolate, staticFile, useCurrentFrame } from "remotion";
import { Audio } from "@remotion/media";
import "../fonts";
import vo from "./vo.json";
import { Backdrop, Check, Count, FPS, Headline, Obj, P, Pill, at, rand, useSpring } from "./kit";

/** Voice-over start times (s) — keep in sync with tools/musique-explainer.py */
const VO: [string, number][] = [
  ["e1", 0.4], ["e2", 3.4], ["e3", 6.3], ["e4", 11.9], ["e5", 17.5],
  ["e6", 21.5], ["e7", 24.3], ["e8", 29.7], ["e9", 35.8],
];
export const EXPLAINER_DURATION = Math.round(42.5 * FPS);

/** Renders children only between a and b seconds. */
const Span: React.FC<{ a: number; b: number; children: React.ReactNode }> = ({ a, b, children }) => {
  const f = useCurrentFrame();
  if (f < a * FPS || f >= b * FPS) return null;
  return <>{children}</>;
};

const Drop: React.FC<{ size?: number; color?: string }> = ({ size = 30, color = P.gold }) => (
  <svg width={size} height={size} viewBox="0 0 24 24">
    <path d="M12 2 C12 2 5 10 5 15 a7 7 0 0 0 14 0 C19 10 12 2 12 2Z" fill={color} />
  </svg>
);

/* ---------------- 1. Le problème ---------------- */
const Probleme: React.FC = () => {
  const f = useCurrentFrame();
  const strike = at(f, [2.2, 2.6], [0, 1], Easing.out(Easing.cubic));
  const grey = at(f, [2.3, 2.8], [0, 0.85]);
  const puff = 1 + at(f, [3.8, 5.6], [0, 0.07]) + Math.sin(f / 6) * 0.004 * at(f, [3.8, 4.2], [0, 1]);
  return (
    <>
      <Headline text="Tu as testé *tous* les produits anti-frisottis…" at={0.4} outAt={3.15} width={980} />
      <div style={{ position: "absolute", inset: 0, filter: `grayscale(${grey}) opacity(${1 - grey * 0.35})` }}>
        <Obj src="bottles" x={1290} y={590} w={900} inAt={0.6} outAt={3.25} exitTo="left" float={6} />
      </div>
      <Span a={2.1} b={3.4}>
        <svg width={1920} height={1080} style={{ position: "absolute", inset: 0, opacity: at(f, [3.0, 3.3], [1, 0]) }}>
          <line x1={860} y1={860} x2={1740} y2={330} stroke={P.ink} strokeWidth={14} strokeLinecap="round"
            strokeDasharray={1030} strokeDashoffset={1030 * (1 - strike)} />
        </svg>
        <Pill x={1300} y={930} at={2.45} outAt={3.0} dark>Rien ne tient.</Pill>
      </Span>

      <Headline text="…et tes cheveux gonflent *toujours*." at={3.4} outAt={5.75} width={900} />
      <div style={{ position: "absolute", inset: 0, transformOrigin: "1380px 640px", transform: `scale(${puff})` }}>
        <Obj src="woman-frizz" x={1380} y={600} w={690} inAt={3.45} outAt={5.8} from="right" float={4} />
      </div>
      <Obj src="vapor" x={760} y={600} w={620} inAt={3.8} outAt={5.8} float={22} shadow={false} from="scale"
        style={{ opacity: 0.9, mixBlendMode: "multiply" }} />
      <Pill x={520} y={800} at={4.0} outAt={5.7} size={36}>
        <Drop size={38} color="#7FA6C9" /> Humidité <Count from={40} to={85} start={4.1} end={5.4} suffix=" %" />
      </Pill>
    </>
  );
};

/* ---------------- 2. Pourquoi ---------------- */
const Pourquoi: React.FC = () => {
  const f = useCurrentFrame();
  const q = useSpring(6.15, 9, 0.7);
  const qOut = at(f, [8.2, 8.6], [0, 1]);
  const swell = 1 + at(f, [8.6, 10.8], [0, 0.18], Easing.inOut(Easing.sin));
  return (
    <>
      <Headline text="Mais *pourquoi* ?" at={6.25} outAt={8.3} size={96} />
      <Headline text="L'humidité fait *gonfler* la fibre." at={8.45} outAt={11.35} width={1700} />
      <Obj src="vapor" x={330} y={430} w={460} inAt={7.0} outAt={11.3} float={18} shadow={false} from="scale"
        style={{ mixBlendMode: "multiply" }} />
      <div style={{ position: "absolute", inset: 0, transformOrigin: "1080px 700px", transform: `scaleY(${swell})` }}>
        <Obj src="fiber-open" x={1080} y={700} w={1560} inAt={6.8} outAt={11.3} from="right" float={5} style={{ maskImage: "linear-gradient(to right, transparent, black 14%, black 86%, transparent)" }} />
      </div>
      <div
        style={{
          position: "absolute", left: 1380, top: 140, width: 300, height: 300, borderRadius: "50% 50% 50% 12%",
          background: `radial-gradient(circle at 35% 30%, #fff, ${P.white} 40%, #EBDDC8)`,
          boxShadow: "0 40px 80px rgba(74,42,36,.25), inset 0 -10px 30px rgba(192,138,46,.18)",
          display: "flex", alignItems: "center", justifyContent: "center",
          transform: `scale(${q * (1 - qOut)}) rotate(${(1 - q) * -30 + Math.sin(f / 12) * 4}deg)`,
          fontFamily: "Playfair Display", fontStyle: "italic", fontSize: 210, color: P.gold, lineHeight: 1,
        }}
      >
        ?
      </div>
      {new Array(16).fill(0).map((_, i) => {
        const s = 7.8 + i * 0.18;
        const p = at(f, [s, s + 0.9], [0, 1], Easing.in(Easing.quad));
        if (p <= 0 || p >= 1) return null;
        const tx = 650 + rand(i) * 900;
        const ty = 680 + (rand(i + 9) - 0.5) * 60;
        const x = interpolate(p, [0, 1], [360 + rand(i + 3) * 80, tx]);
        const y = interpolate(p, [0, 1], [450, ty]) - Math.sin(p * Math.PI) * 120;
        return (
          <div key={i} style={{ position: "absolute", left: x, top: y, width: 22, height: 22, borderRadius: "50%",
            background: "radial-gradient(circle at 35% 30%, #fff, #A9C7E0 45%, #5F89B0)",
            boxShadow: "0 4px 10px rgba(40,70,100,.3)", opacity: Math.min(1, (1 - p) * 4), transform: `scale(${0.6 + rand(i + 5) * 0.8})` }} />
        );
      })}
      <Pill x={1360} y={900} at={9.3} outAt={11.2}>
        <span style={{ width: 14, height: 14, borderRadius: 7, background: P.gold }} /> Fibre ouverte = frisottis
      </Pill>
    </>
  );
};

/* ---------------- 3. La solution ---------------- */
const Solution: React.FC = () => {
  const f = useCurrentFrame();
  const wipe = at(f, [13.5, 15.0], [0, 100], Easing.inOut(Easing.cubic));
  const glow = useSpring(11.8, 20);
  return (
    <>
      <Headline text="Un voile *invisible* contre l'humidité." at={11.75} outAt={17.0} width={1700} size={74} />
      <div style={{ position: "absolute", left: 430 - 330, top: 600 - 330, width: 660, height: 660, borderRadius: "50%",
        background: `radial-gradient(circle, rgba(232,194,122,.55), rgba(232,194,122,0) 65%)`, transform: `scale(${glow})` }} />
      <Obj src="tube-gen" x={430} y={615} w={300} inAt={11.8} outAt={17.0} rot={-5} float={9} exitTo="down" />
      <Obj src="fiber-open" x={1250} y={610} w={1250} inAt={12.1} outAt={15.1} from="right" float={0} shadow={false} style={{ maskImage: "linear-gradient(to right, transparent, black 14%, black 86%, transparent)" }} />
      <div style={{ position: "absolute", inset: 0, clipPath: `inset(0 ${100 - wipe}% 0 0)` }}>
        <Obj src="fiber-sealed" x={1250} y={610} w={1250} inAt={13.3} outAt={17.0} from="scale" float={0} style={{ maskImage: "linear-gradient(to right, transparent, black 14%, black 86%, transparent)" }} />
      </div>
      {wipe > 0 && wipe < 100 ? (
        <div style={{ position: "absolute", left: 625 + (1250 * wipe) / 100 - 20, top: 380, width: 40, height: 460,
          background: `radial-gradient(ellipse, rgba(255,230,160,.95), rgba(232,194,122,0) 70%)`, filter: "blur(6px)" }} />
      ) : null}
      <Pill x={1000} y={900} at={15.0} outAt={16.9}><Check at={15.1} size={34} /> Anti-frisottis</Pill>
      <Pill x={1450} y={900} at={15.25} outAt={16.9}><Check at={15.35} size={34} /> Anti-humidité</Pill>
    </>
  );
};

/* ---------------- 4. Comment l'utiliser ---------------- */
const STEPS = [
  { t: "Sur cheveux essorés", a: 17.6, done: 20.9 },
  { t: "Une noisette, des longueurs aux pointes", a: 21.5, done: 23.9 },
  { t: "Coiffe comme d'habitude", a: 24.3, done: 28.6 },
];
const Step: React.FC<{ i: number }> = ({ i }) => {
  const f = useCurrentFrame();
  const s = STEPS[i];
  const p = useSpring(17.5 + i * 0.15, 14);
  const active = at(f, [s.a - 0.2, s.a + 0.2], [0, 1]);
  const done = f >= s.done * FPS;
  return (
    <div style={{ position: "absolute", left: 120, top: 330 + i * 190, width: 720, display: "flex", alignItems: "center", gap: 30,
      opacity: p * (0.35 + 0.65 * active), transform: `translateX(${(1 - p) * -80 + active * 16}px)` }}>
      <div style={{ width: 84, height: 84, borderRadius: 42, flexShrink: 0, background: P.white, display: "flex",
        alignItems: "center", justifyContent: "center", fontFamily: "Montserrat", fontWeight: 800, fontSize: 40, color: P.ink,
        boxShadow: `0 14px 30px rgba(74,42,36,.16), 0 0 0 ${active * 4}px ${P.goldLight}` }}>
        {done ? <Check at={s.done} size={84} /> : i + 1}
      </div>
      <div style={{ fontFamily: "Montserrat", fontWeight: 700, fontSize: 42, lineHeight: 1.15, color: P.ink }}>{s.t}</div>
    </div>
  );
};
const Utilisation: React.FC = () => (
  <>
    <Headline text="Comment l'*utiliser* ?" at={17.3} outAt={29.05} size={84} />
    {STEPS.map((_, i) => <Step key={i} i={i} />)}
    <Obj src="towel" x={1380} y={620} w={820} inAt={17.7} outAt={21.25} from="right" />
    <Obj src="finger-gel" x={1340} y={600} w={660} inAt={21.6} outAt={24.05} from="bottom" rot={-4} />
    <Obj src="tube-gen" x={1720} y={720} w={190} inAt={21.85} outAt={24.05} rot={12} float={7} />
    <Obj src="flat-iron" x={1360} y={580} w={900} inAt={24.45} outAt={29.05} from="right" rot={-6} />
    <Pill x={1360} y={880} at={25.4} outAt={29.0} size={40}>
      Jusqu'à <span style={{ color: P.gold }}><Count from={0} to={230} start={25.5} end={27.0} suffix=" °C" /></span>
    </Pill>
  </>
);

/* ---------------- 5. Résultat ---------------- */
const Resultat: React.FC = () => {
  const f = useCurrentFrame();
  const big = useSpring(30.8, 12);
  const rainOn = at(f, [30.6, 31.0, 34.6, 35.1], [0, 1, 1, 0]);
  return (
    <>
      <Headline text="Lisses, *brillants*… même sous la pluie." at={29.55} outAt={35.05} width={1700} size={74} />
      <Obj src="smooth-lock" x={1480} y={610} w={470} inAt={29.8} outAt={35.0} from="right" float={8} />
      <Obj src="rain-strands" x={600} y={770} w={1300} inAt={30.1} outAt={35.0} from="left" float={4} style={{ maskImage: "linear-gradient(to right, transparent, black 10%)" }} />
      <div style={{ position: "absolute", left: 170, top: 270, opacity: big, transform: `scale(${0.8 + 0.2 * big})`, transformOrigin: "left center",
        fontFamily: "Montserrat", color: P.ink }}>
        <div style={{ fontWeight: 600, fontSize: 38 }}>Tenue jusqu'à</div>
        <div style={{ fontWeight: 800, fontSize: 170, lineHeight: 0.95, color: P.gold, letterSpacing: "-0.03em" }}>
          <Count from={0} to={72} start={31.0} end={32.8} />h<span style={{ fontSize: 90, verticalAlign: "top" }}>*</span>
        </div>
      </div>
      {new Array(26).fill(0).map((_, i) => {
        const period = 0.55 + rand(i) * 0.4;
        const ph = ((f / FPS + rand(i + 2) * period) % period) / period;
        const x = 200 + rand(i + 7) * 1050;
        const y = interpolate(ph, [0, 1], [180, 640 + rand(i + 1) * 120]);
        return <div key={i} style={{ position: "absolute", left: x, top: y, width: 3, height: 46, borderRadius: 2,
          background: "linear-gradient(rgba(127,166,201,0), rgba(127,166,201,.75))", opacity: rainOn * (ph < 0.9 ? 1 : 0) }} />;
      })}
    </>
  );
};

/* ---------------- 6. Fin ---------------- */
const Fin: React.FC = () => {
  const f = useCurrentFrame();
  const r = at(f, [35.2, 36.0], [0, 2400], Easing.inOut(Easing.cubic));
  const logo = useSpring(36.0, 16);
  return (
    <>
      <div style={{ position: "absolute", inset: 0, clipPath: `circle(${r}px at 1260px 540px)`,
        background: `radial-gradient(ellipse 60% 70% at 66% 50%, #6A3C30, ${P.plum} 55%, #24120D)` }} />
      <div style={{ position: "absolute", left: 1260 - 380, top: 540 - 380, width: 760, height: 760, borderRadius: "50%",
        background: "radial-gradient(circle, rgba(232,194,122,.45), rgba(232,194,122,0) 65%)", opacity: logo }} />
      <Obj src="pearls" x={1460} y={840} w={300} inAt={35.9} rot={10} float={6} />
      <Obj src="gel-swirl" x={1040} y={860} w={280} inAt={36.05} float={6} />
      <Obj src="tube-gen" x={1260} y={520} w={330} inAt={35.5} rot={-3} float={8} from="bottom" />
      <div style={{ position: "absolute", left: 170, top: 150, width: 330, height: 330, borderRadius: "50%", overflow: "hidden",
        opacity: logo, transform: `translateY(${(1 - logo) * 40}px) scale(${0.85 + 0.15 * logo})`,
        boxShadow: "0 30px 70px rgba(0,0,0,.45), 0 0 60px rgba(232,194,122,.25)" }}>
        <Img src={staticFile("logo-fr.png")} style={{ width: "100%", transform: "scale(1.04)" }} />
      </div>
      <Headline text="La météo n'a plus le *dernier mot*." at={37.2} x={170} y={560} size={62} width={700} color={P.white} accent={P.goldLight} />
      <Pill x={390} y={850} at={38.5} size={34}>www.glossbyk.com</Pill>
    </>
  );
};
export const Explainer: React.FC = () => {
  const f = useCurrentFrame();
  const disclaimerOn = at(f, [30.9, 31.4], [0, 1]);
  const dark = f >= 35.6 * FPS;
  return (
    <AbsoluteFill style={{ backgroundColor: P.bg, overflow: "hidden" }}>
      <Backdrop />
      <Span a={0} b={6.0}><Probleme /></Span>
      <Span a={6.0} b={11.6}><Pourquoi /></Span>
      <Span a={11.6} b={17.2}><Solution /></Span>
      <Span a={17.2} b={29.4}><Utilisation /></Span>
      <Span a={29.4} b={35.4}><Resultat /></Span>
      <Span a={35.2} b={42.5}><Fin /></Span>

      <div style={{ position: "absolute", left: 0, right: 0, bottom: 26, textAlign: "center", fontFamily: "Montserrat",
        fontSize: 19, fontWeight: 400, color: dark ? "rgba(255,248,236,.7)" : P.soft, opacity: disclaimerOn }}>
        *Selon le type de cheveux, le coiffage et la météo. Les résultats peuvent varier.
      </div>

      {VO.map(([id, t]) => (
        <Sequence key={id} name={`Voix ${id}`} from={Math.round(t * FPS)} durationInFrames={Math.ceil(((vo as Record<string, number>)[id] + 0.3) * FPS)} layout="none">
          <Audio src={staticFile(`audio/vo-${id}.wav`)} />
        </Sequence>
      ))}
      <Audio name="Musique et bruitages" src={staticFile("audio/musique-explainer.wav")} volume={0.6} />
    </AbsoluteFill>
  );
};
