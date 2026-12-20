import { Easing, interpolate } from "remotion";

export const FPS = 30;
export const DURATION_S = 24.5;

export const C = {
  bg: "#120B08",
  cream: "#F7EFE4",
  gold: "#D9A94E",
  copper: "#B5652D",
  brown: "#2A1810",
  muted: "#8A6A4A",
};

/** Voice-over start times (seconds); durations come from vo.json. */
export const VO = [0.3, 3.5, 6.2, 9.9, 13.9, 18.7];

/** Scene boundaries (seconds). */
export const SCENES = [0, 3.4, 6.1, 9.8, 13.8, 18.5, DURATION_S];

const ease = Easing.inOut(Easing.cubic);
export const k = (frame: number, s: number[], v: number[], easing: (t: number) => number = ease) =>
  interpolate(frame, s.map((x) => x * FPS), v, { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing });

export const rand = (i: number) => {
  const x = Math.sin(i * 127.1 + 311.7) * 43758.5453;
  return x - Math.floor(x);
};
