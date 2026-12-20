import {
  Easing,
  Img,
  Interactive,
  interpolate,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { Pill, Reveal, Ring } from "./parts";
import { C, k } from "./timeline";
import { HairStrands, Rain } from "./visuals";

const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

// ---------------------------------------------------------------- 1. Brushing
const BrushingInner = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <>
      <div style={{ position: "absolute", left: 170, top: 300 }}>
        <Interactive.Div
          name="Kicker"
          style={{
            fontFamily: "Montserrat",
            fontWeight: 700,
            fontSize: 30,
            letterSpacing: 8,
            color: C.gold,
            opacity: interpolate(frame, [0, 0.4 * fps], [0, 1], clamp),
          }}
        >
          7H00 · SALLE DE BAIN
        </Interactive.Div>
        <Reveal name="1H DE" delay={0.3} stagger={0.12} style={{ fontFamily: "Montserrat", fontWeight: 800, fontSize: 150, lineHeight: 1.02, color: C.cream, marginTop: 20 }}>
          1H DE
        </Reveal>
        <Reveal name="BRUSHING" delay={0.55} stagger={0.12} style={{ fontFamily: "Montserrat", fontWeight: 800, fontSize: 150, lineHeight: 1.02, color: C.gold }}>
          BRUSHING.
        </Reveal>
        <div style={{ marginTop: 44 }}>
          <Pill name="Résultat parfait" delay={1.5} checkAt={2.1} filled={false} style={{}}>
            RÉSULTAT PARFAIT
          </Pill>
        </div>
      </div>
      <Ring name="Timer 60 min" start={0.4} end={1.6} valueFrom={0} valueTo={60} suffix="MIN" done style={{ position: "absolute", right: 220, top: 260 }} />
    </>
  );
};
export const Brushing = Interactive.create({ Component: BrushingInner, layout: "absolute-fill", schema: { ...Interactive.backgroundSchema } });

// ---------------------------------------------------------------- 2. Humidity
const HumidityInner = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const pct = Math.round(k(frame, [0.3, 1.6], [38, 92]));
  return (
    <>
      <Rain start={0.2} end={2.7} width={1920} height={1080} />
      <div style={{ position: "absolute", left: 170, top: 270 }}>
        <Reveal name="Puis" delay={0.1} stagger={0.1} style={{ fontFamily: "Montserrat", fontWeight: 700, fontSize: 56, color: C.muted }}>
          PUIS
        </Reveal>
        <Reveal name="L'humidité" delay={0.2} stagger={0.1} style={{ fontFamily: "Montserrat", fontWeight: 800, fontSize: 140, lineHeight: 1.02, color: C.cream }}>
          L'HUMIDITÉ.
        </Reveal>
        <Interactive.Div
          name="Humidity meter"
          style={{
            marginTop: 40,
            width: 640,
            opacity: interpolate(frame, [0.25 * fps, 0.5 * fps], [0, 1], clamp),
          }}
        >
          <div style={{ display: "flex", justifyContent: "space-between", fontFamily: "Montserrat", fontWeight: 700, fontSize: 30, letterSpacing: 4, color: C.cream }}>
            <span>HUMIDITÉ</span>
            <span style={{ color: C.gold }}>{pct} %</span>
          </div>
          <div style={{ marginTop: 14, height: 18, borderRadius: 999, backgroundColor: "rgba(247,239,228,0.1)" }}>
            <div style={{ height: 18, borderRadius: 999, width: `${pct}%`, background: `linear-gradient(90deg, ${C.gold}, #C9D3F0)` }} />
          </div>
        </Interactive.Div>
        <Interactive.Div
          name="Et tout gonfle"
          style={{
            marginTop: 50,
            fontFamily: "Montserrat",
            fontWeight: 800,
            fontSize: 84,
            color: C.gold,
            transformOrigin: "0% 50%",
            opacity: interpolate(frame, [1.4 * fps, 1.6 * fps], [0, 1], clamp),
            scale: interpolate(frame, [1.4 * fps, 1.75 * fps, 2.6 * fps], [0.6, 1.06, 1.1], {
              ...clamp,
              easing: Easing.out(Easing.back(3)),
            }),
          }}
        >
          ET TOUT GONFLE.
        </Interactive.Div>
      </div>
      <HairStrands width={640} height={560} frizzFrom={0} frizzTo={0.75} start={0.6} end={2.7} style={{ position: "absolute", right: 100, top: 430 }} />
    </>
  );
};
export const Humidity = Interactive.create({ Component: HumidityInner, layout: "absolute-fill", schema: { ...Interactive.backgroundSchema } });

