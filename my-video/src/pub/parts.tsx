import type React from "react";
import { Easing, Interactive, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { C } from "./timeline";

/** Headline text that slides in from a blur, word by word. */
const RevealInner = ({
  children,
  style,
  delay,
  stagger,
}: {
  readonly children: React.ReactNode;
  readonly style: React.CSSProperties;
  readonly delay: number;
  readonly stagger: number;
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const words = String(children).split(" ");
  return (
    <div style={{ margin: 0, display: "flex", flexWrap: "wrap", columnGap: "0.28em", ...style }}>
      {words.map((w, i) => {
        const start = (delay + i * stagger) * fps;
        const p = interpolate(frame, [start, start + 0.45 * fps], [0, 1], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
          easing: Easing.bezier(0.16, 1, 0.3, 1),
        });
        return (
          <span
            key={i}
            style={{
              display: "inline-block",
              opacity: p,
              filter: `blur(${(1 - p) * 18}px)`,
              translate: `${(1 - p) * 60}px 0px`,
            }}
          >
            {w}
          </span>
        );
      })}
    </div>
  );
};

export const Reveal = Interactive.create({
  Component: RevealInner,
  layout: "none",
  schema: {
    ...Interactive.textSchema,
    ...Interactive.childrenSchema,
    delay: { type: "number", hiddenFromList: false, default: 0, min: 0, step: 0.05, description: "Delay (s)" },
    stagger: { type: "number", hiddenFromList: false, default: 0.12, min: 0, step: 0.01, description: "Delay between words (s)" },
  },
});

/** Rounded label that pops in, then gets a check mark. */
const PillInner = ({
  children,
  style,
  delay,
  checkAt,
  filled,
}: {
  readonly children: React.ReactNode;
  readonly style: React.CSSProperties;
  readonly delay: number;
  readonly checkAt: number;
  readonly filled: boolean;
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const pop = interpolate(frame, [delay * fps, (delay + 0.35) * fps], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.out(Easing.back(2)),
  });
  const check = interpolate(frame, [checkAt * fps, (checkAt + 0.3) * fps], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.out(Easing.back(2.5)),
  });
  const on = filled || check > 0.5;
  return (
    <div
      style={{
        display: "inline-flex",
        alignItems: "center",
        gap: 18,
        padding: "16px 20px 16px 34px",
        borderRadius: 999,
        fontFamily: "Montserrat",
        fontWeight: 800,
        fontSize: 36,
        letterSpacing: 1,
        color: on ? C.brown : C.cream,
        backgroundColor: on ? C.gold : "rgba(247,239,228,0.06)",
        border: `2px solid ${on ? C.gold : "rgba(247,239,228,0.18)"}`,
        opacity: pop,
        scale: `${0.6 + 0.4 * pop}`,
        ...style,
      }}
    >
      {children}
      <div
        style={{
          width: 46,
          height: 46,
          borderRadius: 999,
          backgroundColor: C.cream,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          scale: `${Math.max(0.001, check)}`,
        }}
      >
        <svg width="26" height="26" viewBox="0 0 24 24">
          <path d="M4 12.5 L10 18 L20 6" fill="none" stroke={C.brown} strokeWidth="3.6" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </div>
    </div>
  );
};

export const Pill = Interactive.create({
  Component: PillInner,
  layout: "none",
  schema: {
    ...Interactive.childrenSchema,
    delay: { type: "number", hiddenFromList: false, default: 0, min: 0, step: 0.05, description: "Appears at (s)" },
    checkAt: { type: "number", hiddenFromList: false, default: 0.5, min: 0, step: 0.05, description: "Checked at (s)" },
    filled: { type: "boolean", default: false, description: "Filled from the start" },
  },
});

/** Circular timer: a ring that fills while a counter runs. */
const RingInner = ({
  style,
  start,
  end,
  valueFrom,
  valueTo,
  suffix,
  done,
}: {
  readonly style: React.CSSProperties;
  readonly start: number;
  readonly end: number;
  readonly valueFrom: number;
  readonly valueTo: number;
  readonly suffix: string;
  readonly done: boolean;
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const pop = interpolate(frame, [(start - 0.3) * fps, start * fps], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.out(Easing.back(1.6)),
  });
  const p = interpolate(frame, [start * fps, end * fps], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.inOut(Easing.cubic),
  });
  const fin = done
    ? interpolate(frame, [end * fps, (end + 0.35) * fps], [0, 1], {
        extrapolateLeft: "clamp",
        extrapolateRight: "clamp",
        easing: Easing.out(Easing.back(2.2)),
      })
    : 0;
  const R = 200;
  const L = 2 * Math.PI * R;
  const value = Math.round(valueFrom + (valueTo - valueFrom) * p);
  return (
    <div style={{ position: "relative", width: 480, height: 480, opacity: pop, scale: `${0.7 + 0.3 * pop}`, ...style }}>
      <svg width="480" height="480" viewBox="0 0 480 480" style={{ position: "absolute", inset: 0 }}>
        <circle cx="240" cy="240" r={R} fill="none" stroke="rgba(247,239,228,0.1)" strokeWidth="22" />
        <circle
          cx="240"
          cy="240"
          r={R}
          fill={fin > 0 ? C.gold : "none"}
          fillOpacity={fin}
          stroke={C.gold}
          strokeWidth="22"
          strokeLinecap="round"
          strokeDasharray={L}
          strokeDashoffset={L * (1 - p)}
          transform="rotate(-90 240 240)"
        />
      </svg>
      <div
        style={{
          position: "absolute",
          inset: 0,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          fontFamily: "Montserrat",
          fontWeight: 800,
          fontSize: 120,
          color: C.cream,
          opacity: 1 - fin,
        }}
      >
        {String(value).padStart(2, "0")}
        <span style={{ fontSize: 64, marginLeft: 6, color: C.gold }}>{suffix}</span>
      </div>
      <svg
        width="480"
        height="480"
        viewBox="0 0 480 480"
        style={{ position: "absolute", inset: 0, scale: `${Math.max(0.001, fin)}` }}
      >
        <path d="M160 245 L215 300 L325 185" fill="none" stroke={C.brown} strokeWidth="34" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    </div>
  );
};

export const Ring = Interactive.create({
  Component: RingInner,
  layout: "none",
  schema: {
    start: { type: "number", hiddenFromList: false, default: 0, step: 0.05, description: "Starts counting (s)" },
    end: { type: "number", hiddenFromList: false, default: 1, step: 0.05, description: "Ends counting (s)" },
    valueFrom: { type: "number", hiddenFromList: false, default: 0, description: "Counter from" },
    valueTo: { type: "number", hiddenFromList: false, default: 60, description: "Counter to" },
    suffix: { type: "string", default: "", description: "Unit" },
    done: { type: "boolean", default: true, description: "Turn into a check mark" },
  },
});
