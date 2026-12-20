import type React from "react";
import { Easing, Img, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";

export const FPS = 30;

/** GlossbyK light palette */
export const P = {
  bg: "#F4ECE1",
  bg2: "#EADCC9",
  ink: "#2A1810",
  soft: "#7A5E48",
  gold: "#C08A2E",
  goldLight: "#E8C27A",
  plum: "#4A2A24",
  white: "#FFFDF9",
};

export const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const easeOut = Easing.bezier(0.16, 1, 0.3, 1);
const easeInOut = Easing.inOut(Easing.cubic);

/** Interpolate on seconds. */
export const at = (frame: number, s: number[], v: number[], easing: (t: number) => number = easeInOut) =>
  interpolate(frame, s.map((x) => x * FPS), v, { ...clamp, easing });

/** 0→1 spring starting at t seconds. */
export const useSpring = (t: number, damping = 14, mass = 0.8) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return spring({ frame: frame - t * fps, fps, config: { damping, mass, stiffness: 120 } });
};

/** Exit progress 0→1 over 0.45s starting at t. */
const useExit = (t: number | undefined) => {
  const frame = useCurrentFrame();
  if (t === undefined) return 0;
  return interpolate(frame, [t * FPS, (t + 0.45) * FPS], [0, 1], { ...clamp, easing: Easing.in(Easing.cubic) });
};

/**
 * Photoreal cutout object: pops in with a spring from below + blur,
 * floats gently, casts a soft contact shadow, and leaves at `outAt`.
 */
export const Obj: React.FC<{
  src: string;
  x: number; // center x (px)
  y: number; // center y (px)
  w: number; // width (px)
  inAt: number;
  outAt?: number;
  rot?: number;
  float?: number; // px amplitude
  shadow?: boolean;
  from?: "bottom" | "left" | "right" | "top" | "scale";
  exitTo?: "left" | "right" | "down" | "fade";
  style?: React.CSSProperties;
  children?: React.ReactNode;
}> = ({ src, x, y, w, inAt, outAt, rot = 0, float = 10, shadow = true, from = "bottom", exitTo = "fade", style, children }) => {
  const frame = useCurrentFrame();
  const p = useSpring(inAt);
  const e = useExit(outAt);
  if (frame < inAt * FPS - 1) return null;
  if (outAt !== undefined && frame > (outAt + 0.5) * FPS) return null;
  const t = frame / FPS;
  const off = (1 - p) * 220;
  const dx = from === "left" ? -off * 2 : from === "right" ? off * 2 : 0;
  const dy = from === "bottom" ? off : from === "top" ? -off : 0;
  const ex = exitTo === "left" ? -e * 900 : exitTo === "right" ? e * 900 : 0;
  const ey = exitTo === "down" ? e * 500 : 0;
  const sc = (from === "scale" ? 0.4 + 0.6 * p : 0.85 + 0.15 * p) * (exitTo === "fade" ? 1 - e * 0.15 : 1);
  const fl = Math.sin(t * 1.6 + x * 0.01) * float;
  const r = rot + (1 - p) * (from === "left" ? -12 : 12) + Math.sin(t * 1.1 + y) * float * 0.08;
  return (
    <div
      style={{
        position: "absolute",
        left: x - w / 2,
        top: y,
        width: w,
        transform: `translate(${dx + ex}px, calc(-50% + ${dy + ey + fl}px)) rotate(${r}deg) scale(${sc})`,
        opacity: Math.min(1, p * 1.4) * (1 - e),
        filter: `blur(${Math.max(0, 1 - p * 1.3) * 14}px)${shadow ? ` drop-shadow(0 ${30 + fl * 0.6}px 40px rgba(74,42,36,0.28)) drop-shadow(0 6px 10px rgba(74,42,36,0.18))` : ""}`,
        ...style,
      }}
    >
      <Img src={staticFile(`x/${src}.webp`)} style={{ width: "100%", display: "block" }} />
      {children}
    </div>
  );
};

/**
 * Headline written word by word. Words wrapped in *stars* are the accent
 * (gold serif italic), as in the reference video.
 */