// ---------------------------------------------------------------- 3. Frizz
const FrizzInner = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const shake = k(frame, [0.1, 0.3, 1.0, 1.2, 1.5], [0, 1, 0, 1, 0]);
  return (
    <>
      <HairStrands width={1920} height={1080} frizzFrom={0.75} frizzTo={1} start={0} end={1.6} style={{ position: "absolute", left: 0, top: 0, opacity: 0.28 }} />
      <div
        style={{
          position: "absolute",
          inset: 0,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          justifyContent: "center",
          translate: `${Math.sin(frame * 2.1) * 10 * shake}px ${Math.cos(frame * 2.7) * 8 * shake}px`,
        }}
      >
        <Interactive.Div
          name="Frisottis"
          from={0.1 * fps}
          durationInFrames={0.9 * fps}
          style={{
            position: "absolute",
            fontFamily: "Montserrat",
            fontWeight: 800,
            fontSize: 230,
            color: C.cream,
            scale: interpolate(frame, [0.1 * fps, 0.3 * fps], [1.8, 1], { ...clamp, easing: Easing.out(Easing.cubic) }),
            opacity: interpolate(frame, [0.1 * fps, 0.2 * fps], [0, 1], clamp),
          }}
        >
          FRISOTTIS.
        </Interactive.Div>
        <Interactive.Div
          name="Volume"
          from={1 * fps}
          durationInFrames={0.8 * fps}
          style={{
            position: "absolute",
            fontFamily: "Montserrat",
            fontWeight: 800,
            fontSize: 230,
            color: C.gold,
            scale: interpolate(frame, [1 * fps, 1.2 * fps, 1.8 * fps], [0.5, 1.05, 1.25], { ...clamp, easing: Easing.out(Easing.cubic) }),
            opacity: interpolate(frame, [1 * fps, 1.1 * fps], [0, 1], clamp),
          }}
        >
          VOLUME.
        </Interactive.Div>
        <Interactive.Div name="Plus rien ne tient" from={1.8 * fps} style={{ position: "absolute", display: "flex", flexDirection: "column", alignItems: "center" }}>
          <div style={{ position: "relative" }}>
            <Reveal name="Résultat parfait barré" delay={0} stagger={0.08} style={{ fontFamily: "Montserrat", fontWeight: 800, fontSize: 120, color: "rgba(247,239,228,0.55)" }}>
              RÉSULTAT PARFAIT.
            </Reveal>
            <Interactive.Div
              name="Strike"
              style={{
                position: "absolute",
                left: -10,
                right: -10,
                top: "52%",
                height: 12,
                borderRadius: 6,
                backgroundColor: C.gold,
                transformOrigin: "0% 50%",
                scale: interpolate(frame, [2.3 * fps, 2.7 * fps], ["0 1", "1 1"], { ...clamp, easing: Easing.inOut(Easing.cubic) }),
              }}
            />
          </div>
          <Reveal name="Plus rien ne tient" delay={0.6} stagger={0.1} style={{ marginTop: 30, fontFamily: "Montserrat", fontWeight: 800, fontSize: 96, color: C.gold }}>
            PLUS RIEN NE TIENT.
          </Reveal>
        </Interactive.Div>
      </div>
    </>
  );
};
export const Frizz = Interactive.create({ Component: FrizzInner, layout: "absolute-fill", schema: { ...Interactive.backgroundSchema } });

