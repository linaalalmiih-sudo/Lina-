import { Audio } from "@remotion/media";
import { AbsoluteFill, Interactive, staticFile, Track, useCurrentFrame, useVideoConfig } from "remotion";
import "../fonts";
import { Brand, Brushing, Frizz, Humidity, Protection, Solution } from "./scenes";
import { C, SCENES } from "./timeline";
import { Subtitles } from "./visuals";

const Chrome = () => {
  const frame = useCurrentFrame();
  const t = frame / 30;
  const idx = SCENES.findIndex((s, i) => t >= s && t < SCENES[i + 1]);
  const onGold = t >= SCENES[5] + 0.3;
  return (
    <div
      style={{
        position: "absolute",
        left: 90,
        right: 90,
        top: 56,
        display: "flex",
        justifyContent: "space-between",
        fontFamily: "Montserrat",
        fontWeight: 600,
        fontSize: 20,
        letterSpacing: 5,
        color: onGold ? C.brown : C.muted,
      }}
    >
      <span>GLOSS BY K — MIRROR 72H</span>
      <span>
        {String(idx + 1).padStart(2, "0")} / 06
      </span>
    </div>
  );
};

export const GlossAd = () => {
  const { fps } = useVideoConfig();
  return (
    <AbsoluteFill style={{ backgroundColor: C.bg }}>
      <Track name="Scenes">
        <Brushing name="1 Brushing" durationInFrames={3.4 * fps} style={{ backgroundColor: C.bg }} />
        <Humidity name="2 Humidité" from={3.4 * fps} durationInFrames={2.7 * fps} style={{ backgroundColor: "#0F0E14" }} />
        <Frizz name="3 Frisottis" from={6.1 * fps} durationInFrames={3.7 * fps} style={{ backgroundColor: "#0F0E14" }} />
        <Solution name="4 Mirror 72H" from={9.8 * fps} durationInFrames={4 * fps} style={{ backgroundColor: C.bg }} />
        <Protection name="5 Protection" from={13.8 * fps} durationInFrames={4.7 * fps} style={{ backgroundColor: C.bg }} />
        <Brand name="6 Marque" from={18.5 * fps} durationInFrames={6 * fps} style={{ backgroundColor: C.bg }} />
      </Track>
      <Interactive.Div name="Top bar" style={{ position: "absolute", inset: 0 }}>
        <Chrome />
      </Interactive.Div>
      <Subtitles
        dark={18.8}
        lines={[
          [0.3, 1.5, "Une heure de *brushing*."],
          [1.55, 3.2, "Un résultat *parfait*."],
          [3.5, 4.8, "Puis l'*humidité* s'invite…"],
          [4.8, 6.0, "et tout *gonfle*."],
          [6.2, 7.1, "*Frisottis*."],
          [7.1, 7.9, "*Volume*."],
          [7.9, 9.7, "Plus rien ne *tient*."],
          [9.9, 11.6, "*Mirror 72H* dépose"],
          [11.6, 13.75, "un voile *invisible* et léger,"],
          [13.9, 16.1, "qui *protège* ta coiffure"],
          [16.1, 17.2, "des frisottis et de l'humidité,"],
          [17.2, 18.4, "jusqu'à *72 heures*."],
          [18.7, 20.0, "*Mirror 72H*,"],
          [20.1, 21.3, "par *Gloss By K*."],
          [21.5, 23.6, "La météo n'a plus le *dernier mot*."],
        ]}
      />
      <Track name="Voix off">
        <Audio name="VO 1" src={staticFile("audio/vo-1.wav")} from={0.3 * fps} />
        <Audio name="VO 2" src={staticFile("audio/vo-2.wav")} from={3.5 * fps} />
        <Audio name="VO 3" src={staticFile("audio/vo-3.wav")} from={6.2 * fps} />
        <Audio name="VO 4" src={staticFile("audio/vo-4.wav")} from={9.9 * fps} />
        <Audio name="VO 5" src={staticFile("audio/vo-5.wav")} from={13.9 * fps} />
        <Audio name="VO 6" src={staticFile("audio/vo-6.wav")} from={18.7 * fps} />
      </Track>
      <Audio name="Musique et bruitages" src={staticFile("audio/musique.wav")} volume={0.55} />
    </AbsoluteFill>
  );
};