export const Headline: React.FC<{
  text: string;
  at: number;
  outAt?: number;
  x?: number;
  y?: number;
  size?: number;
  width?: number;
  align?: "left" | "center";
  stagger?: number;
  color?: string;
  accent?: string;
}> = ({ text, at: t0, outAt, x = 120, y = 110, size = 78, width = 1100, align = "left", stagger = 0.11, color = P.ink, accent: accentColor = P.gold }) => {
  const frame = useCurrentFrame();
  const e = useExit(outAt);
  if (frame < t0 * FPS - 1) return null;
  if (outAt !== undefined && frame > (outAt + 0.5) * FPS) return null;
  const words = text.split(" ");
  return (
    <div
      style={{
        position: "absolute",
        left: align === "center" ? x - width / 2 : x,
        top: y,
        width,
        display: "flex",
        flexWrap: "wrap",
        justifyContent: align === "center" ? "center" : "flex-start",
        columnGap: "0.26em",
        rowGap: 4,
        fontFamily: "Montserrat",
        fontWeight: 800,
        fontSize: size,
        lineHeight: 1.08,
        letterSpacing: "-0.02em",
        color,
        opacity: 1 - e,
        transform: `translateY(${-e * 40}px)`,
        filter: `blur(${e * 10}px)`,
      }}
    >
      {words.map((w, i) => {
        const accent = w.includes("*");
        const clean = w.replace(/\*/g, "");
        const s = (t0 + i * stagger) * FPS;
        const p = interpolate(frame, [s, s + 0.5 * FPS], [0, 1], { ...clamp, easing: easeOut });
        return (
          <span
            key={i}
            style={{
              display: "inline-block",
              opacity: p,
              transform: `translateY(${(1 - p) * 50}px) rotate(${(1 - p) * 4}deg)`,
              filter: `blur(${(1 - p) * 12}px)`,
              ...(accent
                ? {
                    fontFamily: "Playfair Display",
                    fontStyle: "italic",
                    fontWeight: 500,
                    fontSize: size * 1.12,
                    color: accentColor,
                    letterSpacing: 0,
                  }
                : {}),
            }}
          >
            {clean}
          </span>
        );
      })}
    </div>
  );
};

/** White rounded label that pops in. */
export const Pill: React.FC<{
  x: number;
  y: number;
  at: number;
  outAt?: number;
  children: React.ReactNode;
  dark?: boolean;
  size?: number;
}> = ({ x, y, at: t0, outAt, children, dark, size = 30 }) => {
  const frame = useCurrentFrame();
  const p = useSpring(t0, 11, 0.6);
  const e = useExit(outAt);
  if (frame < t0 * FPS - 1) return null;
  const fl = Math.sin(frame / FPS * 1.8 + x) * 5;
  return (
    <div
      style={{
        position: "absolute",
        left: x,
        top: y,
        transform: `translate(-50%, calc(-50% + ${fl}px)) scale(${p * (1 - e * 0.3)})`,
        opacity: Math.min(1, p * 2) * (1 - e),
        background: dark ? P.ink : P.white,
        color: dark ? P.white : P.ink,
        fontFamily: "Montserrat",
        fontWeight: 700,
        fontSize: size,
        padding: `${size * 0.55}px ${size * 1.05}px`,
        borderRadius: 999,
        whiteSpace: "nowrap",
        display: "flex",
        alignItems: "center",
        gap: size * 0.45,
        boxShadow: "0 18px 40px rgba(74,42,36,0.16), 0 3px 8px rgba(74,42,36,0.10)",
      }}
    >
      {children}
    </div>
  );
};

/** Gold check disc that draws itself. */
export const Check: React.FC<{ at: number; size?: number }> = ({ at: t0, size = 40 }) => {
  const frame = useCurrentFrame();
  const p = useSpring(t0, 10, 0.5);
  const d = interpolate(frame, [(t0 + 0.1) * FPS, (t0 + 0.4) * FPS], [24, 0], clamp);
  return (
    <svg width={size} height={size} viewBox="0 0 40 40" style={{ transform: `scale(${p})`, flexShrink: 0 }}>
      <circle cx="20" cy="20" r="19" fill={P.gold} />
      <path d="M11 20.5 L17.5 27 L29 14" fill="none" stroke="#fff" strokeWidth="4" strokeLinecap="round" strokeLinejoin="round" strokeDasharray="24" strokeDashoffset={d} />
    </svg>
  );
};

/** Number counting between two values. */
export const Count: React.FC<{ from: number; to: number; start: number; end: number; suffix?: string }> = ({ from, to, start, end, suffix = "" }) => {
  const frame = useCurrentFrame();
  const v = at(frame, [start, end], [from, to], Easing.out(Easing.cubic));
  return (
    <span style={{ fontVariantNumeric: "tabular-nums" }}>
      {Math.round(v)}
      {suffix}
    </span>
  );
};

/** Soft light studio backdrop with a warm floor glow. */
export const Backdrop: React.FC = () => {
  const frame = useCurrentFrame();
  const drift = Math.sin(frame / 90) * 40;
  return (
    <div
      style={{
        position: "absolute",
        inset: 0,
        background: `radial-gradient(ellipse 70% 60% at ${60 + drift / 20}% 45%, ${P.white} 0%, ${P.bg} 55%, ${P.bg2} 100%)`,
      }}
    />
  );
};

export const rand = (i: number) => {
  const x = Math.sin(i * 127.1 + 311.7) * 43758.5453;
  return x - Math.floor(x);
};
