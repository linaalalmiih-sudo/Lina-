import { useCurrentFrame, useVideoConfig } from "remotion";
import { C, k, rand } from "./timeline";

/**
 * Hair drawn as strands. `frizz` goes from `frizzFrom` to `frizzTo` between
 * `start` and `end` (seconds, scene time). Computed per frame, so the shape
 * itself is not keyframe-editable in Studio; its props are.
 */
export const HairStrands = ({
  width,
  height,
  frizzFrom,
  frizzTo,
  start,
  end,
  shineAt = -1,
  style,
}: {
  readonly width: number;
  readonly height: number;
  readonly frizzFrom: number;
  readonly frizzTo: number;
  readonly start: number;
  readonly end: number;
  readonly shineAt?: number;
  readonly style?: React.CSSProperties;
}) => {
  const frame = useCurrentFrame();
  const f = k(frame, [start, end], [frizzFrom, frizzTo]);
  const N = 22;
  const P = 90;
  const t = frame / 30;
  const strands = new Array(N).fill(0).map((_, i) => {
    const s = rand(i + 3);
    const base = height * 0.18 + (i / (N - 1)) * height * 0.64;
    let d = "";
    for (let j = 0; j <= P; j++) {
      const u = j / P;
      const x = u * width;
      const env = 0.35 + 0.65 * Math.abs(Math.sin(u * 4 + s * 10));
      const calm = Math.sin(u * Math.PI * 1.4 + 0.6) * height * 0.06;
      const fr =
        f *
        env *
        (Math.sin(u * 38 + s * 17 + t * 1.5) * 26 +
          Math.sin(u * 91 + s * 5) * 12 +
          (s - 0.5) * 120 * Math.sin(u * 3 + s * 4));
      d += `${j === 0 ? "M" : "L"}${x.toFixed(1)} ${(base + calm + fr).toFixed(1)} `;
    }
    return { d, s };
  });
  // little curls that sprout when frizzy
  const curls = new Array(26).fill(0).map((_, i) => {
    const x = rand(i + 50) * width;
    const y = height * 0.15 + rand(i + 51) * height * 0.7;
    const r = 10 + rand(i + 52) * 22;
    const g = Math.max(0, Math.min(1, (f - rand(i + 53) * 0.5) * 2));
    let d = "";
    for (let j = 0; j <= 40; j++) {
      const a = j * 0.5 + rand(i) * 6;
      const rr = (r * j) / 40;
      d += `${j === 0 ? "M" : "L"}${(x + Math.cos(a) * rr).toFixed(1)} ${(y - j * 1.6 * g + Math.sin(a) * rr).toFixed(1)} `;
    }
    return { d, g };
  });
  const shine = shineAt >= 0 ? k(frame, [shineAt, shineAt + 1.4], [-0.3, 1.3]) : -1;
  const id = `hair-${width}-${height}`;
  return (
    <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} style={{ overflow: "visible", ...style }}>
      <defs>
        <linearGradient id={id} x1="0" x2="1" y1="0" y2="0">
          <stop offset="0" stopColor={C.copper} />
          <stop offset={Math.max(0, shine - 0.12)} stopColor="#8a4e2a" />
          <stop offset={Math.max(0, shine)} stopColor={shine >= 0 ? "#FFE3A8" : "#8a4e2a"} />
          <stop offset={Math.min(1, shine + 0.12)} stopColor="#8a4e2a" />
          <stop offset="1" stopColor={C.gold} />
        </linearGradient>
      </defs>
      {strands.map((st, i) => (
        <path key={i} d={st.d} fill="none" stroke={`url(#${id})`} strokeWidth={4 + st.s * 3} strokeLinecap="round" opacity={0.65 + 0.35 * st.s} />
      ))}
      {curls.map((c, i) =>
        c.g > 0 ? <path key={`c${i}`} d={c.d} fill="none" stroke="#a8754e" strokeWidth={2.5} opacity={c.g} /> : null,
      )}
    </svg>
  );
};

/** Diagonal rain streaks; amount 0..1 between seconds. */
export const Rain = ({ start, end, width, height }: { readonly start: number; readonly end: number; readonly width: number; readonly height: number }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const amount = k(frame, [start, start + 0.5, end - 0.3, end], [0, 1, 1, 0]);
  return (
    <svg width={width} height={height} style={{ position: "absolute", left: 0, top: 0 }}>
      {new Array(90).fill(0).map((_, i) => {
        if (rand(i + 300) > amount) return null;
        const len = 30 + rand(i + 301) * 50;
        const speed = 28 + rand(i + 302) * 20;
        const y = ((frame * speed * (30 / fps) + rand(i + 303) * height * 2) % (height + 200)) - 100;
        const x = rand(i + 304) * (width + 200) - y * 0.18;
        return <line key={i} x1={x} y1={y} x2={x - len * 0.18} y2={y + len} stroke="#C9D3F0" strokeWidth={2.4} strokeLinecap="round" opacity={0.25 + rand(i + 305) * 0.4} />;
      })}
    </svg>
  );
};

/** Subtitles: *word* is shown in the accent colour. */
export const Subtitles = ({ lines, dark }: { readonly lines: [number, number, string][]; readonly dark: number }) => {
  const frame = useCurrentFrame();
  const t = frame / 30;
  const cur = lines.find(([a, b]) => t >= a && t < b);
  if (!cur) return null;
  const parts = cur[2].split(/(\*[^*]+\*)/);
  const onGold = t >= dark;
  return (
    <div
      style={{
        position: "absolute",
        left: 0,
        right: 0,
        bottom: 70,
        textAlign: "center",
        fontFamily: "Montserrat",
        fontWeight: 600,
        fontSize: 40,
        color: onGold ? C.brown : C.cream,
      }}
    >
      {parts.map((p, i) =>
        p.startsWith("*") ? (
          <span key={i} style={{ color: onGold ? "#FFF6E6" : C.gold, fontWeight: 700 }}>
            {p.slice(1, -1)}
          </span>
        ) : (
          <span key={i}>{p}</span>
        ),
      )}
    </div>
  );
};