// ---------------------------------------------------------------- 4. Solution
const SolutionInner = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <>
      <Interactive.Div
        name="Morphing card"
        style={{
          position: "absolute",
          right: interpolate(frame, [0, 0.7 * fps, 1.2 * fps], [945, 360, 260], { ...clamp, easing: Easing.inOut(Easing.cubic) }),
          top: interpolate(frame, [0, 0.7 * fps, 1.2 * fps], [525, 525, 170], { ...clamp, easing: Easing.inOut(Easing.cubic) }),
          width: interpolate(frame, [0.3 * fps, 0.7 * fps, 1.2 * fps], [30, 420, 520], { ...clamp, easing: Easing.inOut(Easing.cubic) }),
          height: interpolate(frame, [0.7 * fps, 1.2 * fps], [30, 700], { ...clamp, easing: Easing.inOut(Easing.cubic) }),
          borderRadius: interpolate(frame, [0.7 * fps, 1.2 * fps], [15, 44], clamp),
          backgroundColor: C.gold,
          overflow: "hidden",
          scale: interpolate(frame, [0, 0.25 * fps], [0, 1], { ...clamp, easing: Easing.out(Easing.back(3)) }),
          rotate: interpolate(frame, [1.2 * fps, 4 * fps], ["0deg", "-3deg"], clamp),
          boxShadow: "0 40px 90px rgba(0,0,0,0.55)",
        }}
      >
        <Img
          name="Packshot"
          src={staticFile("packshot-satin.jpg")}
          style={{
            width: "100%",
            height: "100%",
            objectFit: "cover",
            opacity: interpolate(frame, [1.0 * fps, 1.4 * fps], [0, 1], clamp),
            scale: interpolate(frame, [1.0 * fps, 4 * fps], [1.25, 1.05], { ...clamp, easing: Easing.out(Easing.cubic) }),
          }}
        />
      </Interactive.Div>
      <div style={{ position: "absolute", left: 170, top: 250 }}>
        <Interactive.Div
          name="Kicker"
          style={{
            fontFamily: "Montserrat",
            fontWeight: 700,
            fontSize: 30,
            letterSpacing: 8,
            color: C.gold,
            opacity: interpolate(frame, [0.1 * fps, 0.5 * fps], [0, 1], clamp),
          }}
        >
          LA SOLUTION
        </Interactive.Div>
        <Reveal name="Mirror 72H" delay={0.25} stagger={0.15} style={{ fontFamily: "Montserrat", fontWeight: 800, fontSize: 150, lineHeight: 1.05, color: C.cream, marginTop: 16 }}>
          MIRROR 72H
        </Reveal>
        <Reveal name="Un voile invisible" delay={1.8} stagger={0.09} style={{ fontFamily: "Playfair Display", fontStyle: "italic", fontWeight: 500, fontSize: 72, color: C.gold, marginTop: 10 }}>
          Un voile invisible et léger.
        </Reveal>
        <div style={{ display: "flex", gap: 18, marginTop: 50 }}>
          <Pill name="Invisible" delay={2.2} checkAt={2.5} filled={false} style={{}}>INVISIBLE</Pill>
          <Pill name="Léger" delay={2.5} checkAt={2.8} filled={false} style={{}}>LÉGER</Pill>
          <Pill name="Sans silicone" delay={2.8} checkAt={3.1} filled={false} style={{}}>SANS SILICONE</Pill>
        </div>
      </div>
    </>
  );
};
export const Solution = Interactive.create({ Component: SolutionInner, layout: "absolute-fill", schema: { ...Interactive.backgroundSchema } });

// ---------------------------------------------------------------- 5. Protection
const ProtectionInner = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <>
      <div style={{ position: "absolute", left: 170, top: 210 }}>
        <Reveal name="Il protège" delay={0.1} stagger={0.12} style={{ fontFamily: "Montserrat", fontWeight: 800, fontSize: 120, lineHeight: 1.02, color: C.cream }}>
          PROTÈGE TA
        </Reveal>
        <Reveal name="Coiffure" delay={0.4} stagger={0.12} style={{ fontFamily: "Montserrat", fontWeight: 800, fontSize: 120, lineHeight: 1.02, color: C.gold }}>
          COIFFURE.
        </Reveal>
        <div style={{ display: "flex", flexDirection: "column", alignItems: "flex-start", gap: 20, marginTop: 50 }}>
          <Pill name="Frisottis" delay={1.0} checkAt={2.3} filled={false} style={{}}>DES FRISOTTIS</Pill>
          <Pill name="Humidité" delay={1.2} checkAt={2.9} filled={false} style={{}}>DE L'HUMIDITÉ</Pill>
          <Pill name="Chaleur" delay={1.4} checkAt={3.3} filled={false} style={{}}>DE LA CHALEUR · 230 °C</Pill>
        </div>
      </div>
      <Interactive.Div
        name="Smoothing hair"
        style={{
          position: "absolute",
          right: 110,
          top: 230,
          opacity: interpolate(frame, [0, 0.3 * fps, 2.8 * fps, 3.1 * fps], [0, 1, 1, 0], clamp),
          scale: interpolate(frame, [2.8 * fps, 3.1 * fps], [1, 0.8], clamp),
        }}
      >
        <HairStrands width={760} height={620} frizzFrom={1} frizzTo={0} start={0.2} end={2.3} shineAt={1.4} />
      </Interactive.Div>
      <Ring name="Timer 72H" start={3.2} end={4.3} valueFrom={0} valueTo={72} suffix="H" done style={{ position: "absolute", right: 250, top: 250 }} />
      <Interactive.Div
        name="Disclaimer"
        style={{
          position: "absolute",
          right: 120,
          bottom: 150,
          fontFamily: "Montserrat",
          fontWeight: 400,
          fontSize: 22,
          color: C.muted,
          opacity: interpolate(frame, [3.2 * fps, 3.6 * fps], [0, 1], clamp),
        }}
      >
        *Jusqu'à 72H selon le type de cheveux, le coiffage et la météo.
      </Interactive.Div>
    </>
  );
};
export const Protection = Interactive.create({ Component: ProtectionInner, layout: "absolute-fill", schema: { ...Interactive.backgroundSchema } });

// ---------------------------------------------------------------- 6. Brand end card
const BrandInner = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <>
      <Interactive.Div
        name="Gold wipe"
        style={{
          position: "absolute",
          left: 960 - 1200,
          top: 540 - 1200,
          width: 2400,
          height: 2400,
          borderRadius: 1200,
          backgroundColor: C.gold,
          scale: interpolate(frame, [0, 0.5 * fps], [0, 1], { ...clamp, easing: Easing.inOut(Easing.cubic) }),
        }}
      />
      <div style={{ position: "absolute", inset: 0, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", paddingBottom: 60 }}>
        <Img
          name="Logo"
          src={staticFile("logo-fr.png")}
          style={{
            width: 190,
            height: 190,
            marginBottom: 20,
            opacity: interpolate(frame, [1.6 * fps, 1.9 * fps], [0, 1], clamp),
            scale: interpolate(frame, [1.6 * fps, 2.1 * fps], [0.4, 1], { ...clamp, easing: Easing.out(Easing.back(2)) }),
          }}
        />
        <Reveal name="Mirror 72H" delay={0.25} stagger={0.18} style={{ fontFamily: "Montserrat", fontWeight: 800, fontSize: 210, lineHeight: 1, color: C.brown }}>
          MIRROR 72H
        </Reveal>
        <Reveal name="Tagline" delay={3.0} stagger={0.08} style={{ fontFamily: "Playfair Display", fontStyle: "italic", fontWeight: 500, fontSize: 70, color: C.brown, marginTop: 26 }}>
          La météo n'a plus le dernier mot.
        </Reveal>
        <Interactive.Div
          name="Website"
          style={{
            marginTop: 40,
            padding: "16px 40px",
            borderRadius: 999,
            backgroundColor: C.brown,
            fontFamily: "Montserrat",
            fontWeight: 700,
            fontSize: 38,
            letterSpacing: 3,
            color: "#F3D9A4",
            opacity: interpolate(frame, [4.2 * fps, 4.5 * fps], [0, 1], clamp),
            scale: interpolate(frame, [4.2 * fps, 4.6 * fps], [0.6, 1], { ...clamp, easing: Easing.out(Easing.back(2)) }),
          }}
        >
          www.glossbyk.com
        </Interactive.Div>
      </div>
    </>
  );
};
export const Brand = Interactive.create({ Component: BrandInner, layout: "absolute-fill", schema: { ...Interactive.backgroundSchema } });
